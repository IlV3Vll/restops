"""PRG(POST → redirect → GET) 이후 화면 상단에 한 번 보여 줄 안내 문구.

주소에는 문구 자체가 아니라 코드(?notice=menu_created)만 실리고, 문구는 여기서만 정한다.
그래서 주소를 조작해도 임의의 문장을 화면에 띄울 수 없다.
"""
from __future__ import annotations

NOTICES: dict[str, tuple[str, str]] = {
    # 코드: (종류 success | warning | error, 문구)
    "menu_created": ("success", "메뉴를 등록했습니다."),
    "menu_deleted": ("success", "메뉴를 삭제했습니다."),
    "menu_not_found": ("warning", "이미 삭제되었거나 존재하지 않는 메뉴입니다."),
    "menu_in_use": ("error", "주문 내역에서 사용된 메뉴는 삭제할 수 없습니다."),
    "stock_updated": ("success", "재고 수량을 변경했습니다."),
    "stock_unchanged": ("warning", "수량이 그대로라 변경하지 않았습니다."),
    "stock_conflict": ("warning", "그 사이 다른 처리(주문·발주 등)로 재고가 바뀌어 적용하지 않았습니다. 현재 수량을 확인한 뒤 다시 시도해 주세요."),
    "stock_not_found": ("warning", "존재하지 않는 식자재입니다."),
    "stock_invalid": ("error", "재고 수량은 0 이상의 정수여야 합니다."),
}


def lookup(code: str | None) -> dict | None:
    """알려진 코드면 {'level','message'}, 아니면 None."""
    entry = NOTICES.get(code or "")
    return {"level": entry[0], "message": entry[1]} if entry else None
