"""Microsoft Security Response Center — security updates & CVE announcements.

MSRC blog is a JavaScript SPA. We scrape the RSS feed directly using
the known RSS endpoint that returns XML.
"""
import logging
import re
import html as _html
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class MSRCRSSSource(BaseIntelSource):
    name = "MSRC"
    base_url = "https://msrc.microsoft.com"
    # MSRC RSS feed wrapped in HTML; use regex extraction
    feed_url = "https://msrc.microsoft.com/blog/rss/"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self.feed_url)
            if resp.status != 200:
                logger.error(f"[MSRC] HTTP {resp.status}")
                return
            text = resp.html_content
        except Exception as e:
            logger.error(f"[MSRC] Fetch failed: {e}")
            return

        # Try RSS regex extraction (handles both XML and HTML-wrapped RSS)
        item_pattern = re.compile(
            r"<(?:item|entry)>\s*"
            r"<title>(.*?)</title>\s*"
            r"<link(?:[^>]*href=\"([^\"]+)\"[^>]*|.*?)>(.*?)</link>\s*"
            r"(?:<description>(.*?)</description>\s*)?"
            r"(?:<pubDate>(.*?)</pubDate>\s*)?"
            r"(?:<updated>(.*?)</updated>\s*)?"
            r".*?</(?:item|entry)>",
            re.DOTALL,
        )

        count = 0
        for match in item_pattern.finditer(text):
            if count >= self._cr.max_items_per_source:
                break

            title = _html.unescape((match.group(1) or "").strip())
            link = (match.group(2) or match.group(3) or "").strip()
            description = _html.unescape((match.group(4) or "").strip())
            pub_date = (match.group(5) or match.group(6) or "").strip()

            # Clean description
            description = re.sub(r"<[^>]+>", " ", description).strip()

            if not title or len(title) < 10:
                continue

            full_url = link if link.startswith("http") else f"{self.base_url}{link}" if link else ""
            search_text = f"{title} {description}".lower()
            if not self.matches_keyword(search_text):
                continue

            count += 1
            yield self.make_item(
                title=title,
                url=full_url,
                content=description or title,
                published_at=self.parse_rss_date(pub_date),
            )
