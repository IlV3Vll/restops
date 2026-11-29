
import os
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv


# ============================================================
# 프로젝트 경로 및 DB 설정
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "connect_timeout": 3,
}


# ============================================================
# 출력 너비 계산 (한글 지원)
# ============================================================
def display_width(value):
    """한글은 2칸, 영문 및 숫자는 1칸으로 계산합니다."""
    text = str(value)
    return sum(2 if ord(ch) > 127 else 1 for ch in text)


def fit_text(value, width):
    """문자열을 지정한 출력 너비에 맞춥니다."""
    text = str(value)
    result = ""
    current_width = 0

    for ch in text:
        char_width = 2 if ord(ch) > 127 else 1

        if current_width + char_width > width:
            break

        result += ch
        current_width += char_width

    return result + " " * (width - current_width)


# ============================================================
# 전체 테이블 조회
# ============================================================
def get_all_tables(cur):
    """public 스키마의 모든 테이블 조회"""

    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name ASC
    """)

    return [row[0] for row in cur.fetchall()]


# ============================================================
# 테이블별 정렬 기준
# ============================================================
TABLE_ORDER = {
    "orders": "order_id DESC",
    "order_items": "order_item_id DESC",
    "order_logs": "order_log_id DESC",
    "purchase_orders": "purchase_order_id DESC",
    "purchase_order_items": "purchase_order_item_id DESC",
    "purchase_order_logs": "purchase_order_log_id DESC",
}


# ============================================================
# 테이블 데이터 출력
# ============================================================
def print_table_data(cur, table_name):
    """테이블의 모든 컬럼과 데이터를 출력"""

    order_by = TABLE_ORDER.get(table_name)

    query = sql.SQL("SELECT * FROM {}").format(
        sql.Identifier(table_name)
    )

    if order_by:
        query += sql.SQL(" ORDER BY {}").format(
            sql.SQL(order_by)
        )

    cur.execute(query)

    rows = cur.fetchall()
    columns = [desc.name for desc in cur.description]

    print("\n" + "=" * 120)
    print(f"📋 [테이블명: {table_name}]")
    print(f"총 {len(rows)}개의 데이터가 등록되어 있습니다.")
    print("=" * 120)

    if not rows:
        print("등록된 데이터가 없습니다.")
        return

    # 컬럼별 너비 계산
    widths = []

    for i, column in enumerate(columns):
        max_width = max(
            [display_width(row[i] if row[i] is not None else "NULL")
             for row in rows]
            + [display_width(column)]
        )

        widths.append(min(max_width, 30))

    # 헤더 출력
    header = " | ".join(
        fit_text(column, widths[i])
        for i, column in enumerate(columns)
    )

    print(header)
    print("-" * display_width(header))

    # 데이터 출력
    for row in rows:
        values = []

        for i, value in enumerate(row):
            text = "NULL" if value is None else str(value)
            values.append(fit_text(text, widths[i]))

        print(" | ".join(values))

    print("=" * 120)


# ============================================================
# 주문 유형별 통계
# ============================================================
def print_order_summary(cur):
    """홀/배달별 주문 상태 통계"""

    cur.execute("""
        SELECT
            order_type,
            status,
            COUNT(*) AS order_count,
            SUM(total_amount) AS total_amount
        FROM orders
        GROUP BY order_type, status
        ORDER BY order_type, status
    """)

    rows = cur.fetchall()

    print("\n" + "=" * 100)
    print("📊 [주문 유형 및 상태별 통계]")
    print("=" * 100)

    if not rows:
        print("주문 데이터가 없습니다.")
        return

    print(
        f"{'주문 유형':<15}"
        f"{'상태':<20}"
        f"{'주문 건수':>12}"
        f"{'주문 금액':>20}"
    )

    print("-" * 70)

    for order_type, status, count, amount in rows:
        print(
            f"{order_type:<15}"
            f"{status:<20}"
            f"{count:>10}건"
            f"{amount:>19,.0f}원"
        )

    print("=" * 100)


# ============================================================
# 주문 상태 이력 조회
# ============================================================
def print_order_history(cur):
    """주문 유형과 함께 주문 상태 변경 이력 조회"""

    cur.execute("""
        SELECT
            o.order_id,
            o.order_type,
            ol.status,
            ol.total_amount,
            ol.logged_at
        FROM order_logs ol
        JOIN orders o
            ON ol.order_id = o.order_id
        ORDER BY o.order_id DESC, ol.logged_at ASC
    """)

    rows = cur.fetchall()

    print("\n" + "=" * 120)
    print("📜 [주문 상태 변경 이력]")
    print("=" * 120)

    if not rows:
        print("주문 이력이 없습니다.")
        return

    print(
        f"{'주문번호':<12}"
        f"{'주문유형':<15}"
        f"{'상태':<18}"
        f"{'주문금액':>15}"
        f"{'변경시간':>25}"
    )

    print("-" * 90)

    for order_id, order_type, status, amount, logged_at in rows:
        print(
            f"{order_id:<12}"
            f"{order_type:<15}"
            f"{status:<18}"
            f"{amount:>14,.0f}원"
            f"{str(logged_at):>25}"
        )

    print("=" * 120)


# ============================================================
# 데이터베이스 전체 조회
# ============================================================
def read_all_tables():
    """데이터베이스 전체 테이블 및 주요 통계 조회"""

    conn = None

    try:
        conn = psycopg.connect(**DB_CONFIG)

        with conn.cursor() as cur:

            print("\n" + "=" * 100)
            print("🗄️ [데이터베이스 전체 테이블 조회]")
            print(
                f"대상 DB: {DB_CONFIG['dbname']} "
                f"({DB_CONFIG['host']})"
            )
            print("=" * 100)

            # 전체 테이블 목록
            tables = get_all_tables(cur)

            print(f"\n총 {len(tables)}개의 테이블이 확인되었습니다.")

            if not tables:
                print("조회할 테이블이 없습니다.")
                return

            # 모든 테이블 데이터 출력
            for table_name in tables:
                print_table_data(cur, table_name)

            # 주문 통계
            if "orders" in tables:
                print_order_summary(cur)

            # 주문 상태 이력
            if "orders" in tables and "order_logs" in tables:
                print_order_history(cur)

            print("\n" + "=" * 100)
            print("✅ 모든 테이블 조회가 완료되었습니다.")
            print("=" * 100)

    except Exception as e:
        print(
            f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}"
        )

    finally:
        if conn:
            conn.close()


# ============================================================
# 실행
# ============================================================
if __name__ == "__main__":
    read_all_tables()
