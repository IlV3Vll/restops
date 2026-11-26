from __future__ import annotations

from .base import BaseRepository, escape_like
from .pagination import Page, PagedResult


class MenuRepository(BaseRepository):
    """메뉴(menus)와 레시피(recipes) 조회."""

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
