"""챗봇이 호출할 수 있는 도구(tool) 모음.

원칙
  - LLM 이 만든 인자는 전부 신뢰하지 않고 서버에서 검증한다. (Groq 도 인자 JSON 의 유효성을 보장하지 않는다)
  - 도구 하나 = 고정된 질문 하나. LLM 이 SQL 을 쓰지 않는다. (text-to-SQL 금지)
  - 검증 실패는 예외가 아니라 {"error": ...} 로 LLM 에게 돌려줘서, 스스로 고치거나 사용자에게 되묻게 한다.
  - 기간 계산은 LLM 이 아니라 서버가 한다 (period 인자 → DateRange).
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pages import get_page, routable_pages
from repositories import (
    DateRange,
    EmployeeRepository,
    IngredientRepository,
    MenuRepository,
    OrderFilter,
    OrderRepository,
    Page,
    PurchaseOrderRepository,
    SalesReportRepository,
    StatisticsRepository,
    StatsFilter,
)
from repositories.filters import MAX_CATEGORY_LENGTH, PERIODS, STATS_PERIOD_OPTIONS
from statuses import ORDER_STATUS_OPTIONS, PURCHASE_STATUS_OPTIONS, status_values

ORDER_TYPE_OPTIONS = (("HALL", "매장"), ("DELIVERY", "배달"))  # orders.order_type 의 허용값 (주문 화면 필터와 같음)

logger = logging.getLogger(__name__)

TOOL_ERROR_MESSAGE = "데이터를 조회하는 중 오류가 발생했습니다."
STOCK_TOOL_LIMIT = 20  # 재고 도구가 한 번에 돌려주는 최대 건수 (DB 에서 이만큼만 읽는다)
LIST_TOOL_LIMIT = 20   # 주문·발주·메뉴·직원 목록 도구가 한 번에 돌려주는 최대 건수
MAX_LIST_PAGE = 50     # 목록 도구의 page 상한
MAX_ID = 2_147_483_647  # PostgreSQL INT 의 상한 (이보다 큰 번호는 조회하지 않는다)
# 통계 추이는 한 번에 100행을 넘기지 않도록 집계 단위별로 조회 기간을 제한한다
TREND_MAX_DAYS = {"day": 92, "week": 366, "month": 366 * 3, "year": 366 * 3}


# ── 기반 ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict  # JSON Schema
    handler: Callable[[dict], dict]

    def spec(self) -> dict:
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }


def jsonable(value: Any) -> Any:
    """Decimal / date 를 JSON 으로 직렬화 가능한 값으로 바꾼다."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


class ToolRegistry:
    def __init__(self, tools: list[Tool]):
        self._tools = {t.name: t for t in tools}

    def specs(self) -> list[dict]:
        return [t.spec() for t in self._tools.values()]

    def call(self, name: str, raw_arguments: Any) -> dict:
        """도구를 실행하고 항상 dict 를 반환한다. 실패하면 {"error": 사유}."""
        tool = self._tools.get(name)
        if tool is None:
            return {"error": f"알 수 없는 도구입니다: {name}"}

        try:
            if isinstance(raw_arguments, str):
                args = json.loads(raw_arguments) if raw_arguments.strip() else {}
            else:
                args = raw_arguments or {}
            if not isinstance(args, dict):
                raise ValueError("도구 인자는 JSON 객체여야 합니다.")
            return jsonable(tool.handler(args))
        except json.JSONDecodeError:
            return {"error": "도구 인자의 JSON 형식이 올바르지 않습니다."}
        except ValueError as e:  # 사용자/LLM 입력 오류: 사유를 LLM 에게 전달
            return {"error": str(e)}
        except Exception:
            logger.exception("도구 실행 실패: %s", name)
            return {"error": TOOL_ERROR_MESSAGE}


# ── 스키마 조각 ──────────────────────────────────────────────────────

_PERIOD_PROP = {
    "type": "string",
    "enum": list(PERIODS),
    "description": "상대 기간. " + " / ".join(f"{k}={v}" for k, v in PERIODS.items()),
}
_DATE_PROPS = {
    "period": _PERIOD_PROP,
    "start_date": {"type": "string", "description": "시작일 YYYY-MM-DD (end_date 와 함께 사용, period 보다 우선)"},
    "end_date": {"type": "string", "description": "종료일 YYYY-MM-DD (포함)"},
}


