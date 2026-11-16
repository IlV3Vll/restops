from flask import Blueprint, render_template, request, redirect, url_for
from psycopg import sql
from db import get_db_connection
from psycopg.rows import dict_row

# 'purchase_orders'라는 이름의 블루프린트 생성 (url_prefix로 공통 경로 지정 가능)
bp = Blueprint('orders', __name__, url_prefix='/orders')

@bp.route('/', methods=['GET'])
def list_orders():
    conn = None
    orders = []
    order_items = []

    # 검색 날짜
    start_date = request.args.get('start_date') or None
    end_date = request.args.get('end_date') or None

    #처리 상태
    status = request.args.get('status') or None

    #주문 상세
    selected_order_ID = request.args.get('selected_order_ID', type=int) or None        

    try:
        conn = get_db_connection()
        with conn.cursor(row_factory=dict_row) as cur:
            query_orders = sql.SQL("""
                SELECT
                    order_id,
                    customer_id,
                    status,
                    total_amount,
                    ordered_at
                FROM orders
                WHERE
                    (%s::date IS NULL OR ordered_at >= %s::date)
                    AND
                    (%s::date IS NULL OR ordered_at < (%s::date + INTERVAL '1 day'))
                    AND (%s::order_status IS NULL OR status = %s::order_status)
                ORDER BY order_id DESC
            """)
            cur.execute(query_orders, (
                start_date, start_date,
                end_date, end_date,
                status, status
            ))
            orders = cur.fetchall()

        if selected_order_ID is not None:
            with conn.cursor(row_factory=dict_row) as cur:
                query_orders_details = sql.SQL("""
                    SELECT
                        b.name as menu_name,
                        a.quantity as quantity,
                        a.unit_price as unit_price,
                        (a.unit_price * a.quantity) as sub_total
                    FROM order_items a
                    JOIN menus b on a.menu_id = b.menu_id and a.order_id = %s
                """)
                cur.execute(query_orders_details, (selected_order_ID,))
                order_items = cur.fetchall()

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")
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
        active_menu='orders'
    )

    # 블루프린트 사용 시 url_for는 '블루프린트이름.함수이름' 형태로 작성
    return redirect(url_for('orders.list_orders'))