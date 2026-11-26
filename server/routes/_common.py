"""라우트 공통 렌더링 인터페이스.

모든 화면이 반복하던 흐름
    커넥션 열기 → SQL 실행 → 예외 처리 → 커넥션 닫기 → render_template
을 이 모듈로 모아, 각 라우트는 '무엇을 조회해서 어떤 템플릿에 넘길지'만 선언한다.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from flask import render_template

from repositories import PagedResult

logger = logging.getLogger(__name__)

DB_ERROR_MESSAGE = "데이터를 조회하는 중 오류가 발생했습니다."


def render_query_page(
    template: str,
    *,
    queries: Mapping[str, Callable[[], Any]],
    error_message: str | None = None,
    **context: Any,
) -> str:
    """조회 화면 공통 렌더링.

    queries       : {템플릿 변수명: 인자 없는 조회 함수}
    error_message : 호출자가 이미 알고 있는 사유(입력값 검증 실패 등). 있으면 그대로 화면에 표시한다.
    조회 함수가 PagedResult 를 돌려주면 목록(items)은 해당 변수명으로, 페이지 정보는 `pager` 로 전달한다.
    (templates/components/macros.html 의 pagination 매크로가 pager 를 사용한다)
    조회가 실패하면 해당 변수는 빈 리스트가 되고, 호출자가 넘긴 메시지가 없으면 공통 오류 문구가 표시된다.
    (base.html 이 error_message 를 공통 배너로 표시한다)
    """
    results: dict[str, Any] = {}

    for key, query in queries.items():
        try:
            value = query()
            if isinstance(value, PagedResult):
                results[key] = value.items
                results["pager"] = value
            else:
                results[key] = value
        except Exception:
            logger.exception("DB 조회 실패: %s", key)
            results[key] = []
            error_message = error_message or DB_ERROR_MESSAGE  # 호출자가 넘긴 구체적 메시지가 우선

    return render_template(template, error_message=error_message, **results, **context)
