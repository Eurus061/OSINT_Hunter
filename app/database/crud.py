import json
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import IntelItem, IOC, Task, CrawlSchedule, BriefingSchedule
from app.database.engine import AsyncSessionLocal


# ═══ Crawl Schedule CRUD ═══

async def get_crawl_schedules() -> list[CrawlSchedule]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(CrawlSchedule).order_by(CrawlSchedule.created_at)
        )
        return list(result.scalars().all())


async def get_crawl_schedule(schedule_id: str) -> CrawlSchedule | None:
    async with AsyncSessionLocal() as session:
        return await session.get(CrawlSchedule, schedule_id)


async def create_crawl_schedule(data: dict) -> CrawlSchedule:
    async with AsyncSessionLocal() as session:
        sched = CrawlSchedule(
            name=data["name"],
            enabled=data.get("enabled", True),
            keywords_json=json.dumps(data.get("keywords", []), ensure_ascii=False),
            time_range=data.get("time_range", "24h"),
            target_type=data.get("target_type", "all"),
            interval_minutes=data.get("interval_minutes", 120),
            sources_json=json.dumps(data.get("sources", []), ensure_ascii=False) if data.get("sources") else None,
        )
        session.add(sched)
        await session.commit()
        await session.refresh(sched)
        return sched


async def update_crawl_schedule(schedule_id: str, data: dict) -> CrawlSchedule | None:
    async with AsyncSessionLocal() as session:
        sched = await session.get(CrawlSchedule, schedule_id)
        if not sched:
            return None
        for field in ["name", "enabled", "time_range", "target_type", "interval_minutes"]:
            if field in data:
                setattr(sched, field, data[field])
        if "keywords" in data:
            sched.keywords_json = json.dumps(data["keywords"], ensure_ascii=False)
        if "sources" in data:
            sched.sources_json = json.dumps(data["sources"], ensure_ascii=False) if data["sources"] else None
        await session.commit()
        await session.refresh(sched)
        return sched


async def delete_crawl_schedule(schedule_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        sched = await session.get(CrawlSchedule, schedule_id)
        if not sched:
            return False
        await session.delete(sched)
        await session.commit()
        return True


async def mark_crawl_schedule_run(schedule_id: str, new_items: int):
    async with AsyncSessionLocal() as session:
        sched = await session.get(CrawlSchedule, schedule_id)
        if sched:
            sched.last_run_at = datetime.now(timezone.utc)
            sched.last_new_items = new_items
            await session.commit()


# ═══ Briefing Schedule CRUD ═══

async def get_briefing_schedules() -> list[BriefingSchedule]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(BriefingSchedule).order_by(BriefingSchedule.created_at)
        )
        return list(result.scalars().all())


async def get_briefing_schedule(schedule_id: str) -> BriefingSchedule | None:
    async with AsyncSessionLocal() as session:
        return await session.get(BriefingSchedule, schedule_id)


async def create_briefing_schedule(data: dict) -> BriefingSchedule:
    async with AsyncSessionLocal() as session:
        sched = BriefingSchedule(
            name=data["name"],
            enabled=data.get("enabled", True),
            push_time=data.get("push_time", "09:00"),
            feishu_webhook_url=data.get("feishu_webhook_url"),
        )
        session.add(sched)
        await session.commit()
        await session.refresh(sched)
        return sched


async def update_briefing_schedule(schedule_id: str, data: dict) -> BriefingSchedule | None:
    async with AsyncSessionLocal() as session:
        sched = await session.get(BriefingSchedule, schedule_id)
        if not sched:
            return None
        for field in ["name", "enabled", "push_time", "feishu_webhook_url"]:
            if field in data:
                setattr(sched, field, data[field])
        await session.commit()
        await session.refresh(sched)
        return sched


async def delete_briefing_schedule(schedule_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        sched = await session.get(BriefingSchedule, schedule_id)
        if not sched:
            return False
        await session.delete(sched)
        await session.commit()
        return True


async def mark_briefing_sent(schedule_id: str):
    async with AsyncSessionLocal() as session:
        sched = await session.get(BriefingSchedule, schedule_id)
        if sched:
            sched.last_sent_at = datetime.now(timezone.utc)
            await session.commit()


async def get_all_enabled_crawl_schedules() -> list[CrawlSchedule]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(CrawlSchedule).where(CrawlSchedule.enabled == True)
        )
        return list(result.scalars().all())


