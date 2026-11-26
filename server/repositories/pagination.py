from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_NUMBER = 100_000  # OFFSET 이 비정상적으로 커지는 것을 막는 상한


@dataclass(frozen=True)
class Page:
    """요청한 페이지. number 는 1부터 시작한다."""

    number: int = 1
    size: int = DEFAULT_PAGE_SIZE

    @classmethod
    def from_args(cls, args: Mapping[str, str], size: int = DEFAULT_PAGE_SIZE) -> Page:
        """쿼리스트링의 ?page=N 을 읽는다. 없거나 잘못된 값이면 1페이지."""
        try:
            number = int(args.get("page", 1))
        except (TypeError, ValueError):
            number = 1
        return cls(min(max(number, 1), MAX_PAGE_NUMBER), size)

    @property
    def offset(self) -> int:
        return (self.number - 1) * self.size

    def query_value(self, delta: int = 0) -> int | None:
        """URL 에 넣을 page 값. 1페이지는 None 으로 돌려 URL 에서 생략한다. (템플릿에서 사용)"""
        number = self.number + delta
        return number if number > 1 else None


@dataclass(frozen=True)
class PagedResult:
    """한 페이지 분량의 조회 결과. 전체 건수는 세지 않고 '다음 페이지가 있는지'만 안다."""

    items: list[dict]
    page: Page
    has_next: bool

    @property
    def has_prev(self) -> bool:
        return self.page.number > 1
