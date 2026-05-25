"""Scrapling-based intelligence source base class.

Uses Scrapling's AsyncFetcher (curl_cffi TLS fingerprinting) for HTTP requests
and lxml for reliable HTML/XML parsing. Subclasses override search().
"""

import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import AsyncIterator

from scrapling.fetchers import AsyncFetcher

from app.collector.base import CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class BaseIntelSource:
    """Base class for all intelligence sources.

    Subclasses must set: name, base_url
    Subclasses must override: search()
    """

    name: str = ""
    base_url: str = ""

    def __init__(self, request: CrawlRequest):
        self._cr = request
        self._kw_lower = {k.lower() for k in request.keywords}

    # ── keyword / time utilities ──

    def matches_keyword(self, text: str) -> bool:
        if not self._kw_lower:
            return True
        return any(kw in text.lower() for kw in self._kw_lower)

    @property
    def cutoff(self) -> datetime:
        days_map = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}
        return datetime.now(timezone.utc) - timedelta(days=days_map.get(self._cr.time_range, 7))

    @staticmethod
    def parse_rss_date(date_str: str) -> str:
        if not date_str:
            return ""
        try:
            dt = parsedate_to_datetime(date_str)
            return dt.astimezone(timezone.utc).isoformat()
        except Exception:
            return date_str

    @staticmethod
    def parse_iso_date(date_str: str) -> datetime | None:
        if not date_str:
            return None
        for fmt in (
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                dt = datetime.strptime(date_str.replace("Z", "+00:00"), fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except (ValueError, TypeError):
                continue
        return None

    # ── HTTP fetching (Scrapling) ──

    @staticmethod
    async def fetch(url: str, **kwargs):
        """Async HTTP GET via Scrapling's curl_cffi backend (TLS fingerprinting)."""
        return await AsyncFetcher.get(url, **kwargs)

    # ── HTML parsing (lxml) ──

    @staticmethod
    def parse_html(html: str):
        """Parse HTML string with lxml for reliable DOM traversal."""
        import lxml.html
        return lxml.html.fromstring(html)

    # ── item factory ──

    def make_item(
        self,
        title: str,
        url: str = "",
        content: str = "",
        published_at: str = "",
        raw_data: dict | None = None,
        language: str = "en",
    ) -> RawIntelItem:
        return RawIntelItem(
            source_name=self.name,
            source_url=url or self.base_url,
            title=title,
            content=content,
            published_at=published_at,
            raw_data=raw_data or {},
            language=language,
        )

    # ── subclasses override this ──

    async def search(self) -> AsyncIterator[RawIntelItem]:
        raise NotImplementedError


__all__ = ["BaseIntelSource", "AsyncFetcher", "CrawlRequest", "RawIntelItem"]
