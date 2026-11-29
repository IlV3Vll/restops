from __future__ import annotations

from .base import BaseRepository
from .filters import StatsFilter


class StatisticsRepository(BaseRepository):
    """통계 대시보드에 필요한 조회를 담당한다."""

    read_only = True
    statement_timeout_ms = 5000

    @staticmethod
    def _build_sales_cte(flt: StatsFilter) -> tuple[str, list]:
        """sales_base CTE 와 그 파라미터. 매출 통계 쿼리들이 이 CTE 를 공유한다."""
        flt.validate()

        conditions = ["o.status IN ('PAID', 'IN_DELIVERY', 'COMPLETED')"]
        params: list = []
        if flt.start_date:
            conditions.append("o.ordered_at >= %s::date")
            params.append(flt.start_date)
        if flt.end_date:
            conditions.append("o.ordered_at < (%s::date + INTERVAL '1 day')")
            params.append(flt.end_date)
        if flt.categories:
            conditions.append("m.category = ANY(%s)")
            params.append(list(flt.categories))

        cte = f"""
            WITH sales_base AS (
                SELECT DATE_TRUNC(%s, o.ordered_at)::date AS period_start,
                       o.order_id, oi.menu_id, m.name AS menu_name, oi.quantity,
                       oi.unit_price, oi.quantity * oi.unit_price AS sales_amount
                FROM orders o
                JOIN order_items oi ON o.order_id = oi.order_id
                JOIN menus m ON oi.menu_id = m.menu_id
                WHERE {' AND '.join(conditions)}
            )
        """
        return cte, [flt.period] + params

    def list_categories(self) -> list[str]:
        with self._cursor() as cur:
            cur.execute("""
                SELECT DISTINCT category
                FROM menus
                WHERE category IS NOT NULL
                ORDER BY category
            """)
            return [row["category"] for row in cur.fetchall()]

    def sales_summary(self, flt: StatsFilter) -> dict:
        cte, query_params = self._build_sales_cte(flt)
        with self._cursor() as cur:
            cur.execute(
                cte + """
                SELECT COALESCE(SUM(sales_amount), 0) AS total_sales,
                    COUNT(DISTINCT order_id) AS total_order_count
                FROM sales_base
                """,
                query_params,
            )
            return cur.fetchone()

    def total_cost(self, flt: StatsFilter) -> int:
        flt.validate()  # 발주액은 카테고리와 무관하게 기간으로만 집계한다

        conditions = ["pol.status = 'COMPLETED'"]
        params: list[str] = []

        if flt.start_date:
            conditions.append("pol.logged_at >= %s::date")
            params.append(flt.start_date)

        if flt.end_date:
            conditions.append(
                "pol.logged_at < (%s::date + INTERVAL '1 day')"
            )
            params.append(flt.end_date)

        with self._cursor() as cur:
            cur.execute(
                """
                SELECT COALESCE(SUM(completed_logs.total_amount), 0) AS total_cost
                FROM (
                    SELECT DISTINCT ON (pol.purchase_order_id)
                        pol.purchase_order_id,
                        pol.total_amount
                    FROM purchase_order_logs pol
                    WHERE
                """ + " AND ".join(conditions) + """
                    ORDER BY
                        pol.purchase_order_id,
                        pol.logged_at DESC
                ) AS completed_logs
                """,
                params,
            )

            row = cur.fetchone()
            return row["total_cost"]

    def menu_statistics(self, flt: StatsFilter) -> list[dict]:
        cte, query_params = self._build_sales_cte(flt)
        with self._cursor() as cur:
            cur.execute(
                cte + """
                SELECT menu_id, menu_name, SUM(quantity) AS total_quantity,
                       SUM(sales_amount) AS total_sales
                FROM sales_base GROUP BY menu_id, menu_name
                ORDER BY total_quantity DESC
                """,
                query_params,
            )
            return cur.fetchall()

    def period_statistics(self, flt: StatsFilter) -> list[dict]:
        cte, query_params = self._build_sales_cte(flt)
        with self._cursor() as cur:
            cur.execute(
                cte + f"""
                SELECT period_start, SUM(quantity) AS total_quantity,
                       SUM(sales_amount) AS total_sales
                FROM sales_base GROUP BY period_start
                ORDER BY period_start {flt.sort_direction}
                """,
                query_params,
            )
            return cur.fetchall()

    def daily_menu_statistics(self, flt: StatsFilter) -> list[dict]:
        cte, query_params = self._build_sales_cte(flt)
        with self._cursor() as cur:
            cur.execute(
                cte + f"""
                SELECT period_start, menu_id, menu_name,
                       SUM(quantity) AS total_quantity,
                       SUM(sales_amount) AS total_sales
                FROM sales_base
                GROUP BY period_start, menu_id, menu_name
                ORDER BY period_start {flt.sort_direction}, total_quantity DESC
                """,
                query_params,
            )
            return cur.fetchall()