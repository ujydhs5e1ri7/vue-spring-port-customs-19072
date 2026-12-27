"""Shared Playwright browser context helpers and currency parser."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
import re

from playwright.sync_api import BrowserContext, Page, sync_playwright


@contextmanager
def open_browser_context(timeout_ms: int = 12000) -> Iterator[BrowserContext]:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        context.set_default_timeout(timeout_ms)
        try:
            yield context
        finally:
            context.close()
            browser.close()


def open_console(context: BrowserContext, frontend_url: str) -> Page:
    page = context.new_page()
    page.goto(frontend_url, wait_until="networkidle")
    return page


def parse_usd_text(raw: str) -> Decimal:
    assert "NaN" not in raw, f"Unexpected NaN in rendered currency: {raw!r}"
    cleaned = re.sub(r"[^0-9.-]", "", raw)
    assert cleaned, f"Empty currency value from {raw!r}"
    return Decimal(cleaned).quantize(Decimal("0.01"))
