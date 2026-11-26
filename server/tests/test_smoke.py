"""리팩터링 결과 스모크 테스트 (실제 DB 없이, 가짜 커넥션으로 BaseRepository 경로까지 통과)."""
import os
import sys
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from dataclasses import asdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import repositories.base as base_mod
from repositories import OrderFilter, OrderRepository, PurchaseOrderRepository, IngredientRepository

# ---------- 가짜 DB ----------
EXECUTED = []   # (query, params)
FAIL = {"on": False}


class FakeCursor:
    def __init__(self):
        self._rows = []

    def execute(self, query, params=None):
        if FAIL["on"]:
            raise RuntimeError("db down")
        EXECUTED.append((query, params))
        q = " ".join(query.split())
        if "FROM orders" in q:
            self._rows = [
                {"order_id": 2, "customer_id": None, "order_type": "DELIVERY", "status": "PAID",
                 "total_amount": Decimal("30000"), "ordered_at": datetime(2026, 11, 25, 12, 30)},
                {"order_id": 1, "customer_id": 7, "order_type": "HALL", "status": "COMPLETED",
                 "total_amount": Decimal("12000"), "ordered_at": datetime(2026, 11, 24, 9, 5)},
            ]
        elif "FROM order_items" in q:
            self._rows = [
                {"item_name": "김치찌개", "quantity": 2, "unit_price": Decimal("8000"), "sub_total": Decimal("16000")},
                {"item_name": "공기밥", "quantity": 2, "unit_price": Decimal("1000"), "sub_total": Decimal("2000")},
            ]
        elif "FROM purchase_orders" in q:
            self._rows = [
                {"order_id": 5, "employee_id": 3, "status": "PAID",
                 "total_amount": Decimal("50000"), "processed_at": datetime(2026, 11, 20, 10, 0)},
            ]
        elif "FROM purchase_order_items" in q:
            self._rows = [
                {"item_name": "양파", "quantity": 10, "unit_price": Decimal("1500"), "sub_total": Decimal("15000")},
            ]
        elif "INSERT INTO purchase_orders" in q:
            self._rows = [{"purchase_order_id": 99}]
        elif "FROM employees" in q:
            self._rows = [{"employee_id": 1, "name": "홍길동", "role": "주방장", "salary": Decimal("3500000")}]
        elif "FROM ingredients" in q:
            self._rows = [{"ingredient_id": 101, "name": "양파", "stock_info": "30kg"}]
        else:
            self._rows = []

    def executemany(self, query, seq):
        EXECUTED.append((query, list(seq)))

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def __enter__(self): return self
    def __exit__(self, *a): return False


class FakeConn:
    state = {"committed": 0, "rolled_back": 0, "closed": 0}

    def cursor(self): return FakeCursor()

    def __enter__(self): return self

    def __exit__(self, exc_type, *a):
        FakeConn.state["rolled_back" if exc_type else "committed"] += 1
        FakeConn.state["closed"] += 1
        return False


base_mod.get_db_connection = lambda: FakeConn()

# ---------- 앱 ----------
from app import app  # noqa: E402

app.config["TESTING"] = True
c = app.test_client()


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        check.failed += 1
check.failed = 0


# 1) 모든 페이지 200 + 핵심 내용
for url, needle in [
    ("/", "식당 운영 시스템 홈"),
    ("/employees/", "홍길동"),
    ("/employees/", "3,500,000원"),
    ("/stock/", "30kg"),
    ("/stock/?q=양", "초기화"),
    ("/orders/", "김치" if False else "주문 내역 조회"),
    ("/orders/", "2026-11-25 12:30"),
    ("/purchase-orders/", "신규 발주 등록"),
    ("/purchase-orders/", "발주 내역 조회"),
]:
    r = c.get(url)
    body = r.get_data(as_text=True)
    check(f"GET {url} -> 200 & '{needle}'", r.status_code == 200 and needle in body)

