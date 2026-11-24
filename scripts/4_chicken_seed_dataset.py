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

# (이름, 카테고리, 재고, 단위)
INGREDIENTS = [
    ("닭고기", "육가공류", 20000, "g"),
    ("튀김가루", "가공식품", 10000, "g"),
    ("식용유", "유지류", 15000, "ml"),
    ("마늘", "농산물", 3000, "g"),
    ("고춧가루", "조미료", 3000, "g"),
    ("간장", "조미료", 5000, "ml"),
    ("물엿", "조미료", 5000, "ml"),
    ("고추장", "조미료", 3000, "g"),
    ("감자", "농산물", 10000, "g"),
    ("모짜렐라치즈", "유제품", 3000, "g"),
    ("빵가루", "가공식품", 3000, "g"),
    ("콜라(250ml)", "음료", 10000, "개"),
    ("콜라(500ml)", "음료", 10000, "개"),
    ("콜라(1.5L)", "음료", 10000, "개"),
    ("사이다(250ml)", "음료", 10000, "개"),
    ("사이다(500ml)", "음료", 10000, "개"),
    ("사이다(1.5L)", "음료", 10000, "개"),
]

# (이름, 가격, 카테고리)
MENUS = [
    ("후라이드치킨", 18000, "메인"),      
    ("양념치킨", 20000, "메인"),         
    ("간장치킨", 20000, "메인"),          
    ("마늘간장치킨", 21000, "메인"),     
    ("치즈볼", 5000, "사이드"),          
    ("감자튀김", 4000, "사이드"),         
    ("콜라(250ml)", 1000, "음료"),
    ("콜라(500ml)", 2000, "음료"),
    ("콜라(1.5L)", 3000, "음료"),
    ("사이다(250ml)", 1000, "음료"),
    ("사이다(500ml)", 2000, "음료"),
    ("사이다(1.5L)", 3000, "음료"),
]

# (메뉴명, 재료명, 필요수량)
RECIPES = [
    # 후라이드치킨: A만(마늘)
    ("후라이드치킨", "닭고기", 1000),
    ("후라이드치킨", "튀김가루", 200),
    ("후라이드치킨", "식용유", 300),
    ("후라이드치킨", "마늘", 10),

    # 양념치킨: A+B(마늘 + 고춧가루)
    ("양념치킨", "닭고기", 1000),
    ("양념치킨", "튀김가루", 200),
    ("양념치킨", "식용유", 300),
    ("양념치킨", "마늘", 10),
    ("양념치킨", "고춧가루", 20),
    ("양념치킨", "고추장", 80),
    ("양념치킨", "물엿", 50),

    # 간장치킨: B만(고춧가루)
    ("간장치킨", "닭고기", 1000),
    ("간장치킨", "튀김가루", 200),
    ("간장치킨", "식용유", 300),
    ("간장치킨", "고춧가루", 5),
    ("간장치킨", "간장", 80),

    # 마늘간장치킨: A+B
    ("마늘간장치킨", "닭고기", 1000),
    ("마늘간장치킨", "튀김가루", 200),
    ("마늘간장치킨", "식용유", 300),
    ("마늘간장치킨", "마늘", 30),
    ("마늘간장치킨", "고춧가루", 5),
    ("마늘간장치킨", "간장", 80),

    # 사이드
    ("치즈볼", "모짜렐라치즈", 120),
    ("치즈볼", "빵가루", 50),
    ("치즈볼", "식용유", 100),
    ("감자튀김", "감자", 200),
    ("감자튀김", "식용유", 100),

    # 음료
    ("콜라(250ml)", "콜라(250ml)", 500),
    ("콜라(500ml)", "콜라(500ml)",500),
    ("콜라(1.5L)", "콜라(1.5L)", 500),
    ("사이다(250ml)", "사이다(250ml)", 500),
    ("사이다(500ml)", "사이다(500ml)", 500),
    ("사이다(1.5L)", "사이다(1.5L)", 500),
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
    ("오세훈", "주방장", 3200000),
    ("윤아름", "배달담당", 2400000),
    ("강동원", "구매담당", 2800000),
]

