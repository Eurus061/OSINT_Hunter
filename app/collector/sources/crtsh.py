"""crt.sh Certificate Transparency log search — no API key required."""
import logging
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class CRTshSource(BaseIntelSource):
    """Query crt.sh for certificate transparency logs matching keyword domains.

    crt.sh is free, rate-limited (~2 req/s), no auth required.
    """

    name = "crt.sh"
    base_url = "https://crt.sh"

    _api_url = "https://crt.sh/"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        import re
        import json

        # 从关键词中提取域名模式
        domain_pattern = re.compile(
            r'(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}'
        )

        for keyword in self._cr.keywords:
            domains = domain_pattern.findall(keyword)
            if not domains:
                # 如果关键词不是域名，尝试当作根域名查询
                if not any(c in keyword for c in (' ', '/', ':', '\\')):
                    domains = [keyword]

            for domain in domains:
                query = f"%.{domain}"
                url = f"{self._api_url}?q={query}&output=json&exclude=expired"

                try:
                    resp = await self.fetch(url)
                    if resp.status != 200:
                        logger.warning(f"[crt.sh] HTTP {resp.status} for domain={domain}")
                        continue

                    data = resp.json()
                    if not isinstance(data, list):
                        continue

                    count = 0
                    seen_names = set()
                    for entry in data[:self._cr.max_items_per_source]:
                        name_value = entry.get("name_value", "")
                        if name_value in seen_names:
                            continue
                        seen_names.add(name_value)

                        issuer = entry.get("issuer_name", "")
                        not_before = entry.get("not_before", "")
                        not_after = entry.get("not_after", "")
                        entry_id = entry.get("id", "")

                        entry_dt = self.parse_iso_date(not_before)
                        if entry_dt and entry_dt < self.cutoff:
                            continue

                        # 筛选匹配关键词的证书名
                        subdomains = [n.strip() for n in name_value.split("\n") if n.strip()]
                        for sub in subdomains:
                            if self.matches_keyword(sub):
                                count += 1
                                break
                        else:
                            if count == 0:
                                continue

                        content = (
                            f"Domain: {name_value}\n"
                            f"Issuer: {issuer}\n"
                            f"Valid: {not_before} → {not_after}\n"
                            f"crt.sh ID: {entry_id}"
                        )

                        yield self.make_item(
                            title=f"[crt.sh] {name_value[:120]}",
                            url=f"https://crt.sh/?id={entry_id}",
                            content=content,
                            published_at=not_before or "",
                            raw_data=entry,
                        )

                    logger.info(f"[crt.sh] domain={domain}: {count} certificates found")

                except json.JSONDecodeError:
                    logger.warning(f"[crt.sh] Invalid JSON for domain={domain}")
                    continue
                except Exception as e:
                    logger.warning(f"[crt.sh] Error for domain={domain}: {e}")
                    continue
