import httpx
import logging
from datetime import datetime, timedelta, timezone
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class NVDSource(SourceConnector):
    name = "NVD"
    base_url = "https://services.nvd.nist.gov/rest/json/cves/2.0"

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        days = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}[request.time_range]
        now = datetime.now(timezone.utc)
        start_date = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000")
        end_date = now.strftime("%Y-%m-%dT%H:%M:%S.000")
        limit = min(request.max_items_per_source, 20)

        async with httpx.AsyncClient(timeout=45) as client:
            client.headers.update({"User-Agent": "OSINT-Hunter/1.0"})

            for keyword in request.keywords:
                cve_keyword = keyword.upper().replace("CVE-", "").strip()
                params = {
                    "keywordSearch": cve_keyword,
                    "pubStartDate": start_date,
                    "pubEndDate": end_date,
                    "resultsPerPage": limit,
                }
                try:
                    resp = await client.get(self.base_url, params=params)
                    resp.raise_for_status()
                    data = resp.json()

                    for vuln in data.get("vulnerabilities", []):
                        cve = vuln.get("cve", {})
                        cve_id = cve.get("id", "")
                        descriptions = cve.get("descriptions", [])
                        desc_en = next(
                            (d["value"] for d in descriptions if d.get("lang") == "en"),
                            descriptions[0]["value"] if descriptions else "",
                        )

                        metrics = cve.get("metrics", {})
                        cvss_score = ""
                        cvss_severity = ""
                        cvss_v31 = metrics.get("cvssMetricV31", [])
                        if cvss_v31:
                            cvss_data = cvss_v31[0].get("cvssData", {})
                            cvss_score = cvss_data.get("baseScore", "")
                            cvss_severity = cvss_data.get("baseSeverity", "")

                        published = cve.get("published", "")

                        weaknesses = cve.get("weaknesses", [])
                        cwe_ids = []
                        for w in weaknesses:
                            for desc in w.get("description", []):
                                if desc.get("lang") == "en":
                                    cwe_ids.append(desc.get("value", ""))

                        references = cve.get("references", [])
                        ref_urls = [r.get("url", "") for r in references[:5]]

                        content = (
                            f"CVE: {cve_id}\n"
                            f"CVSS: {cvss_score} ({cvss_severity})\n"
                            f"CWE: {', '.join(cwe_ids)}\n"
                            f"描述: {desc_en}\n"
                            f"参考链接:\n" + "\n".join(f"  - {u}" for u in ref_urls)
                        )

                        yield RawIntelItem(
                            source_name=self.name,
                            source_url=f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                            title=f"[NVD] {cve_id} — CVSS {cvss_score} ({cvss_severity})",
                            content=content,
                            published_at=published,
                            raw_data=vuln,
                        )

                except Exception as e:
                    logger.warning(f"[NVD] '{keyword}' 失败: {e}")
                    continue

    @property
    def rate_limit_rps(self) -> float:
        return 0.5