def _int_arg(args: dict, key: str, default: int, low: int, high: int) -> int:
    raw = args.get(key, default)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{key} 는 정수여야 합니다.") from None
    if not low <= value <= high:
        raise ValueError(f"{key} 는 {low}~{high} 사이여야 합니다.")
    return value


def _id_arg(args: dict, key: str) -> int:
    """양의 정수 번호 (주문 번호, 메뉴 번호 등). bool·문자열 숫자 변환 실수·INT 범위 초과를 거부한다."""
    raw = args.get(key)
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"{key} 가 필요합니다. (정수)")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{key} 는 정수여야 합니다.") from None
    if not 1 <= value <= MAX_ID:
        raise ValueError(f"{key} 는 1 이상의 올바른 번호여야 합니다.")
    return value


def _list_page(args: dict) -> Page:
    """목록 도구 공통: limit(1~20, 기본 10)과 page(1~50, 기본 1)."""
    return Page(_int_arg(args, "page", 1, 1, MAX_LIST_PAGE), _int_arg(args, "limit", 10, 1, LIST_TOOL_LIMIT))


_LIST_PROPS = {
    "limit": {"type": "integer", "description": f"한 번에 가져올 건수 (1~{LIST_TOOL_LIMIT}, 기본 10)"},
    "page": {"type": "integer", "description": f"페이지 번호 (1~{MAX_LIST_PAGE}, 기본 1). has_more 가 true 일 때 다음 페이지를 조회"},
}


# ── 도구 구성 ────────────────────────────────────────────────────────