async def get_all_enabled_briefing_schedules() -> list[BriefingSchedule]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(BriefingSchedule).where(BriefingSchedule.enabled == True)
        )
        return list(result.scalars().all())


async def ensure_default_schedules():
    """Ensure default schedules exist in DB, create if none present."""
    existing_crawl = await get_crawl_schedules()
    if not existing_crawl:
        await create_crawl_schedule({
            "name": "常规威胁监控",
            "enabled": True,
            "keywords": [
                "ransomware", "data breach", "CVE exploit",
                "zero-day vulnerability", "APT attack", "phishing campaign",
                "malware", "botnet", "supply chain attack",
            ],
            "time_range": "24h",
            "target_type": "all",
            "interval_minutes": 120,
        })

    existing_briefing = await get_briefing_schedules()
    if not existing_briefing:
        await create_briefing_schedule({
            "name": "早间日报",
            "enabled": True,
            "push_time": "09:00",
        })


async def save_intel_batch(items: list[dict], task_id: str | None = None) -> int:
    async with AsyncSessionLocal() as session:
        saved = 0
        now_utc = datetime.now(timezone.utc)
        for item in items:
            pub_at = item.get("published_at") or now_utc
            intel = IntelItem(
                uid=item["uid"],
                title=item["title"],
                summary=item.get("summary", ""),
                content=item["content"],
                content_zh=item.get("content_zh", ""),
                source_name=item["source_name"],
                source_url=item["source_url"],
                language=item.get("language", "en"),
                published_at=pub_at,
                confidence=item.get("confidence", "medium"),
                severity=item.get("severity", "unknown"),
                attack_type=item.get("attack_type", ""),
                cross_source_count=item.get("cross_source_count", 1),
                tags_json=json.dumps(item.get("tags", []), ensure_ascii=False),
                actors_json=json.dumps(item.get("threat_actors", []), ensure_ascii=False),
                ttps_json=json.dumps(item.get("ttps", []), ensure_ascii=False),
                raw_meta_json=json.dumps(item.get("raw_meta", {}), ensure_ascii=False),
                task_id=task_id,
            )
            try:
                session.add(intel)
                await session.flush()
                for ioc_data in item.get("iocs", []):
                    session.add(IOC(
                        intel_id=intel.id,
                        ioc_type=ioc_data["type"],
                        value=ioc_data["value"],
                        context=ioc_data.get("context", ""),
                        confidence=ioc_data.get("confidence", "medium"),
                    ))
                saved += 1
            except Exception:
                await session.rollback()
                continue
        await session.commit()
        return saved


async def update_task(task_id: str, status: str, **kwargs):
    async with AsyncSessionLocal() as session:
        task = await session.get(Task, task_id)
        if task:
            task.status = status
            for k, v in kwargs.items():
                setattr(task, k, v)
            if status in ("done", "completed", "failed"):
                task.finished_at = datetime.now(timezone.utc)
            await session.commit()


async def get_recent_intel(limit: int = 50) -> list[IntelItem]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IntelItem).order_by(desc(IntelItem.created_at)).limit(limit)
        )
        return list(result.scalars().all())


async def search_intel_fts(query: str, limit: int = 50) -> list[IntelItem]:
    async with AsyncSessionLocal() as session:
        stmt = (
            select(IntelItem)
            .from_statement(
                select(IntelItem)
                .where(func.intel_fts.match(query))
                .order_by(desc(IntelItem.created_at))
                .limit(limit)
            )
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def get_intel_paginated(
    page: int = 1,
    page_size: int = 20,
    severity: str | None = None,
    source: str | None = None,
    search: str | None = None,
) -> dict:
    """真正的数据库层分页查询，支持过滤和全文搜索。

    Returns:
        {"items": [...], "total": int, "page": int, "page_size": int, "total_pages": int}
    """
    async with AsyncSessionLocal() as session:
        # 构建基础查询
        base = select(IntelItem)

        if search:
            base = base.where(func.intel_fts.match(search))
        if severity:
            base = base.where(IntelItem.severity == severity)
        if source:
            base = base.where(IntelItem.source_name == source)

        # 先查总数
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await session.execute(count_stmt)).scalar() or 0

        # 再查分页数据
        offset = (page - 1) * page_size
        data_stmt = base.order_by(desc(IntelItem.created_at)).offset(offset).limit(page_size)
        items = list((await session.execute(data_stmt)).scalars().all())

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }


