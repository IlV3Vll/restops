import logging
from decimal import Decimal, InvalidOperation

from flask import Blueprint, redirect, request, url_for

from repositories import PurchaseItem, PurchaseOrderRepository
from statuses import PURCHASE_STATUS_OPTIONS, status_values
from ._common import render_order_page

logger = logging.getLogger(__name__)

bp = Blueprint('purchase_orders', __name__, url_prefix='/purchase-orders')
repo = PurchaseOrderRepository()

TEMPLATE = 'purchase_orders.html'


def _render(error_message: str | None = None) -> str:
    return render_order_page(TEMPLATE, repo, PURCHASE_STATUS_OPTIONS, error_message=error_message)


@bp.route('/', methods=['GET'])
def list_orders():
    return _render()


@bp.route('/create', methods=['POST'])
def create_order():
    try:
        employee_id, status, items = _parse_create_form(request.form)
        repo.create(employee_id, status, items)

    except ValueError as e:  # 입력값 오류 → 사유와 함께 화면 다시 표시
        return _render(str(e)), 400
    except Exception:
        logger.exception("발주 등록 실패")
        return _render("발주 등록 중 오류가 발생했습니다."), 500

    return redirect(url_for('purchase_orders.list_orders'))


def _parse_create_form(form):
    """발주 등록 폼을 검증해 (직원 ID, 상태, 품목 목록)으로 변환한다. 잘못되면 ValueError."""
    try:
        employee_id = int(form.get('employee_id'))
    except (TypeError, ValueError):
        raise ValueError("담당 직원 ID가 올바르지 않습니다.") from None

    status = form.get('status', 'PAID')
    if status not in status_values(PURCHASE_STATUS_OPTIONS):
        raise ValueError("올바르지 않은 발주 상태입니다.")

    items = []
    rows = zip(
        form.getlist('ingredient_id[]'),
        form.getlist('quantity[]'),
        form.getlist('unit_price[]'),
    )
    for ing_id, qty, price in rows:
        if not (ing_id and qty and price):  # 빈 줄은 건너뜀
            continue
        try:
            item = PurchaseItem(int(ing_id), int(qty), Decimal(price))
        except (ValueError, InvalidOperation):
            raise ValueError("발주 품목의 입력값이 올바르지 않습니다.") from None
        if item.quantity <= 0 or item.unit_price < 0:
            raise ValueError("수량은 1 이상, 단가는 0 이상이어야 합니다.")
        items.append(item)

    if not items:
        raise ValueError("발주 품목을 1개 이상 입력해 주세요.")

    return employee_id, status, items