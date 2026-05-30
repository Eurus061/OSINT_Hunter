"""Shodan internet scanning intelligence source.

Requires SHODAN_API_KEY in .env or environment variable.
Uses Shodan's REST API to search for hosts/IOCs matching keywords.
"""
import logging
import os
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)

SHODAN_API_BASE = "https://api.shodan.io"


def _get_api_key() -> str:
    return os.getenv("SHODAN_API_KEY", "")


class ShodanSource(BaseIntelSource):
    """Query Shodan for hosts, services, and vulnerabilities matching IOCs.

    Requires SHODAN_API_KEY. Skips silently if not configured.
    """

    name = "Shodan"
    base_url = "https://www.shodan.io"

    _api_base = SHODAN_API_BASE

    async def search(self) -> AsyncIterator[RawIntelItem]:
        api_key = _get_api_key()
        if not api_key:
            logger.info("[Shodan] No API key configured, skipping")
            return

        import json

        for keyword in self._cr.keywords:
            # Shodan host search
            try:
                resp = await self.fetch(
                    f"{self._api_base}/shodan/host/search",
                    params={"key": api_key, "query": keyword, "minify": "true"},
                )
                if resp.status == 401:
                    logger.error("[Shodan] Invalid API key")
                    return
                if resp.status == 429:
                    logger.warning("[Shodan] Rate limited, skipping keyword")
                    continue
                if resp.status != 200:
                    logger.warning(f"[Shodan] HTTP {resp.status} for keyword={keyword}")
                    continue

                data = resp.json()
                matches = data.get("matches", [])
                total = data.get("total", 0)

                count = 0
                for match in matches[:self._cr.max_items_per_source]:
                    ip = match.get("ip_str", "")
                    port = match.get("port", 0)
                    org = match.get("org", "")
                    hostnames = match.get("hostnames", [])
                    domains = match.get("domains", [])
                    os_info = match.get("os", "")
                    transport = match.get("transport", "tcp")
                    data_banner = match.get("data", "")[:500]
                    vulns = match.get("vulns", {})
                    location = match.get("location", {})

                    if not self.matches_keyword(
                        f"{ip} {org} {' '.join(hostnames)} {' '.join(domains)} {os_info}"
                    ):
                        continue

                    count += 1
                    content = (
                        f"IP: {ip}:{port}/{transport}\n"
                        f"Organization: {org}\n"
                        f"Hostnames: {', '.join(hostnames) if hostnames else 'N/A'}\n"
                        f"Domains: {', '.join(domains) if domains else 'N/A'}\n"
                        f"OS: {os_info or 'unknown'}\n"
                        f"Location: {location.get('city', '')} {location.get('country_name', '')}\n"
                        f"Vulnerabilities: {json.dumps(vulns) if vulns else 'none'}\n"
                        f"Banner: {data_banner}"
                    )

                    yield self.make_item(
                        title=f"[Shodan] {ip}:{port} — {org or 'Unknown'}",
                        url=f"https://www.shodan.io/host/{ip}",
                        content=content,
                        published_at=location.get("last_update", ""),
                        raw_data=match,
                    )

                logger.info(f"[Shodan] keyword={keyword}: {count}/{total} results")

            except Exception as e:
                logger.warning(f"[Shodan] Error for keyword={keyword}: {e}")
                continue
