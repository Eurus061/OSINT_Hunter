"""Cisco Security Advisories RSS — threat & vulnerability alerts."""
import logging
import re
import html as _html
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class CiscoRSSSource(BaseIntelSource):
    name = "Cisco Security"
    base_url = "https://sec.cloudapps.cisco.com"
    feed_url = "https://sec.cloudapps.cisco.com/security/center/psirtrss20/CiscoSecurityAdvisory.xml"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            resp = await self.fetch(self.feed_url)
            if resp.status != 200:
                logger.error(f"[Cisco RSS] HTTP {resp.status}")
                return
            xml_text = resp.html_content
        except Exception as e:
            logger.error(f"[Cisco RSS] Fetch failed: {e}")
            return

        # Two-pass extraction: first get item blocks, then fields from each
        items = re.findall(r"<item>(.*?)</item>", xml_text, re.DOTALL)

        count = 0
        for item_text in items:
            if count >= self._cr.max_items_per_source:
                break

            title_m = re.search(r"<title>(.*?)</title>", item_text, re.DOTALL)
            link_m = re.search(r"<link>(\S+)", item_text)
            desc_m = re.search(r"<description>(.*?)</description>", item_text, re.DOTALL)
            date_m = re.search(r"<pubDate>(.*?)</pubDate>", item_text, re.DOTALL)

            title = _html.unescape((title_m.group(1) or "").strip()) if title_m else ""
            link = (link_m.group(1) or "").strip() if link_m else ""
            description = _html.unescape((desc_m.group(1) or "").strip()) if desc_m else ""
            pub_date = (date_m.group(1) or "").strip() if date_m else ""

            if not title:
                continue

            # Strip HTML tags from description
            description = re.sub(r"<[^>]+>", " ", description).strip()
            description = re.sub(r"\s+", " ", description)

            search_text = f"{title} {description}".lower()
            if not self.matches_keyword(search_text):
                continue

            count += 1
            yield self.make_item(
                title=title,
                url=link or self.base_url,
                content=description or title,
                published_at=self.parse_rss_date(pub_date),
            )
