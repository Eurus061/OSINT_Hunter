import json
import logging
from langchain_core.tools import tool

from app.collector.engine import CollectorEngine
from app.collector.base import CrawlRequest

logger = logging.getLogger(__name__)


@tool
async def crawl_intelligence(
    keywords_json: str,
    time_range: str = "24h",
    target_type: str = "all",
    max_items_per_source: int = 50,
) -> str:
    """从多源威胁情报平台爬取原始情报数据。

    Args:
        keywords_json: 搜索关键字 JSON 数组，如 '["ransomware","zero-day"]'
        time_range: 时间范围，可选 24h / 7d / 30d
        target_type: 目标类型，可选 ioc / ttp / event / all
        max_items_per_source: 每个源最大爬取条数

    Returns:
        JSON 字符串，包含 raw_items 列表和统计信息
    """
    keywords = json.loads(keywords_json)
    request = CrawlRequest(
        keywords=keywords,
        time_range=time_range,
        target_type=target_type if target_type != "all" else None,
        max_items_per_source=max_items_per_source,
    )

    engine = CollectorEngine(sources=CollectorEngine.get_default_sources(), concurrency=5)

    raw_items = []
    sources_used = set()
    async for item in engine.collect(request):
        raw_items.append({
            "source_name": item.source_name,
            "source_url": item.source_url,
            "title": item.title,
            "content": item.content,
            "published_at": item.published_at,
            "language": item.language,
        })
        sources_used.add(item.source_name)

    return json.dumps({
        "raw_items": raw_items,
        "total_crawled": len(raw_items),
        "sources_used": sorted(sources_used),
    }, ensure_ascii=False)
