from flask import Blueprint, request

from repositories import IngredientRepository, Page
from ._common import render_query_page

bp = Blueprint('stock', __name__, url_prefix='/stock')
repo = IngredientRepository()


@bp.route('/', methods=['GET'])
def list_ingredients():
    keyword = request.args.get('q', '').strip()
    page = Page.from_args(request.args)

    return render_query_page(
        'stock.html',
        queries={'ingredients': lambda: repo.search(keyword, page)},
        search_query=keyword,
    )