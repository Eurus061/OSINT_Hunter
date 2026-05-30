import logging
import asyncio
from app.state import AgentState
from app.llm.chat_models import get_llm

logger = logging.getLogger(__name__)

# 批量翻译：一次 LLM 调用处理多条，减少 API 请求数
BATCH_SIZE = 8
SEPARATOR = "\n---ITEM_SEPARATOR---\n"

BATCH_TRANSLATE_TMPL = """将以下威胁情报内容逐条翻译为中文。
规则: IP/域名/URL/Hash/CVE/技术术语保留原文，只翻译自然语言描述部分。
每条翻译结果之间用 "{sep}" 分隔，保持顺序不变。

{items}

中文翻译 (用 "{sep}" 分隔):"""


async def translate_node(state: AgentState) -> dict:
    """节点3: 翻译非中文情报内容，支持批量翻译减少 API 调用"""
    items = state.get("normalized_items", [])
    if not items:
        return {"translated_items": [], "current_step": "translate_skip"}

    logger.info(f"[translate] 处理 {len(items)} 条")
    llm = get_llm(temperature=0.1)

    # 分离中文项（跳过）和非中文项
    zh_indices: list[int] = []
    non_zh: list[tuple[int, dict]] = []
    for i, item in enumerate(items):
        if item.get("language") == "zh":
            zh_indices.append(i)
            items[i]["content_zh"] = items[i].get("content", "")
        else:
            non_zh.append((i, item))

    # 批量翻译
    if non_zh:
        for batch_start in range(0, len(non_zh), BATCH_SIZE):
            batch = non_zh[batch_start:batch_start + BATCH_SIZE]
            parts = []
            for _, item in batch:
                content = item.get("content", "")
                title = item.get("title", "")
                # 截断长文本，为每条保留上下文
                parts.append(f"[标题: {title[:150]}]\n{content[:2500]}")

            batch_text = "\n\n---\n\n".join(
                f"[{j+1}] {parts[j]}" for j in range(len(parts))
            )

            try:
                resp = await llm.ainvoke(
                    BATCH_TRANSLATE_TMPL.format(items=batch_text, sep=SEPARATOR.strip())
                )
                translations = resp.content.split(SEPARATOR.strip())
                # 对齐翻译结果到对应 item
                for j, (idx, item) in enumerate(batch):
                    if j < len(translations):
                        items[idx]["content_zh"] = translations[j].strip()
                    else:
                        items[idx]["content_zh"] = item.get("content", "")
            except Exception as e:
                logger.warning(f"[translate] 批量翻译失败 (batch {batch_start}): {e}")
                for idx, item in batch:
                    items[idx]["content_zh"] = item.get("content", "")

    translated_count = sum(1 for it in items if it.get("content_zh"))
    logger.info(f"[translate] 完成: {translated_count}/{len(items)} 条已翻译 "
                f"(批量调用 {len(non_zh)//BATCH_SIZE + min(1, len(non_zh)%BATCH_SIZE)} 次)")
    return {"translated_items": items, "current_step": "translate_done"}
