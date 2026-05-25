import httpx
import logging
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class URLScanSource(SourceConnector):
    name = "urlscan.io"
    base_url = "https://urlscan.io"

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        async with httpx.AsyncClient(timeout=30) as client:
            for keyword in request.keywords:
                url = f"{self.base_url}/api/v1/search/"
                try:
                    resp = await client.get(url, params={
                        "q": keyword,
                        "size": min(request.max_items_per_source, 100),
                    })
                    resp.raise_for_status()
                    for result in resp.json().get("results", []):
                        page = result.get("page", {})
                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=result.get("task", {}).get("url", "") or page.get("url", ""),
                            title=f"[urlscan] {page.get('domain', '')} - {page.get('title', '')}",
                            content=page.get("title", ""),
                            published_at=result.get("task", {}).get("time", ""),
                            raw_data=result,
                        )
                except Exception as e:
                    logger.warning(f"[urlscan] '{keyword}' 失败: {e}")
                    continue
