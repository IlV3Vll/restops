\import os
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
    ("닭고기(순살 1kg)", "육가공류", 30, "개"),
    ("닭고기(10호)", "가공류", 30, "개"),
    ("튀김가루(1kg)", "가공식품", 15, "개"),
    ("식용유(18L)", "유지류", 8, "개"),
    ("마늘(1kg)", "농산물", 10, "개"),
    ("고춧가루(500g)", "조미료", 8, "개"),
    ("간장(1.8L)", "조미료", 10, "개"),
    ("물엿(2.4kg)", "조미료", 6, "개"),
    ("고추장(3kg)", "조미료", 5, "개"),
    ("감자(10kg)", "농산물", 8, "개"),
    ("모짜렐라치즈(1kg)", "유제품", 10, "개"),
    ("빵가루(1kg)", "가공식품", 12, "개"),

    ("콜라(250ml)", "음료", 100, "개"),
    ("콜라(500ml)", "음료", 80, "개"),
    ("콜라(1.5L)", "음료", 30, "개"),

    ("사이다(250ml)", "음료", 100, "개"),
    ("사이다(500ml)", "음료", 80, "개"),
    ("사이다(1.5L)", "음료", 30, "개"),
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
    # 후라이드치킨
    ("후라이드치킨", "닭고기(순살 1kg)", 30),
    ("후라이드치킨", "튀김가루(1kg)", 30),
    ("후라이드치킨", "식용유(18L)", 300),
    ("후라이드치킨", "마늘(1kg)", 10),

    # 양념치킨
    ("양념치킨", "닭고기(순살 1kg)", 1000),
    ("양념치킨", "튀김가루(1kg)", 200),
    ("양념치킨", "식용유(18L)", 300),
    ("양념치킨", "마늘(1kg)", 10),
    ("양념치킨", "고춧가루(500g)", 20),
    ("양념치킨", "고추장(3kg)", 80),
    ("양념치킨", "물엿(2.4kg)", 50),

    # 간장치킨
    ("간장치킨", "닭고기(순살 1kg)", 1000),
    ("간장치킨", "튀김가루(1kg)", 200),
    ("간장치킨", "식용유(18L)", 300),
    ("간장치킨", "고춧가루(500g)", 5),
    ("간장치킨", "간장(1.8L)", 80),

    # 마늘간장치킨
    ("마늘간장치킨", "닭고기(순살 1kg)", 1000),
    ("마늘간장치킨", "튀김가루(1kg)", 200),
    ("마늘간장치킨", "식용유(18L)", 300),
    ("마늘간장치킨", "마늘(1kg)", 30),
    ("마늘간장치킨", "고춧가루(500g)", 5),
    ("마늘간장치킨", "간장(1.8L)", 80),

    # 사이드
    ("치즈볼", "모짜렐라치즈(1kg)", 120),
    ("치즈볼", "빵가루(1kg)", 50),
    ("치즈볼", "식용유(18L)", 100),

    ("감자튀김", "감자(10kg)", 200),
    ("감자튀김", "식용유(18L)", 100),

    # 음료
    ("콜라(250ml)", "콜라(250ml)", 500),
    ("콜라(500ml)", "콜라(500ml)", 500),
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
    ("강동원", "사장님", 2300000),
    ("한지민", "매니저", 2100000),
    ("오세훈", "주방장", 1900000),
    ("윤아름", "배달담당", 1500000),

]

ORDER_COUNT = 500
PURCHASE_ORDER_COUNT = 100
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


