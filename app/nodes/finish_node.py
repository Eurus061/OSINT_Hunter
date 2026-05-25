import logging
from app.state import AgentState
from app.database.crud import update_task

logger = logging.getLogger(__name__)


async def finish_node(state: AgentState) -> dict:
    """流水线提前结束（无数据 / 全部去重 / 爬取失败），更新任务状态"""
    task_id = state.get("task_id", "")
    error = state.get("error", "")
    raw_items = state.get("raw_items", [])
    crawl_errors = state.get("crawl_errors", [])
    total_crawled = state.get("total_crawled", 0)

    if error and not raw_items:
        # 爬取顶层异常，所有源均失败
        logger.warning(f"[finish] 爬取失败: {error}")
        if task_id:
            await update_task(task_id, "failed", error=error)
        status = "failed"
    elif crawl_errors:
        # 部分源失败但可能有数据已入库（如有 raw_items 但全部去重）
        logger.warning(f"[finish] 部分源失败: {len(crawl_errors)} 个源出错, crawled={total_crawled}")
        if task_id:
            await update_task(task_id, "completed",
                total_items=total_crawled, new_items=0,
                error=f"部分源失败: {len(crawl_errors)} 个源")
        status = "completed_partial"
    else:
        logger.info(f"[finish] 无新增数据: crawled={total_crawled}, raw_items={len(raw_items)}")
        if task_id:
            await update_task(task_id, "completed",
                total_items=total_crawled, new_items=0)
        status = "completed"

    logger.info(f"[finish] 流水线结束, 状态={status}")
    return {"current_step": "finished", "error": error}
