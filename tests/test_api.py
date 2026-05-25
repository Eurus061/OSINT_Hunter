"""P2: FastAPI 端点 — TestClient 集成测试"""

import json
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
class TestHealthEndpoint:
    """GET /health"""

    async def test_health_returns_200(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health")
            assert resp.status_code in (200, 503)  # 503 if LLM unreachable
            data = resp.json()
            assert "status" in data
            assert "database" in data
            assert "version" in data


@pytest.mark.asyncio
class TestIntelAPI:
    """情报 API"""

    async def test_list_intel_empty(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/intel")
            assert resp.status_code == 200
            assert resp.json() == []

    async def test_list_intel_with_data(self, db_session_factory):
        from app.database.crud import save_intel_batch
        await save_intel_batch([{
            "uid": "api_intel_001", "title": "API Test", "summary": "test",
            "content": "test", "content_zh": "", "source_name": "Test",
            "source_url": "https://x.com", "language": "en",
            "published_at": None, "confidence": "high", "severity": "critical",
            "attack_type": "malware", "cross_source_count": 1,
            "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {},
        }])

        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/intel")
            assert resp.status_code == 200
            data = resp.json()
            assert len(data) >= 1
            assert data[0]["title"] == "API Test"

    async def test_intel_detail_404(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/intel/nonexistent-id")
            assert resp.status_code == 404


@pytest.mark.asyncio
class TestStatsAPI:
    """统计 API"""

    async def test_stats_endpoint(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/stats")
            assert resp.status_code == 200
            data = resp.json()
            assert "total" in data
            assert "critical" in data

    async def test_trend_endpoint(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/stats/trend?days=3")
            assert resp.status_code == 200
            data = resp.json()
            assert isinstance(data, list)
            assert len(data) == 3
            assert "date" in data[0]
            assert "count" in data[0]

    async def test_sources_endpoint(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/stats/sources")
            assert resp.status_code == 200
            data = resp.json()
            assert isinstance(data, list)


@pytest.mark.asyncio
class TestScheduleAPI:
    """调度管理 API"""

    async def test_list_crawl_schedules_empty(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/schedules/crawl")
            assert resp.status_code == 200
            assert isinstance(resp.json(), list)

    async def test_create_crawl_schedule(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/schedules/crawl", json={
                "name": "Test Schedule",
                "enabled": False,
                "keywords": ["test", "CVE"],
                "time_range": "24h",
                "target_type": "all",
                "interval_minutes": 120,
            })
            assert resp.status_code == 200
            data = resp.json()
            assert "id" in data
            assert data["message"] == "爬取调度已创建"

            # 清理
            sched_id = data["id"]
            await client.delete(f"/api/v1/schedules/crawl/{sched_id}")

    async def test_create_schedule_validation_fails(self, db_session_factory):
        """参数校验失败"""
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/schedules/crawl", json={
                "name": "",
                "keywords": [],
                "time_range": "invalid",
                "interval_minutes": 5,  # < 10
            })
            assert resp.status_code == 422

    async def test_list_briefing_schedules(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/schedules/briefing")
            assert resp.status_code == 200

    async def test_schedule_404(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.delete("/api/v1/schedules/crawl/nonexistent")    
            assert resp.status_code == 404

    async def test_run_schedule_now_uses_latest_window(self, db_session_factory, monkeypatch):
        captured = {}

        async def fake_create(req, *, task_name=None, schedule_id=None):
            captured["req"] = req
            captured["task_name"] = task_name
            captured["schedule_id"] = schedule_id
            return {"task_id": "task-latest", "status": "running", "message": "ok"}

        monkeypatch.setattr("app.main._create_and_start_task", fake_create)

        from app.database.crud import create_crawl_schedule
        sched = await create_crawl_schedule({
            "name": "Manual Latest",
            "enabled": True,
            "keywords": ["漏洞", "CVE"],
            "time_range": "6h",
            "target_type": "all",
            "interval_minutes": 120,
        })

        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(f"/api/v1/schedules/crawl/{sched.id}/run")
            assert resp.status_code == 200
            assert captured["req"].time_range == "24h"
            assert captured["schedule_id"] == sched.id


@pytest.mark.asyncio
class TestTaskAPI:
    """任务 API"""

    async def test_create_task(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/tasks", json={
                "keywords": ["test"],
                "time_range": "24h",
                "target_type": "all",
            })
            assert resp.status_code == 200
            data = resp.json()
            assert "task_id" in data
            assert data["status"] == "running"

    async def test_create_task_validation(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/tasks", json={
                "keywords": [],
            })
            assert resp.status_code == 422

    async def test_get_task_404(self, db_session_factory):
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/tasks/nonexistent-task")
            assert resp.status_code == 404

    async def test_create_latest_task(self, db_session_factory, monkeypatch):
        captured = {}

        async def fake_create(req, *, task_name=None, schedule_id=None):
            captured["req"] = req
            captured["task_name"] = task_name
            return {"task_id": "latest-task", "status": "running", "message": "ok"}

        monkeypatch.setattr("app.main._create_and_start_task", fake_create)

        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/tasks/latest")
            assert resp.status_code == 200
            assert captured["req"].time_range == "24h"
            assert captured["req"].run_mode == "today_latest"
            assert captured["task_name"] == "一键抓取今日最新情报"

    async def test_retry_task_reuses_original_payload(self, db_session_factory, monkeypatch):
        captured = {}

        async def fake_create(req, *, task_name=None, schedule_id=None):
            captured["req"] = req
            captured["task_name"] = task_name
            return {"task_id": "retry-task", "status": "running", "message": "ok"}

        monkeypatch.setattr("app.main._create_and_start_task", fake_create)

        from app.database.engine import AsyncSessionLocal
        from app.database.models import Task
        async with AsyncSessionLocal() as session:
            session.add(Task(
                id="retry-source-task",
                name="原始任务",
                status="failed",
                params_json=json.dumps({
                    "keywords": ["漏洞", "CVE"],
                    "time_range": "7d",
                    "target_type": "all",
                    "keyword_logic": "all",
                    "run_mode": "custom",
                }, ensure_ascii=False),
            ))
            await session.commit()

        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/tasks/retry-source-task/retry")
            assert resp.status_code == 200
            assert captured["req"].keywords == ["漏洞", "CVE"]
            assert captured["req"].time_range == "7d"
            assert captured["req"].keyword_logic == "all"
            assert captured["req"].retry_of_task_id == "retry-source-task"
