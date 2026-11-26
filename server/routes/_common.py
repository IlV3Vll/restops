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

from repositories import OrderFilter, OrderQueryRepository, Page, PagedResult
from statuses import StatusOptions, status_values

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
    조회 함수가 PagedResult 를 돌려주면 목록(items)은 해당 변수명으로, 페이지 정보는 `pager` 로 전달한다.
    (templates/components/macros.html 의 pagination 매크로가 pager 를 사용한다)
    조회가 실패하면 해당 변수는 빈 리스트가 되고, 템플릿에는 error_message 가 전달된다.
    (base.html 이 error_message 를 공통 배너로 표시한다)
    """
    results: dict[str, Any] = {}
    error_message = None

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
            error_message = DB_ERROR_MESSAGE

    return render_template(template, error_message=error_message, **results, **context)


def render_order_page(
    template: str,
    repo: OrderQueryRepository,
    status_options: StatusOptions,
    *,
    error_message: str | None = None,
) -> str:
    """주문/발주처럼 '필터 목록 + 선택 건 상세' 구조를 가진 화면용.

    OrderQueryRepository 규약을 따르는 레포지토리라면 어떤 것이든 넘길 수 있다.
    status_options 는 화면 계층(statuses.py)의 상태 목록으로, <select> 와 입력값 검증에 쓰인다.
    템플릿에는 orders, order_items, flt, pager, status_options, selected_order_ID, error_message 가 전달된다.
    """
    flt = OrderFilter.from_args(request.args)
    page = Page.from_args(request.args)
    selected_id = request.args.get("selected_order_ID", type=int)
    pager: PagedResult | None = None
    orders: list[dict] = []
    order_items: list[dict] = []

    try:
        flt.validate(status_values(status_options))
        pager = repo.search(flt, page)
        orders = pager.items

        # 목록이 페이지로 나뉘므로, 현재 페이지가 아니라 '존재하는 건' 이면 상세를 보여 준다
        if selected_id is not None and repo.exists(selected_id):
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
        pager=pager,
        status_options=status_options,
        selected_order_ID=selected_id,
        error_message=error_message,
    )