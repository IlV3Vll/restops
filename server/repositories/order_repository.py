from __future__ import annotations

from dataclasses import asdict

from .base import BaseRepository
from .filters import OrderFilter
from .pagination import Page, PagedResult


class OrderRepository(BaseRepository):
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
                (%(start_date)s::date IS NULL
                    OR ordered_at >= %(start_date)s::date)

                AND (%(end_date)s::date IS NULL
                    OR ordered_at < (%(end_date)s::date + INTERVAL '1 day'))

                AND (%(status)s::order_status IS NULL
                    OR status = %(status)s::order_status)

                AND (%(order_type)s::varchar IS NULL
                    OR order_type = %(order_type)s)

            ORDER BY order_id DESC
            """,
            asdict(flt),
            page,
        )

    def find(self, order_id: int) -> dict | None:
        """주문 한 건. 없으면 None. (목록의 다른 페이지에 있는 주문도 상세를 열 수 있게 필터와 무관하게 조회)"""
        return self._fetch_one(
            """
            SELECT order_id, customer_id, order_type, status, total_amount, ordered_at
            FROM orders
            WHERE order_id = %s
            """,
            (order_id,),
        )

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
