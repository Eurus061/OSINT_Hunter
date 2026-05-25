import httpx
import logging
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class ThreatFoxSource(SourceConnector):
    name = "ThreatFox"
    base_url = "https://threatfox-api.abuse.ch/api/v1/"

    IOC_TYPES = ["ip:port", "domain", "url", "sha256_hash"]

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        limit = min(request.max_items_per_source, 50)

        async with httpx.AsyncClient(timeout=45) as client:
            for keyword in request.keywords:
                payload = {
                    "query": "search_ioc",
                    "search_term": keyword,
                    "limit": limit,
                }
                try:
                    resp = await client.post(self.base_url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()

                    if data.get("query_status") != "ok":
                        logger.warning(f"[ThreatFox] 查询 '{keyword}' 返回非ok状态")
                        continue

                    for entry in data.get("data", []):
                        ioc_id = entry.get("id", "")
                        ioc_value = entry.get("ioc", "")
                        ioc_type = entry.get("ioc_type", "")
                        threat_type = entry.get("threat_type", "")
                        malware = entry.get("malware", "")
                        confidence = entry.get("confidence_level", 50)
                        tags = entry.get("tags", [])
                        first_seen = entry.get("first_seen", "")

                        content = (
                            f"IOC: {ioc_value}\n"
                            f"类型: {ioc_type}\n"
                            f"威胁类型: {threat_type}\n"
                            f"恶意软件: {malware}\n"
                            f"标签: {', '.join(tags) if tags else 'N/A'}\n"
                            f"首次发现: {first_seen}\n"
                            f"置信度: {confidence}%"
                        )

                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=f"https://threatfox.abuse.ch/ioc/{ioc_id}",
                            title=f"[ThreatFox] {ioc_type}: {ioc_value} — {malware or threat_type}",
                            content=content,
                            published_at=first_seen or "",
                            raw_data=entry,
                        )

                except Exception as e:
                    logger.warning(f"[ThreatFox] '{keyword}' 失败: {e}")
                    continue

    @property
    def rate_limit_rps(self) -> float:
        return 1.0
