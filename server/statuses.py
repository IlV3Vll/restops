"""상태값의 화면 표시명. (DB 의 order_status ENUM 값 -> 사용자에게 보이는 이름)

레포지토리(데이터 계층)는 표시명을 알 필요가 없으므로 여기서만 관리한다.
화면의 <select>, 입력값 검증, 챗봇의 페이지 안내가 모두 이 목록을 쓴다.
"""
from __future__ import annotations

StatusOptions = tuple[tuple[str, str], ...]  # ((DB 값, 표시명), ...)

ORDER_STATUS_OPTIONS: StatusOptions = (
    ("PAID", "결제 완료"),
    ("IN_DELIVERY", "배송 중"),
    ("COMPLETED", "주문 완료"),
    ("REFUNDED", "환불 완료"),
)

# 주문과 발주는 DB 에서 같은 order_status ENUM 을 공유한다. 발주 화면에도 ENUM 에 없는 값
# (PENDING, CANCELLED)을 쓰면 등록 시 DB 오류가 나므로, 값은 ENUM 과 똑같이 맞추고 표시명만 발주 용어로 바꾼다.
PURCHASE_STATUS_OPTIONS: StatusOptions = (
    ("PAID", "결제 완료 (PAID)"),
    ("IN_DELIVERY", "배송 중 (IN_DELIVERY)"),
    ("COMPLETED", "입고 완료 (COMPLETED)"),
    ("REFUNDED", "환불 완료 (REFUNDED)"),
)


def status_values(options: StatusOptions) -> frozenset[str]:
    """허용되는 DB 값만 뽑는다. (입력 검증용)"""
    return frozenset(value for value, _ in options)
