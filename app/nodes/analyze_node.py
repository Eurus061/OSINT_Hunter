import json
import logging
import asyncio
from app.state import AgentState
from app.llm.chat_models import get_llm_json_mode
from app.llm.prompts import EXTRACT_STRUCTURED_PROMPT, ANALYZE_BATCH_PROMPT

logger = logging.getLogger(__name__)


async def analyze_node(state: AgentState) -> dict:
    """节点4: LLM 结构化提取 + 综合分析"""
    items = state.get("translated_items", [])
    if not items:
        return {"analysis_result": {}, "current_step": "analyze_empty"}

    logger.info(f"[analyze] 分析 {len(items)} 条")
    llm = get_llm_json_mode()

    # 阶段1: 并行结构化提取
    async def _extract_item(item):
        content = item.get("content_zh", item.get("content", ""))[:3000]
        try:
            resp = await llm.ainvoke(EXTRACT_STRUCTURED_PROMPT.format(content=content))
            data = json.loads(resp.content)
            data["uid"] = item.get("uid", "")
            data["source_name"] = item.get("source_name", "")
            return data
        except Exception as e:
            logger.warning(f"[analyze] 单条提取失败 (uid={item.get('uid')}): {e}")
            return {"uid": item.get("uid"), "error": str(e)}

    extracted_list = await asyncio.gather(*[_extract_item(item) for item in items])

    # 阶段2: 批量综合分析
    summaries = []
    for ext in extracted_list:
        summaries.append(
            f"- [{ext.get('source_name', '?')}] "
            f"严重度={ext.get('severity', '?')} "
            f"类型={ext.get('attack_type', '?')} "
            f"摘要={ext.get('summary_cn', '')[:150]}"
        )

    analysis_result = {}
    if summaries:
        try:
            resp = await llm.ainvoke(ANALYZE_BATCH_PROMPT.format(
                count=len(summaries),
                summaries="\n".join(summaries),
            ))
            analysis_result = json.loads(resp.content)
        except Exception as e:
            logger.error(f"[analyze] 综合分析失败: {e}")
            analysis_result = {"error": str(e)}

    analysis_result["items_detail"] = extracted_list

    logger.info(
        f"[analyze] 完成: {len(extracted_list)} 条提取, "
        f"综合分析={'ok' if 'error' not in analysis_result else 'failed'}"
    )
    return {"analysis_result": analysis_result, "current_step": "analyze_done"}
