import logging
import asyncio
from app.state import AgentState
from app.llm.chat_models import get_llm

logger = logging.getLogger(__name__)

TRANSLATE_TMPL = """将以下威胁情报内容翻译为中文。
规则: IP/域名/URL/Hash/CVE/技术术语保留原文，只翻译自然语言描述部分。

原文:
{content}
中文:"""


async def translate_node(state: AgentState) -> dict:
    """节点3: 翻译非中文情报内容"""
    items = state.get("normalized_items", [])
    if not items:
        return {"translated_items": [], "current_step": "translate_skip"}

    logger.info(f"[translate] 处理 {len(items)} 条")
    llm = get_llm(temperature=0.1)

    async def _translate_item(item):
        if item.get("language") == "zh":
            item["content_zh"] = item["content"]
            return item

        content = item.get("content", "")[:4000]
        try:
            resp = await llm.ainvoke(TRANSLATE_TMPL.format(content=content))
            item["content_zh"] = resp.content
        except Exception as e:
            logger.warning(f"[translate] 失败 (uid={item.get('uid')}): {e}")
            item["content_zh"] = content
        return item

    translated_items = await asyncio.gather(*[_translate_item(item) for item in items])

    logger.info("[translate] 完成")
    return {"translated_items": translated_items, "current_step": "translate_done"}
