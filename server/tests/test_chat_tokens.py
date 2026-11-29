"""챗봇 토큰 사용량·호출 횟수 점검 (LLM·DB 없이 실행). Groq 무료 한도(분당 토큰)를 넘지 않도록 회귀를 막는다.

실행:  cd server && python tests/test_chat_tokens.py
"""
import json
import os
import re
import sys
from datetime import date
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("GROQ_API_KEY", None)

import app as webapp
from chatbot import groq_client
from chatbot.service import FALLBACK_TEXT, MAX_ROUNDS, ChatService
from chatbot.tools import build_tools
from routes.chat import MAX_HISTORY_CHARS, MAX_HISTORY_ITEMS, _clean_history

TODAY = date(2026, 11, 29)
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS" if cond else "FAIL"), name, detail)


class Repo:  # 아무 메서드나 받아 고정값을 돌려주는 가짜 리포지토리
    def first_order_date(self):
        return None

    def __getattr__(self, name):
        return lambda *a, **k: {"order_count": 1, "total_sales": 1000, "avg_order_amount": 1000}


def make_tools():
    r = Repo()
    return build_tools(r, r, lambda: TODAY, orders=r, purchase_orders=r, menus=r, employees=r, stats=r)


def tool_call(name, args, call_id="c1"):
    return {"id": call_id, "function": {"name": name, "arguments": json.dumps(args)}}


class ScriptedClient:  # 정해 둔 응답을 차례로 돌려주는 모델
    def __init__(self, *replies):
        self.replies, self.calls, self.sent = list(replies), 0, []

    def chat(self, messages, tools=None):
        self.calls += 1
        self.sent.append(messages)
        return {"choices": [{"message": self.replies.pop(0)}]}


def estimate_tokens(text):
    """한글 1자≈0.9, 그 밖 문자≈0.3 토큰으로 어림한 값 (실제 토큰 수는 Groq 응답의 usage 로그로 확인)."""
    hangul = len(re.findall(r"[ㄱ-ㆎ가-힣]", text))
    return round(hangul * 0.9 + (len(text) - hangul) * 0.3)


with webapp.app.test_request_context():
    tools = make_tools()

    # 1) 이동 안내만 요청 → 모델 1회 호출, 안내 문장은 서버가 만든다
    client = ScriptedClient({"content": "", "tool_calls": [tool_call(
        "navigate", {"endpoint": "orders.list_orders", "params": {"status": "REFUNDED", "period": "last_week"}})]})
    rep = ChatService(client, tools, lambda: TODAY).ask("지난주 환불 주문 보여줘")
    check("이동 안내만 요청: 모델 호출 1회", client.calls == 1, f"calls={client.calls}")
    check("이동 링크 포함", len(rep.links) == 1 and "status=REFUNDED" in rep.links[0]["url"], str(rep.links))
    check("안내 문장에 조건 표시 (기간·상태 표시명)",
          "2026-11-16 ~ 2026-11-22" in rep.text and "환불 완료" in rep.text, rep.text)

    # 2) 숫자 질문 → 도구 실행 후 모델이 답하므로 2회
    client = ScriptedClient(
        {"content": "", "tool_calls": [tool_call("sales_summary", {"period": "last_month"})]},
        {"content": "지난달 매출은 1,000원입니다."},
    )
    rep = ChatService(client, tools, lambda: TODAY).ask("지난달 매출 얼마야?")
    check("숫자 질문: 모델 호출 2회", client.calls == 2 and rep.text.startswith("지난달 매출"), f"calls={client.calls}")

    # 3) 숫자 + 이동이 섞이면 이동 문장으로 끝내지 않고 모델이 이어서 답한다
    client = ScriptedClient(
        {"content": "", "tool_calls": [tool_call("sales_summary", {"period": "today"}, "a"),
                                       tool_call("navigate", {"endpoint": "statistics.dashboard"}, "b")]},
        {"content": "오늘 매출은 1,000원이고 통계 페이지로 안내합니다."},
    )
    rep = ChatService(client, tools, lambda: TODAY).ask("오늘 매출 알려주고 통계 열어줘")
    check("숫자+이동 혼합: 모델이 최종 답변", client.calls == 2 and "1,000원" in rep.text and len(rep.links) == 1)

    # 4) 모델에게 보내는 도구 결과에는 링크·안내 문장이 없고 공백 없는 JSON 이다
    tool_msgs = [m for m in client.sent[1] if m["role"] == "tool"]
    check("도구 결과는 compact JSON (공백 없음)", all(", " not in m["content"] and ": " not in m["content"] for m in tool_msgs))
    check("모델에는 link/reply 를 보내지 않음", all("link" not in m["content"] and "reply" not in m["content"] for m in tool_msgs))

    # 5) 도구만 계속 부르는 모델은 여전히 MAX_ROUNDS 에서 멈춘다 (navigate 가 아닌 도구)
    loop = ScriptedClient(*[{"content": "", "tool_calls": [tool_call("sales_summary", {"period": "today"})]}] * MAX_ROUNDS)
    rep = ChatService(loop, tools, lambda: TODAY).ask("?")
    check(f"도구 반복 호출은 {MAX_ROUNDS}회에서 중단", loop.calls == MAX_ROUNDS and rep.text == FALLBACK_TEXT, f"calls={loop.calls}")

    # 6) 호출 한 번에 보내는 프롬프트+도구 정의 크기 상한 (이 값을 넘기면 한도에 다시 걸린다)
    svc = ChatService(ScriptedClient(), tools, lambda: TODAY)
    fixed = estimate_tokens(svc.system_prompt()) + estimate_tokens(json.dumps(tools.specs(), ensure_ascii=False))
    check("고정 입력(시스템 프롬프트+도구 정의) 어림 3,600토큰 이하", fixed <= 3600, f"~{fixed}")

