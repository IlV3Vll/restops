"""처리 결과 안내 문구 (Flask flash). POST 처리 후 redirect 한 화면 상단에 한 번만 보여 준다.

문구는 코드(menu_created 등)로 여기서만 정한다. 라우트는 notify('menu_created') 만 호출하고,
base.html 이 get_flashed_messages 로 모든 화면에 같은 모양(alert-success / alert-warning / alert-error)으로 표시한다.
(예전에는 주소에 ?notice=코드 를 실었는데, 새로고침하면 같은 안내가 다시 떠서 flash 로 바꿨다)
"""
from __future__ import annotations

from flask import flash

NOTICES: dict[str, tuple[str, str]] = {
    # 코드: (종류 success | warning | error, 문구)
    "po_created": ("success", "발주를 등록했습니다."),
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


def notify(code: str) -> None:
    """등록된 코드의 안내를 다음 화면에 한 번 띄운다. 모르는 코드는 개발 실수이므로 바로 알린다."""
    level, message = NOTICES[code]
    flash(message, level)
