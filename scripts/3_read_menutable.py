import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv

# 프로젝트 루트 경로 설정 및 .env 파일 로드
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

def read_menus():
    """menus 테이블의 전체 데이터를 조회하여 출력합니다."""
    conn = None
    try:
        # 데이터베이스 연결
        conn = psycopg.connect(**DB_CONFIG)
        
        with conn.cursor() as cur:
            # 메뉴 목록을 menu_id 기준 오름차순으로 조회
            sql = """
                SELECT menu_id, name, price, category
                FROM menus
                ORDER BY menu_id ASC;
            """
            cur.execute(sql)
            menus = cur.fetchall()
            
            print("=" * 65)
            print(f"📋 [메뉴 테이블 조회 결과] 총 {len(menus)}개의 메뉴가 등록되어 있습니다.")
            print("=" * 65)
            print(f"{'ID':<6} | {'메뉴 이름':<20} | {'가격 (원)':<12} | {'카테고리'}")
            print("-" * 65)
            
            if not menus:
                print("등록된 메뉴가 없습니다.")
            else:
                for menu_id, name, price, category in menus:
                    cat_display = category if category else "-"
                    print(f"{menu_id:<6} | {name:<20} | {float(price):<12,.0f} | {cat_display}")
            print("=" * 65)
            
    except Exception as e:
        print(f"❌ [에러] 메뉴 조회 중 오류가 발생했습니다: {e}")
        
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    read_menus()