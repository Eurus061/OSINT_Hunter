import json
import logging
import asyncio
from langchain_core.tools import tool

from app.llm.chat_models import get_llm

logger = logging.getLogger(__name__)

TRANSLATE_TMPL = """将以下威胁情报内容翻译为中文。
规则: IP/域名/URL/Hash/CVE/技术术语保留原文，只翻译自然语言描述。

原文:
{content}
中文:"""


@tool
async def translate_to_chinese(normalized_items_json: str) -> str:
    """将非中文情报翻译为中文。保留 IOC/CVE/技术术语原文。

    Args:
        normalized_items_json: 归一化后情报 JSON 数组

    Returns:
        JSON 字符串，包含翻译后的情报列表
    """
    items = json.loads(normalized_items_json)
    llm = get_llm(temperature=0.1)

    async def _translate(item):
        if item.get("language") == "zh":
            item["content_zh"] = item["content"]
            return item

        content = item.get("content", "")[:4000]
        try:
            resp = await llm.ainvoke(TRANSLATE_TMPL.format(content=content))
            item["content_zh"] = resp.content
        except Exception as e:
            logger.warning(f"[translate_tool] 失败: {e}")
            item["content_zh"] = content
        return item

    translated_items = await asyncio.gather(*[_translate(item) for item in items])
    return json.dumps(translated_items, ensure_ascii=False)
