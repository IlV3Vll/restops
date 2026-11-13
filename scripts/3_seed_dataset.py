import os
import random
from datetime import datetime, timedelta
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

# ============================================================
# 시드 데이터 정의
# 설계: 메뉴 간 겹치는 재료 2가지 (A=올리브오일, B=마늘) → 2^2 = 4가지 패턴
#   (A+B) / (A만) / (B만) / (없음) 을 메뉴 2개씩 배정
# ============================================================
SHARED_A = "올리브오일"
SHARED_B = "마늘"

# (이름, 재고, 단위)
INGREDIENTS = [
    (SHARED_A, 5000, "ml"),
    (SHARED_B, 3000, "g"),
    ("소고기", 4000, "g"),
    ("감자", 6000, "g"),
    ("스파게티면", 5000, "g"),
    ("쌀", 8000, "g"),
    ("양상추", 2000, "g"),
    ("닭가슴살", 3000, "g"),
    ("식빵", 200, "ea"),
    ("커피원두", 4000, "g"),
    ("탄산시럽", 3000, "ml"),
]

# (이름, 가격, 카테고리)
MENUS = [
    ("스테이크", 28000, "메인"),    # A+B
    ("갈릭파스타", 16000, "메인"),  # A+B
    ("감자튀김", 5000, "사이드"),   # A
    ("시저샐러드", 9000, "사이드"), # A
    ("갈릭라이스", 4000, "사이드"), # B
    ("마늘빵", 4500, "사이드"),     # B
    ("아메리카노", 4000, "음료"),   # 없음
    ("콜라", 2500, "음료"),         # 없음
]

# (메뉴명, 재료명, 필요수량)
RECIPES = [
    # 패턴 1: A + B
    ("스테이크", "소고기", 250), ("스테이크", SHARED_A, 20), ("스테이크", SHARED_B, 15),
    ("갈릭파스타", "스파게티면", 150), ("갈릭파스타", SHARED_A, 30), ("갈릭파스타", SHARED_B, 20),
    # 패턴 2: A만
    ("감자튀김", "감자", 200), ("감자튀김", SHARED_A, 40),
    ("시저샐러드", "양상추", 120), ("시저샐러드", "닭가슴살", 100), ("시저샐러드", SHARED_A, 15),
    # 패턴 3: B만
    ("갈릭라이스", "쌀", 200), ("갈릭라이스", SHARED_B, 25),
    ("마늘빵", "식빵", 2), ("마늘빵", SHARED_B, 20),
    # 패턴 4: 겹치는 재료 없음
    ("아메리카노", "커피원두", 18),
    ("콜라", "탄산시럽", 40),
]

# (이름, 전화번호, 주소)
CUSTOMERS = [
    ("김민수", "010-1111-0001", "충남 공주시 중학동 1"),
    ("이서연", "010-1111-0002", "충남 공주시 신관동 2"),
    ("박지훈", "010-1111-0003", "충남 공주시 금학동 3"),
    ("최유진", "010-1111-0004", "충남 공주시 웅진동 4"),
    ("정하늘", "010-1111-0005", "충남 공주시 옥룡동 5"),
]

# (이름, 직무, 급여)
EMPLOYEES = [
    ("한지민", "매니저", 3500000),
    ("오세훈", "셰프", 3200000),
    ("윤아름", "홀서빙", 2400000),
    ("강동원", "구매담당", 2800000),
]

ORDER_COUNT = 30           # 생성할 주문 수
PURCHASE_ORDER_COUNT = 10  # 생성할 발주 수
RANDOM_SEED = 42           # 재현 가능한 랜덤 데이터를 위한 시드
STATUS = "PAID"            # order_status ENUM 값 (확실한 값만 사용)


