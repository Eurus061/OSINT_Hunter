"""
OSINT Hunter — LangGraph Agent 入口

CLI 用法:
    uv run python -m app.main --keywords "ransomware,APT29" --time-range 24h

Web 用法:
    uv run uvicorn app.main:app --reload --port 8000
"""

import asyncio
import argparse
import json
import uuid
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload

from app.state import make_initial_state
from app.graph import graph_app, run_graph_and_finalize, shutdown_checkpointer
from app.database.models import init_db, Task, IntelItem
from app.database.engine import AsyncSessionLocal
from app.database.crud import (
    get_recent_intel, get_stats, search_intel_fts, update_task,
    get_trend_data, get_source_distribution, get_distinct_sources,
    get_daily_briefing_data,
    get_crawl_schedules, get_crawl_schedule, create_crawl_schedule,
    update_crawl_schedule, delete_crawl_schedule, mark_crawl_schedule_run,
    get_briefing_schedules, get_briefing_schedule, create_briefing_schedule,
    update_briefing_schedule, delete_briefing_schedule, mark_briefing_sent,
    get_ioc_graph_data, get_intel_paginated,
)
from app.config import settings
from app.scheduler import start_scheduler, scheduler
from app.webhooks.feishu import send_daily_briefing, build_briefing_html

# ── Logging ──
log_dir = Path("data/logs")
log_dir.mkdir(parents=True, exist_ok=True)

file_handler = RotatingFileHandler(
    log_dir / "osint.log", maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8",
)
file_handler.setFormatter(logging.Formatter(
    "%(asctime)s [%(name)s] %(levelname)s: %(message)s"
))
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(
    "%(asctime)s [%(name)s] %(levelname)s: %(message)s"
))

logging.basicConfig(level=logging.INFO, handlers=[console_handler, file_handler])
logger = logging.getLogger(__name__)


# ═══ FastAPI 生命周期 ═══

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await start_scheduler()
    # 启动时后台刷新一次情报源状态
    asyncio.create_task(_refresh_source_status())
    logger.info("OSINT Hunter (LangGraph) 启动完成")
    yield
    scheduler.shutdown()
    await shutdown_checkpointer()
    logger.info("OSINT Hunter 关闭")


app = FastAPI(
    title="OSINT Hunter - LangGraph Agent",
    version="1.2.0",
    lifespan=lifespan,
)

# ── CORS Middleware ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static & Templates ──
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

templates_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(templates_dir))


# ═══ 请求模型 ═══

class CrawlRequest(BaseModel):
    keywords: list[str] = Field(..., min_length=1, max_length=20)
    time_range: str = Field(default="24h", pattern="^(6h|24h|7d|30d)$")
    target_type: str = Field(default="all", pattern="^(ioc|ttp|event|all)$")
    keyword_logic: str = Field(default="any", pattern="^(any|all)$")
    run_mode: str = Field(default="custom", pattern="^(custom|today_latest|schedule_retry)$")
    retry_of_task_id: str | None = None


class BriefingSendRequest(BaseModel):
    date: str | None = None


LATEST_INTEL_KEYWORDS = [
    "漏洞",
    "CVE",
    "vulnerability",
    "exploit",
    "勒索软件",
    "ransomware",
    "APT",
    "恶意软件",
    "malware",
    "数据泄露",
    "phishing",
]


