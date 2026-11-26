from flask import Blueprint

from repositories import OrderRepository
from statuses import ORDER_STATUS_OPTIONS
from ._common import render_order_page

bp = Blueprint('orders', __name__, url_prefix='/orders')
repo = OrderRepository()


@bp.route('/', methods=['GET'])
def list_orders():
    return render_order_page('orders.html', repo, ORDER_STATUS_OPTIONS)