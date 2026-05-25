import json
import logging
from langchain_core.tools import tool

from app.normalizer.dedup import Deduplicator, compute_uid
from app.normalizer.cleaner import clean_html, normalize_text
from app.normalizer.extractor import extract_entities

logger = logging.getLogger(__name__)


@tool
async def normalize_and_dedup(raw_items_json: str) -> str:
    """对原始情报数据进行去重、清洗、IOC 提取。

    Args:
        raw_items_json: 原始情报 JSON 数组字符串

    Returns:
        JSON 字符串，包含去重后的标准化情报列表和统计
    """
    raw_items = json.loads(raw_items_json)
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

    return json.dumps({
        "normalized_items": normalized,
        "total_before": len(raw_items),
        "total_after": len(normalized),
        "duplicates_removed": dup_count,
    }, ensure_ascii=False)
