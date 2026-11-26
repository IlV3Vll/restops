from flask import Blueprint

from repositories import EmployeeRepository
from ._common import render_query_page

bp = Blueprint('employees', __name__, url_prefix='/employees')
repo = EmployeeRepository()


@bp.route('/', methods=['GET'])
def list_employees():
    return render_query_page('employees.html', queries={'employees': repo.find_all})
