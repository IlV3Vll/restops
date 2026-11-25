from flask import Blueprint, render_template, request
from db import get_db_connection
from psycopg.rows import dict_row
from datetime import date

bp = Blueprint('orders', __name__, url_prefix='/orders')


@bp.route('/', methods=['GET'])
def list_orders():
    conn = None

    orders = []
    order_items = []

    # 검색 조건
    start_date = request.args.get('start_date') or None
    end_date = request.args.get('end_date') or None
    status = request.args.get('status') or None

    selected_order_ID = request.args.get(
        'selected_order_ID', type=int
    )

    error_message = None

    try:
        # 1. 날짜 검증
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None

        if start and end and start > end:
            raise ValueError(
                "시작 날짜는 종료 날짜보다 늦을 수 없습니다."
            )

        # 상태 ENUM 검증
        allowed_statuses = {
            'PAID',
            'IN_DELIVERY',
            'COMPLETED',
            'REFUNDED'
        }

        if status and status not in allowed_statuses:
            raise ValueError("올바르지 않은 주문 상태입니다.")

        conn = get_db_connection()

        with conn.cursor(row_factory=dict_row) as cur:

            # 주문 목록 조회
            query_orders = """
                SELECT
                    order_id,
                    customer_id,
                    order_type,
                    status,
                    total_amount,
                    ordered_at
                FROM orders
                WHERE
                    (%s::date IS NULL OR ordered_at >= %s::date)
                    AND
                    (%s::date IS NULL OR ordered_at < (%s::date + INTERVAL '1 day'))
                    AND
                    (%s::order_status IS NULL OR status = %s::order_status)
                ORDER BY order_id DESC
            """

            cur.execute(
                query_orders,
                (
                    start_date, start_date,
                    end_date, end_date,
                    status, status
                )
            )

            orders = cur.fetchall()

            # 선택한 주문 상세 조회
            if selected_order_ID is not None:

                query_details = """
                    SELECT
                        b.name AS menu_name,
                        a.quantity,
                        a.unit_price,
                        (a.unit_price * a.quantity) AS sub_total
                    FROM order_items a
                    JOIN menus b
                        ON a.menu_id = b.menu_id
                    WHERE a.order_id = %s
                    ORDER BY a.order_item_id
                """

                cur.execute(
                    query_details,
                    (selected_order_ID,)
                )

                order_items = cur.fetchall()

                # 해당 주문이 존재하는지 확인
                if not any(
                    order['order_id'] == selected_order_ID
                    for order in orders
                ):
                    selected_order_ID = None
                    order_items = []

    except ValueError as e:
        error_message = str(e)

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 오류: {e}")
        error_message = "주문 정보를 조회하는 중 오류가 발생했습니다."

    finally:
        if conn:
            conn.close()

    return render_template(
        'orders.html',
        orders=orders,
        order_items=order_items,
        start_date=start_date or '',
        end_date=end_date or '',
        selected_status=status or '',
        selected_order_ID=selected_order_ID or '',
        error_message=error_message,
        active_menu='orders'
    )