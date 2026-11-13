
import os
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv


# ============================================================
# 프로젝트 루트 경로 설정 및 .env 파일 로드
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
# 모든 테이블 조회
# ============================================================
def get_all_tables(cur):
    """public 스키마에 존재하는 모든 테이블 이름을 조회합니다."""

    sql_query = """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name ASC;
    """

    cur.execute(sql_query)

    return [row[0] for row in cur.fetchall()]


# ============================================================
# 테이블 데이터 출력
# ============================================================
def print_table_data(cur, table_name):
    """지정한 테이블의 모든 컬럼과 데이터를 출력합니다."""

    # 테이블 전체 데이터 조회
    query = sql.SQL("SELECT * FROM {}").format(
        sql.Identifier(table_name)
    )

    cur.execute(query)

    rows = cur.fetchall()

    # 컬럼명 가져오기
    columns = [desc.name for desc in cur.description]

    print("\n" + "=" * 100)
    print(f"📋 [테이블명: {table_name}]")
    print(f"총 {len(rows)}개의 데이터가 등록되어 있습니다.")
    print("=" * 100)

    if not rows:
        print("등록된 데이터가 없습니다.")
        return

    # 컬럼 너비 계산 (최대 30자)
    widths = []

    for i, column in enumerate(columns):
        max_width = max(
            [len(str(row[i])) if row[i] is not None else 4 for row in rows]
            + [len(column)]
        )

        widths.append(min(max_width, 30))

    # 헤더 출력
    header = " | ".join(
        column[:widths[i]].ljust(widths[i])
        for i, column in enumerate(columns)
    )

    print(header)
    print("-" * len(header))

    # 데이터 출력
    for row in rows:
        values = []

        for i, value in enumerate(row):
            text = "NULL" if value is None else str(value)

            if len(text) > widths[i]:
                text = text[:widths[i] - 3] + "..."

            values.append(text.ljust(widths[i]))

        print(" | ".join(values))

    print("=" * 100)


# ============================================================
# 데이터베이스 전체 조회
# ============================================================
def read_all_tables():
    """데이터베이스에 존재하는 모든 테이블의 데이터를 조회합니다."""

    conn = None

    try:
        # 데이터베이스 연결
        conn = psycopg.connect(**DB_CONFIG)

        with conn.cursor() as cur:

            print("\n" + "=" * 100)
            print(f"🗄️ [데이터베이스 전체 테이블 조회]")
            print(f"대상 DB: {DB_CONFIG['dbname']} ({DB_CONFIG['host']})")
            print("=" * 100)

            # 전체 테이블 목록 조회
            tables = get_all_tables(cur)

            print(f"\n총 {len(tables)}개의 테이블이 확인되었습니다.")

            if not tables:
                print("조회할 테이블이 없습니다.")
                return

            # 각 테이블 데이터 출력
            for table_name in tables:
                print_table_data(cur, table_name)

            print("\n" + "=" * 100)
            print("✅ 모든 테이블 조회가 완료되었습니다.")
            print("=" * 100)

    except Exception as e:
        print(f"❌ [에러] 데이터베이스 조회 중 오류가 발생했습니다: {e}")

    finally:
        if conn:
            conn.close()


# ============================================================
# 실행
# ============================================================
if __name__ == "__main__":
    read_all_tables()
