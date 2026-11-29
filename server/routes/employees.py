from flask import Blueprint, request

from repositories import EmployeeRepository, Page
from ._common import render_query_page

bp = Blueprint('employees', __name__, url_prefix='/employees')
repo = EmployeeRepository()


@bp.route('/', methods=['GET'])
def list_employees():
    page = Page.from_args(request.args)
    return render_query_page('employees.html', queries={'employees': lambda: repo.find_page(page)})
