import logging

from flask import Blueprint, redirect, request, url_for

from notices import notify
from repositories import IngredientRepository, MenuDraft, MenuInUseError, MenuRepository, Page
from ._common import render_query_page

logger = logging.getLogger(__name__)

bp = Blueprint('menus', __name__, url_prefix='/menus')
repo = MenuRepository()
ingredient_repo = IngredientRepository()


def _render_list(error_message: str | None = None, form: dict | None = None) -> str:
    """메뉴 화면(목록 + 레시피 + 등록 폼). 등록 실패 시에는 입력값(form)을 채워 같은 화면을 다시 그린다."""
    keyword = request.args.get('q', '').strip()[:50]
    page = Page.from_args(request.args)
    selected_id = request.args.get('selected_menu_ID', type=int)

    queries = {
        'menus': lambda: repo.search(keyword, page),
        'ingredient_options': ingredient_repo.options,  # 레시피 행의 식자재 선택 목록
    }
    if selected_id is not None:  # 메뉴를 선택했을 때만 상세(레시피)를 조회
        queries['selected_menu'] = lambda: repo.find(selected_id)
        queries['recipe'] = lambda: repo.find_recipe(selected_id)

    return render_query_page(
        'menus.html',
        queries=queries,
        error_message=error_message,
        search_query=keyword,
        selected_menu_ID=selected_id,
        form=form,
    )


@bp.route('/', methods=['GET'])
def list_menus():
    return _render_list()


@bp.route('/create', methods=['POST'])
def create_menu():
    form = request.form
    try:
        draft = MenuDraft.from_fields(
            form.get('name'),
            form.get('category'),
            form.get('price'),
            form.getlist('ingredient_id[]'),
            form.getlist('required_quantity[]'),
        )
        menu_id = repo.create(draft)
    except ValueError as e:  # 입력값 오류 → 사유와 함께 입력값을 유지한 채 화면 다시 표시
        return _render_list(str(e), form=_form_values(form)), 400
    except Exception:
        logger.exception("메뉴 등록 실패")
        return _render_list("메뉴 등록 중 오류가 발생했습니다.", form=_form_values(form)), 500

    # 새 메뉴를 바로 선택해 레시피까지 보여 준다 (새로고침해도 중복 등록되지 않도록 PRG)
    notify('menu_created')
    return redirect(url_for('menus.list_menus', selected_menu_ID=menu_id))


@bp.route('/<int:menu_id>/delete', methods=['POST'])
def delete_menu(menu_id: int):
    # 삭제 후에도 보던 검색어·페이지를 유지한다 (잘못된 값은 버림)
    keep = {
        'q': request.form.get('q', '').strip()[:50] or None,
        'page': Page.from_args(request.form).query_value(),
    }
    try:
        deleted = repo.delete(menu_id)
    except MenuInUseError:
        notify('menu_in_use')
        return redirect(url_for('menus.list_menus', selected_menu_ID=menu_id, **keep))
    except Exception:
        logger.exception("메뉴 삭제 실패: %s", menu_id)
        return _render_list("메뉴 삭제 중 오류가 발생했습니다."), 500

    notify('menu_deleted' if deleted else 'menu_not_found')
    return redirect(url_for('menus.list_menus', **keep))


def _form_values(form) -> dict:
    """실패한 등록 폼을 다시 채우기 위한 입력값. 레시피는 (식자재 ID, 필요량) 줄 목록."""
    ids, qtys = form.getlist('ingredient_id[]'), form.getlist('required_quantity[]')
    return {
        'name': form.get('name', ''),
        'category': form.get('category', ''),
        'price': form.get('price', ''),
        'recipe': list(zip(ids, qtys))[:30],
    }
