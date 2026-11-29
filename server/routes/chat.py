import logging

from flask import Blueprint, jsonify, request

from chatbot import ChatUnavailable, RateLimiter, build_default_service

logger = logging.getLogger(__name__)

bp = Blueprint('chat', __name__, url_prefix='/chat')

service = build_default_service()
limiter = RateLimiter(limit=20, window_seconds=60)  # IP 당 분당 20회

MAX_MESSAGE_CHARS = 500
MAX_HISTORY_ITEMS = 4      # 이전 대화는 매 호출마다 토큰으로 계산되므로 최근 2턴만 보낸다
MAX_HISTORY_CHARS = 300     # 이전 대화 한 건당 글자 수 상한


def _clean_history(raw) -> list[dict]:
    """클라이언트가 보낸 이전 대화를 정제한다. user/assistant 의 문자열 메시지만 허용 (system/tool 위조 차단)."""
    if not isinstance(raw, list):
        return []
    cleaned = []
    for item in raw[-MAX_HISTORY_ITEMS:]:
        if (isinstance(item, dict)
                and item.get('role') in ('user', 'assistant')
                and isinstance(item.get('content'), str)
                and item['content'].strip()):
            cleaned.append({'role': item['role'], 'content': item['content'][:MAX_HISTORY_CHARS]})
    return cleaned


@bp.route('/ask', methods=['POST'])
def ask():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="요청 형식이 올바르지 않습니다."), 400

    message = payload.get('message')
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="질문을 입력해 주세요."), 400
    message = message.strip()
    if len(message) > MAX_MESSAGE_CHARS:
        return jsonify(error=f"질문은 {MAX_MESSAGE_CHARS}자 이내로 입력해 주세요."), 400

    if not limiter.allow(request.remote_addr or 'unknown'):
        return jsonify(error="요청이 너무 많습니다. 잠시 후 다시 시도해 주세요."), 429

    try:
        reply = service.ask(message, _clean_history(payload.get('history')))
    except ChatUnavailable as e:
        return jsonify(error=str(e)), 503
    except Exception:
        logger.exception("챗봇 처리 실패")
        return jsonify(error="챗봇 처리 중 오류가 발생했습니다."), 500

    return jsonify(reply.to_dict())
