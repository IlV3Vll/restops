from flask import Blueprint, request

from repositories import MenuRepository, Page
from ._common import render_query_page

bp = Blueprint('menus', __name__, url_prefix='/menus')
repo = MenuRepository()


@bp.route('/', methods=['GET'])
def list_menus():
    keyword = request.args.get('q', '').strip()[:50]
    page = Page.from_args(request.args)
    selected_id = request.args.get('selected_menu_ID', type=int)

    queries = {'menus': lambda: repo.search(keyword, page)}
    if selected_id is not None:  # 메뉴를 선택했을 때만 상세(레시피)를 조회
        queries['selected_menu'] = lambda: repo.find(selected_id)
        queries['recipe'] = lambda: repo.find_recipe(selected_id)

    return render_query_page(
        'menus.html',
        queries=queries,
        search_query=keyword,
        selected_menu_ID=selected_id,
    )
