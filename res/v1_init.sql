-- 1. 주문/발주 상태 ENUM 타입
CREATE TYPE order_status AS ENUM (
    'PAID',
    'IN_DELIVERY',
    'COMPLETED',
    'REFUNDED'
);

-- 2. 기본 마스터 테이블 (부모 테이블)
CREATE TABLE menus (
    menu_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price NUMERIC(12, 2) NOT NULL,
    category VARCHAR(100)
);

CREATE TABLE ingredients (
    ingredient_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    stock_quantity INT NOT NULL DEFAULT 0,
    unit VARCHAR(50) NOT NULL
);

CREATE TABLE employees (
    employee_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(100) NOT NULL,
    salary NUMERIC(12, 2)
);

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(50),
    address VARCHAR(255)
);

-- 3. 레시피 (메뉴와 재료 매핑)
CREATE TABLE recipes (
    recipe_id SERIAL PRIMARY KEY,
    menu_id INT NOT NULL REFERENCES menus(menu_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES ingredients(ingredient_id),
    required_quantity INT NOT NULL
);

-- 4. 발주(Purchase Order) 관련 테이블
CREATE TABLE purchase_orders (
    purchase_order_id SERIAL PRIMARY KEY,
    employee_id INT REFERENCES employees(employee_id),
    status order_status NOT NULL DEFAULT 'PAID',
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchase_order_logs (
    purchase_order_log_id SERIAL PRIMARY KEY,
    purchase_order_id INT NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    employee_id INT REFERENCES employees(employee_id),
    status order_status NOT NULL,
    total_amount NUMERIC(12, 2),
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchase_order_items (
    purchase_order_item_id SERIAL PRIMARY KEY,
    purchase_order_id INT NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES ingredients(ingredient_id),
    quantity INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL
);

-- 5. 고객 주문(Customer Order) 관련 테이블
CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(customer_id),
    status order_status NOT NULL DEFAULT 'PAID',
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    ordered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_logs (
    order_log_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    customer_id INT REFERENCES customers(customer_id),
    status order_status NOT NULL,
    total_amount NUMERIC(12, 2),
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    menu_id INT NOT NULL REFERENCES menus(menu_id),
    quantity INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL
);