def build_order_status_history(ordered_at, now, order_type):
    history = [
        ("PAID", ordered_at)
    ]

    if ordered_at > now:
        return history

    # 매장 주문은 완료 상태를 사용하지 않음
    if order_type == "HALL":
        if random.random() < 0.1:
            refund_at = ordered_at + timedelta(
                minutes=random.randint(1, 20)
            )

            if refund_at <= now:
                history.append(("REFUNDED", refund_at))

        return history

    # 배달 주문: 환불 또는 완료
    if random.random() < 0.1:
        next_status = "REFUNDED"
    else:
        next_status = "COMPLETED"

    status_at = ordered_at + timedelta(
        minutes=random.randint(1, 20)
    )

    if status_at <= now:
        history.append((next_status, status_at))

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

    # DB에 등록된 전체 메뉴 조회
    cur.execute("""
        SELECT menu_id, price, category
        FROM menus
    """)

    menus = cur.fetchall()

    # 메인 메뉴만 따로 추출
    main_menus = [
        menu for menu in menus
        if menu[2] == "메인"
    ]

    # 메인 메뉴가 아닌 메뉴
    other_menus = [
        menu for menu in menus
        if menu[2] != "메인"
    ]

    cur.execute("SELECT customer_id FROM customers")

    customer_ids = [
        row[0] for row in cur.fetchall()
    ]

    if not main_menus:
        raise ValueError("주문에 사용할 메인 메뉴가 없습니다.")

    if not customer_ids:
        raise ValueError("주문에 사용할 고객이 없습니다.")

    now = datetime.now()

    # 기존 주문 중 가장 큰 주문번호와 날짜 확인
    cur.execute("""
        SELECT COALESCE(MAX(order_id), 0), MAX(ordered_at)
        FROM orders
    """)

    # 주문시간 랜덤
    def random_time_on_date(target_date):
        return target_date + timedelta(
            hours=random.randint(9, 21),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
    )

    max_order_id, latest_ordered_at = cur.fetchone()

    # 기존 주문이 있으면 마지막 주문 날짜 다음부터 생성
    # 기존 주문이 없으면 최근 30일 범위에서 생성
    if latest_ordered_at:
        start_date = latest_ordered_at + timedelta(days=1)
    else:
        start_date = now - timedelta(days=count - 1)

    for order_index in range(count):
        customer_id = random.choice(customer_ids)

        # 주문번호가 증가할수록 주문 날짜도 증가
        order_date = start_date + timedelta(days=order_index)
        # 주문시간 랜덤
        ordered_at = random_time_on_date(order_date)

            # 홀 또는 배달 주문 선택
        order_type = random.choice(ORDER_TYPES)

            # 반드시 메인 메뉴 하나 선택
        main_menu = random.choice(main_menus)

        picked = [main_menu]

        # 총 주문 품목 수: 1~3개
        total_item_count = random.randint(1, 3)

        # 메인 메뉴 외 추가할 품목 수
        additional_count = total_item_count - 1

        # 추가 메뉴 선택
        if additional_count > 0 and other_menus:

            additional_items = random.sample(
                other_menus,
                min(additional_count, len(other_menus)),
            )

            picked.extend(additional_items)

        # 주문 상세 데이터 생성
        items = [
            (menu_id, random.randint(1, 3), price)
            for menu_id, price, category in picked
        ]

        total = sum(
            qty * price
            for _, qty, price in items
        )

        # 주문 유형에 맞는 상태 이력 생성
        status_history = build_order_status_history(
            ordered_at,
            now,
            order_type
        )

         # 주문의 최종 상태
        final_status = status_history[-1][0]

        # --------------------------------------------------
        # 1. 주문 기본 정보 INSERT
        # --------------------------------------------------
        cur.execute("""
            INSERT INTO orders (
                customer_id,
                order_type,
                status,
                total_amount,
                ordered_at
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING order_id
        """, (
            customer_id,
            order_type,
            final_status,
            total,
            ordered_at
        ))

        # 생성된 주문 ID 가져오기
        order_id = cur.fetchone()[0]

        # --------------------------------------------------
        # 2. 주문 상세 정보 INSERT
        # --------------------------------------------------
        cur.executemany("""
            INSERT INTO order_items (
                order_id,
                menu_id,
                quantity,
                unit_price
            )
            VALUES (%s, %s, %s, %s)
        """, [
            (
                order_id,
                menu_id,
                qty,
                price
            )
            for menu_id, qty, price in items
        ])

        # --------------------------------------------------
        # 3. 주문 상태 이력 INSERT
        # --------------------------------------------------
        cur.executemany("""
            INSERT INTO order_logs (
                order_id,
                customer_id,
                status,
                total_amount,
                logged_at
            )
            VALUES (%s, %s, %s, %s, %s)
        """, [
            (
                order_id,
                customer_id,
                status,
                total,
                logged_at
            )
            for status, logged_at in status_history
        ])
    return count


