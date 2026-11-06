import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv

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

# 1. 사용자가 만든 일반 테이블 목록 조회 쿼리
QUERY_TABLES = """
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public' 
  AND table_type = 'BASE TABLE'
ORDER BY table_name;
"""

# 2. 특정 테이블의 컬럼 구조 상세 조회 쿼리
QUERY_COLUMNS = """
SELECT 
    column_name,
    data_type,
    character_maximum_length,
    numeric_precision,
    numeric_scale,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_schema = 'public' 
  AND table_name = %s
ORDER BY ordinal_position;
"""


def check_schema():
    print("=" * 60)
    print(f"[DB 테이블 정보 조회] 대상 DB: {DB_CONFIG['dbname']} ({DB_CONFIG['host']})")
    print("=" * 60)

    try:
        with psycopg.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cur:
                # 1. 테이블 목록 가져오기
                cur.execute(QUERY_TABLES)
                tables = cur.fetchall()

                if not tables:
                    print("생성된 테이블이 존재하지 않습니다.")
                    return

                print(f"총 {len(tables)}개의 테이블이 확인되었습니다.\n")

                # 2. 각 테이블의 컬럼 상세 정보 출력
                for (tbl_name,) in tables:
                    print(f"📌 [테이블명: {tbl_name}]")
                    cur.execute(QUERY_COLUMNS, (tbl_name,))
                    columns = cur.fetchall()

                    # 헤더 출력
                    print(f"  {'컬럼명':<25} | {'데이터 타입':<15} | {'NULL 허용':<10} | {'기본값'}")
                    print("  " + "-" * 70)

                    for col in columns:
                        name, dtype, char_len, num_prec, num_scale, nullable, default = col

                        # 타입 포맷 정리 (예: varchar(100), numeric(12,2))
                        if char_len:
                            type_display = f"{dtype}({char_len})"
                        elif num_prec and num_scale:
                            type_display = f"{dtype}({num_prec},{num_scale})"
                        else:
                            type_display = dtype

                        nullable_display = "YES" if nullable == "YES" else "NOT NULL"
                        default_display = default if default else "-"

                        print(f"  {name:<25} | {type_display:<15} | {nullable_display:<10} | {default_display}")
                    print()

        print("=" * 60)
        print("조회가 완료되었습니다.")

    except psycopg.Error as e:
        print(f"[조회 실패]:\n{e}")


if __name__ == "__main__":
    check_schema()