ORDER_COUNT = 30
PURCHASE_ORDER_COUNT = 10
RANDOM_SEED = 42

ORDER_TYPES = ("HALL", "DELIVERY")

HALL_STATUSES = ("PAID",)

DELIVERY_STATUSES = (
    "PAID",
    "IN_DELIVERY",
    "COMPLETED",
)


# ============================================================
# 마스터 데이터 (이미 있으면 건너뜀)
# ============================================================
def seed_ingredients(cur) -> int:
    inserted = 0

    for name, category, stock, unit in INGREDIENTS:
        cur.execute(
            "SELECT 1 FROM ingredients WHERE name = %s",
            (name,)
        )

        if cur.fetchone():
            continue

        cur.execute(
            """
            INSERT INTO ingredients (
                name,
                category,
                stock_quantity,
                unit
            )
            VALUES (%s, %s, %s, %s)
            """,
            (name, category, stock, unit)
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
            """
            INSERT INTO menus (name, price, category)
            VALUES (%s, %s, %s)
            """,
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
        if menu_name not in menu_ids:
            raise ValueError(f"메뉴를 찾을 수 없습니다: {menu_name}")
        if ing_name not in ingredient_ids:
            raise ValueError(f"재료를 찾을 수 없습니다: {ing_name}")

        menu_id = menu_ids[menu_name]
        ing_id = ingredient_ids[ing_name]
        cur.execute(
            """
            SELECT 1 FROM recipes
            WHERE menu_id = %s AND ingredient_id = %s
            """,
            (menu_id, ing_id),
        )
        if cur.fetchone():
            continue
        cur.execute(
            """
            INSERT INTO recipes (menu_id, ingredient_id, required_quantity)
            VALUES (%s, %s, %s)
            """,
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
            """
            INSERT INTO customers (name, phone_number, address)
            VALUES (%s, %s, %s)
            """,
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
            """
            INSERT INTO employees (name, role, salary)
            VALUES (%s, %s, %s)
            """,
            (name, role, salary),
        )
        inserted += 1
    return inserted


# ============================================================
# 주문 및 발주 상태 이력 생성 함수
# ============================================================
def build_order_status_history(
    ordered_at: datetime,
    now: datetime,
    order_type: str,
):
    paid_at = min(ordered_at, now)

    history = [("PAID", paid_at)]

    # 홀 주문은 PAID 상태만 저장
    if order_type == "HALL":
        return history

    elapsed = now - paid_at

    # 결제 후 20분 미만
    if elapsed < timedelta(minutes=20):
        return history

    # 결제 후 20분: 배달 시작
    shipping_at = paid_at + timedelta(minutes=20)
    history.append(("IN_DELIVERY", shipping_at))

    # 결제 후 60분 미만
    if elapsed < timedelta(minutes=60):
        return history

    # 결제 후 60분: 배달 완료
    completed_at = shipping_at + timedelta(minutes=40)
    history.append(("COMPLETED", completed_at))

    return history

#발주
def build_purchase_status_history(
    base_at: datetime,
    now: datetime,
):
    paid_at = min(base_at, now)
    elapsed = now - paid_at

    history = [("PAID", paid_at)]

    if elapsed < timedelta(minutes=20):
        return history

    shipping_at = paid_at + timedelta(minutes=20)

    if elapsed < timedelta(minutes=60):
        choices = ["PAID", "IN_DELIVERY"]
        weights = [3, 7]

        if elapsed >= timedelta(minutes=6):
            choices.append("REFUNDED")
            weights.append(1)

        final_status = random.choices(
            choices, weights=weights, k=1
        )[0]
    else:
        final_status = random.choices(
            ["COMPLETED", "REFUNDED", "IN_DELIVERY", "PAID"],
            weights=[75, 10, 10, 5],
            k=1,
        )[0]

    if final_status == "PAID":
        return history

    history.append(("IN_DELIVERY", shipping_at))

    if final_status == "IN_DELIVERY":
        return history

    completed_at = shipping_at + timedelta(minutes=40)

    if final_status == "COMPLETED":
        history.append(("COMPLETED", completed_at))
        return history

    refund_stages = ["after_paid"]

    if elapsed >= timedelta(minutes=26):
        refund_stages.append("after_shipping")

    if elapsed >= timedelta(minutes=66):
        refund_stages.append("after_completed")

    refund_stage = random.choice(refund_stages)

    if refund_stage == "after_paid":
        history = [("PAID", paid_at)]
        latest_event_at = paid_at

    elif refund_stage == "after_shipping":
        latest_event_at = shipping_at

    else:
        history.append(("COMPLETED", completed_at))
        latest_event_at = completed_at

    max_refund_minutes = int(
        (now - latest_event_at).total_seconds() // 60
    )

    refund_minutes = random.randint(
        1, max(1, max_refund_minutes)
    )

    refund_at = latest_event_at + timedelta(
        minutes=refund_minutes
    )

    history.append(("REFUNDED", refund_at))

    return history

# ============================================================
# 거래 데이터 생성
# ============================================================
def seed_orders(cur, count: int) -> int:
    menu_names = [name for name, _, _ in MENUS]

    cur.execute(
        """
        SELECT menu_id, price
        FROM menus
        WHERE name = ANY(%s)
        """,
        (menu_names,),
    )
    menus = cur.fetchall()

    cur.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cur.fetchall()]

    if not menus:
        raise ValueError("주문에 사용할 메뉴가 없습니다.")

    if not customer_ids:
        raise ValueError("주문에 사용할 고객이 없습니다.")

    now = datetime.now()

    for _ in range(count):
        customer_id = random.choice(customer_ids)

        ordered_at = now - timedelta(
            days=random.uniform(0, 30)
        )

        # 홀 또는 배달 주문 선택
        order_type = random.choice(ORDER_TYPES)

        picked = random.sample(
            menus,
            random.randint(1, min(3, len(menus))),
        )

        items = [
            (menu_id, random.randint(1, 3), price)
            for menu_id, price in picked
        ]

        total = sum(
            qty * price
            for _, qty, price in items
        )

        # 주문 유형에 맞는 상태 이력 생성
        status_history = build_order_status_history(
            ordered_at,
            now,
            order_type,
        )

        current_status = status_history[-1][0]

        cur.execute(
            """
            INSERT INTO orders (
                customer_id,
                order_type,
                status,
                total_amount,
                ordered_at
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING order_id
            """,
            (
                customer_id,
                order_type,
                current_status,
                total,
                ordered_at,
            ),
        )

        order_id = cur.fetchone()[0]

        # 주문 상세
        cur.executemany(
            """
            INSERT INTO order_items (
                order_id,
                menu_id,
                quantity,
                unit_price
            )
            VALUES (%s, %s, %s, %s)
            """,
            [
                (order_id, menu_id, qty, price)
                for menu_id, qty, price in items
            ],
        )

        # 주문 상태 이력
        cur.executemany(
            """
            INSERT INTO order_logs (
                order_id,
                customer_id,
                status,
                total_amount,
                logged_at
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (
                    order_id,
                    customer_id,
                    status,
                    total,
                    logged_at,
                )
                for status, logged_at in status_history
            ],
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

    if not employee_ids:
        raise ValueError("발주를 처리할 직원이 없습니다.")
    if len(ingredient_ids) < 2:
        raise ValueError("발주에 사용할 재료가 부족합니다.")

    now = datetime.now()
    for _ in range(count):
        employee_id = random.choice(employee_ids)
        processed_at = now - timedelta(days=random.uniform(0, 30))
        picked = random.sample(
            ingredient_ids,
            random.randint(2, min(4, len(ingredient_ids))),
        )

        items = [
            (ing_id, 10 * random.randint(1, 10), 5 * random.randint(1, 20))
            for ing_id in picked
        ]
        total = sum(qty * price for _, qty, price in items)

        # 발주도 주문과 동일한 상태 이력 로직 적용
        status_history = build_purchase_status_history(
            processed_at,
            now,
        )
        current_status = status_history[-1][0]

        cur.execute(
            """
            INSERT INTO purchase_orders
                (employee_id, status, total_amount, processed_at)
            VALUES (%s, %s, %s, %s)
            RETURNING purchase_order_id
            """,
            (employee_id, current_status, total, processed_at),
        )
        po_id = cur.fetchone()[0]

        cur.executemany(
            """
            INSERT INTO purchase_order_items
                (purchase_order_id, ingredient_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s)
            """,
            [(po_id, ing_id, qty, price) for ing_id, qty, price in items],
        )

        cur.executemany(
            """
            INSERT INTO purchase_order_logs
                (purchase_order_id, employee_id, status, total_amount, logged_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (po_id, employee_id, status, total, logged_at)
                for status, logged_at in status_history
            ],
        )

    return count

