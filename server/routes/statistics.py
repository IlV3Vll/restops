from flask import Blueprint, request

from repositories import StatisticRepository
from ._common import render_data_page

bp = Blueprint("statistics", __name__, url_prefix="/statistics")
repo = StatisticRepository()


@bp.route("/", methods=["GET"])
def dashboard():
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    period = request.args.get("period", "day")
    sort_order = request.args.get("sort_order", "asc")

    try:
        selected_menus = [int(menu_id) for menu_id in request.args.getlist("menu_id")]
    except ValueError:
        selected_menus = []

    return render_data_page(
        "statistics.html",
        lambda: repo.dashboard(
            start_date=start_date,
            end_date=end_date,
            selected_menus=selected_menus,
            period=period,
            sort_order=sort_order,
        ),
        start_date=start_date,
        end_date=end_date,
        selected_menus=selected_menus,
        period=period if period in ("day", "week", "month") else "day",
        sort_order=sort_order if sort_order in ("asc", "desc") else "asc",
        menus=[],
        menu_statistics=[],
        period_statistics=[],
        ranking_statistics=[],
        daily_menu_statistics=[],
        total_sales=0,
        total_cost=0,
        total_quantity=0,
        error_message=None,
        active_menu="statistics",
    )
