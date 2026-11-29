"""챗봇 전용 읽기 전용 레포지토리.

화면용 레포지토리(OrderRepository 등)를 그대로 상속하되
  - 모든 쿼리가 읽기 전용 트랜잭션(BEGIN READ ONLY) + 5초 statement_timeout 으로 실행되고
  - 쓰기 메서드는 호출 자체를 막는다.
챗봇이 어떤 이유로든 쓰기 경로에 닿지 못하게 하는 최소 권한(least privilege) 장치다.
(OWASP LLM06 'Excessive Agency' 대응: 도구에는 읽기 권한만 준다)
"""
from __future__ import annotations

from .employee_repository import EmployeeRepository
from .ingredient_repository import IngredientRepository
from .menu_repository import MenuRepository
from .order_repository import OrderRepository
from .purchase_order_repository import PurchaseOrderRepository


def _denied(*_args, **_kwargs):
    raise PermissionError("챗봇용 레포지토리는 읽기 전용입니다.")


class _ReadOnly:
    read_only = True
    statement_timeout_ms = 5000


class ReadOnlyOrderRepository(_ReadOnly, OrderRepository):
    pass


class ReadOnlyPurchaseOrderRepository(_ReadOnly, PurchaseOrderRepository):
    create = _denied


class ReadOnlyMenuRepository(_ReadOnly, MenuRepository):
    create = _denied
    delete = _denied


class ReadOnlyIngredientRepository(_ReadOnly, IngredientRepository):
    set_stock = _denied


class ReadOnlyEmployeeRepository(_ReadOnly, EmployeeRepository):
    pass
