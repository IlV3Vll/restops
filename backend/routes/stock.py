from flask import Blueprint, render_template, request, redirect, url_for
from psycopg import sql
from db import get_db_connection

    # 'purchase_orders'라는 이름의 블루프린트 생성 (url_prefix로 공통 경로 지정 가능)
bp = Blueprint('stock', __name__, url_prefix='/stock')

@bp.route('/', methods=['GET'])
def list_ingredients():
    conn = None
    ingredients = []
    search_query = request.args.get('q', '').strip()

    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            if search_query:
                query_ingredients = sql.SQL("""
                    SELECT 
                        ingredient_id,
                        name, 
                        stock_quantity, 
                        unit
                    FROM ingredients
                    WHERE name ILIKE %s
                    ORDER BY ingredient_id DESC
                """)
                cur.execute(query_ingredients, (f"%{search_query}%",))

            else:
                query_ingredients = sql.SQL("""
                    SELECT 
                        ingredient_id, 
                        name, 
                        stock_quantity, 
                        unit
                    FROM ingredients
                    ORDER BY ingredient_id DESC
                """)
                cur.execute(query_ingredients)
            ingredients = cur.fetchall()

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")
    finally:
        if conn:
            conn.close()

    return render_template(
        'stock.html',
        ingredients=ingredients,
        search_query=search_query,
        active_menu='stock'
    )