# ============================================================
# 마스터 데이터 (이미 있으면 건너뜀)
# ============================================================
def seed_ingredients(cur) -> int:
    inserted = 0
    for name, stock, unit in INGREDIENTS:
        cur.execute("SELECT 1 FROM ingredients WHERE name = %s", (name,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO ingredients (name, stock_quantity, unit) VALUES (%s, %s, %s)",
            (name, stock, unit),
        )
        inserted += 1
    return inserted


def seed_menus(cur) -> int:
    inserted = 0
    for name, price, category in MENUS:
        cur.execute("SELECT 1 FROM menus WHERE name = %s", (name,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO menus (name, price, category) VALUES (%s, %s, %s)",
            (name, price, category),
        )
        inserted += 1
    return inserted


def seed_recipes(cur) -> int:
    cur.execute("SELECT name, menu_id FROM menus")
    menu_ids = dict(cur.fetchall())
    cur.execute("SELECT name, ingredient_id FROM ingredients")
    ingredient_ids = dict(cur.fetchall())

    inserted = 0
    for menu_name, ing_name, qty in RECIPES:
        menu_id = menu_ids[menu_name]
        ing_id = ingredient_ids[ing_name]
        cur.execute(
            "SELECT 1 FROM recipes WHERE menu_id = %s AND ingredient_id = %s",
            (menu_id, ing_id),
        )
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO recipes (menu_id, ingredient_id, required_quantity) VALUES (%s, %s, %s)",
            (menu_id, ing_id, qty),
        )
        inserted += 1
    return inserted


def seed_customers(cur) -> int:
    inserted = 0
    for name, phone, address in CUSTOMERS:
        cur.execute("SELECT 1 FROM customers WHERE phone_number = %s", (phone,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO customers (name, phone_number, address) VALUES (%s, %s, %s)",
            (name, phone, address),
        )
        inserted += 1
    return inserted


def seed_employees(cur) -> int:
    inserted = 0
    for name, role, salary in EMPLOYEES:
        cur.execute("SELECT 1 FROM employees WHERE name = %s", (name,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO employees (name, role, salary) VALUES (%s, %s, %s)",
            (name, role, salary),
        )
        inserted += 1
    return inserted


# ============================================================
# 거래 데이터 (실행할 때마다 추가됨)
# ============================================================
def seed_orders(cur, count: int) -> int:
    cur.execute("SELECT menu_id, price FROM menus")
    menus = cur.fetchall()
    cur.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cur.fetchall()]

    now = datetime.now()
    for _ in range(count):
        customer_id = random.choice(customer_ids)
        ordered_at = now - timedelta(days=random.uniform(0, 30))
        picked = random.sample(menus, random.randint(1, min(3, len(menus))))

        items = [(menu_id, random.randint(1, 3), price) for menu_id, price in picked]
        total = sum(qty * price for _, qty, price in items)

        cur.execute(
            """
            INSERT INTO orders (customer_id, status, total_amount, ordered_at)
            VALUES (%s, %s, %s, %s)
            RETURNING order_id
            """,
            (customer_id, STATUS, total, ordered_at),
        )
        order_id = cur.fetchone()[0]

        cur.executemany(
            """
            INSERT INTO order_items (order_id, menu_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s)
            """,
            [(order_id, menu_id, qty, price) for menu_id, qty, price in items],
        )
        cur.execute(
            """
            INSERT INTO order_logs (order_id, customer_id, status, total_amount, logged_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (order_id, customer_id, STATUS, total, ordered_at),
        )
    return count


def seed_purchase_orders(cur, count: int) -> int:
    cur.execute("SELECT employee_id FROM employees WHERE role = '구매담당'")
    employee_ids = [row[0] for row in cur.fetchall()]
    if not employee_ids:
        cur.execute("SELECT employee_id FROM employees")
        employee_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT ingredient_id FROM ingredients")
    ingredient_ids = [row[0] for row in cur.fetchall()]

    now = datetime.now()
    for _ in range(count):
        employee_id = random.choice(employee_ids)
        processed_at = now - timedelta(days=random.uniform(0, 30))
        picked = random.sample(ingredient_ids, random.randint(2, min(4, len(ingredient_ids))))

        items = [
            (ing_id, 10 * random.randint(1, 10), 5 * random.randint(1, 20))
            for ing_id in picked
        ]
        total = sum(qty * price for _, qty, price in items)

        cur.execute(
            """
            INSERT INTO purchase_orders (employee_id, status, total_amount, processed_at)
            VALUES (%s, %s, %s, %s)
            RETURNING purchase_order_id
            """,
            (employee_id, STATUS, total, processed_at),
        )
        po_id = cur.fetchone()[0]

        cur.executemany(
            """
            INSERT INTO purchase_order_items (purchase_order_id, ingredient_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s)
            """,
            [(po_id, ing_id, qty, price) for ing_id, qty, price in items],
        )
        cur.execute(
            """
            INSERT INTO purchase_order_logs (purchase_order_id, employee_id, status, total_amount, logged_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (po_id, employee_id, STATUS, total, processed_at),
        )
    return count


# ============================================================
# 검증: 메뉴별 공통 재료 패턴 (2^2 = 4가지)
# ============================================================
def verify_patterns(cur) -> None:
    cur.execute(
        """
        SELECT m.name,
               COALESCE(BOOL_OR(i.name = %s), FALSE) AS has_a,
               COALESCE(BOOL_OR(i.name = %s), FALSE) AS has_b
        FROM menus m
        LEFT JOIN recipes r     ON r.menu_id = m.menu_id
        LEFT JOIN ingredients i ON i.ingredient_id = r.ingredient_id
        GROUP BY m.menu_id, m.name
        ORDER BY has_a DESC, has_b DESC, m.menu_id
        """,
        (SHARED_A, SHARED_B),
    )
    rows = cur.fetchall()

    print(f"\n[검증] 메뉴별 공통 재료 패턴 (A={SHARED_A}, B={SHARED_B})")
    print(f"  {'메뉴':<12} | {'A':<3} | {'B':<3}")
    print("  " + "-" * 28)
    patterns = set()
    for name, has_a, has_b in rows:
        patterns.add((has_a, has_b))
        print(f"  {name:<12} | {'O' if has_a else '-':<3} | {'O' if has_b else '-':<3}")

    print(f"\n  → 확인된 패턴 수: {len(patterns)} / 4 (2^2)")


def print_counts(cur) -> None:
    tables = [
        "ingredients", "menus", "recipes", "customers", "employees",
        "orders", "order_items", "order_logs",
        "purchase_orders", "purchase_order_items", "purchase_order_logs",
    ]
    print("\n[테이블별 행 수]")
    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table}")  # 테이블명은 위 고정 목록만 사용
        print(f"  {table:<22} {cur.fetchone()[0]:>6}")


# ============================================================
# 실행
# ============================================================
def seed_dataset() -> None:
    print("=" * 60)
    print(f"[데이터셋 구축] 대상 DB: {DB_CONFIG['dbname']} ({DB_CONFIG['host']})")
    print("=" * 60)

    random.seed(RANDOM_SEED)
    conn = None
    try:
        conn = psycopg.connect(**DB_CONFIG)

        with conn.cursor() as cur:
            # 거래 데이터가 이미 있으면 중복 생성 여부를 확인
            cur.execute("SELECT COUNT(*) FROM orders")
            existing_orders = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM purchase_orders")
            existing_pos = cur.fetchone()[0]

            add_transactions = True
            if existing_orders or existing_pos:
                answer = input(
                    f"이미 주문 {existing_orders}건 / 발주 {existing_pos}건이 있습니다. "
                    f"주문 {ORDER_COUNT}건, 발주 {PURCHASE_ORDER_COUNT}건을 더 추가할까요? (y/N): "
                ).strip().lower()
                add_transactions = answer == "y"

            print(f"✅ 재료 {seed_ingredients(cur)}건 추가")
            print(f"✅ 메뉴 {seed_menus(cur)}건 추가")
            print(f"✅ 레시피 {seed_recipes(cur)}건 추가")
            print(f"✅ 고객 {seed_customers(cur)}건 추가")
            print(f"✅ 직원 {seed_employees(cur)}건 추가")

            if add_transactions:
                print(f"✅ 주문 {seed_orders(cur, ORDER_COUNT)}건 추가 (order_items, order_logs 포함)")
                print(f"✅ 발주 {seed_purchase_orders(cur, PURCHASE_ORDER_COUNT)}건 추가 (items, logs 포함)")
            else:
                print("⏭️  주문/발주 데이터 추가를 건너뜁니다.")

            verify_patterns(cur)
            print_counts(cur)

        conn.commit()
        print("\n" + "=" * 60)
        print("데이터셋 구축이 완료되었습니다.")

    except Exception as e:
        print(f"❌ [에러] 데이터셋 구축 중 오류가 발생했습니다: {e}")
        if conn:
            conn.rollback()

    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    seed_dataset()