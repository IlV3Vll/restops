from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from .base import BaseRepository
from .filters import OrderFilter


class OrderQueryRepository(BaseRepository, ABC):
    """'기간·상태로 검색하는 목록 + 선택한 건의 품목 상세' 구조를 가진 조회용 공통 인터페이스.

    주문(orders)과 발주(purchase_orders)가 같은 화면 구조를 갖기 때문에,
    구현체가 아래 규약만 지키면 routes/_common.render_order_page 와
    templates/components/macros.html 을 그대로 재사용할 수 있다.

    규약 (컬럼명이 달라도 SQL 별칭으로 맞춘다)
      - search()      : 각 행에 'order_id' 키가 있어야 한다.
      - find_items()  : 각 행에 'item_name', 'quantity', 'unit_price', 'sub_total' 키가 있어야 한다.
      - status_options: (DB 값, 화면 표시명) 튜플의 튜플. 검증과 <select> 에 함께 쓰인다.
    """

    status_options: ClassVar[tuple[tuple[str, str], ...]] = ()

    @property
    def allowed_statuses(self) -> frozenset[str]:
        return frozenset(value for value, _ in self.status_options)

    @abstractmethod
    def search(self, flt: OrderFilter) -> list[dict]:
        """조건에 맞는 목록 조회."""

    @abstractmethod
    def find_items(self, order_id: int) -> list[dict]:
        """한 건의 품목 상세 조회."""
