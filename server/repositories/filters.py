from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

MAX_RANGE_DAYS = 366 * 3

# 상대 기간 이름 → 설명 (챗봇 도구 스키마와 프롬프트에 그대로 쓰인다)
PERIODS: dict[str, str] = {
    "today": "오늘",
    "yesterday": "어제",
    "this_week": "이번 주 (월요일부터 오늘까지)",
    "last_week": "지난주 (월~일)",
    "this_month": "이번 달 (1일부터 오늘까지)",
    "last_month": "지난달 (1일~말일)",
    "last_7_days": "최근 7일 (오늘 포함)",
    "last_30_days": "최근 30일 (오늘 포함)",
    "this_year": "올해 (1월 1일부터 오늘까지)",
}


def parse_date(value: str | None) -> date | None:
    """'YYYY-MM-DD' 문자열을 date 로. 비어 있으면 None, 형식이 틀리면 ValueError."""
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("날짜 형식이 올바르지 않습니다. (YYYY-MM-DD)") from None


def normalize_range(
    start: str | None,
    end: str | None,
    *,
    required: bool = False,
    max_days: int | None = None,
) -> tuple[str | None, str | None]:
    """기간 문자열의 검증 규칙을 한 곳에 모은다: 날짜 형식 · 필수 여부 · 시작 <= 종료 · 최대 기간.

    통과하면 ISO 문자열 쌍을 돌려주고, 위반하면 사용자에게 보여줄 메시지로 ValueError 를 던진다.
    DateRange(통계/챗봇), OrderFilter(주문·발주 화면), PageInfo.build_url(챗봇 링크)이 모두 이 함수를 쓴다.
    """
    start_d, end_d = parse_date(start), parse_date(end)

    if required and (start_d is None or end_d is None):
        raise ValueError("시작일과 종료일이 모두 필요합니다.")

    if start_d and end_d:
        if start_d > end_d:
            raise ValueError("시작 날짜는 종료 날짜보다 늦을 수 없습니다.")
        if max_days is not None and (end_d - start_d).days > max_days:
            raise ValueError(f"조회 기간이 너무 깁니다. (최대 {max_days}일)")

    return (start_d.isoformat() if start_d else None,
            end_d.isoformat() if end_d else None)


def resolve_period(period: str, today: date) -> tuple[date, date]:
    """상대 기간 이름을 (시작일, 종료일)로 바꾼다. 날짜 계산은 LLM 이 아니라 서버가 한다."""
    if period == "today":
        return today, today
    if period == "yesterday":
        day = today - timedelta(days=1)
        return day, day
    if period == "this_week":
        return today - timedelta(days=today.weekday()), today
    if period == "last_week":
        this_monday = today - timedelta(days=today.weekday())
        return this_monday - timedelta(days=7), this_monday - timedelta(days=1)
    if period == "this_month":
        return today.replace(day=1), today
    if period == "last_month":
        last_day = today.replace(day=1) - timedelta(days=1)
        return last_day.replace(day=1), last_day
    if period == "last_7_days":
        return today - timedelta(days=6), today
    if period == "last_30_days":
        return today - timedelta(days=29), today
    if period == "this_year":
        return date(today.year, 1, 1), today
    raise ValueError(f"알 수 없는 기간입니다: {period}")


@dataclass(frozen=True)
class DateRange:
    """통계 조회용 기간 (양 끝 포함, 둘 다 필수). asdict() 로 SQL 이름 파라미터에 바로 쓴다."""

    start_date: str
    end_date: str

    @classmethod
    def parse(cls, start: str | None, end: str | None) -> DateRange:
        start_s, end_s = normalize_range(start, end, required=True, max_days=MAX_RANGE_DAYS)
        return cls(start_s, end_s)

    @classmethod
    def from_args(cls, args: Mapping[str, object], today: date) -> DateRange:
        """start_date/end_date 가 둘 다 있으면 그것을, 아니면 period 를 사용한다."""
        start, end, period = args.get("start_date"), args.get("end_date"), args.get("period")
        if start and end:
            return cls.parse(str(start).strip(), str(end).strip())
        if period:
            start_d, end_d = resolve_period(str(period).strip(), today)
            return cls.parse(start_d.isoformat(), end_d.isoformat())
        raise ValueError("기간이 필요합니다. period 또는 start_date·end_date를 지정하세요. "
                         "기간을 알 수 없으면 사용자에게 물어보세요.")


@dataclass(frozen=True)
class OrderFilter:
    """주문/발주 목록이 공유하는 검색 조건."""

    start_date: str | None = None
    end_date: str | None = None
    status: str | None = None
    order_type: str | None = None

    @classmethod
    def from_args(cls, args: Mapping[str, str]) -> OrderFilter:
        return cls(
            start_date=args.get("start_date") or None,
            end_date=args.get("end_date") or None,
            status=args.get("status") or None,
            order_type=args.get("order_type") or None,
        )

    def validate(
        self,
        allowed_statuses: Collection[str],
        allowed_order_types: Collection[str] | None = None,
    ) -> None:
        normalize_range(self.start_date, self.end_date)

        if self.status and self.status not in allowed_statuses:
            raise ValueError("올바르지 않은 처리 상태입니다.")

        if self.order_type:
            if allowed_order_types is None:
                raise ValueError("주문 유형을 사용할 수 없는 화면입니다.")

            if self.order_type not in allowed_order_types:
                raise ValueError("올바르지 않은 주문 유형입니다.")