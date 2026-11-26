from flask import Blueprint, request

from repositories import IngredientRepository
from ._common import render_query_page

bp = Blueprint('stock', __name__, url_prefix='/stock')
repo = IngredientRepository()


@bp.route('/', methods=['GET'])
def list_ingredients():
    keyword = request.args.get('q', '').strip()

    return render_query_page(
        'stock.html',
        queries={'ingredients': lambda: repo.search(keyword)},
        search_query=keyword,
    )
