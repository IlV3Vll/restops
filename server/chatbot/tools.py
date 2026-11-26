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
    IngredientRepository,
    Page,
    SalesReportRepository,
)
from repositories.filters import PERIODS
from statuses import ORDER_STATUS_OPTIONS

logger = logging.getLogger(__name__)

TOOL_ERROR_MESSAGE = "데이터를 조회하는 중 오류가 발생했습니다."
STOCK_TOOL_LIMIT = 20  # 재고 도구가 한 번에 돌려주는 최대 건수 (DB 에서 이만큼만 읽는다)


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


# ── 도구 구성 ────────────────────────────────────────────────────────

def build_tools(
    reports: SalesReportRepository,
    ingredients: IngredientRepository,
    today_fn: Callable[[], date],
) -> ToolRegistry:
    status_labels = dict(ORDER_STATUS_OPTIONS)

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
    nav_props["period"] = _PERIOD_PROP  # start_date/end_date 가 있는 페이지는 서버가 기간으로 변환

    def navigate(args: dict) -> dict:
        page = get_page(args.get("endpoint"))
        if page is None or not page.routable:
            raise ValueError(f"이동할 수 없는 페이지입니다: {args.get('endpoint')}")

        params = args.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError("params 는 객체여야 합니다.")
        params = dict(params)

        period = params.pop("period", None)
        if period and "start_date" in page.params and not (params.get("start_date") and params.get("end_date")):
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
    ])