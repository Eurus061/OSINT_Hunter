import json
import logging
from pathlib import Path
from datetime import datetime
from langchain_core.tools import tool

from app.llm.chat_models import get_llm
from app.llm.prompts import REPORT_PROMPT
from app.config import settings

logger = logging.getLogger(__name__)


@tool
async def generate_report_tool(analysis_json: str) -> str:
    """基于分析结果生成威胁情报报告 (Markdown 格式)。

    Args:
        analysis_json: LLM 分析结果 + 统计信息 JSON

    Returns:
        JSON 字符串，包含 report 和 filepath
    """
    data = json.loads(analysis_json)
    llm = get_llm(temperature=0.3)

    result = await llm.ainvoke(REPORT_PROMPT.format(
        analysis_result=json.dumps(
            data.get("analysis_result", {}), ensure_ascii=False, indent=2
        ),
        total_items=data.get("total_items", 0),
        sources=", ".join(data.get("sources", [])),
    ))
    report = result.content

    report_dir = Path(settings.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = report_dir / f"threat_report_{ts}.md"
    filepath.write_text(report, encoding="utf-8")

    return json.dumps({"report": report, "filepath": str(filepath)}, ensure_ascii=False)
