"""Jinja 공통 설정: 표시용 필터와 상단 내비게이션."""
from __future__ import annotations

from datetime import datetime

from flask import Flask, request, url_for

from notices import lookup as lookup_notice
from pages import PAGES


def won(value) -> str:
    """12345 -> '12,345원'"""
    return "-" if value is None else f"{value:,.0f}원"


def datetime_minute(value: datetime | None) -> str:
    """datetime -> '2026-11-25 16:28'"""
    return value.strftime("%Y-%m-%d %H:%M") if value else ""


def init_templating(app: Flask) -> None:
    app.add_template_filter(won, "won")
    app.add_template_filter(datetime_minute, "datetime_minute")

    @app.context_processor
    def inject_notice():
        # PRG 후 상단에 띄울 안내 (?notice=코드). 모르는 코드는 무시한다.
        return {"notice": lookup_notice(request.args.get("notice"))}

    @app.context_processor
    def inject_nav():
        # 현재 요청이 속한 블루프린트와 endpoint 의 블루프린트가 같으면 활성 메뉴
        current = request.blueprint
        return {
            "nav_items": [
                {
                    "label": page.label,
                    "url": url_for(page.endpoint) if page.enabled else "#",
                    "enabled": page.enabled,
                    "active": page.enabled and page.endpoint.split(".")[0] == current,
                }
                for page in PAGES
            ]
        }
