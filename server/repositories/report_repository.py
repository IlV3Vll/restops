from __future__ import annotations

from dataclasses import asdict

from .base import BaseRepository
from .filters import DateRange

# ── 비즈니스 정의 (바꾸려면 여기만 수정) ───────────────────────────────
# 매출 = 환불(REFUNDED)을 제외한 주문의 total_amount 합계
EXCLUDED_ORDER_STATUS = "REFUNDED"
# 발주 비용 = 환불(REFUNDED)을 제외한 발주의 total_amount 합계
# (order_status ENUM 에 CANCELLED 값이 없어서, 발주의 '무효' 상태는 REFUNDED 로 본다)
EXCLUDED_PURCHASE_STATUS = "REFUNDED"

# top_menus 정렬 기준 → SQL 별칭. 사용자 입력이 SQL 에 들어가지 않도록 허용 목록으로만 매핑한다.
_TOP_MENU_ORDER = {"quantity": "total_quantity", "revenue": "total_revenue"}


class SalesReportRepository(BaseRepository):
    """'질문 단위' 통계 조회. 메서드 하나가 질문 하나에 대응한다.

    읽기 전용 트랜잭션 + 5초 타임아웃으로 실행되므로 운영 DB 에 부담을 주지 않는다.
    챗봇은 이 메서드들을 도구(tool)로 사용한다.
    """

    read_only = True
    statement_timeout_ms = 5000

    def sales_summary(self, rng: DateRange) -> dict:
        """기간 내 매출 합계 / 주문 건수 / 평균 주문 금액 (환불 제외)."""
        return self._fetch_one(
            """
            SELECT
                COUNT(*)                                   AS order_count,
                COALESCE(SUM(total_amount), 0)             AS total_sales,
                COALESCE(ROUND(AVG(total_amount)), 0)      AS avg_order_amount
            FROM orders
            WHERE status <> %(excluded)s::order_status
              AND ordered_at >= %(start_date)s::date
              AND ordered_at <  (%(end_date)s::date + INTERVAL '1 day')
            """,
            {**asdict(rng), "excluded": EXCLUDED_ORDER_STATUS},
        )

    def first_order_date(self):
        """가장 오래된 주문의 날짜 (주문이 없으면 None). '전체 기간' 조회의 시작일."""
        row = self._fetch_one("SELECT MIN(ordered_at)::date AS first_date FROM orders", {})
        return row["first_date"] if row else None

    def order_status_counts(self, rng: DateRange) -> list[dict]:
        """기간 내 주문 상태별 건수와 금액 (환불 포함)."""
        return self._fetch_all(
            """
            SELECT
                status::text                        AS status,
                COUNT(*)                            AS order_count,
                COALESCE(SUM(total_amount), 0)      AS total_amount
            FROM orders
            WHERE ordered_at >= %(start_date)s::date
              AND ordered_at <  (%(end_date)s::date + INTERVAL '1 day')
            GROUP BY status
            ORDER BY status
            """,
            asdict(rng),
        )

    def top_menus(self, rng: DateRange, limit: int = 5, by: str = "quantity") -> list[dict]:
        """기간 내 메뉴별 판매 수량·매출 순위 (환불 제외). by: 'quantity' | 'revenue'."""
        if by not in _TOP_MENU_ORDER:
            raise ValueError("by 는 'quantity' 또는 'revenue' 여야 합니다.")
        order_col = _TOP_MENU_ORDER[by]  # 허용 목록 값만 SQL 에 삽입

        return self._fetch_all(
            f"""
            SELECT
                m.name                              AS menu_name,
                SUM(oi.quantity)                    AS total_quantity,
                SUM(oi.quantity * oi.unit_price)    AS total_revenue
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            JOIN menus  m ON m.menu_id  = oi.menu_id
            WHERE o.status <> %(excluded)s::order_status
              AND o.ordered_at >= %(start_date)s::date
              AND o.ordered_at <  (%(end_date)s::date + INTERVAL '1 day')
            GROUP BY m.menu_id, m.name
            ORDER BY {order_col} DESC, m.name
            LIMIT %(limit)s
            """,
            {**asdict(rng), "excluded": EXCLUDED_ORDER_STATUS, "limit": limit},
        )

    def purchase_summary(self, rng: DateRange) -> dict:
        """기간 내 발주 건수와 발주 비용 합계 (환불 제외)."""
        return self._fetch_one(
            """
            SELECT
                COUNT(*)                            AS purchase_count,
                COALESCE(SUM(total_amount), 0)      AS total_cost
            FROM purchase_orders
            WHERE status <> %(excluded)s::order_status
              AND processed_at >= %(start_date)s::date
              AND processed_at <  (%(end_date)s::date + INTERVAL '1 day')
            """,
            {**asdict(rng), "excluded": EXCLUDED_PURCHASE_STATUS},
        )