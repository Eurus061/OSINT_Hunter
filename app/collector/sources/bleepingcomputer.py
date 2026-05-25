"""BleepingComputer — threat intelligence & malware news."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import RawIntelItem

logger = logging.getLogger(__name__)


class BleepingComputerSource(BaseIntelSource):
    name = "BleepingComputer"
    base_url = "https://www.bleepingcomputer.com"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        try:
            # Try with browser-like headers to avoid 403
            resp = await self.fetch(
                self.base_url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/125.0.0.0 Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            if resp.status != 200:
                logger.error(f"[BleepingComputer] HTTP {resp.status}")
                return
            html = resp.html_content
        except Exception as e:
            logger.error(f"[BleepingComputer] Fetch failed: {e}")
            return

        tree = self.parse_html(html)
        articles = tree.cssselect("ul.bc_latest_news li") or tree.cssselect("article, .news_item, .post")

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
            full_url = best_href if best_href.startswith("http") else f"{self.base_url}{best_href}"
            if not self.matches_keyword(best_text):
                continue
            count += 1
            yield self.make_item(title=best_text, url=full_url, content=best_text)
