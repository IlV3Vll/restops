import os
from pathlib import Path
import time
import psycopg
from dotenv import load_dotenv

# 1. 프로젝트 루트 경로 및 파일 경로 설정
# scripts/0_init_db.py 기준: .parent는 scripts/, .parent.parent는 프로젝트 루트
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"
SCHEMA_FILE = BASE_DIR / "res" / "v2_init.sql"

# .env 파일 명시적 로드
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
    print(f"[DEBUG] .env 로드 성공: {ENV_FILE}")
else:
    print(f"[WARN] .env 파일을 찾을 수 없어 시스템 환경변수를 참조합니다: {ENV_FILE}")

# 2. PostgreSQL 접속 정보 설정
# localhost 연결 지연(IPv6 타임아웃)을 방지하기 위해 기본 호스트는 127.0.0.1 권장
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
}


def execute_schema(sql_file_path: Path = SCHEMA_FILE) -> None:
    """SQL 파일을 읽어 PostgreSQL 데이터베이스에 테이블 스키마를 적재합니다."""
    print("=" * 60)
    print("[DEBUG] 스키마 적재 작업 시작")

    # SQL 파일 존재 여부 확인
    if not sql_file_path.exists():
        raise FileNotFoundError(f"[오류] SQL 파일을 찾을 수 없습니다: {sql_file_path}")

    # SQL 파일 로드
    file_read_start = time.perf_counter()
    sql_query = sql_file_path.read_text(encoding="utf-8")
    print(f"[DEBUG] SQL 파일 로드 완료 ({time.perf_counter() - file_read_start:.4f}초 소요): {sql_file_path}")

    # DB 접속 정보 디버깅 출력 (보안을 위해 비밀번호는 마스킹)
    masked_config = {k: ("***" if k == "password" and v else v) for k, v in DB_CONFIG.items()}
    print(f"[DEBUG] DB 연결 시도 대상: {masked_config}")

    try:
        # DB 연결 단계 시간 측정
        conn_start = time.perf_counter()
        with psycopg.connect(**DB_CONFIG) as conn:
            conn_elapsed = time.perf_counter() - conn_start
            print(f"[DEBUG] 1단계: DB 연결 성공 (소요 시간: {conn_elapsed:.2f}초)")

            # SQL 쿼리 실행 단계 시간 측정
            query_start = time.perf_counter()
            with conn.cursor() as cur:
                cur.execute(sql_query)
            query_elapsed = time.perf_counter() - query_start
            print(f"[DEBUG] 2단계: 쿼리 실행 및 커밋 완료 (소요 시간: {query_elapsed:.2f}초)")

        total_elapsed = time.perf_counter() - conn_start
        print(f"[성공] '{sql_file_path.name}' 스키마가 정상 적재되었습니다. (총 작업 시간: {total_elapsed:.2f}초)")
        print("=" * 60)

    except psycopg.OperationalError as e:
        print(f"\n[오류] DB 연결 실패 (호스트, 포트, 인증 정보 또는 방화벽 확인 필요):\n{e}")
        raise
    except psycopg.Error as e:
        print(f"\n[오류] SQL 쿼리 실행 중 문법/트랜잭션 오류 발생:\n{e}")
        raise


if __name__ == "__main__":
    execute_schema()