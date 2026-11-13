from flask import Blueprint, render_template, request, redirect, url_for
from psycopg import sql
from db import get_db_connection

# 'purchase_orders'라는 이름의 블루프린트 생성 (url_prefix로 공통 경로 지정 가능)
bp = Blueprint('purchase_orders', __name__, url_prefix='/purchase-orders')

@bp.route('/', methods=['GET'])
def list_orders():
    conn = None
    orders = []
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            query_orders = sql.SQL("""
                SELECT purchase_order_id, employee_id, status, total_amount, processed_at
                FROM purchase_orders
                ORDER BY purchase_order_id DESC
            """)
            cur.execute(query_orders)
            orders = cur.fetchall()

            query_items = sql.SQL("""
                SELECT purchase_order_item_id, purchase_order_id, ingredient_id, quantity, unit_price
                FROM purchase_order_items
                WHERE purchase_order_id = %s
            """)
            for order in orders:
                cur.execute(query_items, (order['purchase_order_id'],))
                order['order_items'] = cur.fetchall()

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")
    finally:
        if conn:
            conn.close()

    return render_template('purchase_orders.html', orders=orders, active_menu='purchase')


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
            with conn.cursor() as cur:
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

    # 블루프린트 사용 시 url_for는 '블루프린트이름.함수이름' 형태로 작성
    return redirect(url_for('purchase_orders.list_orders'))