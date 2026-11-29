
from flask import Blueprint, request

from repositories import OrderFilter, OrderRepository, Page
from statuses import ORDER_STATUS_OPTIONS, status_values
from ._common import render_query_page

bp = Blueprint('orders', __name__, url_prefix='/orders')
repo = OrderRepository()


@bp.route('/', methods=['GET'])
def list_orders():
    flt = OrderFilter.from_args(request.args)
    page = Page.from_args(request.args)
    selected_id = request.args.get('selected_order_ID', type=int)

    queries = {}
    error_message = None

    try:
        flt.validate(
            status_values(ORDER_STATUS_OPTIONS),
            allowed_order_types=("HALL", "DELIVERY"),
        )
    except ValueError as e:
        error_message = str(e)
    else:
        queries['orders'] = lambda: repo.search(flt, page)

        if selected_id is not None:
            queries['selected_order'] = lambda: repo.find(selected_id)
            queries['order_items'] = lambda: repo.find_items(selected_id)

    return render_query_page(
        'orders.html',
        queries=queries,
        error_message=error_message,
        flt=flt,
        status_options=ORDER_STATUS_OPTIONS,
    )
