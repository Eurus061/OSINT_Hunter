"""Unit 42 — Palo Alto Networks threat intelligence blog."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class Unit42Source(BaseIntelSource):
    name = "Unit 42"
    base_url = "https://unit42.paloaltonetworks.com"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self.base_url)
            if resp.status != 200:
                logger.error(f"[Unit42] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[Unit42] Fetch failed: {e}")
            return

        tree = self.parse_html(html)

        # .post-title elements are h4 tags; their parent <a> has the article URL
        post_titles = tree.cssselect(".post-title")
        if not post_titles:
            post_titles = tree.xpath('//*[contains(@class, "post-title")]')

        count = 0
        seen = set()
        for pt in post_titles:
            if count >= self._cr.max_items_per_source:
                break

            title = (pt.text_content() or "").strip()
            if not title or len(title) < 10:
                continue

            # The parent element should be <a> with the article URL
            parent = pt.getparent()
            link = ""
            if parent is not None and parent.tag == "a":
                link = parent.get("href", "")

            if not link:
                continue

            full_url = link if link.startswith("http") else f"{self.base_url}{link}"
            if full_url in seen:
                continue
            seen.add(full_url)

            if not self.matches_keyword(title):
                continue

            count += 1
            yield self.make_item(title=title, url=full_url, content=title)