async def get_stats() -> dict:
    async with AsyncSessionLocal() as session:
        total_intel = (await session.execute(select(func.count(IntelItem.id)))).scalar() or 0
        critical_count = (await session.execute(
            select(func.count(IntelItem.id)).where(IntelItem.severity == "critical")
        )).scalar() or 0
        high_count = (await session.execute(
            select(func.count(IntelItem.id)).where(IntelItem.severity == "high")
        )).scalar() or 0
        medium_count = (await session.execute(
            select(func.count(IntelItem.id)).where(IntelItem.severity == "medium")
        )).scalar() or 0
        low_count = (await session.execute(
            select(func.count(IntelItem.id)).where(IntelItem.severity == "low")
        )).scalar() or 0

        total_iocs = (await session.execute(select(func.count(IOC.id)))).scalar() or 0
        total_sources = (await session.execute(
            select(func.count(func.distinct(IntelItem.source_name)))
        )).scalar() or 0

        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        today_new = (await session.execute(
            select(func.count(IntelItem.id)).where(IntelItem.created_at >= today_start)
        )).scalar() or 0

        return {
            "total": total_intel,
            "critical": critical_count,
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
            "today_new": today_new,
            "total_iocs": total_iocs,
            "total_sources": total_sources,
            "total_intel": total_intel,
            "critical_count": critical_count,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
        }


async def get_trend_data(days: int = 7) -> list[dict]:
    """获取最近 N 天趋势数据"""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    results = []
    
    async with AsyncSessionLocal() as session:
        for i in range(days - 1, -1, -1):
            day_start = today - timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            
            day_total = (await session.execute(
                select(func.count(IntelItem.id)).where(
                    IntelItem.created_at >= day_start, IntelItem.created_at < day_end
                )
            )).scalar() or 0
            day_critical = (await session.execute(
                select(func.count(IntelItem.id)).where(
                    IntelItem.created_at >= day_start, IntelItem.created_at < day_end,
                    IntelItem.severity == "critical",
                )
            )).scalar() or 0
            day_high = (await session.execute(
                select(func.count(IntelItem.id)).where(
                    IntelItem.created_at >= day_start, IntelItem.created_at < day_end,
                    IntelItem.severity == "high",
                )
            )).scalar() or 0

            results.append({
                "date": day_start.strftime("%Y-%m-%d"),
                "count": day_total,
                "critical": day_critical,
                "high": day_high,
            })

    return results


async def get_source_distribution() -> list[dict]:
    """获取各情报来源的数量分布"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IntelItem.source_name, func.count(IntelItem.id))
            .group_by(IntelItem.source_name)
            .order_by(desc(func.count(IntelItem.id)))
        )
        return [{"source": row[0], "count": row[1]} for row in result.all()]


async def get_distinct_sources() -> list[str]:
    """获取所有不重复的来源名称"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IntelItem.source_name).distinct().order_by(IntelItem.source_name)
        )
        return list(result.scalars().all())


async def get_daily_briefing_data(date: str) -> dict:
    """获取指定日期的日报数据"""
    day_start = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)

    async with AsyncSessionLocal() as session:
        items_result = await session.execute(
            select(IntelItem).where(
                IntelItem.created_at >= day_start, IntelItem.created_at < day_end
            ).order_by(desc(IntelItem.severity == "critical"), desc(IntelItem.confidence), desc(IntelItem.created_at))
        )
        items = list(items_result.scalars().all())

        total_new = len(items)
        critical = sum(1 for i in items if i.severity == "critical")
        high = sum(1 for i in items if i.severity == "high")

        top_events = []
        for item in items[:10]:
            top_events.append({
                "title": item.title or "",
                "summary": item.summary or "",
                "source_name": item.source_name,
                "severity": item.severity,
                "confidence": item.confidence,
                "attack_type": item.attack_type or "",
            })

        iocs_result = await session.execute(
            select(IOC).where(
                IOC.first_seen >= day_start, IOC.first_seen < day_end
            ).order_by(IOC.confidence.desc()).limit(10)
        )
        iocs = list(iocs_result.scalars().all())
        top_iocs = [
            {"type": i.ioc_type, "value": i.value, "context": i.context or "", "confidence": i.confidence}
            for i in iocs
        ]

        sources = list({item.source_name for item in items})

        prev_start = day_start - timedelta(days=6)
        prev_count = (await session.execute(
            select(func.count(IntelItem.id)).where(
                IntelItem.created_at >= prev_start, IntelItem.created_at < day_start
            )
        )).scalar() or 0

        if prev_count == 0:
            trend_direction = "up" if total_new > 0 else "flat"
        elif total_new > prev_count:
            trend_direction = "up"
        elif total_new < prev_count:
            trend_direction = "down"
        else:
            trend_direction = "flat"

        return {
            "date": date,
            "total_new": total_new,
            "critical": critical,
            "high": high,
            "top_events": top_events,
            "top_iocs": top_iocs,
            "sources": sources,
            "trend_direction": trend_direction,
        }


