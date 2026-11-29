-- 1. 기존 테이블 삭제
DROP TABLE IF EXISTS
    order_items,
    order_logs,
    purchase_order_items,
    purchase_order_logs,
    orders,
    purchase_orders,
    recipes,
    customers,
    employees,
    ingredients,
    menus
CASCADE;

-- 2. ENUM 타입 삭제
DROP TYPE IF EXISTS order_status CASCADE;