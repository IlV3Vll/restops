from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal

from .base import BaseRepository
from .filters import OrderFilter
from .pagination import Page, PagedResult


@dataclass(frozen=True)
class PurchaseItem:
    """발주 등록 시 한 줄의 품목."""

    ingredient_id: int
    quantity: int
    unit_price: Decimal


class PurchaseOrderRepository(BaseRepository):
    """발주(purchase_orders / purchase_order_items) 조회 및 등록."""

    def search(self, flt: OrderFilter, page: Page) -> PagedResult:
        return self._fetch_page(
            """
            SELECT
                purchase_order_id,
                employee_id,
                status,
                total_amount,
                processed_at
            FROM purchase_orders
            WHERE
                (%(start_date)s::date IS NULL OR processed_at >= %(start_date)s::date)
                AND (%(end_date)s::date IS NULL OR processed_at < (%(end_date)s::date + INTERVAL '1 day'))
                AND (%(status)s::order_status IS NULL OR status = %(status)s::order_status)
            ORDER BY purchase_order_id DESC
            """,
            asdict(flt),
            page,
        )

    def find(self, purchase_order_id: int) -> dict | None:
        """발주 한 건. 없으면 None. (목록의 다른 페이지에 있는 발주도 상세를 열 수 있게 필터와 무관하게 조회)"""
        return self._fetch_one(
            """
            SELECT purchase_order_id, employee_id, status, total_amount, processed_at
            FROM purchase_orders
            WHERE purchase_order_id = %s
            """,
            (purchase_order_id,),
        )

    def find_items(self, order_id: int) -> list[dict]:
        return self._fetch_all(
            """
            SELECT
                b.name AS item_name,
                a.quantity,
                a.unit_price,
                (a.unit_price * a.quantity) AS sub_total
            FROM purchase_order_items a
            JOIN ingredients b ON a.ingredient_id = b.ingredient_id
            WHERE a.purchase_order_id = %s
            """,
            (order_id,),
        )

    def create(self, employee_id: int, status: str, items: list[PurchaseItem]) -> int:
        """발주서와 품목을 한 트랜잭션으로 등록하고 새 발주 번호를 반환한다."""
        total_amount = sum((i.quantity * i.unit_price for i in items), Decimal(0))

        with self._cursor() as cur:
            cur.execute(
                """
                INSERT INTO purchase_orders (employee_id, status, total_amount)
                VALUES (%s, %s, %s)
                RETURNING purchase_order_id
                """,
                (employee_id, status, total_amount),
            )
            new_order_id = cur.fetchone()["purchase_order_id"]

            cur.executemany(
                """
                INSERT INTO purchase_order_items (purchase_order_id, ingredient_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)
                """,
                [(new_order_id, i.ingredient_id, i.quantity, i.unit_price) for i in items],
            )

        return new_order_id
