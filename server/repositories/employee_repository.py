from __future__ import annotations

from .base import BaseRepository


class EmployeeRepository(BaseRepository):
    """직원(employees) 조회."""

    def find_all(self) -> list[dict]:
        return self._fetch_all(
            """
            SELECT employee_id, name, role, salary
            FROM employees
            ORDER BY employee_id DESC
            """
        )
