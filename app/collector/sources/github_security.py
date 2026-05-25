import httpx
import logging
from datetime import datetime, timedelta, timezone
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class GitHubSecuritySource(SourceConnector):
    name = "GitHub Security"
    base_url = "https://api.github.com"

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        days = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}[request.time_range]
        since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

        async with httpx.AsyncClient(timeout=30) as client:
            client.headers.update({"Accept": "application/vnd.github.v3+json"})
            for keyword in request.keywords:
                url = f"{self.base_url}/search/repositories"
                try:
                    resp = await client.get(url, params={
                        "q": f"{keyword} security",
                        "sort": "updated",
                        "order": "desc",
                        "per_page": min(request.max_items_per_source, 30),
                    })
                    resp.raise_for_status()
                    for repo in resp.json().get("items", []):
                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=repo.get("html_url", ""),
                            title=f"[GitHub] {repo.get('full_name', '')} - {repo.get('description', '')}",
                            content=repo.get("description", ""),
                            published_at=repo.get("updated_at", ""),
                            raw_data=repo,
                        )
                except Exception as e:
                    logger.warning(f"[GitHub] '{keyword}' 失败: {e}")
                    continue
