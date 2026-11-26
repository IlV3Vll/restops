from __future__ import annotations

from .base import BaseRepository, escape_like
from .pagination import Page, PagedResult


class IngredientRepository(BaseRepository):
    """식자재 재고(ingredients) 조회."""

    def search(self, keyword: str, page: Page) -> PagedResult:
        """이름에 keyword 가 포함된 재고를 한 페이지만 조회. keyword 가 비어 있으면 전체."""
        pattern = f"%{escape_like(keyword)}%" if keyword else None
        return self._fetch_page(
            """
            SELECT
                ingredient_id,
                name,
                CONCAT(stock_quantity, '', unit) AS stock_info
            FROM ingredients
            WHERE %(pattern)s::text IS NULL OR name ILIKE %(pattern)s
            ORDER BY ingredient_id DESC
            """,
            {"pattern": pattern},
            page,
        )