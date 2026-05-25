"""Recorded Future — threat intelligence blog."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class RecordedFutureSource(BaseIntelSource):
    name = "Recorded Future"
    base_url = "https://www.recordedfuture.com"
    _blog_url = "https://www.recordedfuture.com/blog/"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self._blog_url)
            if resp.status != 200:
                logger.error(f"[RecordedFuture] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[RecordedFuture] Fetch failed: {e}")
            return

        tree = self.parse_html(html)
        articles = tree.cssselect("article, .blog-post, .post, .entry, .card")

        count = 0
        for article in articles:
            if count >= self._cr.max_items_per_source:
                break
            links = article.xpath(".//a")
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
