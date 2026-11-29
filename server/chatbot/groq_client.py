"""Groq Chat Completions(OpenAI 호환) 얇은 HTTP 클라이언트.

환경변수
  GROQ_API_KEY : 필수
  GROQ_MODEL   : 선택 (기본 llama-3.3-70b-versatile — 도구 호출 지원 모델이어야 한다)
값은 호출 시점에 읽는다. (db.py 가 .env 를 로드한 뒤라면 import 순서와 무관)
"""
from __future__ import annotations

import logging
import os

import requests

logger = logging.getLogger(__name__)

API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"
MAX_OUTPUT_TOKENS = 400


class ChatUnavailable(Exception):
    """챗봇을 사용할 수 없을 때. 메시지는 사용자에게 그대로 보여줘도 안전한 문장이다."""


class GroqClient:
    def __init__(self, timeout: float = 20.0):
        self.timeout = timeout

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ChatUnavailable("챗봇이 아직 설정되지 않았습니다. (GROQ_API_KEY 필요)")

        payload: dict = {
            "model": os.getenv("GROQ_MODEL", DEFAULT_MODEL),
            "messages": messages,
            "temperature": 0,  # 안내/집계 답변이므로 일관성 우선
            "max_tokens": MAX_OUTPUT_TOKENS,  # 답은 2~4문장. Groq 는 요청한 최대 출력량도 분당 토큰 한도에 포함해 계산한다
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            resp = requests.post(
                API_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException:
            logger.exception("Groq 연결 실패")
            raise ChatUnavailable("챗봇 서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.") from None

        if resp.status_code == 429:
            wait = _retry_after_seconds(resp)
            logger.warning("Groq 한도 초과(429): retry-after=%s", wait)
            hint = f" 약 {wait}초 후 " if wait else " 잠시 후 "
            raise ChatUnavailable(f"챗봇 사용량 한도(분당 토큰)에 도달했습니다.{hint}다시 시도해 주세요.")
        if not resp.ok:
            # 응답 본문은 로그에만 남기고 사용자에게는 노출하지 않는다 (키는 절대 로그에 남기지 않음)
            logger.error("Groq 오류 %s: %s", resp.status_code, resp.text[:300])
            raise ChatUnavailable("챗봇 응답 중 오류가 발생했습니다.")

        try:
            data = resp.json()
        except ValueError:
            raise ChatUnavailable("챗봇 응답 형식이 올바르지 않습니다.") from None
        usage = data.get("usage") if isinstance(data, dict) else None
        if isinstance(usage, dict):  # 질문당 토큰 사용량을 로그로 확인할 수 있게 한다 (프롬프트·도구 크기 조정용)
            logger.info("Groq 토큰 사용: prompt=%s completion=%s total=%s",
                        usage.get("prompt_tokens"), usage.get("completion_tokens"), usage.get("total_tokens"))
        return data


def _retry_after_seconds(resp) -> int | None:
    """429 응답이 알려 준 대기 시간(초). 없거나 이상하면 None. (사용자에게 보여 줄 값이라 상한을 둔다)"""
    try:
        value = float(resp.headers.get("retry-after", ""))
    except (TypeError, ValueError):
        return None
    return min(int(value) + 1, 120) if value > 0 else None
