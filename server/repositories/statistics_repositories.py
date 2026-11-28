from __future__ import annotations

from datetime import datetime

from .base import BaseRepository


class StatisticsRepository(BaseRepository):
    """통계 대시보드에 필요한 조회를 담당한다."""

    read_only = True
    statement_timeout_ms = 5000

    @staticmethod
    def _validate_and_normalize(
        start_date: str,
        end_date: str,
        period: str,
        sort_order: str,
    ) -> tuple[str, str]:
        if start_date:
            datetime.strptime(start_date, "%Y-%m-%d")
        if end_date:
            datetime.strptime(end_date, "%Y-%m-%d")
        if start_date and end_date and start_date > end_date:
            raise ValueError("시작일은 종료일보다 늦을 수 없습니다.")

        norm_period = period if period in ("day", "week", "month", "year") else "day"
        norm_sort = "ASC" if (sort_order if sort_order in ("asc", "desc") else "asc") == "asc" else "DESC"
        return norm_period, norm_sort

    @classmethod
    def _build_sales_cte(
        cls,
        start_date: str,
        end_date: str,
        selected_categories: list[str],
        period: str,
        sort_order: str = "asc",
    ) -> tuple[str, list, str]:
        norm_period, sort_direction = cls._validate_and_normalize(
            start_date, end_date, period, sort_order
        )

        conditions = ["o.status IN ('PAID', 'IN_DELIVERY', 'COMPLETED')"]
        params: list = []
        if start_date:
            conditions.append("o.ordered_at >= %s::date")
            params.append(start_date)
        if end_date:
            conditions.append("o.ordered_at < (%s::date + INTERVAL '1 day')")
            params.append(end_date)
        if selected_categories:
            conditions.append("m.category = ANY(%s)")
            params.append(selected_categories)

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
        return cte, [norm_period] + params, sort_direction

    def list_categories(self) -> list[str]:
        with self._cursor() as cur:
            cur.execute("""
                SELECT DISTINCT category
                FROM menus
                WHERE category IS NOT NULL
                ORDER BY category
            """)
            return [row["category"] for row in cur.fetchall()]

    def sales_summary(
        self,
        *,
        start_date: str,
        end_date: str,
        selected_categories: list[str],
        period: str,
    ) -> dict:
        cte, query_params, _ = self._build_sales_cte(
            start_date, end_date, selected_categories, period
        )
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

    def total_cost(self, *, start_date: str, end_date: str) -> int:
        self._validate_and_normalize(start_date, end_date, "day", "asc")

        conditions = ["pol.status = 'COMPLETED'"]
        params: list[str] = []

        if start_date:
            conditions.append("pol.logged_at >= %s::date")
            params.append(start_date)

        if end_date:
            conditions.append(
                "pol.logged_at < (%s::date + INTERVAL '1 day')"
            )
            params.append(end_date)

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

    def menu_statistics(
        self,
        *,
        start_date: str,
        end_date: str,
        selected_categories: list[str],
        period: str,
    ) -> list[dict]:
        cte, query_params, _ = self._build_sales_cte(
            start_date, end_date, selected_categories, period
        )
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

    def period_statistics(
        self,
        *,
        start_date: str,
        end_date: str,
        selected_categories: list[str],
        period: str,
        sort_order: str,
    ) -> list[dict]:
        cte, query_params, sort_direction = self._build_sales_cte(
            start_date, end_date, selected_categories, period, sort_order
        )
        with self._cursor() as cur:
            cur.execute(
                cte + f"""
                SELECT period_start, SUM(quantity) AS total_quantity,
                       SUM(sales_amount) AS total_sales
                FROM sales_base GROUP BY period_start
                ORDER BY period_start {sort_direction}
                """,
                query_params,
            )
            return cur.fetchall()

    def daily_menu_statistics(
        self,
        *,
        start_date: str,
        end_date: str,
        selected_categories: list[str],
        period: str,
        sort_order: str,
    ) -> list[dict]:
        cte, query_params, sort_direction = self._build_sales_cte(
            start_date, end_date, selected_categories, period, sort_order
        )
        with self._cursor() as cur:
            cur.execute(
                cte + f"""
                SELECT period_start, menu_id, menu_name,
                       SUM(quantity) AS total_quantity,
                       SUM(sales_amount) AS total_sales
                FROM sales_base
                GROUP BY period_start, menu_id, menu_name
                ORDER BY period_start {sort_direction}, total_quantity DESC
                """,
                query_params,
            )
            return cur.fetchall()