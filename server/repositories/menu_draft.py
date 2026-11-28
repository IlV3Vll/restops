"""메뉴 등록 폼 입력의 검증. HTTP 와 무관하게 '문자열 필드 → 검증된 값' 으로만 변환한다."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

MAX_NAME_LENGTH = 100        # menus.name VARCHAR(100)
MAX_CATEGORY_LENGTH = 100    # menus.category VARCHAR(100)
MAX_PRICE = Decimal("9999999999.99")  # menus.price NUMERIC(12,2)
MAX_RECIPE_LINES = 30
MAX_REQUIRED_QUANTITY = 2_147_483_647  # recipes.required_quantity INT

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class RecipeLine:
    ingredient_id: int
    required_quantity: int


@dataclass(frozen=True)
class MenuDraft:
    name: str
    category: str | None
    price: Decimal
    recipe: tuple[RecipeLine, ...] = field(default_factory=tuple)

    @classmethod
    def from_fields(
        cls,
        name: str | None,
        category: str | None,
        price: str | None,
        ingredient_ids: Sequence[str],
        quantities: Sequence[str],
    ) -> MenuDraft:
        """폼 필드를 검증해 MenuDraft 로 만든다. 잘못되면 사용자에게 보여 줄 ValueError."""
        name = _clean(name)
        if not name:
            raise ValueError("메뉴명을 입력해 주세요.")
        if len(name) > MAX_NAME_LENGTH:
            raise ValueError(f"메뉴명은 {MAX_NAME_LENGTH}자 이하로 입력해 주세요.")

        category = _clean(category) or None
        if category and len(category) > MAX_CATEGORY_LENGTH:
            raise ValueError(f"카테고리는 {MAX_CATEGORY_LENGTH}자 이하로 입력해 주세요.")

        return cls(name, category, _parse_price(price), _parse_recipe(ingredient_ids, quantities))


def _clean(value: str | None) -> str:
    """앞뒤 공백 제거. 제어문자가 섞여 있으면 거부한다."""
    value = (value or "").strip()
    if _CONTROL_CHARS.search(value):
        raise ValueError("입력값에 사용할 수 없는 문자가 포함되어 있습니다.")
    return value


def _parse_price(raw: str | None) -> Decimal:
    try:
        price = Decimal((raw or "").strip())
    except InvalidOperation:
        raise ValueError("가격은 숫자로 입력해 주세요.") from None
    if not price.is_finite():  # 'NaN', 'Infinity' 거부
        raise ValueError("가격은 숫자로 입력해 주세요.")
    if price < 0:
        raise ValueError("가격은 0 이상이어야 합니다.")
    if price > MAX_PRICE:
        raise ValueError("가격이 너무 큽니다.")
    if price != price.quantize(Decimal("0.01")):
        raise ValueError("가격은 소수점 둘째 자리까지만 입력할 수 있습니다.")
    return price


def _parse_recipe(ingredient_ids: Sequence[str], quantities: Sequence[str]) -> tuple[RecipeLine, ...]:
    if len(ingredient_ids) != len(quantities):
        raise ValueError("레시피 입력값이 올바르지 않습니다.")

    lines: list[RecipeLine] = []
    seen: set[int] = set()
    for raw_id, raw_qty in zip(ingredient_ids, quantities):
        raw_id, raw_qty = (raw_id or "").strip(), (raw_qty or "").strip()
        if not raw_id and not raw_qty:  # 빈 줄은 건너뜀
            continue
        if not raw_id or not raw_qty:
            raise ValueError("레시피의 식자재와 필요량을 모두 입력해 주세요.")
        if not (raw_id.isascii() and raw_id.isdigit() and len(raw_id) <= 9
                and raw_qty.isascii() and raw_qty.isdigit() and len(raw_qty) <= 10):
            raise ValueError("레시피의 식자재 또는 필요량이 올바르지 않습니다.")
        ingredient_id, quantity = int(raw_id), int(raw_qty)
        if quantity < 1 or quantity > MAX_REQUIRED_QUANTITY:
            raise ValueError("레시피의 필요량은 1 이상의 정수여야 합니다.")
        if ingredient_id in seen:
            raise ValueError("같은 식자재를 레시피에 두 번 넣을 수 없습니다.")
        seen.add(ingredient_id)
        lines.append(RecipeLine(ingredient_id, quantity))

    if len(lines) > MAX_RECIPE_LINES:
        raise ValueError(f"레시피 식자재는 {MAX_RECIPE_LINES}개까지 입력할 수 있습니다.")
    return tuple(lines)
