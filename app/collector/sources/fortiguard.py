"""FortiGuard PSIRT — Fortinet security advisories."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class FortiGuardSource(BaseIntelSource):
    name = "FortiGuard PSIRT"
    base_url = "https://fortiguard.fortinet.com"
    _psirt_url = "https://fortiguard.fortinet.com/psirt"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self._psirt_url, timeout=45)
            if resp.status != 200:
                logger.error(f"[FortiGuard] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[FortiGuard] Fetch failed: {e}")
            return

        tree = self.parse_html(html)
        rows = (
            tree.cssselect("table tbody tr")
            or tree.cssselect(".advisory-row, .psirt-item, article, .item, .card")
        )

        count = 0
        for row in rows:
            if count >= self._cr.max_items_per_source:
                break

            # Find title from link or heading elements
            title_el = row.cssselect("a, .title, h3, h4, h5")
            title = ""
            link = ""
            for el in title_el:
                t = el.text_content().strip()
                h = el.get("href", "")
                if len(t) > 10:
                    title = t
                    link = h
                    break

            if not title:
                continue

            summary_el = row.cssselect(".description, .summary, td:nth-child(2), p")
            summary = summary_el[0].text_content().strip() if summary_el else ""

            date_el = row.cssselect("time, .date, td:first-child, .published")
            date_str = date_el[0].text_content().strip() if date_el else ""

            full_url = link if link.startswith("http") else f"{self.base_url}{link}" if link else ""
            if not self.matches_keyword(f"{title} {summary}"):
                continue

            count += 1
            yield self.make_item(title=title, url=full_url, content=summary, published_at=date_str)
