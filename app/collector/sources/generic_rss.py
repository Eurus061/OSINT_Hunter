"""通用 RSS 订阅源基类"""
import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import AsyncIterator

import httpx

from app.collector.base import SourceConnector, SourceType, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class BaseRSSSource(SourceConnector):
    """RSS 订阅源基类 — 子类只需设置 name, base_url, feed_url"""

    feed_url: str = ""

    @property
    def source_type(self) -> SourceType:
        return SourceType.RSS

    @property
    def rate_limit_rps(self) -> float:
        return 0.5  # RSS 源通常不需要高频请求

    def _parse_date(self, date_str: str) -> str:
        """解析 RSS 日期为标准 ISO 格式"""
        if not date_str:
            return ""
        try:
            dt = parsedate_to_datetime(date_str)
            return dt.astimezone(timezone.utc).isoformat()
        except Exception:
            return date_str

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        if not self.feed_url:
            return

        days_map = {"6h": 0.25, "24h": 1, "7d": 7, "30d": 30}
        cutoff = datetime.now(timezone.utc).timestamp() - days_map.get(request.time_range, 7) * 86400
        keyword_lower = {k.lower() for k in request.keywords}

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                self.feed_url,
                headers={"User-Agent": "OSINT-Hunter/1.0 RSS Reader"},
            )
            resp.raise_for_status()

            try:
                root = ET.fromstring(resp.text)
            except ET.ParseError as e:
                logger.error(f"[{self.name}] RSS 解析失败: {e}")
                return

            # 支持 RSS 2.0 和 Atom 格式
            items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
            count = 0
            max_items = min(request.max_items_per_source, 30)

            for item in items:
                if count >= max_items:
                    break

                # RSS 2.0
                title_el = item.find("title")
                link_el = item.find("link")
                desc_el = item.find("description")
                date_el = item.find("pubDate")

                # Atom fallback
                if title_el is None:
                    title_el = item.find("{http://www.w3.org/2005/Atom}title")
                if link_el is None:
                    link_el = item.find("{http://www.w3.org/2005/Atom}link")
                if desc_el is None:
                    desc_el = item.find("{http://www.w3.org/2005/Atom}summary")
                if date_el is None:
                    updated = item.find("{http://www.w3.org/2005/Atom}updated")
                    published = item.find("{http://www.w3.org/2005/Atom}published")
                    date_el = updated if updated is not None else published

                title = (title_el.text or "").strip() if title_el is not None else ""
                link = (link_el.get("href") or link_el.text or "").strip() if link_el is not None else ""
                description = (desc_el.text or "").strip() if desc_el is not None else ""
                pub_date_str = (date_el.text or "").strip() if date_el is not None else ""

                pub_date_iso = self._parse_date(pub_date_str)

                # 时间过滤
                if pub_date_iso:
                    try:
                        dt = datetime.fromisoformat(pub_date_iso)
                        if dt.timestamp() < cutoff:
                            continue
                    except (ValueError, OverflowError):
                        pass

                # 关键字过滤
                search_text = f"{title} {description}".lower()
                if keyword_lower and not any(kw in search_text for kw in keyword_lower):
                    continue

                count += 1
                yield RawIntelItem(
                    source_name=self.name,
                    source_url=link or self.base_url,
                    title=title or "(无标题)",
                    content=description or title or "",
                    published_at=pub_date_iso,
                    raw_data={"title": title, "link": link, "published": pub_date_str},
                    language="zh",
                )
