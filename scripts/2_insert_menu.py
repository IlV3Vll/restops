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

#try
#conn #use database
    #sql
#catch
#finally


def add_menu(name: str, price: float, category: str = None):
    """menus 테이블에 새로운 메뉴를 추가합니다."""
    conn = None
    try:
        # 데이터베이스 연결
        conn = psycopg.connect(**DB_CONFIG)
        
        with conn.cursor() as cur:
            # SQL 쿼리 작성 (SQL Injection 방지를 위한 %s 플레이스홀더 사용)
            sql = """
                INSERT INTO menus (name, price, category)
                VALUES (%s, %s, %s)
            """
            cur.execute(sql, (name, price, category))
            
        # 트랜잭션 커밋 (데이터베이스에 영구 반영)
        conn.commit()
        print(f"✅ [성공] 메뉴가 추가되었습니다 -> 카테고리: {category or '기본'}, 메뉴명: {name}, 가격: {price:,.0f}원")
        
    except Exception as e:
        print(f"❌ [에러] 메뉴 추가 중 오류가 발생했습니다: {e}")
        if conn:
            conn.rollback() # 오류 발생 시 롤백

            
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("[레스토랑 메뉴 등록 프로그램]")
    print("=" * 60)
    
    # 사용자로부터 입력받기
    name = input("추가할 메뉴 이름: ").strip()
    try:
        price = float(input("메뉴 가격 (원): ").strip())
    except ValueError:
        print("❌ 가격은 숫자만 입력해야 합니다.")
        exit(1)
        
    category = input("카테고리 (예: 메인, 사이드, 음료 / 입력하지 않으려면 엔터): ").strip()
    if not category:
        category = None

    # 함수 실행
    add_menu(name, price, category)