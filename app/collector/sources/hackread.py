"""HackRead — data breaches & hacking news."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class HackReadSource(BaseIntelSource):
    name = "HackRead"
    base_url = "https://hackread.com"
    _category_url = "https://hackread.com/category/data-breaches/hacking-news/"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self._category_url)
            if resp.status != 200:
                logger.error(f"[HackRead] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[HackRead] Fetch failed: {e}")
            return

        tree = self.parse_html(html)
        articles = tree.cssselect("article.post, article")

        count = 0
        for article in articles:
            if count >= self._cr.max_items_per_source:
                break

            # Find all links in article, pick the one with the longest text as title
            links = article.xpath(".//a")
            best_link = None
            best_text = ""
            for a in links:
                text = (a.text_content() or "").strip()
                href = a.get("href", "")
                if href and len(text) > len(best_text) and len(text) > 15:
                    best_text = text
                    best_link = href

            if not best_text:
                continue

            full_url = best_link if best_link.startswith("http") else f"{self.base_url}{best_link}" if best_link else ""
            if not self.matches_keyword(best_text):
                continue

            count += 1
            yield self.make_item(title=best_text, url=full_url, content=best_text)
