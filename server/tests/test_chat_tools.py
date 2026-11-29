"""챗봇 도구(화면별 조회 도구)와 읽기 전용 레포지토리 점검. DB 에 연결해 실행한다 (데이터는 바꾸지 않는다).

실행:  cd server && python tests/test_chat_tools.py      (.env 의 DB 설정 사용)
"""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg.errors

from chatbot.tools import LIST_TOOL_LIMIT, build_tools
from repositories import (
    ReadOnlyEmployeeRepository, ReadOnlyIngredientRepository, ReadOnlyMenuRepository,
    ReadOnlyOrderRepository, ReadOnlyPurchaseOrderRepository, SalesReportRepository, StatisticsRepository,
)

TODAY = date(2026, 11, 29)
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS" if cond else "FAIL"), name, detail)


tools = build_tools(
    SalesReportRepository(), ReadOnlyIngredientRepository(), lambda: TODAY,
    orders=ReadOnlyOrderRepository(), purchase_orders=ReadOnlyPurchaseOrderRepository(),
    menus=ReadOnlyMenuRepository(), employees=ReadOnlyEmployeeRepository(), stats=StatisticsRepository(),
)


def call(name, **args):
    return tools.call(name, json.dumps(args))


def is_error(result, *needles):
    return "error" in result and all(n in result["error"] for n in needles)


names = {s["function"]["name"] for s in tools.specs()}
expected = {"navigate", "sales_summary", "order_status_counts", "top_menus", "purchase_summary", "ingredient_stock",
            "order_list", "order_detail", "purchase_order_list", "purchase_order_detail",
            "menu_search", "menu_recipe", "employee_list", "sales_trend", "sales_by_menu"}
check("모든 화면의 도구가 등록됨", names == expected, str(names ^ expected))
check("레포지토리를 안 넘기면 해당 도구는 등록되지 않음",
      "order_list" not in {s["function"]["name"] for s in build_tools(None, None, lambda: TODAY).specs()})

# ── 페이지 이동: period 의 두 가지 뜻 ──
from flask import Flask
import app as webapp
with webapp.app.test_request_context():
    r = call("navigate", endpoint="statistics.dashboard", params={"period": "year", "category": "메인", "sort_order": "asc"})
    url = r.get("link", {}).get("url", "")
    check("navigate 통계: 집계 단위 period=year 유지", "period=year" in url and "category=" in url and "start_date" not in url, url)
    r = call("navigate", endpoint="statistics.dashboard", params={"period": "last_month"})
    url = r.get("link", {}).get("url", "")
    check("navigate 통계: 상대 기간은 날짜로 변환", "start_date=" in url and "period=" not in url, url)
    r = call("navigate", endpoint="statistics.dashboard", params={"period": "last_month"} | {"sort_order": "asc"})
    check("navigate 통계: 상대 기간 + 정렬", "sort_order=asc" in r.get("link", {}).get("url", ""))
    check("navigate 통계: 모르는 period -> error", "error" in call("navigate", endpoint="statistics.dashboard", params={"period": "hour"}))
    r = call("navigate", endpoint="orders.list_orders", params={"order_type": "HALL"})
    check("navigate 주문: order_type", "order_type=HALL" in r.get("link", {}).get("url", ""))

# ── 주문 ──
r = call("order_list", period="this_year", limit=5)
check("order_list 정상", "orders" in r and len(r["orders"]) <= 5 and r["count"] == len(r["orders"]), str(r)[:120])
if r.get("orders"):
    check("order_list 상태 표시명 포함", all("status_label" in o for o in r["orders"]))
    first = r["orders"][0]["order_id"]
    d = call("order_detail", order_id=first)
    check("order_detail 정상", d.get("order_id") == first and isinstance(d.get("items"), list))
r = call("order_list", status="REFUNDED", limit=20)
check("order_list status 필터", all(o["status"] == "REFUNDED" for o in r.get("orders", [])), str(r)[:100])
r = call("order_list", order_type="HALL", limit=20)
check("order_list order_type 필터", r.get("orders") is not None and all(o["order_type"] == "HALL" for o in r["orders"]), str(r)[:100])
check("order_list 잘못된 order_type -> error", is_error(call("order_list", order_type="DRIVE_THRU")))
check("purchase_order_list 는 order_type 을 무시(필터 안 됨)", "purchase_orders" in call("purchase_order_list", order_type="HALL", limit=1))
check("order_list 잘못된 status -> error", is_error(call("order_list", status="HACKED")))
check("order_list 잘못된 period -> error", is_error(call("order_list", period="next_century")))
check("order_list 시작일>종료일 -> error", is_error(call("order_list", start_date="2026-12-01", end_date="2026-01-01")))
check("order_list limit 0 -> error", is_error(call("order_list", limit=0)))
check(f"order_list limit {LIST_TOOL_LIMIT + 1} -> error", is_error(call("order_list", limit=LIST_TOOL_LIMIT + 1)))
check("order_list limit 문자 -> error", is_error(call("order_list", limit="many")))
check("order_list page 51 -> error", is_error(call("order_list", page=51)))
for label, value in [("누락", None), ("0", 0), ("음수", -1), ("문자", "abc"), ("bool", True), ("실수 문자열", "1.5"),
                     ("INT 초과", 2**31), ("주입", "1; DROP TABLE orders")]:
    args = {} if value is None else {"order_id": value}
    check(f"order_detail order_id {label} -> error", "error" in call("order_detail", **args))
check("order_detail 없는 번호 -> error", is_error(call("order_detail", order_id=2**31 - 1), "없습니다"))

