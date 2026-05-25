import json
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from app.state import make_initial_state
from app.graph import run_graph_and_finalize
from app.config import settings
from app.webhooks.feishu import send_daily_briefing

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


async def _run_crawl(schedule_id: str, keywords: list[str], time_range: str, target_type: str):
    """Execute a crawl from a schedule."""
    logger.info(f"[Scheduler] 爬取触发: schedule={schedule_id} keywords={keywords[:3]}...")
    state = make_initial_state(keywords=keywords, time_range=time_range, target_type=target_type)
    state["task_id"] = schedule_id
    config = {"configurable": {"thread_id": f"sched_{schedule_id}"}}
    from app.database.crud import mark_crawl_schedule_run
    new_items = await run_graph_and_finalize(state, config)
    await mark_crawl_schedule_run(schedule_id, new_items)
    logger.info(f"[Scheduler:{schedule_id[:8]}] 完成, new_items={new_items}")


async def _send_briefing(schedule_id: str, webhook_url: str | None = None):
    """Send a daily briefing from a schedule."""
    logger.info(f"[Scheduler] 日报推送触发: schedule={schedule_id}")
    try:
        from app.database.crud import mark_briefing_sent
        url = webhook_url or settings.feishu_webhook_url
        result = await send_daily_briefing(webhook_url=url)
        if result.get("success"):
            await mark_briefing_sent(schedule_id)
            logger.info(f"[Scheduler:{schedule_id[:8]}] 日报推送成功")
        else:
            logger.warning(f"[Scheduler:{schedule_id[:8]}] 日报推送跳过: {result.get('message')}")
    except Exception as e:
        logger.error(f"[Scheduler:{schedule_id[:8]}] 日报推送失败: {e}")


# ═══ Dynamic job management ═══

def add_crawl_job(sched) -> None:
    """Add or replace a crawl schedule job."""
    if not sched.enabled:
        return
    job_id = f"crawl_{sched.id}"
    keywords = json.loads(sched.keywords_json)
    scheduler.add_job(
        _run_crawl,
        trigger=IntervalTrigger(minutes=sched.interval_minutes),
        args=[sched.id, keywords, sched.time_range, sched.target_type],
        id=job_id,
        replace_existing=True,
    )
    logger.info(f"[Scheduler] 爬取任务注册: {sched.name} (间隔={sched.interval_minutes}min)")


def remove_crawl_job(schedule_id: str) -> None:
    """Remove a crawl schedule job."""
    job_id = f"crawl_{schedule_id}"
    try:
        scheduler.remove_job(job_id)
        logger.info(f"[Scheduler] 爬取任务移除: {schedule_id}")
    except Exception:
        pass


def add_briefing_job(sched) -> None:
    """Add or replace a briefing schedule job."""
    if not sched.enabled:
        return
    job_id = f"briefing_{sched.id}"
    hour, minute = map(int, sched.push_time.split(":"))
    webhook_url = sched.feishu_webhook_url or settings.feishu_webhook_url
    if not webhook_url:
        logger.warning(f"[Scheduler] 日报推送 {sched.name} 未配置 Webhook URL，跳过")
        return
    scheduler.add_job(
        _send_briefing,
        trigger=CronTrigger(hour=hour, minute=minute),
        args=[sched.id, webhook_url],
        id=job_id,
        replace_existing=True,
    )
    logger.info(f"[Scheduler] 日报推送注册: {sched.name} (时间={sched.push_time})")


def remove_briefing_job(schedule_id: str) -> None:
    """Remove a briefing schedule job."""
    job_id = f"briefing_{schedule_id}"
    try:
        scheduler.remove_job(job_id)
        logger.info(f"[Scheduler] 日报推送移除: {schedule_id}")
    except Exception:
        pass


# ═══ Startup ═══

async def start_scheduler():
    """Load schedules from DB and register all enabled jobs. Must be called from async context."""
    from app.database.crud import (
        get_all_enabled_crawl_schedules,
        get_all_enabled_briefing_schedules,
        ensure_default_schedules,
    )

    await ensure_default_schedules()

    crawl_schedules = await get_all_enabled_crawl_schedules()
    for s in crawl_schedules:
        add_crawl_job(s)
    logger.info(f"[Scheduler] 已加载 {len(crawl_schedules)} 个爬取调度")

    briefing_schedules = await get_all_enabled_briefing_schedules()
    for s in briefing_schedules:
        add_briefing_job(s)
    logger.info(f"[Scheduler] 已加载 {len(briefing_schedules)} 个推送调度")

    scheduler.start()
    logger.info("[Scheduler] 调度器启动完成")
