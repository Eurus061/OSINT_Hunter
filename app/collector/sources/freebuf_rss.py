"""FreeBuf 威胁情报 — 网页抓取（RSS受WAF保护不可用）"""
import logging
from datetime import datetime, timezone, timedelta
from typing import AsyncIterator

import httpx

from app.collector.base import SourceConnector, SourceType, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class FreeBufRSSSource(SourceConnector):
    name = "FreeBuf"
    base_url = "https://www.freebuf.com"

    @property
    def source_type(self) -> SourceType:
        return SourceType.WEB

    @property
    def rate_limit_rps(self) -> float:
        return 0.5

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        days_map = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_map.get(request.time_range, 7))
        keyword_lower = {k.lower() for k in request.keywords}

        # FreeBuf 文章列表页
        urls = [
            f"{self.base_url}/articles",
            f"{self.base_url}/vuls",
        ]

        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            client.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml",
            })

            for url in urls:
                try:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        continue

                    html = resp.text
                    items = self._parse_articles(html)

                    count = 0
                    for item in items:
                        if count >= request.max_items_per_source:
                            break
                        search_text = f"{item['title']} {item['summary']}".lower()
                        if keyword_lower and not any(kw in search_text for kw in keyword_lower):
                            continue
                        count += 1
                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=item["url"],
                            title=item["title"],
                            content=item["summary"],
                            published_at=item.get("date", ""),
                            raw_data=item,
                            language="zh",
                        )
                except Exception as e:
                    logger.warning(f"[FreeBuf] {url} 抓取失败: {e}")

    def _parse_articles(self, html: str) -> list[dict]:
        """从FreeBuf文章列表HTML中提取文章信息"""
        items = []
        import re
        # 匹配文章卡片: 标题通常在 h2/h3 中的 <a> 标签，摘要通常在 p 标签
        pattern = re.compile(
            r'<a[^>]*href="(/articles/[^"]*)"[^>]*title="([^"]*)"[^>]*>.*?</a>'
            r'|'
            r'<a[^>]*href="(/vuls/[^"]*)"[^>]*title="([^"]*)"[^>]*>.*?</a>',
            re.DOTALL,
        )
        seen = set()
        for m in pattern.finditer(html):
            url_path = m.group(1) or m.group(3)
            title = (m.group(2) or m.group(4) or "").strip()
            if not title or url_path in seen:
                continue
            seen.add(url_path)
            items.append({
                "title": title,
                "url": f"{self.base_url}{url_path}",
                "summary": "",
                "date": "",
            })
        return items[:30]
