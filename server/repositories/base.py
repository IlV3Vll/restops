from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any, ClassVar

from db import get_db_connection
from .pagination import Page, PagedResult

Params = Sequence[Any] | Mapping[str, Any] | None


def escape_like(keyword: str) -> str:
    """LIKE / ILIKE 패턴 안에서 특수 의미가 있는 문자(\\, %, _)를 글자 그대로 검색하도록 이스케이프한다.

    PostgreSQL 의 기본 이스케이프 문자는 백슬래시다. 사용자가 '%' 나 '_' 를 입력해도 전체 조회가 되지 않는다.
    """
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class BaseRepository:
    """모든 레포지토리의 공통 기반 클래스.

    커넥션/커서의 생성·커밋·롤백·종료를 한 곳에서 관리하므로
    하위 레포지토리는 SQL 과 파라미터만 신경 쓰면 된다.
    """

    # 통계·챗봇처럼 '읽기만 하는' 레포지토리는 True 로 두면
    # 읽기 전용 트랜잭션 + statement_timeout 이 걸려 실수로 데이터를 바꾸거나 DB 를 오래 붙잡지 못한다.
    read_only: ClassVar[bool] = False
    statement_timeout_ms: ClassVar[int] = 0

    @contextmanager
    def _cursor(self) -> Iterator:
        """하나의 트랜잭션 단위로 커서를 제공한다.

        psycopg3 의 `with connection` 은 정상 종료 시 commit, 예외 시 rollback 후
        커넥션을 닫아 준다. (get_db_connection 이 dict_row 를 기본으로 설정함)
        """
        with get_db_connection() as conn:
            if self.read_only:
                conn.read_only = True  # BEGIN READ ONLY
            with conn.cursor() as cur:
                if self.read_only and self.statement_timeout_ms:
                    cur.execute(f"SET LOCAL statement_timeout = {int(self.statement_timeout_ms)}")
                yield cur

    def _fetch_all(self, query: str, params: Params = None) -> list[dict]:
        with self._cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def _fetch_one(self, query: str, params: Params = None) -> dict | None:
        with self._cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()

    def _fetch_page(self, query: str, params: Mapping[str, Any] | None, page: Page) -> PagedResult:
        """ORDER BY 로 끝나는 쿼리에 LIMIT/OFFSET 을 붙여 한 페이지만 가져온다.

        '다음 페이지가 있는가' 를 알기 위해 size + 1 건을 읽고 (COUNT(*) 를 따로 돌리지 않는다),
        초과분 한 건은 버린다. 정렬이 유일하지 않으면 페이지 사이에 행이 겹치거나 빠지므로
        ORDER BY 는 기본키처럼 유일한 값으로 끝나야 한다.
        """
        rows = self._fetch_all(
            query + "\nLIMIT %(page_limit)s OFFSET %(page_offset)s",
            {**(params or {}), "page_limit": page.size + 1, "page_offset": page.offset},
        )
        return PagedResult(rows[: page.size], page, len(rows) > page.size)