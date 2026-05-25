"""P1: 分析节点 — mock LLM + 结构化输出验证"""

import json

import pytest
from unittest.mock import MagicMock

from app.state import make_initial_state
from app.nodes.analyze_node import analyze_node


GOOD_EXTRACT_JSON = {
    "summary_cn": "CVE-2024-1234 远程代码执行漏洞",
    "threat_actors": ["APT29"],
    "attack_type": "exploit",
    "severity": "critical",
    "confidence": "high",
    "target_industries": ["政府", "金融"],
    "target_regions": ["全球"],
    "ttps": [{"technique_id": "T1190", "technique_name": "Exploit Public-Facing Application", "tactic": "Initial Access"}],
    "iocs_from_text": {"ips": ["45.33.32.156"], "domains": ["c2.evil.net"], "urls": [], "hashes": []},
}

GOOD_BATCH_JSON = {
    "overall_assessment": "本周威胁态势严峻",
    "key_events": [{"title": "CVE-2024-1234 野外利用", "description": "APT29 漏洞利用", "severity": "critical"}],
    "emerging_threats": ["供应链攻击增加"],
    "most_active_actors": ["APT29"],
    "common_ttps": ["T1190"],
    "high_confidence_findings": ["CVE-2024-1234 确认在野利用"],
    "information_gaps": ["受影响具体组织数量不明"],
}


def _make_mock_llm(responses: list[dict | Exception]):
    """Helper: create a mock LLM that returns sequential responses."""

    class MockLLM:
        def __init__(self):
            self.call_count = 0

        async def ainvoke(self, prompt):
            i = self.call_count
            self.call_count += 1
            if i < len(responses):
                resp = responses[i]
                if isinstance(resp, Exception):
                    raise resp
                m = MagicMock()
                m.content = json.dumps(resp, ensure_ascii=False)
                return m
            m = MagicMock()
            m.content = json.dumps(GOOD_BATCH_JSON, ensure_ascii=False)
            return m

    return MockLLM()


class TestAnalyzeNode:
    """分析节点逻辑"""

    @pytest.mark.asyncio
    async def test_empty_items(self, sample_state):
        result = await analyze_node(sample_state)
        assert result["analysis_result"] == {}
        assert result["current_step"] == "analyze_empty"

    @pytest.mark.asyncio
    async def test_structured_extraction(self, monkeypatch):
        """验证结构化提取流程 — 1 item → 2 LLM calls (extract + batch)"""
        from app.nodes import analyze_node as an
        mock_llm = _make_mock_llm([GOOD_EXTRACT_JSON, GOOD_BATCH_JSON])
        monkeypatch.setattr(an, "get_llm_json_mode", lambda: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["translated_items"] = [{
            "uid": "test001",
            "title": "CVE-2024-1234",
            "content": "CVE-2024-1234 is critical.",
            "content_zh": "CVE-2024-1234 是严重漏洞。",
            "source_name": "CISA KEV",
            "source_url": "https://example.com",
            "language": "en",
            "extracted_iocs": {},
        }]

        result = await analyze_node(state)
        assert result["current_step"] == "analyze_done"
        assert "items_detail" in result["analysis_result"]
        assert "overall_assessment" in result["analysis_result"]

    @pytest.mark.asyncio
    async def test_extraction_failure_fallback(self, monkeypatch):
        """单条提取失败时插入 error 条目，batch 仍然执行"""
        from app.nodes import analyze_node as an
        mock_llm = _make_mock_llm([Exception("LLM parse error"), GOOD_BATCH_JSON])
        monkeypatch.setattr(an, "get_llm_json_mode", lambda: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["translated_items"] = [{
            "uid": "test002", "title": "Test", "content": "test",
            "content_zh": "test", "source_name": "NVD",
            "source_url": "https://x.com", "language": "en",
            "extracted_iocs": {},
        }]

        result = await analyze_node(state)
        detail = result["analysis_result"].get("items_detail", [])
        assert len(detail) == 1
        assert "error" in detail[0]

    @pytest.mark.asyncio
    async def test_batch_analysis_failure(self, monkeypatch):
        """综合分析失败也继续执行"""
        from app.nodes import analyze_node as an
        mock_llm = _make_mock_llm([GOOD_EXTRACT_JSON, Exception("Batch analysis failed")])
        monkeypatch.setattr(an, "get_llm_json_mode", lambda: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["translated_items"] = [{
            "uid": "test003", "title": "Test", "content": "test",
            "content_zh": "test", "source_name": "Test",
            "source_url": "", "language": "en",
            "extracted_iocs": {},
        }]

        result = await analyze_node(state)
        assert "items_detail" in result["analysis_result"]
        assert "error" in result["analysis_result"]

    @pytest.mark.asyncio
    async def test_content_truncated(self, monkeypatch):
        """内容被截断到 3000 字符"""
        from app.nodes import analyze_node as an
        mock_llm = _make_mock_llm([GOOD_EXTRACT_JSON, GOOD_BATCH_JSON])
        monkeypatch.setattr(an, "get_llm_json_mode", lambda: mock_llm)

        long_content = "B" * 5000
        state = make_initial_state(keywords=["test"])
        state["translated_items"] = [{
            "uid": "test004", "title": "Long", "content": long_content,
            "content_zh": long_content, "source_name": "Test",
            "source_url": "https://x.com", "language": "en",
            "extracted_iocs": {},
        }]

        result = await analyze_node(state)
        assert result["current_step"] == "analyze_done"
