"""Webpage fetch and parse service using Requests + BeautifulSoup."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from app.config import get_settings


class CrawlError(Exception):
    """Raised when a page cannot be fetched or parsed."""


def fetch_page(url: str) -> dict[str, Any]:
    """Fetch a URL and return parsed page context for audit engines."""
    settings = get_settings()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise CrawlError("URL must start with http:// or https://")

    try:
        response = requests.get(
            url,
            timeout=settings.request_timeout,
            headers={
                "User-Agent": settings.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
            allow_redirects=True,
        )
    except requests.RequestException as exc:
        raise CrawlError(f"Request failed: {exc}") from exc

    content_type = (response.headers.get("Content-Type") or "").lower()
    html = response.text or ""
    soup = BeautifulSoup(html, "lxml")

    title_tag = soup.find("title")
    page_title = title_tag.get_text(strip=True) if title_tag else None

    return {
        "url": url,
        "final_url": str(response.url),
        "http_status": response.status_code,
        "content_type": content_type,
        "html": html,
        "soup": soup,
        "page_title": page_title,
        "headers": dict(response.headers),
    }
