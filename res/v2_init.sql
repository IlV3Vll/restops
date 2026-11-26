-- 1. 주문/발주 상태 ENUM 타입 (중복 생성 방지)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_status') THEN
        CREATE TYPE order_status AS ENUM (
            'PAID',
            'IN_DELIVERY',
            'COMPLETED',
            'REFUNDED'
        );
    END IF;
END$$;

-- 2. 기본 마스터 테이블 (부모 테이블)
CREATE TABLE IF NOT EXISTS menus (
    menu_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price NUMERIC(12, 2) NOT NULL,
    category VARCHAR(100),

    CONSTRAINT chk_menu_price
        CHECK (price >= 0)
);

CREATE TABLE IF NOT EXISTS ingredients (
    ingredient_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(100) NOT NULL,
    stock_quantity INT NOT NULL DEFAULT 0,
    unit VARCHAR(50) NOT NULL,

    CONSTRAINT chk_ingredient_stock
        CHECK (stock_quantity >= 0)
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(100) NOT NULL,
    salary NUMERIC(12, 2),

    CONSTRAINT chk_employee_salary
        CHECK (salary IS NULL OR salary >= 0)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(50),
    address VARCHAR(255)
);

-- 3. 레시피 (메뉴와 재료 매핑)
CREATE TABLE IF NOT EXISTS recipes (
    recipe_id SERIAL PRIMARY KEY,
    menu_id INT NOT NULL REFERENCES menus(menu_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES ingredients(ingredient_id),
    required_quantity INT NOT NULL,

    CONSTRAINT chk_recipe_quantity
        CHECK (required_quantity > 0),

    CONSTRAINT uq_recipe_menu_ingredient
        UNIQUE (menu_id, ingredient_id)
);

-- 4. 발주(Purchase Order) 관련 테이블
CREATE TABLE IF NOT EXISTS purchase_orders (
    purchase_order_id SERIAL PRIMARY KEY,
    employee_id INT REFERENCES employees(employee_id),
    status order_status NOT NULL DEFAULT 'PAID',
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_purchase_order_amount
        CHECK (total_amount >= 0)
);

CREATE TABLE IF NOT EXISTS purchase_order_logs (
    purchase_order_log_id SERIAL PRIMARY KEY,
    purchase_order_id INT NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    employee_id INT,
    status order_status NOT NULL,
    total_amount NUMERIC(12, 2),
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_purchase_log_amount
        CHECK (total_amount IS NULL OR total_amount >= 0)
);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    purchase_order_item_id SERIAL PRIMARY KEY,
    purchase_order_id INT NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES ingredients(ingredient_id),
    quantity INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,

    CONSTRAINT chk_purchase_item_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_purchase_item_price
        CHECK (unit_price >= 0)
);

-- 발주 로그 기록 통합 트리거 함수 (INSERT 및 UPDATE 공용)
CREATE OR REPLACE FUNCTION fn_log_purchase_orders()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO purchase_order_logs (
        purchase_order_id,
        employee_id,
        status,
        total_amount
    )
    VALUES (
        NEW.purchase_order_id,
        NEW.employee_id,
        NEW.status,
        NEW.total_amount
    );

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_purchase_orders_after_insert ON purchase_orders;
CREATE TRIGGER trg_purchase_orders_after_insert
AFTER INSERT ON purchase_orders
FOR EACH ROW
EXECUTE FUNCTION fn_log_purchase_orders();

DROP TRIGGER IF EXISTS trg_purchase_orders_after_status_update ON purchase_orders;
CREATE TRIGGER trg_purchase_orders_after_status_update
AFTER UPDATE OF status ON purchase_orders
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION fn_log_purchase_orders();

-- 5. 고객 주문(Customer Order) 관련 테이블
CREATE TABLE IF NOT EXISTS orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(customer_id),
    order_type VARCHAR(20) NOT NULL DEFAULT 'DELIVERY',
    status order_status NOT NULL DEFAULT 'PAID',
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    ordered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_order_type
        CHECK (order_type IN ('HALL', 'DELIVERY')),

    -- HALL 주문은 배달 중(IN_DELIVERY) 상태를 제외한 결제/완료/환불 허용
    CONSTRAINT chk_hall_order_status
        CHECK (
            order_type <> 'HALL'
            OR status IN ('PAID', 'REFUNDED')
        ),

    CONSTRAINT chk_order_amount
        CHECK (total_amount >= 0)
);

CREATE TABLE IF NOT EXISTS order_logs (
    order_log_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    customer_id INT,
    status order_status NOT NULL,
    total_amount NUMERIC(12, 2),
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_order_log_amount
        CHECK (total_amount IS NULL OR total_amount >= 0)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    menu_id INT NOT NULL REFERENCES menus(menu_id),
    quantity INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,

    CONSTRAINT chk_order_item_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_order_item_price
        CHECK (unit_price >= 0)
);

-- 고객 주문 로그 기록 통합 트리거 함수 (INSERT 및 UPDATE 공용)
CREATE OR REPLACE FUNCTION fn_log_orders()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO order_logs (
        order_id,
        customer_id,
        status,
        total_amount
    )
    VALUES (
        NEW.order_id,
        NEW.customer_id,
        NEW.status,
        NEW.total_amount
    );

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_orders_after_insert ON orders;
CREATE TRIGGER trg_orders_after_insert
AFTER INSERT ON orders
FOR EACH ROW
EXECUTE FUNCTION fn_log_orders();

DROP TRIGGER IF EXISTS trg_orders_after_status_update ON orders;
CREATE TRIGGER trg_orders_after_status_update
AFTER UPDATE OF status ON orders
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION fn_log_orders();

-- 6. 외래키(FK) 조회 성능 최적화 인덱스
CREATE INDEX IF NOT EXISTS idx_recipes_ingredient_id ON recipes(ingredient_id);

CREATE INDEX IF NOT EXISTS idx_purchase_orders_employee_id ON purchase_orders(employee_id);
CREATE INDEX IF NOT EXISTS idx_purchase_order_logs_order_id ON purchase_order_logs(purchase_order_id);
CREATE INDEX IF NOT EXISTS idx_purchase_order_items_order_id ON purchase_order_items(purchase_order_id);
CREATE INDEX IF NOT EXISTS idx_purchase_order_items_ingredient_id ON purchase_order_items(ingredient_id);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_order_logs_order_id ON order_logs(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_menu_id ON order_items(menu_id);