"""CircleID — internet infrastructure & security news."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class CircleIDSource(BaseIntelSource):
    name = "CircleID"
    base_url = "https://circleid.com"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self.base_url)
            if resp.status != 200:
                logger.error(f"[CircleID] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[CircleID] Fetch failed: {e}")
            return

        tree = self.parse_html(html)

        # CircleID: article-like blocks contain h3>a links with full article URLs
        links = tree.xpath('//h3/a[@href]')
        if not links:
            links = tree.xpath('//h2/a[@href]')

        count = 0
        for a in links:
            if count >= self._cr.max_items_per_source:
                break
            title = (a.text_content() or "").strip()
            href = a.get("href", "")
            if not title or len(title) < 10:
                continue

            full_url = href if href.startswith("http") else f"{self.base_url}{href}"
            if not self.matches_keyword(title):
                continue

            count += 1
            yield self.make_item(title=title, url=full_url, content=title)
