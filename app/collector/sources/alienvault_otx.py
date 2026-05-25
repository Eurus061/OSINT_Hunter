import httpx
import logging
from datetime import datetime, timedelta, timezone
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class AlienVaultOTXSource(SourceConnector):
    name = "AlienVault OTX"
    base_url = "https://otx.alienvault.com"

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        days = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}[request.time_range]
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

        async with httpx.AsyncClient(timeout=30) as client:
            for keyword in request.keywords:
                url = f"{self.base_url}/api/v1/search/pulses"
                try:
                    resp = await client.get(url, params={
                        "q": keyword,
                        "limit": request.max_items_per_source,
                        "modified_since": since,
                    })
                    resp.raise_for_status()
                    for pulse in resp.json().get("results", []):
                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=f"{self.base_url}/pulse/{pulse['id']}",
                            title=pulse.get("name", ""),
                            content=pulse.get("description", ""),
                            published_at=pulse.get("created", ""),
                            raw_data=pulse,
                        )
                except Exception as e:
                    logger.warning(f"[OTX] '{keyword}' 失败: {e}")
                    continue

    @property
    def rate_limit_rps(self) -> float:
        return 1.0
