import logging
from app.state import AgentState
from app.collector.engine import ScraplingEngine
from app.collector.base import CrawlRequest

logger = logging.getLogger(__name__)


def _matches_keyword_logic(item: dict, keywords: list[str], logic: str) -> bool:
    if logic != "all":
        return True

    normalized_keywords = [kw.strip().lower() for kw in keywords if kw.strip()]
    if len(normalized_keywords) <= 1:
        return True

    haystack = f"{item.get('title', '')} {item.get('content', '')}".lower()
    return all(keyword in haystack for keyword in normalized_keywords)


async def crawl_node(state: AgentState) -> dict:
    """Node 1: Multi-source parallel crawl using Scrapling Fetcher."""
    keywords = state.get("keywords", [])
    time_range = state.get("time_range", "24h")
    keyword_logic = state.get("keyword_logic", "any")
    logger.info(f"[crawl] Starting: keywords={keywords}, time={time_range}, logic={keyword_logic}")

    request = CrawlRequest(
        keywords=keywords,
        time_range=time_range,
        target_type=state.get("target_type") if state.get("target_type") != "all" else None,
        crawl_timeout=120,
    )

    engine = ScraplingEngine(
        source_classes=ScraplingEngine.get_default_source_classes(),
        concurrency=6,
    )

    raw_items = []
    sources_used = set()
    warnings = []

    try:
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
    except Exception as e:
        logger.error(f"[crawl] Exception: {e}")
        return {
            "error": str(e),
            "current_step": "crawl_error",
            "crawl_errors": [{"source": "*", "error": str(e)[:200]}],
        }

    crawl_errors = []
    for err in engine.errors:
        crawl_errors.append({"source": err.source_name, "keyword": err.keyword, "error": err.error})
        logger.warning(f"[crawl] Source error [{err.source_name}][{err.keyword}]: {err.error}")

    if keyword_logic == "all":
        filtered_items = [item for item in raw_items if _matches_keyword_logic(item, keywords, keyword_logic)]
        filtered_count = len(raw_items) - len(filtered_items)
        if filtered_count > 0:
            warnings.append(f"Keyword-logic ALL filter removed {filtered_count} non-matching items")
            logger.info(f"[crawl] Keyword filter: before={len(raw_items)}, after={len(filtered_items)}")
        raw_items = filtered_items

    logger.info(f"[crawl] Done: total={len(raw_items)}, sources={sources_used}, errors={len(crawl_errors)}")
    return {
        "raw_items": raw_items,
        "total_crawled": len(raw_items),
        "sources_used": sorted(sources_used),
        "crawl_errors": crawl_errors,
        "warnings": warnings,
        "current_step": "crawl_done",
    }
