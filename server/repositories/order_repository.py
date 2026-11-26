from __future__ import annotations

from dataclasses import asdict

from .filters import OrderFilter
from .order_base import OrderQueryRepository
from .pagination import Page, PagedResult


class OrderRepository(OrderQueryRepository):
    """주문(orders / order_items) 조회."""

    def search(self, flt: OrderFilter, page: Page) -> PagedResult:
        return self._fetch_page(
            """
            SELECT
                order_id,
                customer_id,
                order_type,
                status,
                total_amount,
                ordered_at
            FROM orders
            WHERE
                (%(start_date)s::date IS NULL OR ordered_at >= %(start_date)s::date)
                AND (%(end_date)s::date IS NULL OR ordered_at < (%(end_date)s::date + INTERVAL '1 day'))
                AND (%(status)s::order_status IS NULL OR status = %(status)s::order_status)
            ORDER BY order_id DESC
            """,
            asdict(flt),
            page,
        )

    def exists(self, order_id: int) -> bool:
        return self._fetch_one("SELECT 1 AS found FROM orders WHERE order_id = %s", (order_id,)) is not None

    def find_items(self, order_id: int) -> list[dict]:
        return self._fetch_all(
            """
            SELECT
                b.name AS item_name,
                a.quantity,
                a.unit_price,
                (a.unit_price * a.quantity) AS sub_total
            FROM order_items a
            JOIN menus b ON a.menu_id = b.menu_id
            WHERE a.order_id = %s
            ORDER BY a.order_item_id
            """,
            (order_id,),
        )