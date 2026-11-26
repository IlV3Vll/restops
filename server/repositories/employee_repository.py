from __future__ import annotations

from .base import BaseRepository
from .pagination import Page, PagedResult


class EmployeeRepository(BaseRepository):
    """직원(employees) 조회."""

    def find_page(self, page: Page) -> PagedResult:
        return self._fetch_page(
            """
            SELECT employee_id, name, role, salary
            FROM employees
            ORDER BY employee_id DESC
            """,
            None,
            page,
        )