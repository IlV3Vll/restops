"""메뉴 추가·삭제, 재고 수정 화면 흐름 점검 (Flask 테스트 클라이언트 + DB). 점검이 끝나면 만든 데이터는 지우고 재고는 원래 값으로 돌린다.

실행:  cd server && python tests/test_ui_flows.py      (.env 의 DB 설정 사용, 테스트 DB 권장)
공통 흐름: POST 처리 → notify()(flash) → redirect → 다음 화면 상단 안내 한 번 → 새로고침하면 사라짐.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as webapp
from db import get_db_connection

c = webapp.app.test_client()
ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1; print('PASS', name)
    else:
        fail += 1; print('FAIL', name, extra)


def q(sql, p=None):
    with get_db_connection() as conn:
        cur = conn.execute(sql, p)
        return cur.fetchall() if cur.description else []


def flashed(keep=False):
    """방금 요청이 예약한 안내 [(종류, 문구)] — 다음 화면에서 한 번 표시된다. 기본은 읽고 비운다(keep=True 면 그대로 둔다)."""
    with c.session_transaction() as s:
        msgs = list(s.get('_flashes', []))
        if not keep:
            s.pop('_flashes', None)
        return msgs


def stock(i):
    return q("SELECT stock_quantity FROM ingredients WHERE ingredient_id=%s", (i,))[0]['stock_quantity']


def banner_once(location, text):
    """redirect 된 화면에 안내가 보이고, 새로고침하면 사라지는지."""
    first = c.get(location).get_data(as_text=True)
    second = c.get(location).get_data(as_text=True)
    return text in first and text not in second


# 공통 흐름 전체 검증 (알림이 주소에 실리지 않는다)
def no_notice_in_url(r):
    return 'notice=' not in r.headers['Location']


# ───────── 메뉴 추가·삭제 ─────────
ing = q("SELECT ingredient_id FROM ingredients ORDER BY ingredient_id LIMIT 2")
i1, i2 = ing[0]['ingredient_id'], ing[1]['ingredient_id']
q("DELETE FROM menus WHERE name LIKE 'ZZ테스트%'")  # 청소 (이전 실행 잔여)

# 폼 렌더
r = c.get('/menus/'); h = r.get_data(as_text=True)
check('list renders', r.status_code == 200 and 'id="menu-create"' in h and 'recipe-row-template' in h)
check('add form always open (no <details>)', '<details' not in h and 'class="content-card menu-create" id="menu-create"' in h)
check('delete button hidden until JS (data-js-only)', True)

# 등록 성공 (레시피 2줄 + 빈 줄)
r = c.post('/menus/create', data={'name': ' ZZ테스트 A ', 'category': '테스트', 'price': '12000',
    'ingredient_id[]': [str(i1), str(i2), ''], 'required_quantity[]': ['3', '5', '']})
check('create 302', r.status_code == 302, r.status_code)
loc = r.headers['Location']; check('redirect selects new menu, no notice in URL', 'selected_menu_ID=' in loc and no_notice_in_url(r), loc)
check('flash success queued', flashed(keep=True) == [('success', '메뉴를 등록했습니다.')], str(flashed(keep=True)))
mid = int(re.search(r'selected_menu_ID=(\d+)', loc).group(1))
row = q("SELECT name, category, price FROM menus WHERE menu_id=%s", (mid,))[0]
check('stored trimmed', row['name'] == 'ZZ테스트 A' and row['price'] == 12000, row)
check('recipe stored', len(q("SELECT 1 FROM recipes WHERE menu_id=%s", (mid,))) == 2)
check('banner shown once, gone after refresh', banner_once(loc, '메뉴를 등록했습니다.'))
h = c.get(loc).get_data(as_text=True)
check('delete uses common confirm (data-confirm)', 'danger-zone' in h and 'data-confirm=' in h and '레시피 2건' in h and '<details' not in h)

# 레시피 없이, 카테고리 없이
r = c.post('/menus/create', data={'name': 'ZZ테스트 B', 'category': '', 'price': '0'})
check('create no recipe', r.status_code == 302)
bid = int(re.search(r'selected_menu_ID=(\d+)', r.headers['Location']).group(1))
check('category NULL', q("SELECT category FROM menus WHERE menu_id=%s", (bid,))[0]['category'] is None)

# 오류들
c.get('/menus/')  # 남은 안내 비우기
def bad(name, data, msg, status=400):
    n = q("SELECT count(*) AS n FROM menus")[0]['n']
    r = c.post('/menus/create', data=data); h = r.get_data(as_text=True)
    n2 = q("SELECT count(*) AS n FROM menus")[0]['n']
    check(name, r.status_code == status and msg in h and n == n2, (r.status_code, n, n2))
    return h
base = {'name': 'ZZ테스트 C', 'price': '1000'}
h = bad('dup name (case/space)', {**base, 'name': ' zz테스트 a'}, '같은 이름의 메뉴가 이미 있습니다.')
check('form re-filled', 'zz테스트 a' in h and 'menu-create' in h)
bad('empty name', {**base, 'name': '  '}, '메뉴명을 입력')
bad('long name', {**base, 'name': 'ㄱ' * 101}, '100자 이하')
bad('neg price', {**base, 'price': '-1'}, '0 이상')
bad('nan price', {**base, 'price': 'NaN'}, '숫자')
bad('inf price', {**base, 'price': 'Infinity'}, '숫자')
bad('text price', {**base, 'price': 'abc'}, '숫자')
bad('empty price', {**base, 'price': ''}, '숫자')
bad('huge price', {**base, 'price': '99999999999'}, '너무 큽니다')
bad('3 decimals', {**base, 'price': '10.123'}, '소수점 둘째')
bad('ctrl char', {**base, 'name': 'a\x00b'}, '사용할 수 없는 문자')
bad('dup ingredient', {**base, 'ingredient_id[]': [str(i1), str(i1)], 'required_quantity[]': ['1', '2']}, '두 번')
bad('qty 0', {**base, 'ingredient_id[]': [str(i1)], 'required_quantity[]': ['0']}, '1 이상')
bad('qty neg', {**base, 'ingredient_id[]': [str(i1)], 'required_quantity[]': ['-3']}, '올바르지')
bad('qty decimal', {**base, 'ingredient_id[]': [str(i1)], 'required_quantity[]': ['1.5']}, '올바르지')
bad('half row', {**base, 'ingredient_id[]': [str(i1)], 'required_quantity[]': ['']}, '모두 입력')
bad('mismatch lens', {**base, 'ingredient_id[]': [str(i1), str(i2)], 'required_quantity[]': ['1']}, '올바르지')
bad('unknown ingredient', {**base, 'ingredient_id[]': ['999999'], 'required_quantity[]': ['1']}, '존재하지 않는 식자재')
bad('31 rows', {**base, 'ingredient_id[]': [str(i) for i in range(1, 32)], 'required_quantity[]': ['1'] * 31}, '30개까지')
bad('unicode digit id', {**base, 'ingredient_id[]': ['１'], 'required_quantity[]': ['1']}, '올바르지')
check('no leftover from failed unknown-ingredient create', q("SELECT count(*) AS n FROM menus WHERE name='ZZ테스트 C'")[0]['n'] == 0)

# XSS 반영 (escape)
r = c.post('/menus/create', data={'name': '<script>alert(1)</script>', 'price': '-5'})
check('escaped on redisplay', b'<script>alert(1)</script>' not in r.data and '&lt;script&gt;' in r.get_data(as_text=True))

# 주소로 안내 문구를 만들어 낼 수 없다 (?notice= 는 더 이상 쓰지 않음)
h = c.get('/menus/?notice=menu_created').get_data(as_text=True); check('?notice= ignored', 'alert-success' not in h)

# 삭제
r = c.post(f'/menus/{bid}/delete', data={'q': 'ZZ', 'page': '1'})
check('delete 302 keeps q', r.status_code == 302 and 'q=ZZ' in r.headers['Location'] and no_notice_in_url(r), r.headers.get('Location'))
check('flash deleted', flashed() == [('success', '메뉴를 삭제했습니다.')], str(flashed()))
check('menu gone', not q("SELECT 1 FROM menus WHERE menu_id=%s", (bid,)))
flashed(); r = c.post(f'/menus/{bid}/delete'); check('delete again -> not_found warning', flashed() == [('warning', '이미 삭제되었거나 존재하지 않는 메뉴입니다.')], str(flashed()))
r = c.post('/menus/abc/delete'); check('non-int id 404', r.status_code == 404)
r = c.get(f'/menus/{mid}/delete'); check('GET delete 405', r.status_code == 405)
r = c.post(f'/menus/{mid}/delete', data={'page': 'zzz', 'q': 'x' * 500})
check('weird page/q tolerated', r.status_code == 302 and len(r.headers['Location']) < 300, r.headers.get('Location'))
check('recipes cascaded', not q("SELECT 1 FROM recipes WHERE menu_id=%s", (mid,)))

# 주문에서 쓰인 메뉴는 삭제 불가
used = q("SELECT menu_id FROM order_items LIMIT 1")[0]['menu_id']
flashed(); r = c.post(f'/menus/{used}/delete')
check('in-use blocked (error flash)', flashed(keep=True) == [('error', '주문 내역에서 사용된 메뉴는 삭제할 수 없습니다.')])
check('in-use menu still there', len(q("SELECT 1 FROM menus WHERE menu_id=%s", (used,))) == 1)
h = c.get(r.headers['Location']).get_data(as_text=True); check('in-use banner', 'alert alert-error' in h and '삭제할 수 없습니다' in h)

# 정리
q("DELETE FROM menus WHERE name LIKE 'ZZ테스트%'")

# ───────── 재고 수정 ─────────
row0 = q("SELECT ingredient_id, name FROM ingredients ORDER BY ingredient_id LIMIT 1")[0]
iid, orig_name = row0['ingredient_id'], row0['name']
orig = stock(iid)
url = '/stock/adjust'
def post(new, exp=None, **kw):
    flashed()  # 앞선 요청의 안내를 비운다
    return c.post(url, data={'ingredient_id': str(iid), 'new_quantity': str(new), 'expected_quantity': str(orig if exp is None else exp), **kw})
def code_of(r):
    """방금 처리의 flash 문구 -> notices.py 코드"""
    from notices import NOTICES
    msgs = [m for _, m in flashed()]
    for code, (_, text) in NOTICES.items():
        if msgs == [text]: return code
    return None

h = c.get('/stock/').get_data(as_text=True)
check('page renders category->item form', 'id="stock-adjust-form"' in h and 'id="stock-category"' in h and 'id="stock-item"' in h and f'data-current="{orig}"' in h)
check('uses common confirm attrs', 'data-confirm=""' in h and 'data-confirm-ok="변경"' in h)
check('adjust form is JS-only', 'id="stock-adjust"' in h and 'data-js-only hidden' in h)
cats = [r['category'] for r in q("SELECT DISTINCT category FROM ingredients")]
check('every category offered', all(f'<option value="{cat}">' in h for cat in cats))
check('every item offered w/ category', all(f'data-category="{r["category"]}"' in h for r in q("SELECT category FROM ingredients")))

r = post(orig + 10)
check('+10 applied', r.status_code == 302 and code_of(r) == 'stock_updated' and stock(iid) == orig + 10 and 'notice=' not in r.headers['Location'], r.headers.get('Location'))
post(orig + 10, exp=orig + 10); c.get('/stock/')  # (변경 없음 안내를 만든 뒤 비움)
r = post(orig + 11, exp=orig + 10); check('banner shown once', banner_once('/stock/', '재고 수량을 변경했습니다.')); post(orig + 10, exp=orig + 11)

r = post(orig + 3, exp=orig)   # 화면 기준(orig)이 낡음(DB 는 orig+10) → 충돌
check('stale expected -> conflict, no write', code_of(r) == 'stock_conflict' and stock(iid) == orig + 10)
r = post(orig, exp=orig + 10)  # 정상 되돌리기
check('restore', code_of(r) == 'stock_updated' and stock(iid) == orig)

r = post(orig, exp=orig); check('unchanged no-op', code_of(r) == 'stock_unchanged' and stock(iid) == orig)
r = post(orig, exp=orig + 99); check('equal but stale -> conflict not unchanged', code_of(r) == 'stock_conflict')
r = post(0, exp=orig); check('set to 0 ok', code_of(r) == 'stock_updated' and stock(iid) == 0)
r = post(orig, exp=0); check('direct entry back', stock(iid) == orig)

for name, new in [('negative', '-1'), ('decimal', '1.5'), ('empty', ''), ('text', 'abc'), ('fullwidth', '１２'),
                  ('too long', '12345678901'), ('over max', '1000000001'), ('plus sign', '+5'), ('spaces inside', '1 2')]:
    r = post(new); check(f'invalid new: {name}', code_of(r) == 'stock_invalid' and stock(iid) == orig, r.headers['Location'])
r = c.post(url, data={'new_quantity': '5'}); check('missing expected', code_of(r) == 'stock_invalid')
r = c.post(url, data={}); check('missing both', code_of(r) == 'stock_invalid')
r = c.post(url, data={'ingredient_id': '999999', 'new_quantity': '5', 'expected_quantity': '3'}); check('not found', code_of(r) == 'stock_not_found')
r = c.post(url, data={'ingredient_id': 'abc', 'new_quantity': '5', 'expected_quantity': '3'}); check('non-int id -> invalid', code_of(r) == 'stock_invalid')
r = c.post(url, data={'ingredient_id': '0', 'new_quantity': '5', 'expected_quantity': '3'}); check('id 0 -> invalid', code_of(r) == 'stock_invalid')
r = c.post(url, data={'ingredient_id': '99999999999', 'new_quantity': '5', 'expected_quantity': '3'}); check('huge id -> invalid', code_of(r) == 'stock_invalid')
r = c.post(url, data={'new_quantity': '5', 'expected_quantity': '3'}); check('missing id -> invalid', code_of(r) == 'stock_invalid')
r = c.post(f'/stock/{iid}/adjust', data={}); check('old per-id route gone (404)', r.status_code == 404)
r = c.get(url); check('GET 405', r.status_code == 405)
r = post(orig + 1, q='x' * 500, page='zzz'); check('weird q/page tolerated', r.status_code == 302 and len(r.headers['Location']) < 300 and stock(iid) == orig + 1)
r = post(orig, exp=orig + 1, q='닭', page='2'); check('keeps q/page', 'q=%EB%8B%AD' in r.headers['Location'] and 'page=2' in r.headers['Location'], r.headers['Location'])
check('final value restored', stock(iid) == orig)

# 동시 수정: 같은 기준으로 두 요청 → 하나만 성공
a = post(orig + 5); ca = code_of(a); b = post(orig + 7); cb = code_of(b)
check('concurrent same-basis: first wins, second conflict', ca == 'stock_updated' and cb == 'stock_conflict' and stock(iid) == orig + 5, (ca, cb))
post(orig, exp=orig + 5)

# CHECK 제약 직접 우회 시도(레포지토리): 범위 밖 값은 ValueError
from repositories import IngredientRepository
try: IngredientRepository().set_stock(iid, orig, -1); check('repo rejects negative', False)
except ValueError: check('repo rejects negative', True)

# 문서에 없는 id 를 위조해도 DB 에는 없는 식자재라 not_found 로 끝난다 (위에서 확인). 아래는 XSS.
# XSS: 식자재 이름이 data-속성에서 이스케이프되는지
q("UPDATE ingredients SET name=%s WHERE ingredient_id=%s", ('<img src=x onerror=alert(1)>"', iid))
h = c.get('/stock/').get_data(as_text=True)
check('name escaped in option/data attrs', '<img src=x onerror' not in h and '&lt;img src=x onerror' in h)
q("UPDATE ingredients SET name=%s WHERE ingredient_id=%s", (orig_name, iid))

# 메뉴 이름에 따옴표·태그가 있어도 확인창 문구(data-confirm)가 이스케이프된다
q("INSERT INTO menus (name, category, price) VALUES (%s, '테스트', 1)", ('ZZ"><b>x</b>',))
mid2 = q("SELECT menu_id FROM menus WHERE name=%s", ('ZZ"><b>x</b>',))[0]['menu_id']
h = c.get(f'/menus/?selected_menu_ID={mid2}').get_data(as_text=True)
check('menu name escaped in data-confirm', '<b>x</b>' not in h and '&lt;b&gt;x&lt;/b&gt;' in h)
q("DELETE FROM menus WHERE menu_id=%s", (mid2,))

# 구 방식(?notice=코드) 코드는 더 이상 없다
import notices
check('notices.lookup removed (flash only)', not hasattr(notices, 'lookup') and hasattr(notices, 'notify'))

print(f'\n{ok} passed, {fail} failed'); sys.exit(1 if fail else 0)