def build_tools(
    reports: SalesReportRepository,
    ingredients: IngredientRepository,
    today_fn: Callable[[], date],
    *,
    orders: OrderRepository | None = None,
    purchase_orders: PurchaseOrderRepository | None = None,
    menus: MenuRepository | None = None,
    employees: EmployeeRepository | None = None,
    stats: StatisticsRepository | None = None,
) -> ToolRegistry:
    """도구 목록을 만든다. 키워드 인자로 레포지토리를 넘긴 화면의 도구만 등록된다.

    화면(페이지)마다 하나씩 짝이 있다: 주문=orders, 발주=purchase_orders, 메뉴=menus, 직원=employees, 통계=stats.
    챗봇에는 반드시 읽기 전용 레포지토리(repositories.readonly)를 넘길 것.
    """
    status_labels = dict(ORDER_STATUS_OPTIONS)
    purchase_status_labels = dict(PURCHASE_STATUS_OPTIONS)

    def period_of(args: dict) -> DateRange:
        return DateRange.from_args(args, today_fn())

    # 1) 페이지 이동 ----------------------------------------------------
    # 같은 이름의 파라미터를 여러 페이지가 쓰면(q: 재고·메뉴, status: 주문·발주 ...) 설명을 합쳐서 한 속성으로 만든다.
    nav_types: dict[str, str] = {}
    nav_notes: dict[str, list[str]] = {}
    for page in routable_pages():
        for name, spec in page.params.items():
            nav_types.setdefault(name, "integer" if spec.kind == "int" else "string")
            notes = nav_notes.setdefault(name, [])
            if spec.description not in notes:
                notes.append(spec.description)
    nav_props: dict[str, dict] = {
        name: {"type": nav_types[name],
               "description": " / ".join(notes) + " (페이지별 허용값은 시스템 안내의 페이지 목록 참고)"}
        for name, notes in nav_notes.items()
    }
    # period 는 두 가지 뜻이 있다: 상대 기간(today, last_month ...)은 서버가 start_date/end_date 로 바꿔 주고,
    # 통계 페이지의 집계 단위(day/week/month/year)는 그대로 페이지 파라미터로 넘긴다. 두 값 집합은 겹치지 않는다.
    nav_props["period"] = {
        "type": "string",
        "enum": [*PERIODS, *(v for v, _ in STATS_PERIOD_OPTIONS)],
        "description": _PERIOD_PROP["description"]
        + " / 통계 페이지의 집계 단위: " + " / ".join(f"{v}={label}" for v, label in STATS_PERIOD_OPTIONS),
    }

    def navigate(args: dict) -> dict:
        page = get_page(args.get("endpoint"))
        if page is None or not page.routable:
            raise ValueError(f"이동할 수 없는 페이지입니다: {args.get('endpoint')}")

        params = args.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError("params 는 객체여야 합니다.")
        params = dict(params)

        if params.get("period") in PERIODS:  # 상대 기간 → 날짜 범위 (집계 단위 값은 건드리지 않는다)
            period = params.pop("period")
            if "start_date" in page.params and not (params.get("start_date") and params.get("end_date")):
                rng = DateRange.from_args({"period": period}, today_fn())
                params["start_date"], params["end_date"] = rng.start_date, rng.end_date

        url = page.build_url(params)
        return {
            "ok": True,
            "page": page.label,
            "note": "사용자 화면에 이동 버튼이 표시됩니다. 어떤 조건으로 열리는지 한 문장으로 안내하세요.",
            "link": {"label": f"{page.label} 페이지로 이동", "url": url},
        }

    navigate_tool = Tool(
        name="navigate",
        description="사용자를 시스템의 특정 페이지로 안내한다. '~보여줘', '~어디서 해?', '~화면 열어줘' 같은 요청에 사용한다.",
        parameters={
            "type": "object",
            "properties": {
                "endpoint": {"type": "string", "enum": [p.endpoint for p in routable_pages()],
                             "description": "이동할 페이지의 endpoint"},
                "params": {"type": "object", "properties": nav_props,
                           "description": "페이지를 열 때 미리 채울 검색 조건 (필요할 때만)"},
            },
            "required": ["endpoint"],
        },
        handler=navigate,
    )

    # 2) 숫자 질문 ------------------------------------------------------
    def sales_summary(args: dict) -> dict:
        rng = period_of(args)
        row = reports.sales_summary(rng)
        return {"period": [rng.start_date, rng.end_date], "definition": "환불 제외 주문 기준", **row}

    def order_status_counts(args: dict) -> dict:
        rng = period_of(args)
        rows = reports.order_status_counts(rng)
        total = sum(r["order_count"] for r in rows)
        refunded = sum(r["order_count"] for r in rows if r["status"] == "REFUNDED")
        by_status = [{**r, "label": status_labels.get(r["status"], r["status"])} for r in rows]
        return {
            "period": [rng.start_date, rng.end_date],
            "by_status": by_status,
            "total_orders": total,
            # 비율은 LLM 이 계산하지 않고 서버가 계산한다
            "refund_rate_percent": round(refunded / total * 100, 1) if total else 0,
        }

    def top_menus(args: dict) -> dict:
        rng = period_of(args)
        limit = _int_arg(args, "limit", 5, 1, 10)
        by = str(args.get("by", "quantity"))
        rows = reports.top_menus(rng, limit, by)
        return {"period": [rng.start_date, rng.end_date], "ranked_by": by,
                "definition": "환불 제외 주문 기준", "menus": rows}

    def purchase_summary(args: dict) -> dict:
        rng = period_of(args)
        row = reports.purchase_summary(rng)
        return {"period": [rng.start_date, rng.end_date], "definition": "환불 제외 발주 기준", **row}

    def ingredient_stock(args: dict) -> dict:
        keyword = str(args.get("keyword", "")).strip()[:50]
        result = ingredients.search(keyword, Page(1, STOCK_TOOL_LIMIT))
        return {"keyword": keyword, "count": len(result.items), "has_more": result.has_next, "items": result.items}

    date_schema = {"type": "object", "properties": _DATE_PROPS}

    extra: list[Tool] = []

    # 3) 화면별 조회 도구 --------------------------------------------------
    def optional_filter(args: dict, allowed_statuses, allow_order_type: bool = False) -> OrderFilter:
        """주문·발주 목록 조건. 기간(period 또는 start_date·end_date)과 status(주문은 order_type 도)는 모두 선택."""
        start = end = None
        if args.get("period") or args.get("start_date") or args.get("end_date"):
            rng = period_of(args)
            start, end = rng.start_date, rng.end_date
        status = str(args["status"]).strip() if args.get("status") else None
        order_type = str(args["order_type"]).strip() if allow_order_type and args.get("order_type") else None
        flt = OrderFilter(start, end, status, order_type)
        flt.validate(allowed_statuses, allowed_order_types=[v for v, _ in ORDER_TYPE_OPTIONS])
        return flt

    def list_args_schema(options, with_order_type: bool = False) -> dict:
        props = {
            **_DATE_PROPS,
            "status": {"type": "string", "enum": [v for v, _ in options],
                       "description": "처리 상태. " + " / ".join(f"{v}={label}" for v, label in options)},
        }
        if with_order_type:
            props["order_type"] = {"type": "string", "enum": [v for v, _ in ORDER_TYPE_OPTIONS],
                                   "description": "주문 유형. " + " / ".join(f"{v}={label}" for v, label in ORDER_TYPE_OPTIONS)}
        return {"type": "object", "properties": {**props, **_LIST_PROPS}}

    if orders is not None:
        def order_list(args: dict) -> dict:
            flt = optional_filter(args, status_values(ORDER_STATUS_OPTIONS), allow_order_type=True)
            result = orders.search(flt, _list_page(args))
            rows = [{**r, "status_label": status_labels.get(r["status"], r["status"])} for r in result.items]
            return {"filter": {"start_date": flt.start_date, "end_date": flt.end_date, "status": flt.status,
                               "order_type": flt.order_type},
                    "order": "최신 주문 번호순", "count": len(rows), "has_more": result.has_next, "orders": rows}

        def order_detail(args: dict) -> dict:
            order_id = _id_arg(args, "order_id")
            order = orders.find(order_id)
            if order is None:
                raise ValueError(f"{order_id}번 주문이 없습니다.")
            return {**order, "status_label": status_labels.get(order["status"], order["status"]),
                    "items": orders.find_items(order_id)}

        extra += [
            Tool("order_list",
                 f"주문 내역 목록(주문 번호·유형·상태·금액·일시)을 조회한다. 기간·상태·주문 유형(매장/배달)은 선택. 최대 {LIST_TOOL_LIMIT}건씩 "
                 "최신순으로 돌려주며 has_more 가 true 면 더 있다. 건수·합계는 이 도구가 아니라 sales_summary 등으로 구한다.",
                 list_args_schema(ORDER_STATUS_OPTIONS, with_order_type=True), order_list),
            Tool("order_detail", "주문 번호 하나의 상세(주문 정보와 메뉴별 수량·단가·소계)를 조회한다.",
                 {"type": "object", "properties": {"order_id": {"type": "integer", "description": "주문 번호"}},
                  "required": ["order_id"]}, order_detail),
        ]

    if purchase_orders is not None:
        def purchase_order_list(args: dict) -> dict:
            flt = optional_filter(args, status_values(PURCHASE_STATUS_OPTIONS))
            result = purchase_orders.search(flt, _list_page(args))
            rows = [{**r, "status_label": purchase_status_labels.get(r["status"], r["status"])} for r in result.items]
            return {"filter": {"start_date": flt.start_date, "end_date": flt.end_date, "status": flt.status},
                    "order": "최신 발주 번호순", "count": len(rows), "has_more": result.has_next, "purchase_orders": rows}

        def purchase_order_detail(args: dict) -> dict:
            po_id = _id_arg(args, "purchase_order_id")
            po = purchase_orders.find(po_id)
            if po is None:
                raise ValueError(f"{po_id}번 발주가 없습니다.")
            return {**po, "status_label": purchase_status_labels.get(po["status"], po["status"]),
                    "items": purchase_orders.find_items(po_id)}

        extra += [
            Tool("purchase_order_list",
                 f"식자재 발주 내역 목록(발주 번호·담당 직원·상태·금액·처리일시)을 조회한다. 기간·상태는 선택. 최대 {LIST_TOOL_LIMIT}건씩 "
                 "최신순. 발주 비용 합계는 purchase_summary 로 구한다.",
                 list_args_schema(PURCHASE_STATUS_OPTIONS), purchase_order_list),
            Tool("purchase_order_detail", "발주 번호 하나의 상세(발주 정보와 식자재별 수량·단가·소계)를 조회한다.",
                 {"type": "object", "properties": {"purchase_order_id": {"type": "integer", "description": "발주 번호"}},
                  "required": ["purchase_order_id"]}, purchase_order_detail),
        ]

    if menus is not None:
        def menu_search(args: dict) -> dict:
            keyword = str(args.get("keyword", "")).strip()[:50]
            result = menus.search(keyword, _list_page(args))
            return {"keyword": keyword, "count": len(result.items), "has_more": result.has_next, "menus": result.items}

        def menu_recipe(args: dict) -> dict:
            menu_id = _id_arg(args, "menu_id")
            menu = menus.find(menu_id)
            if menu is None:
                raise ValueError(f"{menu_id}번 메뉴가 없습니다. menu_search 로 메뉴 번호를 먼저 확인하세요.")
            recipe = menus.find_recipe(menu_id)
            # 만들 수 있는 최대 인분 수는 LLM 이 아니라 서버가 계산한다 (레시피가 없으면 계산하지 않음)
            servings = min((r["stock_quantity"] // r["required_quantity"] for r in recipe), default=None)
            return {"menu": menu, "recipe": recipe, "max_servings_by_stock": servings,
                    "note": "max_servings_by_stock 은 현재 재고로 만들 수 있는 최대 인분 수 (재료 중 가장 모자란 것 기준)"}

        extra += [
            Tool("menu_search",
                 f"메뉴 목록(번호·이름·카테고리·가격)을 이름 또는 카테고리로 검색한다. keyword 가 비면 전체. 최대 {LIST_TOOL_LIMIT}건씩.",
                 {"type": "object", "properties": {
                     "keyword": {"type": "string", "description": "메뉴 이름 또는 카테고리(일부 가능)"}, **_LIST_PROPS}},
                 menu_search),
            Tool("menu_recipe",
                 "메뉴 하나의 레시피(1인분 필요 식자재·수량·현재 재고)와 현재 재고로 만들 수 있는 최대 인분 수를 조회한다. "
                 "메뉴 번호를 모르면 menu_search 를 먼저 호출한다.",
                 {"type": "object", "properties": {"menu_id": {"type": "integer", "description": "메뉴 번호"}},
                  "required": ["menu_id"]}, menu_recipe),
        ]

    if employees is not None:
        def employee_list(args: dict) -> dict:
            result = employees.find_page(_list_page(args))
            # 월급은 챗봇에 노출하지 않는다 (필요한 사람은 직원 페이지에서 확인) — 최소 정보 원칙
            rows = [{"employee_id": r["employee_id"], "name": r["name"], "role": r["role"]} for r in result.items]
            return {"count": len(rows), "has_more": result.has_next, "employees": rows,
                    "note": "급여 정보는 챗봇으로 제공하지 않습니다. 필요하면 직원 페이지로 안내하세요."}

        extra.append(Tool(
            "employee_list", f"직원 목록(번호·성명·직급)을 조회한다. 최대 {LIST_TOOL_LIMIT}건씩. 급여는 제공하지 않는다.",
            {"type": "object", "properties": _LIST_PROPS}, employee_list))

    if stats is not None:
        def stats_filter(args: dict, unit: str, category: str | None = None) -> StatsFilter:
            rng = period_of(args)
            flt = StatsFilter(rng.start_date, rng.end_date, period=unit, sort_order="asc",
                              categories=(category,) if category else ())
            flt.validate()
            return flt

        def category_arg(args: dict) -> str | None:
            raw = args.get("category")
            if raw is None or str(raw).strip() == "":
                return None
            category = str(raw).strip()
            if len(category) > MAX_CATEGORY_LENGTH:
                raise ValueError("category 가 너무 깁니다.")
            return category

        def sales_trend(args: dict) -> dict:
            unit = str(args.get("unit", "day"))
            if unit not in TREND_MAX_DAYS:
                raise ValueError("unit 은 day, week, month 중 하나여야 합니다.")
            category = category_arg(args)
            flt = stats_filter(args, unit, category)
            days = (date.fromisoformat(flt.end_date) - date.fromisoformat(flt.start_date)).days + 1
            if days > TREND_MAX_DAYS[unit]:
                raise ValueError(f"{unit} 단위 추이는 최대 {TREND_MAX_DAYS[unit]}일까지 조회할 수 있습니다. "
                                 "기간을 줄이거나 더 큰 단위(week/month)를 쓰세요.")
            rows = stats.period_statistics(flt)
            return {"period": [flt.start_date, flt.end_date], "unit": unit, "category": category,
                    "definition": "환불 제외 주문 기준 (판매 수량·매출)", "rows": rows}

        def sales_by_menu(args: dict) -> dict:
            limit = _int_arg(args, "limit", 10, 1, LIST_TOOL_LIMIT)
            flt = stats_filter(args, "day", category_arg(args))
            rows = stats.menu_statistics(flt)
            return {"period": [flt.start_date, flt.end_date], "definition": "환불 제외 주문 기준, 판매 수량 많은 순",
                    "menu_count": len(rows), "has_more": len(rows) > limit, "menus": rows[:limit]}

        extra += [
            Tool("sales_trend",
                 "통계 페이지의 기간별 추이: 일별/주별/월별/연별 판매 수량과 매출을 오래된 날짜순으로 구한다. "
                 "메뉴 카테고리 하나로 좁힐 수 있다. 일별은 최대 92일, 주별은 최대 366일.",
                 {"type": "object", "properties": {
                     **_DATE_PROPS,
                     "unit": {"type": "string", "enum": list(TREND_MAX_DAYS), "description": "집계 단위: day/week/month/year (기본 day)"},
                     "category": {"type": "string", "description": "특정 메뉴 카테고리만 (예: 메인, 사이드, 음료)"}}},
                 sales_trend),
            Tool("sales_by_menu", "통계 페이지의 메뉴별 판매 수량·매출을 기간 내 판매 수량 많은 순으로 구한다. 카테고리로 좁힐 수 있다.",
                 {"type": "object", "properties": {
                     **_DATE_PROPS,
                     "category": {"type": "string", "description": "특정 메뉴 카테고리만 (예: 메인, 사이드, 음료)"},
                     "limit": {"type": "integer", "description": f"상위 몇 개 (1~{LIST_TOOL_LIMIT}, 기본 10)"}}},
                 sales_by_menu),
        ]

    return ToolRegistry([
        navigate_tool,
        Tool("sales_summary",
             "기간의 매출 합계, 주문 건수, 평균 주문 금액을 구한다. (매출 = 환불 제외)",
             date_schema, sales_summary),
        Tool("order_status_counts",
             "기간의 주문 상태별 건수·금액과 환불 비율을 구한다.",
             date_schema, order_status_counts),
        Tool("top_menus",
             "기간 동안 가장 많이 팔린 메뉴 순위를 구한다. 수량 기준 또는 매출 기준.",
             {"type": "object", "properties": {
                 **_DATE_PROPS,
                 "limit": {"type": "integer", "description": "상위 몇 개 (1~10, 기본 5)"},
                 "by": {"type": "string", "enum": ["quantity", "revenue"],
                        "description": "정렬 기준: quantity=판매 수량, revenue=매출 (기본 quantity)"},
             }}, top_menus),
        Tool("purchase_summary",
             "기간의 식자재 발주 건수와 발주 비용 합계를 구한다. (환불 제외)",
             date_schema, purchase_summary),
        Tool("ingredient_stock",
             f"식자재의 현재 재고 수량을 이름으로 조회한다. keyword 가 비면 전체 목록. 최대 {STOCK_TOOL_LIMIT}건까지만 "
             "돌려주며 has_more 가 true 면 더 있다는 뜻이므로 검색어를 좁히거나 재고 페이지로 안내한다.",
             {"type": "object", "properties": {
                 "keyword": {"type": "string", "description": "식자재 이름(일부 가능)"}}},
             ingredient_stock),
        *extra,
    ])