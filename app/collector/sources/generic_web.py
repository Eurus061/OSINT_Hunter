import logging
from typing import AsyncIterator

from app.collector.base import SourceConnector, CrawlRequest, RawIntelItem

logger = logging.getLogger(__name__)


class GenericWebSource(SourceConnector):
    """通用网页爬取 (按需启用 Playwright 渲染)"""

    name = "Generic Web"
    base_url = "https://www.google.com"

    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        logger.info("[GenericWeb] 通用爬取暂未启用，跳过")
        return
        yield  # type: ignore[unreachable]