def seed_purchase_orders(cur, count: int) -> int:
    
    # 전체 직원 조회
    cur.execute("""
        SELECT employee_id, role
        FROM employees
    """)

    employees = cur.fetchall()

    # 사장님 직원 ID
    ceo_ids = [
        employee_id
        for employee_id, role in employees
        if role == "사장님"
    ]

    # 사장님을 제외한 일반 직원 ID
    other_employee_ids = [
        employee_id
        for employee_id, role in employees
        if role != "사장님"
    ]

    # 전체 직원 ID
    employee_ids = [
        employee_id
        for employee_id, role in employees
    ]

    if not employee_ids:
        raise ValueError("발주를 처리할 직원이 없습니다.")


    cur.execute("SELECT ingredient_id FROM ingredients")
    ingredient_ids = [row[0] for row in cur.fetchall()]

    if not employee_ids:
        raise ValueError("발주를 처리할 직원이 없습니다.")
    if len(ingredient_ids) < 2:
        raise ValueError("발주에 사용할 재료가 부족합니다.")

  
    now = datetime.now()

    cur.execute("""
        SELECT
            COALESCE(MAX(purchase_order_id), 0),
            MAX(processed_at)
        FROM purchase_orders
    """)

    max_po_id, latest_processed_at = cur.fetchone()

    # 최초 생성이면 최근 10일간 날짜 분산
    if latest_processed_at is None:
        start_date = now.date() - timedelta(days=count - 1)
    else:
        # 기존 발주가 있다면 마지막 발주 날짜 다음 날부터 생성
        start_date = latest_processed_at.date() + timedelta(days=1)


    # 발주 처리 시간을 날짜별로 랜덤 생성
    def random_processed_time(target_date):
        return datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            random.randint(9, 21),
            random.randint(0, 59),
            random.randint(0, 59)
        )



      # 식재료명 : 개당 구매 가격(원)
    INGREDIENT_PRICES = {
        "닭고기(순살 1kg)": 9500,
        "닭고기(10호)": 11000,
        "튀김가루(1kg)": 3500,
        "식용유(18L)": 25000,
        "마늘(1kg)": 6500,
        "고춧가루(500g)": 8000,
        "간장(1.8L)": 5500,
        "물엿(2.4kg)": 7000,
        "고추장(3kg)": 12000,
        "감자(10kg)": 18000,
        "모짜렐라치즈(1kg)": 15000,
        "빵가루(1kg)": 4000,
        "콜라(250ml)": 500,
        "콜라(500ml)": 900,
        "콜라(1.5L)": 2200,
        "사이다(250ml)": 500,
        "사이다(500ml)": 900,
        "사이다(1.5L)": 2200,
    }

 
    def generate_random_purchase_items():
        """
        발주 상세 품목을 랜덤 생성한다.
        닭고기 발주 비중을 높이고, 수량과 품목은 발주마다 다르게 구성한다.
        """

        # 닭고기 종류
        chicken_items = [
            "닭고기(순살 1kg)",
            "닭고기(10호)",
        ]

        # 일반 식재료
        other_items = [
            "튀김가루(1kg)",
            "식용유(18L)",
            "마늘(1kg)",
            "고춧가루(500g)",
            "간장(1.8L)",
            "물엿(2.4kg)",
            "고추장(3kg)",
            "감자(10kg)",
            "모짜렐라치즈(1kg)",
            "빵가루(1kg)",
        ]

        # 음료
        drink_items = [
            "콜라(250ml)",
            "콜라(500ml)",
            "콜라(1.5L)",
            "사이다(250ml)",
            "사이다(500ml)",
            "사이다(1.5L)",
        ]

        items = []

        # 닭고기는 90% 확률로 발주에 포함
        if random.random() < 0.9:
            chicken_name = random.choice(chicken_items)
            chicken_quantity = random.randint(2, 6)

            items.append((chicken_name, chicken_quantity))

            # 30% 확률로 닭고기 종류를 하나 더 발주
            if random.random() < 0.3:
                second_chicken = random.choice(chicken_items)

                if second_chicken != chicken_name:
                    items.append((
                        second_chicken,
                        random.randint(1, 3)
                    ))

        # 일반 식재료 2~4종 랜덤 선택
        selected_others = random.sample(
            other_items,
            random.randint(2, 4)
        )

        for ingredient_name in selected_others:
            quantity = random.randint(1, 4)
            items.append((ingredient_name, quantity))

        # 35% 확률로 음료 발주
        if random.random() < 0.35:
            drink_name = random.choice(drink_items)

            # 음료는 비교적 대량으로 발주
            drink_quantity = random.randint(10, 30)

            items.append((drink_name, drink_quantity))

        return items

    # DB에 등록된 식재료 이름과 실제 ingredient_id 연결
    cur.execute("""
        SELECT ingredient_id, name
        FROM ingredients
    """)

    ingredient_map = {
        name: ingredient_id
        for ingredient_id, name in cur.fetchall()
    }


    # 발주 데이터 생성
    for order_index in range(count):

        
        # 발주 담당 직원 선택
        if ceo_ids and other_employee_ids:
            # 사장님 90%, 일반 직원 전체 10%
            if random.random() < 0.9:
                employee_id = random.choice(ceo_ids)
            else:
                employee_id = random.choice(other_employee_ids)

        elif ceo_ids:
            # 사장님만 존재하는 경우
            employee_id = random.choice(ceo_ids)

        else:
            # 사장님 데이터가 없으면 전체 직원 중 랜덤 선택
            employee_id = random.choice(employee_ids)


        
        # 발주 번호 순서대로 날짜를 분산하고,
        # 각 날짜의 시각은 랜덤 생성
        order_date = start_date + timedelta(days=order_index)

        processed_at = random_processed_time(order_date)

        # 발주마다 랜덤 상세 품목 생성
        order_items = generate_random_purchase_items()

        items = []

        # 식재료 ID와 고정 가격 연결
        for ingredient_name, quantity in order_items:

            # DB에 해당 식재료가 존재하는지 확인
            if ingredient_name not in ingredient_map:
                raise ValueError(
                    f"DB에 존재하지 않는 식재료: {ingredient_name}"
                )

            # 식재료 이름으로 실제 DB ID 조회
            ingredient_id = ingredient_map[ingredient_name]

            # 식재료 이름으로 고정 구매 가격 조회
            unit_price = INGREDIENT_PRICES[ingredient_name]

            items.append(
                (ingredient_id, quantity, unit_price)
            )

        # 발주 총액 계산
        total = sum(
            quantity * unit_price
            for ingredient_id, quantity, unit_price in items
        )

        # 발주 상태 이력 생성
        status_history = build_purchase_status_history(
            processed_at,
            now,
        )

        # 현재 발주 상태
        current_status = status_history[-1][0]

        # 발주 기본 정보 INSERT
        cur.execute(
            """
            INSERT INTO purchase_orders
                (employee_id, status, total_amount, processed_at)
            VALUES (%s, %s, %s, %s)
            RETURNING purchase_order_id
            """,
            (
                employee_id,
                current_status,
                total,
                processed_at,
            ),
        )

        # 생성된 발주 ID 가져오기
        po_id = cur.fetchone()[0]

        # 발주 상세 정보 INSERT
        cur.executemany(
            """
            INSERT INTO purchase_order_items
                (purchase_order_id, ingredient_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s)
            """,
            [
                (
                    po_id,
                    ingredient_id,
                    quantity,
                    unit_price,
                )
                for ingredient_id, quantity, unit_price in items
            ],
        )

        # 발주 상태 로그 INSERT
        cur.executemany(
            """
            INSERT INTO purchase_order_logs
                (purchase_order_id, employee_id, status, total_amount, logged_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (
                    po_id,
                    employee_id,
                    status,
                    total,
                    logged_at,
                )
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