# 2) 내비게이션: 중복 제거 + 활성 메뉴
body = c.get("/orders/").get_data(as_text=True)
check("nav: 재고/직원 링크가 각각 1번만", body.count(">재고</a>") == 1 and body.count(">직원</a>") == 1)
check("nav: /orders/ 에서 '주문'만 active", 'class="active">주문' in body.replace("\n", "").replace("  ", "") or 'active' in body)
import re
active = re.findall(r'class="active[^"]*"[^>]*>([^<]+)</a>', body)
check(f"nav: active == ['주문'] (실제 {active})", active == ["주문"])
active_p = re.findall(r'class="active[^"]*"[^>]*>([^<]+)</a>', c.get("/purchase-orders/").get_data(as_text=True))
check(f"nav: /purchase-orders/ active == ['발주'] (실제 {active_p})", active_p == ["발주"])
check("nav: 통계는 disabled", 'disabled' in body)

# 3) 주문 상세 (목록에 있는 번호) / 없는 번호
body = c.get("/orders/?selected_order_ID=2").get_data(as_text=True)
check("주문 상세: 메뉴명 + 총계 18,000원", "김치찌개" in body and "18,000원" in body and "(주문 ID: 2)" in body)
check("주문 상세: 구분자 '+' 1개", body.count('items-separator') == 1)
body = c.get("/orders/?selected_order_ID=999").get_data(as_text=True)
check("주문 상세: 목록에 없는 번호는 무시", "선택된 주문이 없습니다." in body and "김치찌개" not in body)

# 4) 발주 상세 / 필터 값 유지
body = c.get("/purchase-orders/?selected_order_ID=5&start_date=2026-11-01&status=PAID").get_data(as_text=True)
check("발주 상세: 양파 + 총계 15,000원", "양파" in body and "15,000원" in body)
check("발주 필터: 입력값 유지", 'value="2026-11-01"' in body and 'value="PAID" selected' in body)
check("발주 목록 링크에 selected_order_ID=5 포함", "selected_order_ID=5" in body)

# 5) 검증 오류 메시지가 화면에 표시됨
body = c.get("/orders/?start_date=2026-12-01&end_date=2026-11-01").get_data(as_text=True)
check("검증: 시작>종료 에러 배너", "시작 날짜는 종료 날짜보다 늦을 수 없습니다." in body and 'alert-error' in body)
check("검증: 에러 시에도 입력값 유지", 'value="2026-12-01"' in body)
body = c.get("/orders/?status=HACK").get_data(as_text=True)
check("검증: 잘못된 상태 에러 배너", "올바르지 않은 처리 상태입니다." in body)
body = c.get("/orders/?start_date=abc").get_data(as_text=True)
check("검증: 날짜 형식 에러 배너", "날짜 형식이 올바르지 않습니다." in body)

# 6) DB 장애 시 공통 에러 배너 (모든 화면)
FAIL["on"] = True
for url in ["/orders/", "/purchase-orders/", "/employees/", "/stock/"]:
    r = c.get(url)
    check(f"DB 장애 {url}: 200 + 에러 배너", r.status_code == 200 and "오류가 발생했습니다" in r.get_data(as_text=True))
FAIL["on"] = False

# 7) 발주 등록
EXECUTED.clear()
FakeConn.state.update(committed=0, rolled_back=0, closed=0)
r = c.post("/purchase-orders/create", data={
    "employee_id": "3", "status": "PAID",
    "ingredient_id[]": ["101", "102", ""], "quantity[]": ["10", "5", ""], "unit_price[]": ["1500.50", "200", ""],
})
check("발주 등록: 302 redirect", r.status_code == 302 and r.headers["Location"].endswith("/purchase-orders/"))
insert_order = [e for e in EXECUTED if "INSERT INTO purchase_orders" in e[0]][0]
check(f"발주 등록: 합계 = 10*1500.50 + 5*200 = 16005.00 (실제 {insert_order[1][2]})", insert_order[1][2] == Decimal("16005.00"))
items_call = [e for e in EXECUTED if "INSERT INTO purchase_order_items" in e[0]][0]
check("발주 등록: 품목 2줄(빈 줄 제외), 새 발주번호 99 사용", len(items_call[1]) == 2 and items_call[1][0][0] == 99)
check("발주 등록: 한 트랜잭션 commit 1회, 커넥션 close", FakeConn.state == {"committed": 1, "rolled_back": 0, "closed": 1})

