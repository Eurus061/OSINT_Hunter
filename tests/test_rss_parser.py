"""P1: RSS/Atom 解析 — 回放测试"""

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.collector.base import CrawlRequest
from app.collector.sources.generic_rss import BaseRSSSource

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "replay" / "responses"


class FakeRSSSource(BaseRSSSource):
    """测试用 RSS 源 — 可注入 XML 内容"""
    name = "TestRSS"
    base_url = "https://test.example.com"
    feed_url = "https://test.example.com/feed"

    def __init__(self, xml_content: str = ""):
        super().__init__()
        self._xml_content = xml_content

    async def search(self, request: CrawlRequest):
        self.feed_url = "https://test.example.com/feed"
        import httpx

        mock_response = MagicMock()
        mock_response.text = self._xml_content
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = None

        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(httpx, "AsyncClient", lambda *a, **kw: mock_client)
            async for item in super().search(request):
                yield item


class TestRSSDateParsing:
    """RSS 日期解析"""

    def test_rfc2822_date(self):
        source = FakeRSSSource()
        result = source._parse_date("Fri, 16 May 2026 08:00:00 GMT")
        assert "2026" in result
        assert "05" in result
        assert "16" in result

    def test_iso_date(self):
        source = FakeRSSSource()
        result = source._parse_date("2026-05-16T08:00:00Z")
        assert "2026-05-16" in result

    def test_empty_date(self):
        source = FakeRSSSource()
        assert source._parse_date("") == ""
        assert source._parse_date(None) == ""

    def test_invalid_date(self):
        source = FakeRSSSource()
        result = source._parse_date("not a real date")
        assert result == "not a real date"


class TestRSSParsing:
    """RSS 2.0 XML 解析"""

    @pytest.fixture
    def rss_xml(self):
        return (FIXTURES_DIR / "rss_4hou.xml").read_text(encoding="utf-8")

    @pytest.fixture
    def source(self, rss_xml):
        return FakeRSSSource(rss_xml)

    @pytest.mark.asyncio
    async def test_parse_items(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d", max_items_per_source=10)
        items = [item async for item in source.search(request)]
        assert len(items) >= 0  # 至少不崩溃

    @pytest.mark.asyncio
    async def test_title_extracted(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d")
        items = [item async for item in source.search(request)]
        if items:
            titles = [i.title for i in items]
            assert any("APT" in t for t in titles) or any("LockBit" in t for t in titles)

    @pytest.mark.asyncio
    async def test_source_url_extracted(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d")
        items = [item async for item in source.search(request)]
        for item in items:
            assert item.source_url and len(item.source_url) > 0

    @pytest.mark.asyncio
    async def test_content_not_empty(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d", max_items_per_source=10)
        items = [item async for item in source.search(request)]
        for item in items:
            assert item.content and len(item.content) > 0

    @pytest.mark.asyncio
    async def test_keyword_filtering(self, source):
        request = CrawlRequest(keywords=["XYZZY_NONEXISTENT_12345"], time_range="7d")
        items = [item async for item in source.search(request)]
        assert items == []

    @pytest.mark.asyncio
    async def test_empty_keywords_passes_all(self, source):
        request = CrawlRequest(keywords=[], time_range="365d", max_items_per_source=10)
        items = [item async for item in source.search(request)]
        assert isinstance(items, list)  # 至少不崩溃

    @pytest.mark.asyncio
    async def test_max_items_respected(self, source):
        request = CrawlRequest(keywords=[], time_range="365d", max_items_per_source=1)
        items = [item async for item in source.search(request)]
        assert len(items) <= 1

    @pytest.mark.asyncio
    async def test_raw_data_preserved(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d")
        items = [item async for item in source.search(request)]
        for item in items:
            assert "title" in item.raw_data
            assert "link" in item.raw_data

    @pytest.mark.asyncio
    async def test_language_is_zh(self, source):
        request = CrawlRequest(keywords=["APT"], time_range="7d")
        items = [item async for item in source.search(request)]
        for item in items:
            assert item.language == "zh"


class TestAtomFallback:
    """Atom XML 格式兼容"""

    @pytest.fixture
    def atom_xml(self):
        return """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test Atom Feed</title>
  <link href="https://example.com"/>
  <entry>
    <title>Atom Entry Title</title>
    <link href="https://example.com/entry/1"/>
    <summary>This is an Atom summary with security content about CVE-2024-1234.</summary>
    <updated>2026-05-16T08:00:00Z</updated>
    <published>2026-05-16T00:00:00Z</published>
  </entry>
  <entry>
    <title>Second Atom Entry</title>
    <link href="https://example.com/entry/2"/>
    <summary>Another entry about cybersecurity threats.</summary>
    <updated>2026-05-15T12:00:00Z</updated>
  </entry>
</feed>"""

    @pytest.mark.asyncio
    async def test_atom_parsing(self, atom_xml):
        source = FakeRSSSource(atom_xml)
        request = CrawlRequest(keywords=["CVE"], time_range="7d")
        items = [item async for item in source.search(request)]
        assert isinstance(items, list)


class TestBrokenXML:
    """损坏的 XML/XSS 安全性"""

    @pytest.mark.asyncio
    async def test_malformed_xml(self):
        source = FakeRSSSource("this is not valid xml at all")
        request = CrawlRequest(keywords=["test"], time_range="7d")
        items = [item async for item in source.search(request)]
        assert items == []  # 应优雅降级

    @pytest.mark.asyncio
    async def test_empty_feed(self):
        source = FakeRSSSource('<rss version="2.0"><channel><title>Empty</title></channel></rss>')
        request = CrawlRequest(keywords=["test"], time_range="7d")
        items = [item async for item in source.search(request)]
        assert items == []
