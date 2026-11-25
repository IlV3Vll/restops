from flask import Blueprint, render_template, request, redirect, url_for
from psycopg import sql
from psycopg.rows import dict_row
from db import get_db_connection

bp = Blueprint('purchase_orders', __name__, url_prefix='/purchase-orders')


@bp.route('/', methods=['GET'])
def list_orders():
    conn = None
    orders = []
    order_items = []

    # 검색 날짜
    start_date = request.args.get('start_date') or None
    end_date = request.args.get('end_date') or None

    # 처리 상태
    status = request.args.get('status') or None

    # 발주 상세
    selected_order_ID = request.args.get('selected_order_ID', type=int) or None

    try:
        conn = get_db_connection()
        with conn.cursor(row_factory=dict_row) as cur:
            query_orders = sql.SQL("""
                SELECT
                    purchase_order_id,
                    employee_id,
                    status,
                    total_amount,
                    processed_at
                FROM purchase_orders
                WHERE
                    (%s::date IS NULL OR processed_at >= %s::date)
                    AND (%s::date IS NULL OR processed_at < (%s::date + INTERVAL '1 day'))
                    AND (%s::text IS NULL OR status::text = %s::text)
                ORDER BY purchase_order_id DESC
            """)
            cur.execute(query_orders, (
                start_date, start_date,
                end_date, end_date,
                status, status
            ))
            orders = cur.fetchall()

        if selected_order_ID is not None:
            with conn.cursor(row_factory=dict_row) as cur:
                query_order_details = sql.SQL("""
                    SELECT
                        b.name AS ingredient_name,
                        a.quantity AS quantity,
                        a.unit_price AS unit_price,
                        (a.unit_price * a.quantity) AS sub_total
                    FROM purchase_order_items a
                    JOIN ingredients b
                      ON a.ingredient_id = b.ingredient_id
                    WHERE a.purchase_order_id = %s
                """)
                cur.execute(query_order_details, (selected_order_ID,))
                order_items = cur.fetchall()

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")
    finally:
        if conn:
            conn.close()

    return render_template(
        'purchase_orders.html',
        orders=orders,
        order_items=order_items,
        start_date=start_date or '',
        end_date=end_date or '',
        selected_status=status or '',
        selected_order_ID=selected_order_ID or '',
        active_menu='purchase'
    )


@bp.route('/create', methods=['POST'])
def create_order():
    employee_id = request.form.get('employee_id')
    status = request.form.get('status', 'PAID')

    ingredient_ids = request.form.getlist('ingredient_id[]')
    quantities = request.form.getlist('quantity[]')
    unit_prices = request.form.getlist('unit_price[]')

    total_amount = 0
    items_data = []
    for ing_id, qty, price in zip(ingredient_ids, quantities, unit_prices):
        if ing_id and qty and price:
            q = int(qty)
            p = float(price)
            total_amount += q * p
            items_data.append((int(ing_id), q, p))

    conn = None
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor(row_factory=dict_row) as cur:
                insert_order_query = sql.SQL("""
                    INSERT INTO purchase_orders (employee_id, status, total_amount)
                    VALUES (%s, %s, %s)
                    RETURNING purchase_order_id
                """)
                cur.execute(insert_order_query, (int(employee_id), status, total_amount))
                new_order_id = cur.fetchone()['purchase_order_id']

                insert_item_query = sql.SQL("""
                    INSERT INTO purchase_order_items (purchase_order_id, ingredient_id, quantity, unit_price)
                    VALUES (%s, %s, %s, %s)
                """)
                for ing_id, q, p in items_data:
                    cur.execute(insert_item_query, (new_order_id, ing_id, q, p))

    except Exception as e:
        print(f"❌ [에러] 발주 등록 중 오류가 발생했습니다: {e}")
    finally:
        if conn:
            conn.close()

    return redirect(url_for('purchase_orders.list_orders'))