# ── 발주 ──
r = call("purchase_order_list", period="this_year", limit=5)
check("purchase_order_list 정상", "purchase_orders" in r, str(r)[:120])
if r.get("purchase_orders"):
    pid = r["purchase_orders"][0]["purchase_order_id"]
    check("purchase_order_detail 정상", call("purchase_order_detail", purchase_order_id=pid).get("purchase_order_id") == pid)
check("purchase_order_detail 잘못된 번호 -> error", "error" in call("purchase_order_detail", purchase_order_id=0))
check("purchase_order_list 잘못된 status -> error", is_error(call("purchase_order_list", status="X")))

# ── 메뉴 ──
r = call("menu_search", keyword="", limit=3)
check("menu_search 전체", len(r.get("menus", [])) == 3 and r["has_more"] in (True, False), str(r)[:100])
mid = r["menus"][0]["menu_id"]
rec = call("menu_recipe", menu_id=mid)
check("menu_recipe 정상", "recipe" in rec and rec["menu"]["menu_id"] == mid)
if rec["recipe"]:
    expect = min(x["stock_quantity"] // x["required_quantity"] for x in rec["recipe"])
    check("max_servings_by_stock 은 서버 계산", rec["max_servings_by_stock"] == expect, f'{rec["max_servings_by_stock"]} vs {expect}')
check("menu_recipe 없는 메뉴 -> error", is_error(call("menu_recipe", menu_id=2**31 - 1), "menu_search"))
check("menu_search % 는 글자 그대로 (전체 조회 안 됨)", call("menu_search", keyword="%", limit=20)["count"] == 0)
check("menu_search 주입 문자열 안전", "menus" in call("menu_search", keyword="'; DROP TABLE menus;--"))
check("menu_search 이후에도 menus 테이블 존재", call("menu_search", keyword="")["count"] > 0)
check("menu_search 긴 keyword 는 50자로 잘림", "menus" in call("menu_search", keyword="가" * 5000))

# ── 직원: 급여 비노출 ──
r = call("employee_list", limit=20)
check("employee_list 정상", r.get("count", 0) > 0, str(r)[:100])
check("employee_list 에 급여 없음", all(set(e) == {"employee_id", "name", "role"} for e in r["employees"]) and "salary" not in json.dumps(r, ensure_ascii=False).replace("급여 정보", ""))

# ── 통계 ──
r = call("sales_trend", start_date="2026-10-01", end_date="2026-10-31", unit="day")
check("sales_trend day 정상", "rows" in r and all({"period_start", "total_quantity", "total_sales"} <= set(x) for x in r["rows"]), str(r)[:100])
check("sales_trend week 정상", "rows" in call("sales_trend", period="this_year", unit="week"))
check("sales_trend month 정상", "rows" in call("sales_trend", period="this_year", unit="month"))
check("sales_trend year 정상", "rows" in call("sales_trend", period="this_year", unit="year"))
r = call("sales_trend", period="this_year", unit="month", category="메인")
check("sales_trend 카테고리 필터", "rows" in r and r["category"] == "메인", str(r)[:100])
check("sales_trend 없는 카테고리는 빈 결과", call("sales_trend", period="this_year", unit="month", category="없음").get("rows") == [])
check("sales_trend 너무 긴 category -> error", "error" in call("sales_trend", period="today", category="가" * 101))
check("sales_trend 일별 93일 -> error", is_error(call("sales_trend", start_date="2026-01-01", end_date="2026-04-04", unit="day"), "92"))
check("sales_trend 잘못된 unit -> error", is_error(call("sales_trend", period="today", unit="hour")))
check("sales_trend 기간 없음 -> error", "error" in call("sales_trend"))
r = call("sales_by_menu", period="this_year", limit=3)
check("sales_by_menu 정상", len(r.get("menus", [])) <= 3 and "menu_count" in r, str(r)[:100])
check("sales_by_menu 카테고리 필터", "menus" in call("sales_by_menu", period="this_year", category="음료"))
check("sales_by_menu limit 초과 -> error", "error" in call("sales_by_menu", period="today", limit=99))

# ── 읽기 전용 보장 ──
for label, fn in [
    ("재고 수정", lambda: ReadOnlyIngredientRepository().set_stock(1, 1, 2)),
    ("메뉴 삭제", lambda: ReadOnlyMenuRepository().delete(1)),
    ("메뉴 등록", lambda: ReadOnlyMenuRepository().create(None)),
    ("발주 등록", lambda: ReadOnlyPurchaseOrderRepository().create(1, "PAID", [])),
]:
    try:
        fn(); check(f"읽기 전용: {label} 차단", False)
    except PermissionError:
        check(f"읽기 전용: {label} 차단", True)

for label, repo, sql in [
    ("재고", ReadOnlyIngredientRepository(), "UPDATE ingredients SET stock_quantity = stock_quantity WHERE false"),
    ("메뉴", ReadOnlyMenuRepository(), "DELETE FROM menus WHERE false"),
    ("주문", ReadOnlyOrderRepository(), "UPDATE orders SET status = status WHERE false"),
    ("직원", ReadOnlyEmployeeRepository(), "UPDATE employees SET salary = 0 WHERE false"),
]:
    try:
        repo._fetch_all(sql); check(f"DB 수준 읽기 전용: {label}", False)
    except psycopg.errors.ReadOnlySqlTransaction:
        check(f"DB 수준 읽기 전용: {label}", True)
    except psycopg.ProgrammingError:  # 쓰기가 막히지 않았다면 'no results to fetch' 가 먼저 난다
        check(f"DB 수준 읽기 전용: {label}", False, "쓰기 쿼리가 실행됨")

print(f"\n== {sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
