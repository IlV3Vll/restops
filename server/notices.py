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
}


def lookup(code: str | None) -> dict | None:
    """알려진 코드면 {'level','message'}, 아니면 None."""
    entry = NOTICES.get(code or "")
    return {"level": entry[0], "message": entry[1]} if entry else None
