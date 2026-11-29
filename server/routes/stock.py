import logging

from flask import Blueprint, redirect, request, url_for

from notices import notify
from repositories import MAX_STOCK_QUANTITY, IngredientRepository, Page
from ._common import render_query_page

logger = logging.getLogger(__name__)

bp = Blueprint('stock', __name__, url_prefix='/stock')
repo = IngredientRepository()


def _render_list(error_message: str | None = None) -> str:
    keyword = request.args.get('q', '').strip()
    page = Page.from_args(request.args)

    return render_query_page(
        'stock.html',
        queries={
            'ingredients': lambda: repo.search(keyword, page),
            'adjust_options': repo.adjust_options,  # 재고 수정 폼의 카테고리·품목 선택 목록
        },
        error_message=error_message,
        search_query=keyword,
        max_stock=MAX_STOCK_QUANTITY,
    )


@bp.route('/', methods=['GET'])
def list_ingredients():
    return _render_list()


@bp.route('/adjust', methods=['POST'])
def adjust_stock():
    """선택한 식자재(ingredient_id)의 재고를 new_quantity 로 바꾼다. 화면에서 본 수량(expected_quantity)과 다르면 거부한다.

    +1/-10 같은 증감 버튼은 화면(JS)이 계산해 '바뀔 최종 수량'만 보낸다. 서버는 최종 수량과 기준 수량만 믿는다.
    결과는 notify() 로 다음 화면 상단에 한 번 알린다 (메뉴 추가·삭제와 같은 흐름).
    """
    keep = {  # 처리 후에도 보던 검색어·페이지를 유지
        'q': request.form.get('q', '').strip()[:50] or None,
        'page': Page.from_args(request.form).query_value(),
    }

    ingredient_id = _parse_id(request.form.get('ingredient_id'))
    expected = _parse_quantity(request.form.get('expected_quantity'))
    new = _parse_quantity(request.form.get('new_quantity'))
    if ingredient_id is None or expected is None or new is None:
        notify('stock_invalid')
        return redirect(url_for('stock.list_ingredients', **keep))
    try:
        outcome = repo.set_stock(ingredient_id, expected, new)
    except Exception:
        logger.exception("재고 수정 실패: %s", ingredient_id)
        return _render_list("재고를 수정하는 중 오류가 발생했습니다."), 500

    notify(f'stock_{outcome}')
    return redirect(url_for('stock.list_ingredients', **keep))


def _parse_quantity(raw: str | None) -> int | None:
    """0 이상 MAX_STOCK_QUANTITY 이하의 정수 문자열만 허용 (부호·소수점·전각 숫자 거부)."""
    raw = (raw or '').strip()
    if not (raw.isascii() and raw.isdigit() and len(raw) <= 10):
        return None
    value = int(raw)
    return value if value <= MAX_STOCK_QUANTITY else None


def _parse_id(raw: str | None) -> int | None:
    """양의 정수 번호 (PostgreSQL INT 범위 안)."""
    raw = (raw or '').strip()
    if not (raw.isascii() and raw.isdigit() and len(raw) <= 10):
        return None
    value = int(raw)
    return value if 1 <= value <= 2_147_483_647 else None