def _normalize_keywords(keywords: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        cleaned = keyword.strip()
        lowered = cleaned.lower()
        if not cleaned or lowered in seen:
            continue
        normalized.append(cleaned)
        seen.add(lowered)
    return normalized[:20]


async def _create_and_start_task(
    req: CrawlRequest,
    *,
    task_name: str | None = None,
    schedule_id: str | None = None,
) -> dict[str, str]:
    keywords = _normalize_keywords(req.keywords)
    if not keywords:
        raise HTTPException(400, "至少需要提供一个关键词")

    task_id = str(uuid.uuid4())
    payload = {
        "keywords": keywords,
        "time_range": req.time_range,
        "target_type": req.target_type,
        "keyword_logic": req.keyword_logic,
        "run_mode": req.run_mode,
        "retry_of_task_id": req.retry_of_task_id,
    }

    async with AsyncSessionLocal() as session:
        task = Task(
            id=task_id,
            name=task_name or f"爬取: {','.join(keywords[:3])}",
            status="running",
            params_json=json.dumps(payload, ensure_ascii=False),
        )
        session.add(task)
        await session.commit()

    initial_state = make_initial_state(
        keywords=keywords,
        time_range=req.time_range,
        target_type=req.target_type,
        keyword_logic=req.keyword_logic,
    )
    initial_state["task_id"] = task_id

    config = {"configurable": {"thread_id": task_id}}

    async def _run():
        try:
            new_items = await run_graph_and_finalize(initial_state, config)
            logger.info(f"[task={task_id[:8]}] 完成, new_items={new_items}")
            if schedule_id:
                await mark_crawl_schedule_run(schedule_id, new_items)
        except Exception as e:
            logger.error(f"[task={task_id[:8]}] 失败: {e}", exc_info=True)
            await update_task(task_id, "failed", error=str(e))

    asyncio.create_task(_run())

    return {
        "task_id": task_id,
        "status": "running",
        "message": "任务已提交",
        "watch_url": f"/api/v1/tasks/{task_id}",
    }


# ═══ Health Check (cached) ═══

_source_status_cache: dict[str, bool] = {}
_source_status_lock = asyncio.Lock()
_last_source_check: float = 0  # epoch timestamp
SOURCE_CHECK_TTL = 300  # re-check sources every 5 minutes


async def _refresh_source_status():
    """Refresh source health cache sequentially (Windows connection limit)."""
    global _source_status_cache, _last_source_check
    from app.collector.engine import ScraplingEngine
    from scrapling.fetchers import AsyncFetcher

    source_classes = ScraplingEngine.get_default_source_classes()
    for cls in source_classes:
        name = getattr(cls, "name", cls.__name__)
        base_url = getattr(cls, "base_url", "")
        try:
            resp = await AsyncFetcher.get(base_url)
            _source_status_cache[name] = resp.status < 500 if base_url else True
        except Exception:
            _source_status_cache[name] = False
    _last_source_check = asyncio.get_event_loop().time()


@app.get("/health")
async def health():
    """健康检查: 返回各组件状态 (总超时8秒)"""
    import httpx
    import time as _time

    # ── DB check ──
    db_ok = False
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(select(1))
            db_ok = True
    except Exception:
        pass

    # ── LLM check (5s timeout) ──
    llm_ok = False
    if settings.deepseek_api_key:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                resp = await c.get(
                    f"{settings.deepseek_base_url}/models",
                    headers={"Authorization": f"Bearer {settings.deepseek_api_key}"},
                )
                llm_ok = resp.status_code == 200
        except Exception:
            pass

    # ── Source status (cached, refresh in background if stale) ──
    now = asyncio.get_event_loop().time()
    if not _source_status_cache or (now - _last_source_check) > SOURCE_CHECK_TTL:
        if _source_status_lock.locked():
            pass  # another request is already refreshing
        else:
            asyncio.create_task(_refresh_source_status())

    return {
        "status": "ok" if (db_ok and llm_ok) else "degraded",
        "database": "ok" if db_ok else "error",
        "llm_api": "ok" if llm_ok else "error",
        "sources": _source_status_cache or {},
        "version": "1.2.0",
    }


# ═══ 页面路由 ═══

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    stats = await get_stats()
    items = await get_recent_intel(limit=10)
    return templates.TemplateResponse(request, "dashboard.html", {
        "active_page": "dashboard",
        "stats": stats,
        "recent_items": items,
        "today_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    })


@app.get("/intel", response_class=HTMLResponse)
async def intel_list_page(
    request: Request,
    search: str | None = None,
    severity: str | None = None,
    source: str | None = None,
    page: int = 1,
    limit: int = 20,
):
    result = await get_intel_paginated(
        page=page, page_size=limit,
        severity=severity, source=source, search=search,
    )

    sources = await get_distinct_sources()

    return templates.TemplateResponse(request, "intel_list.html", {
        "active_page": "intel",
        "items": result["items"],
        "sources": sources,
        "search": search or "",
        "severity": severity or "",
        "source_filter": source or "",
        "page": page,
        "page_size": limit,
        "total": result["total"],
        "total_pages": result["total_pages"],
    })


@app.get("/intel/{intel_id}", response_class=HTMLResponse)
async def intel_detail_page(request: Request, intel_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IntelItem)
            .where(IntelItem.id == intel_id)
            .options(selectinload(IntelItem.iocs))
        )
        item = result.scalar_one_or_none()
        if not item:
            raise HTTPException(404, "情报不存在")

    return templates.TemplateResponse(request, "intel_detail.html", {
        "active_page": "intel",
        "item": item,
        "iocs": item.iocs,
    })


@app.get("/schedules", response_class=HTMLResponse)
async def schedules_page(request: Request):
    return templates.TemplateResponse(request, "schedules.html", {
        "active_page": "schedules",
    })


@app.get("/daily-briefing", response_class=HTMLResponse)
async def daily_briefing_page(request: Request, date: str | None = None):
    if date is None:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    data = await get_daily_briefing_data(date)
    stats = await get_stats()
    briefing_html = build_briefing_html(data, date)

    top_ioc_types = {}
    for ioc in data.get("top_iocs", []):
        t = ioc.get("type", "unknown")
        top_ioc_types[t] = top_ioc_types.get(t, 0) + 1

    return templates.TemplateResponse(request, "daily_briefing.html", {
        "active_page": "briefing",
        "date": date,
        "briefing_content": briefing_html,
        "stats": stats,
        "top_ioc_types": sorted(top_ioc_types.items(), key=lambda x: x[1], reverse=True),
        "webhook_status": settings.feishu_webhook_url[:50] + "..." if settings.feishu_webhook_url else "未配置",
        "webhook_configured": bool(settings.feishu_webhook_url),
        "briefing_time": settings.daily_briefing_time,
    })


# ═══ API: 任务 ═══

@app.post("/api/v1/tasks")
async def create_task(req: CrawlRequest):
    return await _create_and_start_task(req)


@app.post("/api/v1/tasks/latest")
async def create_latest_task():
    return await _create_and_start_task(
        CrawlRequest(
            keywords=LATEST_INTEL_KEYWORDS,
            time_range="24h",
            target_type="all",
            keyword_logic="any",
            run_mode="today_latest",
        ),
        task_name="一键抓取今日最新情报",
    )


@app.get("/api/v1/tasks/{task_id}")
async def get_task(task_id: str):
    async with AsyncSessionLocal() as session:
        task = await session.get(Task, task_id)
        if not task:
            raise HTTPException(404, "任务不存在")
        return {
            "task_id": task.id, "name": task.name, "status": task.status,
            "total_items": task.total_items, "new_items": task.new_items,
            "error": task.error,
            "params_json": task.params_json,
            "created_at": str(task.created_at),
            "finished_at": str(task.finished_at) if task.finished_at else None,
        }


@app.get("/api/v1/tasks")
async def list_tasks(limit: int = 20):
    async with AsyncSessionLocal() as session:
        tasks = (await session.execute(
            select(Task).order_by(desc(Task.created_at)).limit(limit)
        )).scalars().all()
        return [{
            "task_id": t.id, "name": t.name, "status": t.status,
            "total_items": t.total_items, "new_items": t.new_items,
            "error": t.error, "params_json": t.params_json,
            "created_at": str(t.created_at),
        } for t in tasks]


@app.post("/api/v1/tasks/{task_id}/retry")
async def retry_task(task_id: str):
    async with AsyncSessionLocal() as session:
        task = await session.get(Task, task_id)
        if not task:
            raise HTTPException(404, "任务不存在")

    params = {}
    try:
        params = json.loads(task.params_json or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(400, "原任务参数损坏，无法重试") from exc

    keywords = _normalize_keywords(params.get("keywords", []))
    if not keywords:
        raise HTTPException(400, "原任务缺少关键词，无法重试")

    return await _create_and_start_task(
        CrawlRequest(
            keywords=keywords,
            time_range=params.get("time_range", "24h"),
            target_type=params.get("target_type", "all"),
            keyword_logic=params.get("keyword_logic", "any"),
            run_mode="schedule_retry",
            retry_of_task_id=task_id,
        ),
        task_name=f"重试任务: {task.name}",
    )


# ═══ API: 情报查询 ═══

@app.get("/api/v1/intel")
async def list_intel(
    page: int = 1,
    page_size: int = 50,
    limit: int | None = None,  # backward-compat: maps to page_size
    severity: str | None = None,
    source: str | None = None,
    search: str | None = None,
):
    if limit is not None and page_size == 50:
        page_size = limit
    result = await get_intel_paginated(
        page=page, page_size=page_size,
        severity=severity, source=source, search=search,
    )

    return {
        "items": [{
            "id": i.id, "uid": i.uid, "title": i.title,
            "summary": i.summary, "source_name": i.source_name,
            "source_url": i.source_url, "severity": i.severity,
            "confidence": i.confidence, "attack_type": i.attack_type,
            "published_at": str(i.published_at) if i.published_at else None,
            "created_at": str(i.created_at),
        } for i in result["items"]],
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "total_pages": result["total_pages"],
    }


@app.get("/api/v1/intel/{intel_id}")
async def get_intel_detail(intel_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IntelItem)
            .where(IntelItem.id == intel_id)
            .options(selectinload(IntelItem.iocs))
        )
        intel = result.scalar_one_or_none()
        if not intel:
            raise HTTPException(404, "情报不存在")
        return {
            "id": intel.id, "uid": intel.uid, "title": intel.title,
            "summary": intel.summary, "content": intel.content,
            "content_zh": intel.content_zh,
            "source_name": intel.source_name, "source_url": intel.source_url,
            "severity": intel.severity, "confidence": intel.confidence,
            "attack_type": intel.attack_type,
            "iocs": [{"type": ioc.ioc_type, "value": ioc.value, "context": ioc.context}
                     for ioc in intel.iocs],
            "published_at": str(intel.published_at) if intel.published_at else None,
            "created_at": str(intel.created_at),
        }


# ═══ API: 统计 ═══

@app.get("/api/v1/stats")
async def statistics():
    return await get_stats()


@app.get("/api/v1/stats/trend")
async def trend_stats(days: int = 7):
    return await get_trend_data(days)


@app.get("/api/v1/stats/sources")
async def source_stats():
    return await get_source_distribution()


@app.get("/api/v1/graph/ioc")
async def ioc_graph(limit: int = 200):
    """IOC 关系图谱数据: 返回 nodes + edges 用于前端可视化。

    图谱包含:
      - IOC 节点 (IP/域名/URL/Hash/CVE)
      - 攻击行为体节点
      - 攻击类型节点
      - 情报条目节点
      - 边: 包含关系、归属关系、跨源关联
    """
    return await get_ioc_graph_data(limit=limit)


# ═══ API: 调度管理 ═══

class CrawlScheduleRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    enabled: bool = True
    keywords: list[str] = Field(..., min_length=1, max_length=20)
    time_range: str = Field(default="24h", pattern="^(24h|7d|30d|6h)$")
    target_type: str = Field(default="all", pattern="^(ioc|ttp|event|all)$")
    interval_minutes: int = Field(default=120, ge=10, le=1440)
    sources: list[str] | None = None


class CrawlScheduleUpdateRequest(BaseModel):
    name: str | None = None
    enabled: bool | None = None
    keywords: list[str] | None = None
    time_range: str | None = None
    target_type: str | None = None
    interval_minutes: int | None = None
    sources: list[str] | None = None


class BriefingScheduleRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    enabled: bool = True
    push_time: str = Field(default="09:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    feishu_webhook_url: str | None = None


class BriefingScheduleUpdateRequest(BaseModel):
    name: str | None = None
    enabled: bool | None = None
    push_time: str | None = None
    feishu_webhook_url: str | None = None


# ── Crawl Schedules ──

@app.get("/api/v1/schedules/crawl")
async def list_crawl_schedules():
    schedules = await get_crawl_schedules()
    return [{
        "id": s.id,
        "name": s.name,
        "enabled": s.enabled,
        "keywords": json.loads(s.keywords_json),
        "time_range": s.time_range,
        "target_type": s.target_type,
        "interval_minutes": s.interval_minutes,
        "sources": json.loads(s.sources_json) if s.sources_json else None,
        "last_run_at": str(s.last_run_at) if s.last_run_at else None,
        "last_new_items": s.last_new_items,
        "created_at": str(s.created_at),
    } for s in schedules]


@app.post("/api/v1/schedules/crawl")
async def create_crawl_schedule_api(req: CrawlScheduleRequest):
    sched = await create_crawl_schedule(req.model_dump())
    from app.scheduler import add_crawl_job
    add_crawl_job(sched)
    return {"id": sched.id, "name": sched.name, "message": "爬取调度已创建"}


@app.put("/api/v1/schedules/crawl/{schedule_id}")
async def update_crawl_schedule_api(schedule_id: str, req: CrawlScheduleUpdateRequest):
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    sched = await update_crawl_schedule(schedule_id, data)
    if not sched:
        raise HTTPException(404, "调度不存在")
    from app.scheduler import remove_crawl_job, add_crawl_job
    remove_crawl_job(schedule_id)
    if sched.enabled:
        add_crawl_job(sched)
    return {"id": sched.id, "message": "爬取调度已更新"}


@app.delete("/api/v1/schedules/crawl/{schedule_id}")
async def delete_crawl_schedule_api(schedule_id: str):
    ok = await delete_crawl_schedule(schedule_id)
    if not ok:
        raise HTTPException(404, "调度不存在")
    from app.scheduler import remove_crawl_job
    remove_crawl_job(schedule_id)
    return {"message": "爬取调度已删除"}


@app.post("/api/v1/schedules/crawl/{schedule_id}/run")
async def run_crawl_schedule_now(schedule_id: str, latest_only: bool = Query(default=True)):
    sched = await get_crawl_schedule(schedule_id)
    if not sched:
        raise HTTPException(404, "调度不存在")
    if not sched.enabled:
        raise HTTPException(400, "调度已禁用，请先启用")

    keywords = json.loads(sched.keywords_json)
    effective_time_range = "24h" if latest_only else sched.time_range
    
    result = await _create_and_start_task(
        CrawlRequest(
            keywords=keywords,
            time_range=effective_time_range,
            target_type=sched.target_type,
            run_mode="today_latest" if latest_only else "custom",
        ),
        task_name=f"{'手动抓取今日情报' if latest_only else '手动执行调度'}: {sched.name}",
        schedule_id=schedule_id
    )
    result["message"] = (
        f"已触发今日最新情报抓取: {sched.name}"
        if latest_only else f"已按配置触发调度: {sched.name}"
    )
    return result


# ── Briefing Schedules ──

@app.get("/api/v1/schedules/briefing")
async def list_briefing_schedules():
    schedules = await get_briefing_schedules()
    return [{
        "id": s.id,
        "name": s.name,
        "enabled": s.enabled,
        "push_time": s.push_time,
        "feishu_webhook_url": s.feishu_webhook_url,
        "last_sent_at": str(s.last_sent_at) if s.last_sent_at else None,
        "created_at": str(s.created_at),
    } for s in schedules]


@app.post("/api/v1/schedules/briefing")
async def create_briefing_schedule_api(req: BriefingScheduleRequest):
    sched = await create_briefing_schedule(req.model_dump())
    from app.scheduler import add_briefing_job
    add_briefing_job(sched)
    return {"id": sched.id, "name": sched.name, "message": "推送调度已创建"}


@app.put("/api/v1/schedules/briefing/{schedule_id}")
async def update_briefing_schedule_api(schedule_id: str, req: BriefingScheduleUpdateRequest):
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    sched = await update_briefing_schedule(schedule_id, data)
    if not sched:
        raise HTTPException(404, "调度不存在")
    from app.scheduler import remove_briefing_job, add_briefing_job
    remove_briefing_job(schedule_id)
    if sched.enabled:
        add_briefing_job(sched)
    return {"id": sched.id, "message": "推送调度已更新"}


@app.delete("/api/v1/schedules/briefing/{schedule_id}")
async def delete_briefing_schedule_api(schedule_id: str):
    ok = await delete_briefing_schedule(schedule_id)
    if not ok:
        raise HTTPException(404, "调度不存在")
    from app.scheduler import remove_briefing_job
    remove_briefing_job(schedule_id)
    return {"message": "推送调度已删除"}


@app.post("/api/v1/schedules/briefing/{schedule_id}/send")
async def send_briefing_now(schedule_id: str):
    sched = await get_briefing_schedule(schedule_id)
    if not sched:
        raise HTTPException(404, "调度不存在")
    webhook_url = sched.feishu_webhook_url or settings.feishu_webhook_url
    if not webhook_url:
        raise HTTPException(400, "未配置飞书 Webhook URL")

    from app.webhooks.feishu import send_daily_briefing
    result = await send_daily_briefing(webhook_url=webhook_url)
    if result.get("success"):
        await mark_briefing_sent(schedule_id)
    else:
        raise HTTPException(400, result.get("message", "推送失败"))
    return result


# ═══ API: 日报 ═══

@app.get("/api/v1/daily-briefing")
async def get_briefing(date: str | None = None):
    if date is None:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = await get_daily_briefing_data(date)
    briefing_html = build_briefing_html(data, date)
    return {
        "date": date,
        "data": data,
        "briefing_html": briefing_html,
    }


@app.post("/api/v1/daily-briefing/send")
async def send_briefing(req: BriefingSendRequest):
    result = await send_daily_briefing(date=req.date)
    if not result["success"]:
        raise HTTPException(400, result.get("message", "推送失败"))
    return result


# ═══ CLI 入口 ═══

async def _run_cli():
    parser = argparse.ArgumentParser(description="OSINT Hunter CLI")
    parser.add_argument("--keywords", type=str, required=True, help="搜索关键字, 逗号分隔 (如 'ransomware,APT29')")
    parser.add_argument("--time-range", type=str, default="24h", choices=["24h", "7d", "30d"])
    parser.add_argument("--target-type", type=str, default="all", choices=["ioc", "ttp", "event", "all"])
    parser.add_argument("--output", type=str, default=None, help="报告保存路径")
    args = parser.parse_args()

    keywords = [k.strip() for k in args.keywords.split(",")]
    state = make_initial_state(
        keywords=keywords,
        time_range=args.time_range,
        target_type=args.target_type,
    )

    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    final_state = None

    async for event in graph_app.astream(state, config):
        node_name = list(event.keys())[0]
        data = event[node_name]
        step = data.get("current_step", node_name)
        logger.info(f"  [{node_name}] {step}")

        if "report" in node_name:
            final_state = data

    if final_state:
        report = final_state.get("report", "")
        print(f"\n{'='*60}")
        print(report[:2000])
        print(f"\n... 完整报告: {final_state.get('report_path', '')}")
        print(f"有效情报: {final_state.get('new_items_count', 0)}")

        if args.output:
            Path(args.output).write_text(report, encoding="utf-8")
            print(f"报告已保存: {args.output}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        asyncio.run(_run_cli())
    else:
        import uvicorn
        uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True, reload_dirs=["app"])
