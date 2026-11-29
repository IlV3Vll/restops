from __future__ import annotations

from typing import Literal

from .base import BaseRepository, escape_like
from .pagination import Page, PagedResult


MAX_STOCK_QUANTITY = 1_000_000_000  # 입력 오타(자릿수 실수) 방지용 상한. DB 컬럼(INT)의 한계보다 훨씬 작게 둔다

StockChange = Literal["updated", "unchanged", "conflict", "not_found"]


class IngredientRepository(BaseRepository):
    """식자재 재고(ingredients) 조회·수량 수정."""

    def search(self, keyword: str, page: Page) -> PagedResult:
        """이름에 keyword 가 포함된 재고를 한 페이지만 조회. keyword 가 비어 있으면 전체."""
        pattern = f"%{escape_like(keyword)}%" if keyword else None
        return self._fetch_page(
            """
            SELECT
                ingredient_id,
                name,
                category,
                stock_quantity,
                unit
            FROM ingredients
            WHERE %(pattern)s::text IS NULL OR name ILIKE %(pattern)s
            ORDER BY ingredient_id DESC
            """,
            {"pattern": pattern},
            page,
        )

    def adjust_options(self, limit: int = 500) -> list[dict]:
        """재고 수정 화면용: 카테고리·이름순 전체 식자재 (id, 이름, 카테고리, 단위, 현재 수량)."""
        return self._fetch_all(
            """
            SELECT ingredient_id, name, category, unit, stock_quantity
            FROM ingredients
            ORDER BY category, name, ingredient_id
            LIMIT %s
            """,
            (limit,),
        )

    def options(self, limit: int = 500) -> list[dict]:
        """선택 목록(<select>)용: 이름순 식자재 (id, 이름, 단위)."""
        return self._fetch_all(
            "SELECT ingredient_id, name, unit FROM ingredients ORDER BY name, ingredient_id LIMIT %s",
            (limit,),
        )


    def set_stock(self, ingredient_id: int, expected_quantity: int, new_quantity: int) -> StockChange:
        """재고를 new_quantity 로 바꾼다. 화면에서 본 수량(expected_quantity)과 지금 DB 값이 같을 때만 반영한다.

        주문·발주 트리거가 그 사이에 재고를 바꿨다면 'conflict' 로 돌려 덮어쓰지 않는다. (낙관적 동시성 제어)
        바꿀 값이 기준 수량과 같고 DB 도 그대로면 'unchanged'(쓰지 않음), 없는 식자재면 'not_found'.
        """
        if not 0 <= new_quantity <= MAX_STOCK_QUANTITY:
            raise ValueError("재고 수량이 허용 범위를 벗어났습니다.")
        with self._cursor() as cur:
            if new_quantity == expected_quantity:  # 쓸 필요 없음: DB 가 아직 그 값인지만 확인
                cur.execute("SELECT stock_quantity FROM ingredients WHERE ingredient_id = %s", (ingredient_id,))
                row = cur.fetchone()
                if row is None:
                    return "not_found"
                return "unchanged" if row["stock_quantity"] == expected_quantity else "conflict"
            cur.execute(
                """
                UPDATE ingredients SET stock_quantity = %s
                WHERE ingredient_id = %s AND stock_quantity = %s
                """,
                (new_quantity, ingredient_id, expected_quantity),
            )
            if cur.rowcount:
                return "updated"
            cur.execute("SELECT 1 FROM ingredients WHERE ingredient_id = %s", (ingredient_id,))
            return "conflict" if cur.fetchone() else "not_found"
