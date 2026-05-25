"""CISA Known Exploited Vulnerabilities — JSON feed."""
import logging
from pathlib import Path
from typing import AsyncIterator

from app.collector.scrapling_base import BaseIntelSource
from app.collector.base import CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)

CACHE_DIR = Path("data/cache")
CACHE_TTL = 1800


class CISAIKEVSource(BaseIntelSource):
    name = "CISA KEV"
    base_url = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"
    _feed_url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"

    async def search(self) -> AsyncIterator[RawIntelItem]:
        import json
        import time

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file = CACHE_DIR / "cisa_kev.json"
        data: dict = {}

        if cache_file.exists():
            age = time.time() - cache_file.stat().st_mtime
            if age < CACHE_TTL:
                try:
                    data = json.loads(cache_file.read_text(encoding="utf-8"))
                except Exception:
                    cache_file.unlink(missing_ok=True)

        if not data:
            try:
                resp = await self.fetch(self._feed_url)
                if resp.status != 200:
                    logger.error(f"[CISA KEV] HTTP {resp.status}")
                    return
                data = resp.json()
                cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                logger.info(f"[CISA KEV] Cache updated ({len(data.get('vulnerabilities', []))} items)")
            except Exception as e:
                logger.error(f"[CISA KEV] Fetch failed: {e}")
                return

        count = 0
        for vuln in data.get("vulnerabilities", []):
            if count >= self._cr.max_items_per_source:
                break

            cve_id = vuln.get("cveID", "")
            vendor = vuln.get("vendorProject", "")
            product = vuln.get("product", "")
            description = vuln.get("shortDescription", "")
            date_added = vuln.get("dateAdded", "")
            due_date = vuln.get("dueDate", "")
            notes = vuln.get("notes", "")
            required_action = vuln.get("requiredAction", "")

            date_dt = self.parse_iso_date(date_added)
            if date_dt and date_dt < self.cutoff:
                continue

            search_text = f"{cve_id} {vendor} {product} {description} {notes}".lower()
            if not self.matches_keyword(search_text):
                continue

            count += 1
            content = (
                f"CVE: {cve_id}\n"
                f"Vendor/Product: {vendor} / {product}\n"
                f"Description: {description}\n"
                f"Remediation Due: {due_date}\n"
                f"Required Action: {required_action}\n"
                f"Notes: {notes}"
            )

            yield self.make_item(
                title=f"[CISA KEV] {cve_id} — {vendor} {product}",
                url=self.base_url,
                content=content,
                published_at=f"{date_added}T00:00:00Z" if date_added else "",
                raw_data=vuln,
            )
