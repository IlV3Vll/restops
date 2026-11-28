from flask import Blueprint, request

from repositories import StatisticsRepository, StatsFilter
from repositories.filters import SORT_ORDER_OPTIONS, STATS_PERIOD_OPTIONS
from ._common import render_query_page

bp = Blueprint("statistics", __name__, url_prefix="/statistics")
repo = StatisticsRepository()


@bp.route("/", methods=["GET"])
def dashboard():
    flt = StatsFilter.from_args(request.args)

    queries = {"categories": repo.list_categories}
    error_message = None
    extra_defaults = {}

    try:
        flt.validate()
    except ValueError as e:  # 잘못된 조건 → 통계는 조회하지 않고 사유만 표시 (카테고리 체크박스 목록은 유지)
        error_message = str(e)
        extra_defaults = {
            "menu_statistics": [],
            "daily_menu_statistics": [],
            "total_sales": 0,
            "total_order_count": 0,
            "total_cost": 0,
        }
    else:
        queries.update({
            "menu_statistics": lambda: repo.menu_statistics(flt),
            "daily_menu_statistics": lambda: repo.daily_menu_statistics(flt),
            "total_sales": lambda: repo.sales_summary(flt)["total_sales"],
            "total_order_count": lambda: repo.sales_summary(flt)["total_order_count"],
            "total_cost": lambda: repo.total_cost(flt),
        })

    return render_query_page(
        "statistics.html",
        queries=queries,
        error_message=error_message,
        start_date=flt.start_date or "",
        end_date=flt.end_date or "",
        selected_categories=list(flt.categories),
        period=flt.period,
        sort_order=flt.sort_order,
        period_options=STATS_PERIOD_OPTIONS,
        sort_options=SORT_ORDER_OPTIONS,
        active_menu="statistics",
        **extra_defaults,
    )