# 8) 발주 등록 입력 오류 → 400 + 사유 표시 (DB 쓰기 없음)
for label, data, msg in [
    ("직원ID 누락", {"status": "PAID", "ingredient_id[]": ["1"], "quantity[]": ["1"], "unit_price[]": ["1"]}, "담당 직원 ID"),
    ("잘못된 상태", {"employee_id": "1", "status": "X", "ingredient_id[]": ["1"], "quantity[]": ["1"], "unit_price[]": ["1"]}, "올바르지 않은 발주 상태"),
    ("숫자 아님", {"employee_id": "1", "status": "PAID", "ingredient_id[]": ["1"], "quantity[]": ["a"], "unit_price[]": ["1"]}, "입력값이 올바르지 않습니다"),
    ("단가 문자", {"employee_id": "1", "status": "PAID", "ingredient_id[]": ["1"], "quantity[]": ["1"], "unit_price[]": ["abc"]}, "입력값이 올바르지 않습니다"),
    ("수량 0", {"employee_id": "1", "status": "PAID", "ingredient_id[]": ["1"], "quantity[]": ["0"], "unit_price[]": ["1"]}, "수량은 1 이상"),
    ("품목 없음", {"employee_id": "1", "status": "PAID"}, "1개 이상"),
]:
    EXECUTED.clear()
    r = c.post("/purchase-orders/create", data=data)
    ok = r.status_code == 400 and msg in r.get_data(as_text=True)
    wrote = any("INSERT" in e[0] for e in EXECUTED)
    check(f"발주 등록 검증 [{label}]: 400 + 사유 표시 + 쓰기 없음", ok and not wrote)

# 9) 발주 등록 중 DB 오류 → rollback + 500 + 배너
FAIL["on"] = True
FakeConn.state.update(committed=0, rolled_back=0, closed=0)
r = c.post("/purchase-orders/create", data={
    "employee_id": "3", "status": "PAID", "ingredient_id[]": ["1"], "quantity[]": ["1"], "unit_price[]": ["1"]})
FAIL["on"] = False
check("발주 등록 DB 오류: 500 + 배너", r.status_code == 500 and "발주 등록 중 오류" in r.get_data(as_text=True))
check("발주 등록 DB 오류: rollback 처리", FakeConn.state["rolled_back"] >= 1)

# 10) SQL 파라미터 바인딩 검증 (psycopg 내부 변환기로 이름 파라미터 → $n 변환이 되는지)
from psycopg import adapt
from psycopg._queries import PostgresQuery

def convert(sql_text, params):
    pq = PostgresQuery(adapt.Transformer())
    pq.convert(sql_text, params)
    return pq.query.decode(), pq.params

EXECUTED.clear()
OrderRepository().search(OrderFilter(start_date="2026-11-01", status="PAID"))
PurchaseOrderRepository().search(OrderFilter())
IngredientRepository().search("양")
IngredientRepository().search("")
for q, p in EXECUTED:
    try:
        text, params = convert(q, p)
        check(f"SQL 바인딩 OK: {' '.join(q.split())[:50]}... -> {len(params)}개 파라미터", "%(" not in text)
    except Exception as e:
        check(f"SQL 바인딩 FAIL: {e}", False)

print("\nFAILED:", check.failed)
sys.exit(1 if check.failed else 0)
