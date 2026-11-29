import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


# 프로젝트 루트의 .env 파일 로드
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


# Docker Compose에서 PostgreSQL 포트를 호스트로 공개한 설정에 맞춰 작성
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME") or os.getenv("DB_DATABASE") or os.getenv("DB_DBNAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "connect_timeout": 5,
}


# 현재 프로젝트에서 사용하는 테이블
TABLES = [
    "order_items",
    "order_logs",
    "orders",
    "purchase_order_items",
    "purchase_order_logs",
    "purchase_orders",
    "recipes",
    "menus",
    "ingredients",
    "customers",
    "employees",
]


def validate_db_config():
    """필수 DB 접속 정보가 설정되어 있는지 확인한다."""
    required = ["dbname", "user", "password"]
    missing = [key for key in required if not DB_CONFIG.get(key)]

    if missing:
        raise ValueError(
            "DB 접속 정보가 부족합니다: "
            + ", ".join(missing)
            + "\n.env 파일의 DB_NAME(또는 DB_DATABASE/DB_DBNAME), "
              "DB_USER, DB_PASSWORD 설정을 확인하세요."
        )


def delete_all_data():
    """지정된 테이블의 모든 데이터를 삭제하고 ID 시퀀스를 초기화한다."""
    validate_db_config()

    table_sql = ",\n    ".join(f'"{table}"' for table in TABLES)

    truncate_sql = f"""
        TRUNCATE TABLE
            {table_sql}
        RESTART IDENTITY CASCADE;
    """

    print("=" * 60)
    print("PostgreSQL 데이터 전체 삭제")
    print("=" * 60)
    print(f"접속 대상: {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}")
    print("\n삭제 대상 테이블:")
    for table in TABLES:
        print(f" - {table}")

    print("\n주의: 위 테이블의 모든 데이터가 삭제됩니다.")
    print("테이블 구조와 ENUM 타입은 삭제되지 않습니다.")
    confirmation = input('\n계속하려면 DELETE ALL 을 입력하세요: ').strip()

    if confirmation != "DELETE ALL":
        print("\n❎ 삭제를 취소했습니다.")
        return

    try:
        # with 블록을 정상적으로 빠져나오면 자동 COMMIT,
        # 예외가 발생하면 자동 ROLLBACK 된다.
        with psycopg.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cur:
                cur.execute(truncate_sql)

        print("\n✅ 모든 테이블의 데이터 삭제가 완료되었습니다.")
        print("✅ ID 자동 증가 값도 초기화되었습니다.")

    except psycopg.Error as e:
        print(f"\n❌ PostgreSQL 작업 중 오류가 발생했습니다: {e}")
        print("DB 컨테이너 실행 여부와 .env 접속 정보를 확인하세요.")


if __name__ == "__main__":
    delete_all_data()