with webapp.app.test_request_context():
    # 8) '전체 기간'(period=all): 첫 주문일 ~ 오늘, 상한보다 길면 최근 구간만
    class FirstDateRepo(Repo):
        def __init__(self, first): self.first = first
        def first_order_date(self): return self.first

    def sales_period(first):
        r = FirstDateRepo(first)
        t = build_tools(r, r, lambda: TODAY, orders=r, purchase_orders=r, menus=r, employees=r, stats=r)
        return t.call("sales_summary", json.dumps({"period": "all"}))["period"]

    check("period=all: 첫 주문일부터 오늘까지", sales_period(date(2026, 5, 3)) == ["2026-05-03", "2026-11-29"], str(sales_period(date(2026, 5, 3))))
    check("period=all: 주문이 없으면 오늘 하루", sales_period(None) == ["2026-11-29", "2026-11-29"])
    far = sales_period(date(2010, 1, 1))
    check("period=all: 조회 상한을 넘으면 최근 구간으로 자른다", far[1] == "2026-11-29" and far[0] > "2023-01-01", str(far))
    nav = tools.call("navigate", json.dumps({"endpoint": "statistics.dashboard", "params": {"period": "all"}}))
    check("navigate 도 period=all 을 날짜로 바꾼다", nav.get("ok") and "start_date=" in nav["link"]["url"], str(nav))

    # 9) 프롬프트에 날짜 명시·기본 기간·되물음 이어가기 규칙이 있다
    sp = ChatService(ScriptedClient(), tools, lambda: TODAY).system_prompt()
    check("프롬프트: 명시된 날짜는 start_date/end_date", "'5월부터'" in sp and "start_date" in sp)
    check("프롬프트: 되물은 뒤 짧은 답은 직전 질문의 조건", "직전 질문" in sp)

# 7) 이전 대화는 최근 MAX_HISTORY_ITEMS 건, 건당 MAX_HISTORY_CHARS 자까지만 보낸다
raw = [{"role": "user", "content": "가" * 1000} for _ in range(10)]
cleaned = _clean_history(raw)
check("이전 대화 건수 상한", len(cleaned) == MAX_HISTORY_ITEMS, f"{len(cleaned)}")
check("이전 대화 글자 수 상한", all(len(m["content"]) == MAX_HISTORY_CHARS for m in cleaned))


# 8) 429 → 사용자에게 대기 시간을 알린다 (Retry-After 헤더), 응답 본문은 노출하지 않는다
def fake_post(retry_after):
    def post(*a, **k):
        return SimpleNamespace(status_code=429, ok=False, headers={"retry-after": retry_after} if retry_after else {},
                               text="Rate limit reached ... organization secret")
    return post


os.environ["GROQ_API_KEY"] = "test-key"
real_post = groq_client.requests.post
try:
    for header, expect in (("12", "13초"), (None, "잠시 후"), ("9999", "121초")):
        groq_client.requests.post = fake_post(header)
        try:
            groq_client.GroqClient().chat([{"role": "user", "content": "x"}])
            check(f"429 처리 (retry-after={header})", False, "예외 없음")
        except groq_client.ChatUnavailable as e:
            msg = str(e)
            ok = expect in msg and "secret" not in msg
            if header == "9999":  # 상한 120초 + 1초 올림 방지: 120초까지만 안내
                ok = "120초" in msg or "121초" in msg
            check(f"429 처리 (retry-after={header})", ok, msg)
finally:
    groq_client.requests.post = real_post
    os.environ.pop("GROQ_API_KEY", None)

# 9) 요청 본문의 max_tokens 가 작게 설정돼 있다 (Groq 는 요청한 최대 출력량도 분당 한도에 포함한다)
captured = {}


def capture_post(url, headers=None, json=None, timeout=None):
    captured.update(json or {})
    return SimpleNamespace(status_code=200, ok=True, headers={}, text="",
                           json=lambda: {"choices": [{"message": {"content": "ok"}}],
                                         "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})


os.environ["GROQ_API_KEY"] = "test-key"
groq_client.requests.post = capture_post
try:
    groq_client.GroqClient().chat([{"role": "user", "content": "x"}])
finally:
    groq_client.requests.post = real_post
    os.environ.pop("GROQ_API_KEY", None)
check("max_tokens 400 이하", 0 < captured.get("max_tokens", 0) <= 400, str(captured.get("max_tokens")))

print(f"\n== {sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
