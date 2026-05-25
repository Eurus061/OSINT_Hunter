"""P2: 数据库 CRUD — SQLite 内存库测试"""

import json
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio


@pytest.mark.asyncio
class TestSaveIntelBatch:
    """save_intel_batch — 情报入库"""

    async def test_save_single_item(self, db_session_factory):
        from app.database.crud import save_intel_batch
        items = [{
            "uid": "test_uid_001",
            "title": "Test Intel",
            "summary": "Summary text",
            "content": "Full content",
            "content_zh": "中文内容",
            "source_name": "TestSource",
            "source_url": "https://example.com/1",
            "language": "en",
            "published_at": datetime(2026, 5, 15, tzinfo=timezone.utc),
            "confidence": "high",
            "severity": "critical",
            "attack_type": "exploit",
            "cross_source_count": 1,
            "tags": ["test"],
            "threat_actors": ["APT29"],
            "ttps": [],
            "iocs": [],
            "raw_meta": {},
        }]
        saved = await save_intel_batch(items)
        assert saved == 1

    async def test_save_multiple_items(self, db_session_factory):
        from app.database.crud import save_intel_batch
        items = [
            {"uid": f"uid_{i:03d}", "title": f"Title {i}", "summary": "",
             "content": f"Content {i}", "content_zh": "", "source_name": "Test",
             "source_url": f"https://x.com/{i}", "language": "en",
             "published_at": None, "confidence": "medium", "severity": "unknown",
             "attack_type": "", "cross_source_count": 1,
             "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {}}
            for i in range(5)
        ]
        saved = await save_intel_batch(items)
        assert saved == 5

    async def test_duplicate_uid_handled(self, db_session_factory):
        """重复 UID 不应导致崩溃"""
        from app.database.crud import save_intel_batch
        items = [
            {"uid": "dup_uid_001", "title": "A", "summary": "", "content": "A",
             "content_zh": "", "source_name": "T", "source_url": "", "language": "en",
             "published_at": None, "confidence": "low", "severity": "low",
             "attack_type": "", "cross_source_count": 1,
             "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {}},
            {"uid": "dup_uid_001", "title": "B", "summary": "", "content": "B",
             "content_zh": "", "source_name": "T", "source_url": "", "language": "en",
             "published_at": None, "confidence": "low", "severity": "low",
             "attack_type": "", "cross_source_count": 1,
             "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {}},
        ]
        saved = await save_intel_batch(items)
        assert saved >= 1  # 第一个成功，第二个因 duplicate uid 回滚

    async def test_save_with_iocs(self, db_session_factory):
        from app.database.crud import save_intel_batch
        items = [{
            "uid": "ioc_test_001",
            "title": "IOC Intel",
            "summary": "", "content": "", "content_zh": "",
            "source_name": "Test", "source_url": "https://x.com",
            "language": "en", "published_at": None,
            "confidence": "high", "severity": "critical",
            "attack_type": "phishing", "cross_source_count": 2,
            "tags": [], "threat_actors": [], "ttps": [],
            "iocs": [
                {"type": "ip", "value": "45.33.32.156", "confidence": "high"},
                {"type": "domain", "value": "evil.com", "confidence": "medium"},
            ],
            "raw_meta": {},
        }]
        saved = await save_intel_batch(items)
        assert saved == 1


@pytest.mark.asyncio
class TestGetStats:
    """统计查询"""

    async def test_empty_stats(self, db_session_factory):
        from app.database.crud import get_stats
        stats = await get_stats()
        assert stats["total"] == 0
        assert stats["critical"] == 0
        assert stats["today_new"] == 0

    async def test_stats_with_data(self, db_session_factory):
        from app.database.crud import save_intel_batch, get_stats
        items = [
            {"uid": f"stat_{i:03d}", "title": f"S{i}", "summary": "",
             "content": "", "content_zh": "", "source_name": "T",
             "source_url": "", "language": "en", "published_at": None,
             "confidence": "high", "severity": sev, "attack_type": "",
             "cross_source_count": 1,
             "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {}}
            for i, sev in enumerate(["critical", "critical", "high", "medium", "low"])
        ]
        await save_intel_batch(items)
        stats = await get_stats()
        assert stats["total"] == 5
        assert stats["critical"] == 2
        assert stats["high"] == 1


@pytest.mark.asyncio
class TestTrendData:
    """趋势数据"""

    async def test_trend_empty(self, db_session_factory):
        from app.database.crud import get_trend_data
        data = await get_trend_data(days=3)
        assert isinstance(data, list)
        assert len(data) == 3
        assert data[0]["count"] == 0


@pytest.mark.asyncio
class TestSourceDistribution:
    """来源分布"""

    async def test_empty_distribution(self, db_session_factory):
        from app.database.crud import get_source_distribution
        dist = await get_source_distribution()
        assert isinstance(dist, list)
        assert len(dist) == 0

    async def test_distribution_with_data(self, db_session_factory):
        from app.database.crud import save_intel_batch, get_source_distribution
        items = [
            {"uid": f"src_{i:03d}", "title": "X", "summary": "",
             "content": "", "content_zh": "", "source_url": "",
             "language": "en", "published_at": None, "confidence": "low",
             "severity": "low", "attack_type": "", "cross_source_count": 1,
             "tags": [], "threat_actors": [], "ttps": [], "iocs": [], "raw_meta": {},
             "source_name": src}
            for i, src in enumerate(["CISA KEV", "NVD", "CISA KEV"])
        ]
        await save_intel_batch(items)
        dist = await get_source_distribution()
        assert isinstance(dist, list)
        
        cisa_kev = next(item for item in dist if item["source"] == "CISA KEV")
        nvd = next(item for item in dist if item["source"] == "NVD")
        assert cisa_kev["count"] == 2
        assert nvd["count"] == 1
