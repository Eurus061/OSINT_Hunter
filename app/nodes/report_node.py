import json
import logging
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from app.state import AgentState
from app.llm.chat_models import get_llm
from app.llm.prompts import REPORT_PROMPT
from app.database.crud import save_intel_batch, update_task
from app.config import settings

logger = logging.getLogger(__name__)


async def report_node(state: AgentState) -> dict:
    """节点5: 生成报告 + 数据入库"""
    analysis = state.get("analysis_result", {})
    items = state.get("translated_items", [])
    sources = state.get("sources_used", [])
    task_id = state.get("task_id", "")

    logger.info(f"[report] 生成报告, 入库 {len(items)} 条")

    # ── 入库 ──
    items_detail = analysis.get("items_detail", [])
    db_items = []

    for item, detail in zip(items, items_detail):
        iocs = []
        ei = item.get("extracted_iocs", {})
        for ip in ei.get("ips", []):
            iocs.append({"type": "ip", "value": ip, "confidence": "medium"})
        for domain in ei.get("domains", []):
            iocs.append({"type": "domain", "value": domain, "confidence": "medium"})
        for url in ei.get("urls", []):
            iocs.append({"type": "url", "value": url, "confidence": "medium"})
        for sha256 in ei.get("hash_sha256", []):
            iocs.append({"type": "hash_sha256", "value": sha256, "confidence": "medium"})

        pub_at = None
        raw_ts = item.get("published_at", "")
        if raw_ts:
            try:
                raw_ts_clean = raw_ts.replace("Z", "+00:00")
                pub_at = datetime.fromisoformat(raw_ts_clean)
            except (ValueError, TypeError):
                try:
                    pub_at = parsedate_to_datetime(raw_ts)
                except (ValueError, TypeError):
                    pass

        db_items.append({
            "uid": item.get("uid", ""),
            "title": item.get("title", ""),
            "summary": detail.get("summary_cn", item.get("summary", "")),
            "content": item.get("content", ""),
            "content_zh": item.get("content_zh", ""),
            "source_name": item.get("source_name", ""),
            "source_url": item.get("source_url", ""),
            "language": item.get("language", "en"),
            "published_at": pub_at,
            "confidence": detail.get("confidence", "medium"),
            "severity": detail.get("severity", "unknown"),
            "attack_type": detail.get("attack_type", ""),
            "tags": detail.get("target_industries", []),
            "threat_actors": detail.get("threat_actors", []),
            "ttps": detail.get("ttps", []),
            "iocs": iocs,
            "raw_meta": item,
            "cross_source_count": len(sources),
        })

    saved = await save_intel_batch(db_items, task_id)
    if task_id:
        await update_task(task_id, "completed",
            total_items=state.get("total_crawled", 0),
            new_items=saved,
        )

    # ── 报告生成 ──
    llm = get_llm(temperature=0.3)
    try:
        resp = await llm.ainvoke(REPORT_PROMPT.format(
            analysis_result=json.dumps(analysis, ensure_ascii=False, indent=2),
            total_items=len(items),
            sources=", ".join(sources),
        ))
        report = resp.content
    except Exception as e:
        logger.error(f"[report] LLM 失败: {e}")
        report = f"# 报告生成失败\n\n错误: {e}"

    report_dir = Path(settings.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filepath = report_dir / f"threat_report_{ts}.md"
    filepath.write_text(report, encoding="utf-8")

    logger.info(f"[report] 保存: {filepath}, 入库: {saved}")
    return {
        "report": report,
        "report_path": str(filepath),
        "new_items_count": saved,
        "current_step": "report_done",
    }
