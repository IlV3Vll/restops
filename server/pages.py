"""페이지 레지스트리: 상단 메뉴와 챗봇이 함께 쓰는 '페이지 목록'의 단일 출처.

새 페이지를 만들면 여기에 PageInfo 한 줄만 추가하면
  - 상단 메뉴에 나타나고 (templating.py)
  - 챗봇이 그 페이지로 안내할 수 있게 된다 (chatbot/tools.py 의 navigate 도구)
description 이 비어 있으면 '준비중' 메뉴로 표시되며 챗봇은 안내하지 않는다.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from flask import url_for

from repositories.filters import SORT_ORDER_OPTIONS, STATS_PERIOD_OPTIONS, normalize_range, parse_date
from statuses import ORDER_STATUS_OPTIONS, PURCHASE_STATUS_OPTIONS


@dataclass(frozen=True)
class ParamSpec:
    """페이지가 쿼리스트링으로 받는 파라미터 한 개의 명세 (LLM 이 만든 값을 검증하는 허용 목록)."""

    description: str
    kind: str = "text"  # text | date | int | enum
    choices: tuple[tuple[str, str], ...] = ()  # enum 전용: (값, 표시명)

    def coerce(self, name: str, value):
        """값을 검증하고 정규화한다. 잘못되면 ValueError."""
        if self.kind == "date":
            parsed = parse_date(str(value).strip())
            if parsed is None:
                raise ValueError(f"{name} 값이 비어 있습니다.")
            return parsed.isoformat()

        if self.kind == "int":
            if isinstance(value, bool):
                raise ValueError(f"{name} 는 정수여야 합니다.")
            try:
                number = int(value)
            except (TypeError, ValueError):
                raise ValueError(f"{name} 는 정수여야 합니다.") from None
            if number < 1:
                raise ValueError(f"{name} 는 1 이상이어야 합니다.")
            return number

        if self.kind == "enum":
            text = str(value).strip()
            allowed = [v for v, _ in self.choices]
            if text not in allowed:
                raise ValueError(f"{name} 는 {', '.join(allowed)} 중 하나여야 합니다.")
            return text

        return str(value).strip()[:50]


@dataclass(frozen=True)
class PageInfo:
    label: str
    endpoint: str | None = None
    description: str = ""
    params: Mapping[str, ParamSpec] = field(default_factory=dict)

    @property
    def enabled(self) -> bool:
        return self.endpoint is not None

    @property
    def routable(self) -> bool:
        """챗봇이 안내할 수 있는 페이지인가."""
        return self.endpoint is not None and bool(self.description)

    def build_url(self, raw_params: Mapping[str, object] | None = None) -> str:
        """허용된 파라미터만 검증해서 URL 을 만든다. 모르는 파라미터는 무시, 잘못된 값은 ValueError."""
        if not self.endpoint:
            raise ValueError(f"{self.label} 페이지는 아직 준비중입니다.")

        params: dict[str, object] = {}
        for name, value in (raw_params or {}).items():
            spec = self.params.get(name)
            if spec is None or value is None or value == "":
                continue
            params[name] = spec.coerce(name, value)

        normalize_range(params.get("start_date"), params.get("end_date"))  # 시작 <= 종료 검증

        return url_for(self.endpoint, **params)


_DATE_PARAMS = {
    "start_date": ParamSpec("조회 시작일 (YYYY-MM-DD)", "date"),
    "end_date": ParamSpec("조회 종료일 (YYYY-MM-DD)", "date"),
}

# 상단 메뉴 순서 = 이 순서
PAGES: tuple[PageInfo, ...] = (
    PageInfo("홈", "main.index", "업무별 바로가기가 있는 메인 홈 화면"),
    PageInfo(
        "주문", "orders.list_orders",
        "손님 주문 내역을 기간·처리 상태로 검색하고, 주문 번호를 선택하면 주문한 메뉴와 금액 상세를 본다",
        {
            **_DATE_PARAMS,
            "status": ParamSpec("주문 처리 상태", "enum", ORDER_STATUS_OPTIONS),
            "order_type": ParamSpec("주문 유형", "enum", (("HALL", "매장"), ("DELIVERY", "배달"))),
            "selected_order_ID": ParamSpec("상세를 열 주문 번호", "int"),
        },
    ),
    PageInfo(
        "발주", "purchase_orders.list_orders",
        "식자재 발주 내역을 기간·상태로 조회하고 상세를 보며, 새 발주를 등록한다",
        {
            **_DATE_PARAMS,
            "status": ParamSpec("발주 처리 상태", "enum", PURCHASE_STATUS_OPTIONS),
            "selected_order_ID": ParamSpec("상세를 열 발주 번호", "int"),
        },
    ),
    PageInfo(
        "통계", "statistics.dashboard",
        "기간·메뉴 카테고리별 매출, 주문 건수, 발주액 요약과 메뉴별 판매 현황, 일별·주별·월별·연별 추이를 조회한다",
        {
            **_DATE_PARAMS,
            "category": ParamSpec("필터링할 메뉴 카테고리 이름", "text"),
            "period": ParamSpec("집계 기간 단위", "enum", STATS_PERIOD_OPTIONS),
            "sort_order": ParamSpec("기간 정렬 순서", "enum", SORT_ORDER_OPTIONS),
        },
    ),
    PageInfo(
        "메뉴", "menus.list_menus",
        "메뉴 목록(이름·카테고리·가격)을 이름이나 카테고리로 검색하고, 메뉴를 선택하면 레시피(필요한 식자재와 수량)를 본다. 메뉴 추가·삭제도 이 화면에서 한다",
        {
            "q": ParamSpec("메뉴 이름 또는 카테고리 검색어", "text"),
            "selected_menu_ID": ParamSpec("레시피를 열 메뉴 번호", "int"),
        },
    ),
    PageInfo(
        "재고", "stock.list_ingredients",
        "식자재별 현재 재고 수량을 보고 이름으로 검색한다",
        {"q": ParamSpec("식자재 이름 검색어", "text")},
    ),
    PageInfo("직원", "employees.list_employees", "직원 목록(성명·직급·월급)을 조회한다"),
)


def routable_pages() -> list[PageInfo]:
    return [p for p in PAGES if p.routable]


def get_page(endpoint: str | None) -> PageInfo | None:
    return next((p for p in PAGES if p.endpoint and p.endpoint == endpoint), None)


def catalog_text() -> str:
    """챗봇 시스템 프롬프트에 넣을 페이지 목록. (토큰 절약: 페이지당 2줄, 날짜 파라미터는 이름만)"""
    lines = []
    for page in routable_pages():
        lines.append(f"- {page.endpoint} ({page.label}): {page.description}")
        parts = []
        for name, spec in page.params.items():
            if spec.kind == "date":
                parts.append(name)
            elif spec.kind == "enum":
                parts.append(f"{name}[" + ",".join(f"{v}={label}" for v, label in spec.choices) + "]")
            else:
                parts.append(f"{name}({spec.description})")
        if parts:
            lines.append("  params: " + "; ".join(parts))
    return "\n".join(lines)