async def get_ioc_graph_data(limit: int = 200) -> dict:
    """Build IOC relationship graph data (nodes + edges) for visualization.

    Returns graph data with:
      - IOC nodes (IP, domain, URL, hash, CVE)
      - Actor nodes (threat actors)
      - IntelItem nodes (cross-source references)
      - Edges: intel -> ioc, ioc -> ioc (shared across items)
    """
    async with AsyncSessionLocal() as session:
        # 取最近的情报条目
        items_result = await session.execute(
            select(IntelItem).order_by(desc(IntelItem.created_at)).limit(limit)
        )
        items = list(items_result.scalars().all())

        # 收集所有 IOCs
        all_ioc_records: list[IOC] = []
        ioc_by_intel: dict[str, list[IOC]] = {}
        for item in items:
            ioc_result = await session.execute(
                select(IOC).where(IOC.intel_id == item.id)
            )
            iocs = list(ioc_result.scalars().all())
            all_ioc_records.extend(iocs)
            if iocs:
                ioc_by_intel[item.id] = iocs

        # 按 IOC 值聚合，发现跨源关联
        value_to_nodes: dict[str, list[dict]] = {}
        for ioc in all_ioc_records:
            key = ioc.value.lower()
            if key not in value_to_nodes:
                value_to_nodes[key] = []
            value_to_nodes[key].append({
                "intel_id": ioc.intel_id,
                "ioc_type": ioc.ioc_type,
                "value": ioc.value,
                "confidence": ioc.confidence,
                "context": ioc.context or "",
            })

        nodes: list[dict] = []
        edges: list[dict] = []
        node_ids: set[str] = set()

        def _add_node(nid: str, label: str, ntype: str, extra: dict | None = None):
            if nid not in node_ids:
                node_ids.add(nid)
                node = {"id": nid, "label": label, "type": ntype}
                if extra:
                    node.update(extra)
                nodes.append(node)

        # 构建图
        for item in items:
            item_nid = f"intel:{item.id}"
            _add_node(item_nid, item.title[:80] or item.id[:8],
                      "intel", {"severity": item.severity, "source": item.source_name})

            # 攻击组织节点
            actors_json = item.actors_json or "[]"
            try:
                actors = json.loads(actors_json)
            except (json.JSONDecodeError, TypeError):
                actors = []
            for actor in actors:
                if isinstance(actor, str):
                    actor_name = actor
                else:
                    actor_name = actor.get("name", str(actor))
                actor_nid = f"actor:{actor_name}"
                _add_node(actor_nid, actor_name, "actor")
                edges.append({"source": actor_nid, "target": item_nid,
                              "relation": "attributed_to"})

            # attack_type 节点
            atype = item.attack_type or ""
            if atype:
                atype_nid = f"attack_type:{atype}"
                _add_node(atype_nid, atype, "attack_type")
                edges.append({"source": item_nid, "target": atype_nid,
                              "relation": "classified_as"})

            # IOC 节点
            item_iocs = ioc_by_intel.get(item.id, [])
            for ioc in item_iocs:
                ioc_nid = f"{ioc.ioc_type}:{ioc.value}"
                _add_node(ioc_nid, ioc.value, ioc.ioc_type,
                          {"confidence": ioc.confidence, "context": ioc.context})
                edges.append({"source": item_nid, "target": ioc_nid,
                              "relation": "contains"})

        # 跨源关联：同一 IOC 出现在多个 intel 条目中
        for value, occurrences in value_to_nodes.items():
            if len(occurrences) >= 2:
                ntype_ = occurrences[0]["ioc_type"]
                ioc_nid = f"{ntype_}:{value}"
                for occ in occurrences:
                    item_nid = f"intel:{occ['intel_id']}"
                    if item_nid in node_ids:
                        edges.append({
                            "source": ioc_nid, "target": item_nid,
                            "relation": "cross_referenced",
                            "weight": len(occurrences),
                        })

        # 统计
        type_counts: dict[str, int] = {}
        for n in nodes:
            t = n["type"]
            type_counts[t] = type_counts.get(t, 0) + 1

        return {
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "type_summary": type_counts,
        }
