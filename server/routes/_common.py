"""라우트 공통 렌더링 인터페이스.

모든 화면이 반복하던 흐름
    커넥션 열기 → SQL 실행 → 예외 처리 → 커넥션 닫기 → render_template
을 이 모듈로 모아, 각 라우트는 '무엇을 조회해서 어떤 템플릿에 넘길지'만 선언한다.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from flask import render_template, request

from repositories import OrderFilter, OrderQueryRepository

logger = logging.getLogger(__name__)

DB_ERROR_MESSAGE = "데이터를 조회하는 중 오류가 발생했습니다."


def render_query_page(
    template: str,
    *,
    queries: Mapping[str, Callable[[], Any]],
    **context: Any,
) -> str:
    """단순 조회 화면용.

    queries : {템플릿 변수명: 인자 없는 조회 함수}
    조회가 실패하면 해당 변수는 빈 리스트가 되고, 템플릿에는 error_message 가 전달된다.
    (base.html 이 error_message 를 공통 배너로 표시한다)
    """
    results: dict[str, Any] = {}
    error_message = None

    for key, query in queries.items():
        try:
            results[key] = query()
        except Exception:
            logger.exception("DB 조회 실패: %s", key)
            results[key] = []
            error_message = DB_ERROR_MESSAGE

    return render_template(template, error_message=error_message, **results, **context)


def render_data_page(
    template: str,
    query: Callable[[], Mapping[str, Any]],
    **context: Any,
) -> str:
    """저장소가 템플릿 데이터 묶음을 반환하는 조회 화면용."""
    try:
        results = query()
    except ValueError as e:
        results = {}
        if not context.get("error_message"):
            context["error_message"] = str(e)
    except Exception:
        logger.exception("페이지 데이터 조회 실패: %s", template)
        results = {}
        if not context.get("error_message"):
            context["error_message"] = DB_ERROR_MESSAGE

    template_context = {**context, **results}
    return render_template(template, **template_context)


def render_order_page(
    template: str,
    repo: OrderQueryRepository,
    *,
    error_message: str | None = None,
) -> str:
    """주문/발주처럼 '필터 목록 + 선택 건 상세' 구조를 가진 화면용.

    OrderQueryRepository 규약을 따르는 레포지토리라면 어떤 것이든 넘길 수 있다.
    템플릿에는 orders, order_items, flt, status_options, selected_order_ID, error_message 가 전달된다.
    """
    flt = OrderFilter.from_args(request.args)
    selected_id = request.args.get("selected_order_ID", type=int)
    orders: list[dict] = []
    order_items: list[dict] = []

    try:
        flt.validate(repo.allowed_statuses)
        orders = repo.search(flt)

        # 현재 목록에 있는 주문만 상세 조회 (필터 밖의 번호는 무시)
        if selected_id is not None and any(o["order_id"] == selected_id for o in orders):
            order_items = repo.find_items(selected_id)
        else:
            selected_id = None

    except ValueError as e:  # 검증 실패 → 사용자에게 사유 표시
        error_message = str(e)
        selected_id = None
    except Exception:
        logger.exception("DB 조회 실패: %s", type(repo).__name__)
        error_message = error_message or DB_ERROR_MESSAGE  # 호출자가 넘긴 구체적 메시지가 우선
        selected_id = None

    return render_template(
        template,
        orders=orders,
        order_items=order_items,
        flt=flt,
        status_options=repo.status_options,
        selected_order_ID=selected_id,
        error_message=error_message,
    )
