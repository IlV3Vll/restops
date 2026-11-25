from flask import Blueprint, render_template, request, redirect, url_for
from psycopg import sql
from db import get_db_connection

# 'employees'라는 이름의 블루프린트 생성 (url_prefix로 공통 경로 지정 가능)
bp = Blueprint('employees', __name__, url_prefix='/employees')

@bp.route('/', methods=['GET'])
def list_employees():
    conn = None
    employees = []
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            query_employees = sql.SQL("""
                SELECT employee_id, name, role, salary
                FROM employees
                ORDER BY employee_id DESC
            """)
            cur.execute(query_employees)
            employees = cur.fetchall()

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")
    finally:
        if conn:
            conn.close()

    return render_template('employees.html', employees=employees, active_menu='employees')

    # 블루프린트 사용 시 url_for는 '블루프린트이름.함수이름' 형태로 작성
    return redirect(url_for('employees.list_employees'))