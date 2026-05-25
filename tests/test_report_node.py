"""P2: 报告节点 — mock LLM + mock DB + tmp 文件系统"""

import json
from pathlib import Path

import pytest
from unittest.mock import AsyncMock

from app.state import make_initial_state


class TestReportNode:
    """报告节点逻辑"""

    @pytest.mark.asyncio
    async def test_report_generation(self, monkeypatch, tmp_path):
        """完整报告生成流程"""
        # Mock LLM — patch the local reference in report_node module
        mock_llm = AsyncMock()
        resp_mock = AsyncMock()
        resp_mock.content = "# 威胁情报分析报告\n\n测试报告内容"
        mock_llm.ainvoke.return_value = resp_mock

        # Mock DB
        async def mock_save_intel_batch(items, task_id=None):
            return len(items)

        async def mock_update_task(task_id, status, **kwargs):
            pass

        from app.nodes import report_node as rn
        monkeypatch.setattr(rn, "get_llm", lambda **kw: mock_llm)
        monkeypatch.setattr(rn, "save_intel_batch", mock_save_intel_batch)
        monkeypatch.setattr(rn, "update_task", mock_update_task)

        from app.config import settings
        original_dir = settings.report_dir
        settings.report_dir = str(tmp_path)

        try:
            from app.nodes.report_node import report_node
            state = make_initial_state(keywords=["test"])
            state["task_id"] = "test_task_001"
            state["total_crawled"] = 3
            state["sources_used"] = ["CISA KEV", "NVD"]
            state["translated_items"] = [
                {
                    "uid": "test001",
                    "title": "CVE-2024-1234",
                    "summary": "漏洞摘要",
                    "content": "CVE-2024-1234 是一个严重漏洞",
                    "content_zh": "CVE-2024-1234 是严重漏洞",
                    "source_name": "CISA KEV",
                    "source_url": "https://example.com/1",
                    "language": "en",
                    "published_at": "2026-05-15T00:00:00Z",
                    "extracted_iocs": {
                        "ips": ["45.33.32.156"],
                        "domains": ["evil.com"],
                        "urls": ["https://evil.com/path"],
                        "hash_sha256": [],
                        "hash_md5": [],
                        "hash_sha1": [],
                        "emails": [],
                        "cves": ["CVE-2024-1234"],
                    },
                },
            ]
            state["analysis_result"] = {
                "items_detail": [{
                    "uid": "test001",
                    "source_name": "CISA KEV",
                    "summary_cn": "CVE-2024-1234 严重漏洞",
                    "severity": "critical",
                    "confidence": "high",
                    "attack_type": "exploit",
                    "threat_actors": ["APT29"],
                    "target_industries": ["政府"],
                    "ttps": [{"technique_id": "T1190", "technique_name": "Exploit Public-Facing Application"}],
                }],
            }

            result = await report_node(state)

            assert result["report"] is not None
            assert len(result["report"]) > 0
            assert result["current_step"] == "report_done"
            assert result["new_items_count"] is not None
            assert result["report_path"] and result["report_path"].endswith(".md")

            report_file = Path(result["report_path"])
            assert report_file.exists()
            content = report_file.read_text(encoding="utf-8")
            assert "威胁情报分析报告" in content
        finally:
            settings.report_dir = original_dir

    @pytest.mark.asyncio
    async def test_report_llm_failure(self, monkeypatch, tmp_path):
        """LLM 失败时生成错误报告"""
        mock_llm = AsyncMock()
        mock_llm.ainvoke.side_effect = Exception("LLM service unavailable")

        async def mock_save_intel_batch(items, task_id=None):
            return len(items)

        async def mock_update_task(task_id, status, **kwargs):
            pass

        from app.nodes import report_node as rn
        monkeypatch.setattr(rn, "get_llm", lambda **kw: mock_llm)
        monkeypatch.setattr(rn, "save_intel_batch", mock_save_intel_batch)
        monkeypatch.setattr(rn, "update_task", mock_update_task)

        from app.config import settings
        original_dir = settings.report_dir
        settings.report_dir = str(tmp_path)

        try:
            from app.nodes.report_node import report_node
            state = make_initial_state(keywords=["test"])
            state["sources_used"] = ["Test"]
            state["translated_items"] = [{
                "uid": "test_fail", "title": "Test", "summary": "",
                "content": "test", "content_zh": "test",
                "source_name": "Test", "source_url": "",
                "language": "en", "published_at": "", "extracted_iocs": {},
            }]
            state["analysis_result"] = {"items_detail": [{
                "uid": "test_fail", "summary_cn": "", "severity": "unknown",
                "confidence": "low", "attack_type": "", "threat_actors": [],
                "target_industries": [], "ttps": [],
            }]}

            result = await report_node(state)

            assert "报告生成失败" in result["report"] or "错误" in result["report"]
            assert result["current_step"] == "report_done"
        finally:
            settings.report_dir = original_dir

    @pytest.mark.asyncio
    async def test_ioc_expansion(self, monkeypatch, tmp_path):
        """IOC 字段展开到 DB 条目"""
        saved_items = []

        async def capture_save(items, task_id=None):
            saved_items.extend(items)
            return len(items)

        async def mock_update_task(task_id, status, **kwargs):
            pass

        mock_llm = AsyncMock()
        resp_mock = AsyncMock()
        resp_mock.content = "报告内容"
        mock_llm.ainvoke.return_value = resp_mock

        from app.nodes import report_node as rn
        monkeypatch.setattr(rn, "get_llm", lambda **kw: mock_llm)
        monkeypatch.setattr(rn, "save_intel_batch", capture_save)
        monkeypatch.setattr(rn, "update_task", mock_update_task)

        from app.config import settings
        original_dir = settings.report_dir
        settings.report_dir = str(tmp_path)

        try:
            from app.nodes.report_node import report_node
            state = make_initial_state(keywords=["test"])
            state["sources_used"] = ["CISA KEV"]
            state["translated_items"] = [{
                "uid": "ioc_test",
                "title": "IOC Test",
                "summary": "",
                "content": "test",
                "content_zh": "test",
                "source_name": "CISA KEV",
                "source_url": "https://example.com",
                "language": "en",
                "published_at": "2026-05-15T00:00:00Z",
                "extracted_iocs": {
                    "ips": ["1.2.3.4"],
                    "domains": ["evil.net"],
                    "urls": ["https://evil.net/payload"],
                    "hash_sha256": ["a" * 64],
                    "hash_md5": [],
                    "hash_sha1": [],
                    "emails": [],
                    "cves": [],
                },
            }]
            state["analysis_result"] = {"items_detail": [{
                "uid": "ioc_test", "summary_cn": "", "severity": "medium",
                "confidence": "medium", "attack_type": "malware",
                "threat_actors": [], "target_industries": [], "ttps": [],
            }]}

            await report_node(state)

            assert len(saved_items) == 1
            saved = saved_items[0]
            assert len(saved["iocs"]) == 4  # ip + domain + url + sha256
            ioc_types = {i["type"] for i in saved["iocs"]}
            assert "ip" in ioc_types
            assert "domain" in ioc_types
            assert "url" in ioc_types
            assert "hash_sha256" in ioc_types
        finally:
            settings.report_dir = original_dir

    @pytest.mark.asyncio
    async def test_date_parsing(self, monkeypatch, tmp_path):
        """published_at 多种格式解析"""
        saved_items = []

        async def capture_save(items, task_id=None):
            saved_items.extend(items)
            return len(items)

        async def mock_update_task(task_id, status, **kwargs):
            pass

        mock_llm = AsyncMock()
        resp_mock = AsyncMock()
        resp_mock.content = "test"
        mock_llm.ainvoke.return_value = resp_mock

        from app.nodes import report_node as rn
        monkeypatch.setattr(rn, "get_llm", lambda **kw: mock_llm)
        monkeypatch.setattr(rn, "save_intel_batch", capture_save)
        monkeypatch.setattr(rn, "update_task", mock_update_task)

        from app.config import settings
        original_dir = settings.report_dir
        settings.report_dir = str(tmp_path)

        try:
            from app.nodes.report_node import report_node
            state = make_initial_state(keywords=["test"])
            state["sources_used"] = ["Test"]
            state["translated_items"] = [
                {
                    "uid": "date1", "title": "Valid date", "summary": "",
                    "content": "", "content_zh": "",
                    "source_name": "Test", "source_url": "",
                    "language": "en",
                    "published_at": "2026-05-15T00:00:00Z",
                    "extracted_iocs": {},
                },
                {
                    "uid": "date2", "title": "No date", "summary": "",
                    "content": "", "content_zh": "",
                    "source_name": "Test", "source_url": "",
                    "language": "en",
                    "published_at": "",
                    "extracted_iocs": {},
                },
                {
                    "uid": "date3", "title": "Bad date", "summary": "",
                    "content": "", "content_zh": "",
                    "source_name": "Test", "source_url": "",
                    "language": "en",
                    "published_at": "not-a-real-date",
                    "extracted_iocs": {},
                },
            ]
            state["analysis_result"] = {"items_detail": [
                {"uid": "date1", "summary_cn": "", "severity": "low", "confidence": "low", "attack_type": "", "threat_actors": [], "target_industries": [], "ttps": []},
                {"uid": "date2", "summary_cn": "", "severity": "low", "confidence": "low", "attack_type": "", "threat_actors": [], "target_industries": [], "ttps": []},
                {"uid": "date3", "summary_cn": "", "severity": "low", "confidence": "low", "attack_type": "", "threat_actors": [], "target_industries": [], "ttps": []},
            ]}

            await report_node(state)

            assert len(saved_items) == 3
            assert saved_items[0]["published_at"] is not None  # 有效日期
            assert saved_items[1]["published_at"] is None  # 空日期
            assert saved_items[2]["published_at"] is None  # 无效日期不应崩溃
        finally:
            settings.report_dir = original_dir
