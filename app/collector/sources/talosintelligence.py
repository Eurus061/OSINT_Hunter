"""Talos Intelligence — Cisco threat intelligence blog."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class TalosIntelligenceSource(BaseIntelSource):
    name = "Talos Intelligence"
    base_url = "https://blog.talosintelligence.com"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self.base_url)
            if resp.status != 200:
                logger.error(f"[Talos] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[Talos] Fetch failed: {e}")
            return

        tree = self.parse_html(html)

        # Talos blog: find all article-like containers or heading links
        containers = tree.cssselect("article, .post, .entry, .card, .item")
        if not containers:
            # Fallback: extract all heading links
            links = tree.xpath('//h2/a[@href] | //h3/a[@href] | //h1/a[@href]')
            count = 0
            for a in links:
                if count >= self._cr.max_items_per_source:
                    break
                title = (a.text_content() or "").strip()
                href = a.get("href", "")
                if not title or len(title) < 15:
                    continue
                full_url = href if href.startswith("http") else f"{self.base_url}{href}" if href else ""
                if not self.matches_keyword(title):
                    continue
                count += 1
                yield self.make_item(title=title, url=full_url, content=title)
            return

        count = 0
        for container in containers:
            if count >= self._cr.max_items_per_source:
                break
            links = container.xpath(".//a")
            best_text = ""
            best_href = ""
            for a in links:
                text = (a.text_content() or "").strip()
                href = a.get("href", "")
                if href and len(text) > len(best_text) and len(text) > 15:
                    best_text = text
                    best_href = href
            if not best_text:
                continue
            full_url = best_href if best_href.startswith("http") else f"{self.base_url}{best_href}" if best_href else ""
            if not self.matches_keyword(best_text):
                continue
            count += 1
            yield self.make_item(title=best_text, url=full_url, content=best_text)
