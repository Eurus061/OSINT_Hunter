"""
LangGraph StateGraph — 威胁情报流水线核心编排

图结构:
    START → crawl → normalize ──(有数据)──→ translate → analyze → report → END
                         │
                         └──(无数据/错误)──→ finish → END
"""

import logging
import sqlite3
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver

from app.state import AgentState
from app.nodes.crawl_node import crawl_node
from app.nodes.normalize_node import normalize_node, should_continue
from app.nodes.translate_node import translate_node
from app.nodes.analyze_node import analyze_node
from app.nodes.report_node import report_node
from app.nodes.finish_node import finish_node

logger = logging.getLogger(__name__)

# 模块级资源管理器：确保 checkpointer 连接在应用生命周期内保持打开
_exit_stack = ExitStack()


async def run_graph_and_finalize(state: AgentState, config: dict[str, Any]) -> int:
    """Run the full LangGraph workflow and return new_items_count.

    Extracts new_items_count from the last event that carries it (report node),
    so callers don't need to hardcode 0 or re-parse the stream.
    """
    new_items = 0
    async for event in graph_app.astream(state, config):
        node_name = list(event.keys())[0] if event else "?"
        data = event.get(node_name, {})
        if "new_items_count" in data:
            new_items = data["new_items_count"]
        logger.debug(f"[graph] step: {node_name}")
    return new_items


def build_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    workflow.add_node("crawl", crawl_node)
    workflow.add_node("normalize", normalize_node)
    workflow.add_node("translate", translate_node)
    workflow.add_node("analyze", analyze_node)
    workflow.add_node("report", report_node)
    workflow.add_node("finish", finish_node)

    workflow.set_entry_point("crawl")
    workflow.add_edge("crawl", "normalize")

    workflow.add_conditional_edges(
        "normalize",
        should_continue,
        {"translate": "translate", "finish": "finish"},
    )

    workflow.add_edge("translate", "analyze")
    workflow.add_edge("analyze", "report")
    workflow.add_edge("report", END)
    workflow.add_edge("finish", END)

    return workflow


def create_app():
    workflow = build_graph()
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "checkpoint.db"

    # 使用同步 sqlite3 连接 + ExitStack 管理生命周期
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    _exit_stack.callback(conn.close)
    checkpointer = SqliteSaver(conn)
    checkpointer.setup()

    return workflow.compile(checkpointer=checkpointer)


def shutdown_checkpointer():
    """Clean up checkpointer resources on app shutdown."""
    _exit_stack.close()
    logger.info("[graph] Checkpointer 已关闭")


graph_app = create_app()
