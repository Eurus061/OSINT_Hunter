"""LangGraph AgentState — 贯穿所有节点的共享状态"""

from typing import TypedDict


class AgentState(TypedDict):
    # ── 输入参数 ──
    keywords: list[str]
    time_range: str            # "24h" | "7d" | "30d"
    target_type: str           # "ioc" | "ttp" | "event" | "all"
    keyword_logic: str         # "any" | "all"

    # ── 流水线数据 ──
    raw_items: list[dict]
    normalized_items: list[dict]
    translated_items: list[dict]
    analysis_result: dict

    # ── 输出 ──
    report: str
    report_path: str
    task_id: str

    # ── 统计 ──
    total_crawled: int
    new_items_count: int
    duplicate_count: int
    sources_used: list[str]

    # ── 错误与告警 ──
    error: str
    crawl_errors: list[dict]   # [{"source": str, "keyword": str, "error": str}]
    warnings: list[str]

    # ── 控制 ──
    current_step: str


def make_initial_state(
    keywords: list[str],
    time_range: str = "24h",
    target_type: str = "all",
    keyword_logic: str = "any",
) -> AgentState:
    return AgentState(
        keywords=keywords,
        time_range=time_range,
        target_type=target_type,
        keyword_logic=keyword_logic,
        raw_items=[],
        normalized_items=[],
        translated_items=[],
        analysis_result={},
        report="",
        report_path="",
        task_id="",
        total_crawled=0,
        new_items_count=0,
        duplicate_count=0,
        sources_used=[],
        error="",
        crawl_errors=[],
        warnings=[],
        current_step="init",
    )
