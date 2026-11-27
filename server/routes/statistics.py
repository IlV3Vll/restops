from datetime import datetime

from flask import Blueprint, request

from repositories import StatisticsRepository
from ._common import render_query_page

bp = Blueprint("statistics", __name__, url_prefix="/statistics")
repo = StatisticsRepository()


@bp.route("/", methods=["GET"])
def dashboard():
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    period = request.args.get("period", "day")
    sort_order = request.args.get("sort_order", "asc")

    norm_period = period if period in ("day", "week", "month") else "day"
    norm_sort = sort_order if sort_order in ("asc", "desc") else "asc"

    try:
        selected_menus = [int(menu_id) for menu_id in request.args.getlist("menu_id")]
    except ValueError:
        selected_menus = []

    queries = {"menus": repo.list_menus}
    error_message = None
    extra_defaults = {}

    try:
        if start_date:
            datetime.strptime(start_date, "%Y-%m-%d")
        if end_date:
            datetime.strptime(end_date, "%Y-%m-%d")
        if start_date and end_date and start_date > end_date:
            raise ValueError("시작일은 종료일보다 늦을 수 없습니다.")
    except ValueError as e:
        error_message = str(e)
        extra_defaults = {
            "menu_statistics": [],
            "daily_menu_statistics": [],
            "ranking_statistics": [],
            "total_sales": 0,
            "total_quantity": 0,
            "total_cost": 0,
        }
    else:
        base_filters = {
            "start_date": start_date,
            "end_date": end_date,
            "selected_menus": selected_menus,
            "period": norm_period,
        }
        queries.update({
            "menu_statistics": lambda: repo.menu_statistics(**base_filters),
            "ranking_statistics": lambda: repo.ranking_statistics(**base_filters, sort_order=norm_sort),
            "daily_menu_statistics": lambda: repo.daily_menu_statistics(**base_filters, sort_order=norm_sort),
            "total_sales": lambda: repo.sales_summary(**base_filters)["total_sales"],
            "total_quantity": lambda: repo.sales_summary(**base_filters)["total_quantity"],
            "total_cost": lambda: repo.total_cost(start_date=start_date, end_date=end_date),
        })

    return render_query_page(
        "statistics.html",
        queries=queries,
        error_message=error_message,
        start_date=start_date,
        end_date=end_date,
        selected_menus=selected_menus,
        period=norm_period,
        sort_order=norm_sort,
        active_menu="statistics",
        **extra_defaults,
    )
