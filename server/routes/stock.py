import logging

from flask import Blueprint, redirect, request, url_for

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
        queries={'ingredients': lambda: repo.search(keyword, page)},
        error_message=error_message,
        search_query=keyword,
        max_stock=MAX_STOCK_QUANTITY,
    )


@bp.route('/', methods=['GET'])
def list_ingredients():
    return _render_list()


@bp.route('/<int:ingredient_id>/adjust', methods=['POST'])
def adjust_stock(ingredient_id: int):
    """재고 수량을 new_quantity 로 바꾼다. 화면에서 본 수량(expected_quantity)과 다르면 거부한다.

    +1/-10 같은 증감 버튼은 화면(JS)이 계산해 '바뀔 최종 수량'만 보낸다. 서버는 최종 수량과 기준 수량만 믿는다.
    """
    keep = {  # 처리 후에도 보던 검색어·페이지를 유지
        'q': request.form.get('q', '').strip()[:50] or None,
        'page': Page.from_args(request.form).query_value(),
        '_anchor': f'ingredient-{ingredient_id}',
    }

    expected = _parse_quantity(request.form.get('expected_quantity'))
    new = _parse_quantity(request.form.get('new_quantity'))
    if expected is None or new is None:
        return redirect(url_for('stock.list_ingredients', notice='stock_invalid', **keep))
    try:
        outcome = repo.set_stock(ingredient_id, expected, new)
    except Exception:
        logger.exception("재고 수정 실패: %s", ingredient_id)
        return _render_list("재고를 수정하는 중 오류가 발생했습니다."), 500

    return redirect(url_for('stock.list_ingredients', notice=f'stock_{outcome}', **keep))


def _parse_quantity(raw: str | None) -> int | None:
    """0 이상 MAX_STOCK_QUANTITY 이하의 정수 문자열만 허용 (부호·소수점·전각 숫자 거부)."""
    raw = (raw or '').strip()
    if not (raw.isascii() and raw.isdigit() and len(raw) <= 10):
        return None
    value = int(raw)
    return value if value <= MAX_STOCK_QUANTITY else None
