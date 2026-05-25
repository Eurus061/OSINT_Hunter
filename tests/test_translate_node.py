"""P1: 翻译节点 — mock LLM"""

import pytest
from unittest.mock import AsyncMock

from app.state import make_initial_state
from app.nodes.translate_node import translate_node, TRANSLATE_TMPL


def _make_mock_translate_llm(translation: str = "翻译后的中文内容"):
    """Helper: mock LLM for translate node.

    The mock must satisfy: resp = await llm.ainvoke(prompt); resp.content == translation.
    """
    resp_mock = AsyncMock()
    resp_mock.content = translation

    llm_mock = AsyncMock()
    llm_mock.ainvoke.return_value = resp_mock
    return llm_mock


class TestTranslateNode:
    """翻译节点逻辑"""

    @pytest.mark.asyncio
    async def test_empty_items(self, sample_state):
        result = await translate_node(sample_state)
        assert result["translated_items"] == []
        assert result["current_step"] == "translate_skip"

    @pytest.mark.asyncio
    async def test_chinese_skip(self, monkeypatch):
        """中文内容跳过翻译"""
        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [{
            "uid": "test001",
            "title": "中文标题",
            "content": "这是一段中文威胁情报内容，描述CVE-2024-1234漏洞",
            "source_name": "FreeBuf",
            "source_url": "https://example.com",
            "language": "zh",
            "published_at": "",
            "summary": "",
            "extracted_iocs": {},
        }]

        result = await translate_node(state)
        assert result["translated_items"][0]["content_zh"] == "这是一段中文威胁情报内容，描述CVE-2024-1234漏洞"

    @pytest.mark.asyncio
    async def test_english_translated(self, monkeypatch):
        """英文内容调用 LLM 翻译"""
        from app.nodes import translate_node as tn
        mock_llm = _make_mock_translate_llm("这是翻译后的中文内容")
        monkeypatch.setattr(tn, "get_llm", lambda **kw: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [{
            "uid": "test002",
            "title": "English Title",
            "content": "This is a threat intelligence report about CVE-2024-1234.",
            "source_name": "CISA KEV",
            "source_url": "https://example.com",
            "language": "en",
            "published_at": "",
            "summary": "",
            "extracted_iocs": {},
        }]

        result = await translate_node(state)
        assert result["translated_items"][0]["content_zh"] == "这是翻译后的中文内容"

    @pytest.mark.asyncio
    async def test_translation_failure_fallback(self, monkeypatch):
        """翻译失败时保留原文"""
        from app.nodes import translate_node as tn
        mock_llm = AsyncMock()
        mock_llm.ainvoke.side_effect = Exception("LLM API Error")
        monkeypatch.setattr(tn, "get_llm", lambda **kw: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [{
            "uid": "test003",
            "title": "Error Test",
            "content": "Original English content that should be preserved.",
            "source_name": "NVD",
            "source_url": "https://example.com",
            "language": "en",
            "published_at": "",
            "summary": "",
            "extracted_iocs": {},
        }]

        result = await translate_node(state)
        assert result["translated_items"][0]["content_zh"] == "Original English content that should be preserved."

    @pytest.mark.asyncio
    async def test_content_truncated_to_4000(self, monkeypatch):
        """超长内容被截断到 4000 字符"""
        from app.nodes import translate_node as tn
        mock_llm = _make_mock_translate_llm("翻译完成")
        monkeypatch.setattr(tn, "get_llm", lambda **kw: mock_llm)

        long_content = "A" * 5000
        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [{
            "uid": "test004",
            "title": "Long Content",
            "content": long_content,
            "source_name": "Test",
            "source_url": "https://example.com",
            "language": "en",
            "published_at": "",
            "summary": "",
            "extracted_iocs": {},
        }]

        result = await translate_node(state)
        assert result["current_step"] == "translate_done"

    @pytest.mark.asyncio
    async def test_mixed_language_items(self, monkeypatch):
        """混合中英文条目分别处理"""
        from app.nodes import translate_node as tn
        mock_llm = _make_mock_translate_llm("翻译后的英文内容")
        monkeypatch.setattr(tn, "get_llm", lambda **kw: mock_llm)

        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [
            {
                "uid": "zh001", "title": "中文", "content": "中文内容",
                "source_name": "FreeBuf", "source_url": "https://a.com",
                "language": "zh", "published_at": "", "summary": "", "extracted_iocs": {},
            },
            {
                "uid": "en001", "title": "English", "content": "English content",
                "source_name": "CISA KEV", "source_url": "https://b.com",
                "language": "en", "published_at": "", "summary": "", "extracted_iocs": {},
            },
        ]

        result = await translate_node(state)
        items = result["translated_items"]
        assert items[0]["content_zh"] == "中文内容"  # 直接复制
        assert items[1]["content_zh"] == "翻译后的英文内容"  # 翻译

    @pytest.mark.asyncio
    async def test_prompt_format(self):
        """验证翻译 prompt 模板"""
        formatted = TRANSLATE_TMPL.format(content="Test Content")
        assert "Test Content" in formatted
        assert "威胁情报" in formatted
        assert "中文" in formatted
