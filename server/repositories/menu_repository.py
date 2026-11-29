from __future__ import annotations

import psycopg.errors

from .base import BaseRepository, escape_like
from .menu_draft import MenuDraft
from .pagination import Page, PagedResult


class MenuInUseError(Exception):
    """주문 내역(order_items)이 참조하고 있어 삭제할 수 없는 메뉴."""


class MenuRepository(BaseRepository):
    """메뉴(menus)와 레시피(recipes) 조회·등록·삭제."""

    def search(self, keyword: str, page: Page) -> PagedResult:
        """메뉴명 또는 카테고리에 keyword 가 포함된 메뉴를 한 페이지만 조회. keyword 가 비어 있으면 전체."""
        pattern = f"%{escape_like(keyword)}%" if keyword else None
        return self._fetch_page(
            """
            SELECT menu_id, name, category, price
            FROM menus
            WHERE %(pattern)s::text IS NULL
               OR name ILIKE %(pattern)s
               OR category ILIKE %(pattern)s
            ORDER BY menu_id
            """,
            {"pattern": pattern},
            page,
        )

    def find(self, menu_id: int) -> dict | None:
        """메뉴 한 건. 없으면 None."""
        return self._fetch_one(
            "SELECT menu_id, name, category, price FROM menus WHERE menu_id = %s",
            (menu_id,),
        )

    def find_recipe(self, menu_id: int) -> list[dict]:
        """메뉴 한 개를 만드는 데 필요한 식자재와 수량 (현재 재고 포함)."""
        return self._fetch_all(
            """
            SELECT
                i.name AS ingredient_name,
                r.required_quantity,
                i.stock_quantity,
                i.unit
            FROM recipes r
            JOIN ingredients i ON i.ingredient_id = r.ingredient_id
            WHERE r.menu_id = %s
            ORDER BY i.name, i.ingredient_id
            """,
            (menu_id,),
        )


    def create(self, draft: MenuDraft) -> int:
        """메뉴와 레시피를 한 트랜잭션으로 등록하고 새 메뉴 번호를 반환한다.

        같은 이름(대소문자·앞뒤 공백 무시)의 메뉴가 이미 있거나 존재하지 않는 식자재를 쓰면 ValueError.
        """
        with self._cursor() as cur:
            cur.execute(
                "SELECT 1 FROM menus WHERE lower(name) = lower(%s) LIMIT 1",
                (draft.name,),
            )
            if cur.fetchone():
                raise ValueError("같은 이름의 메뉴가 이미 있습니다.")

            cur.execute(
                "INSERT INTO menus (name, category, price) VALUES (%s, %s, %s) RETURNING menu_id",
                (draft.name, draft.category, draft.price),
            )
            menu_id = cur.fetchone()["menu_id"]

            if draft.recipe:
                try:
                    cur.executemany(
                        "INSERT INTO recipes (menu_id, ingredient_id, required_quantity) VALUES (%s, %s, %s)",
                        [(menu_id, r.ingredient_id, r.required_quantity) for r in draft.recipe],
                    )
                except psycopg.errors.ForeignKeyViolation:
                    raise ValueError("존재하지 않는 식자재가 레시피에 포함되어 있습니다.") from None
        return menu_id

    def delete(self, menu_id: int) -> bool:
        """메뉴를 삭제한다(레시피는 ON DELETE CASCADE 로 함께 삭제). 없으면 False.

        주문 내역이 이 메뉴를 참조하면 MenuInUseError. 과거 매출 기록을 지우지 않기 위해 강제 삭제는 하지 않는다.
        """
        try:
            with self._cursor() as cur:
                cur.execute("DELETE FROM menus WHERE menu_id = %s", (menu_id,))
                return cur.rowcount > 0
        except psycopg.errors.ForeignKeyViolation:
            raise MenuInUseError(menu_id) from None