def print_order_status_counts(cur) -> None:
    cur.execute(
        """
        SELECT order_type, status, COUNT(*)
        FROM orders
        GROUP BY order_type, status
        ORDER BY order_type, status
        """
    )

    print("\n[주문 유형 및 상태별 건수]")

    for order_type, status, count in cur.fetchall():
        print(
            f"  {order_type:<12} "
            f"{status:<15} {count:>6}건"
        )

    cur.execute(
        """
        SELECT status, COUNT(*)
        FROM purchase_orders
        GROUP BY status
        ORDER BY status
        """
    )

    print("\n[발주 현재 상태별 건수]")

    for status, count in cur.fetchall():
        print(f"  {status:<12} {count:>6}건")


def print_counts(cur) -> None:
    tables = [
        "ingredients", "menus", "recipes", "customers", "employees",
        "orders", "order_items", "order_logs",
        "purchase_orders", "purchase_order_items", "purchase_order_logs",
    ]

    print("\n[테이블별 행 수]")
    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"  {table:<22} {cur.fetchone()[0]:>6}")


# ============================================================
# 실행
# ============================================================
def seed_dataset() -> None:
    print("=" * 60)
    print(f"[치킨집 데이터셋 구축] 대상 DB: {DB_CONFIG['dbname']} ({DB_CONFIG['host']})")
    print("=" * 60)

    random.seed(RANDOM_SEED)
    conn = None

    try:
        conn = psycopg.connect(**DB_CONFIG)

        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM orders")
            existing_orders = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM purchase_orders")
            existing_pos = cur.fetchone()[0]

            add_transactions = True
            if existing_orders or existing_pos:
                answer = input(
                    f"이미 주문 {existing_orders}건 / 발주 {existing_pos}건이 있습니다. "
                    f"주문 {ORDER_COUNT}건, 발주 {PURCHASE_ORDER_COUNT}건을 "
                    "더 추가할까요? (y/N): "
                ).strip().lower()
                add_transactions = answer == "y"

            print(f"재료 {seed_ingredients(cur)}건 추가")
            print(f"메뉴 {seed_menus(cur)}건 추가")
            print(f"레시피 {seed_recipes(cur)}건 추가")
            print(f"고객 {seed_customers(cur)}건 추가")
            print(f"직원 {seed_employees(cur)}건 추가")

            if add_transactions:
                print(
                    f"주문 {seed_orders(cur, ORDER_COUNT)}건 추가 "
                    "(order_items, order_logs 포함)"
                )
                print(
                    f"발주 {seed_purchase_orders(cur, PURCHASE_ORDER_COUNT)}건 추가 "
                    "(items, logs 포함)"
                )
            else:
                print("주문/발주 데이터 추가를 건너뜁니다.")

            print_order_status_counts(cur)
            print_counts(cur)

        conn.commit()
        print("\n" + "=" * 60)
        print("치킨집 데이터셋 구축이 완료되었습니다.")

    except Exception as e:
        print(f"❌ [에러] 데이터셋 구축 중 오류가 발생했습니다: {e}")
        if conn:
            conn.rollback()

    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    seed_dataset()