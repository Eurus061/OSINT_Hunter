import logging
from app.state import AgentState
from app.normalizer.dedup import Deduplicator, compute_uid
from app.normalizer.cleaner import clean_html, normalize_text
from app.normalizer.extractor import extract_entities

logger = logging.getLogger(__name__)


async def normalize_node(state: AgentState) -> dict:
    """节点2: 去重 + 清洗 + IOC 正则提取"""
    raw_items = state.get("raw_items", [])
    if not raw_items:
        logger.info("[normalize] 无数据，跳过")
        return {"normalized_items": [], "duplicate_count": 0, "current_step": "normalize_empty"}

    logger.info(f"[normalize] 处理 {len(raw_items)} 条")
    dedup = Deduplicator()
    normalized = []
    dup_count = 0

    for item in raw_items:
        content = item.get("content", "")
        url = item.get("source_url", "")

        is_dup, reason = dedup.is_duplicate(url, content)
        if is_dup:
            dup_count += 1
            continue

        cleaned = clean_html(content)
        cleaned = normalize_text(cleaned)
        entities = extract_entities(cleaned)

        normalized.append({
            "uid": compute_uid(item.get("title", ""), cleaned, url),
            "title": item.get("title", ""),
            "summary": cleaned[:300],
            "content": cleaned,
            "source_name": item.get("source_name", ""),
            "source_url": url,
            "language": item.get("language", "en"),
            "published_at": item.get("published_at", ""),
            "extracted_iocs": {
                "ips": entities.ips,
                "domains": entities.domains,
                "urls": entities.urls,
                "hash_sha256": entities.hash_sha256,
                "hash_md5": entities.hash_md5,
                "hash_sha1": entities.hash_sha1,
                "emails": entities.emails,
                "cves": entities.cves,
            },
        })

    logger.info(f"[normalize] 完成: before={len(raw_items)}, after={len(normalized)}, dup={dup_count}")
    return {
        "normalized_items": normalized,
        "duplicate_count": dup_count,
        "current_step": "normalize_done",
    }


def should_continue(state: AgentState) -> str:
    """条件路由: 有归一化数据→translate, 否则→finish（finish_node 内处理错误/空数据）"""
    items = state.get("normalized_items", [])
    return "translate" if items else "finish"
