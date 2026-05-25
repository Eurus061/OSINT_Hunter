"""P1: 源连接器测试 — 覆盖 Scrapling 引擎和源类结构"""

import json
from pathlib import Path

import pytest
import pytest_asyncio

from app.collector.base import CrawlRequest, RawIntelItem

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "replay" / "responses"


@pytest.mark.asyncio
class TestCISAIKEVSource:
    """CISA KEV 源 — 使用录制 JSON 回放 (Scrapling 适配)"""

    async def test_source_instantiation(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        request = CrawlRequest(keywords=["CVE"], time_range="7d")
        source = CISAIKEVSource(request)
        assert source.name == "CISA KEV"
        assert source.base_url and "cisa.gov" in source.base_url

    async def test_search_returns_items(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        request = CrawlRequest(keywords=["CVE"], time_range="30d")
        source = CISAIKEVSource(request)
        items = [item async for item in source.search()]
        assert isinstance(items, list)

    async def test_item_structure(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        request = CrawlRequest(keywords=["CVE"], time_range="30d")
        source = CISAIKEVSource(request)
        async for item in source.search():
            assert isinstance(item, RawIntelItem)
            assert item.source_name
            assert item.title
            break

    async def test_keyword_filter(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        request = CrawlRequest(keywords=["XYZZY_NOT_FOUND_123"], time_range="7d")
        source = CISAIKEVSource(request)
        items = [item async for item in source.search()]
        assert items == []

    async def test_raw_data_present(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        request = CrawlRequest(keywords=["CVE"], time_range="30d")
        source = CISAIKEVSource(request)
        count = 0
        async for item in source.search():
            assert item.raw_data is not None
            count += 1
            if count >= 2:
                break


class TestNVDSource:
    """NVD 源"""

    def test_source_instantiation(self):
        from app.collector.sources.nvd import NVDSource
        source = NVDSource()
        assert source.name == "NVD"


class TestThreatFoxSource:
    """ThreatFox 源"""

    def test_source_instantiation(self):
        from app.collector.sources.threatfox import ThreatFoxSource
        source = ThreatFoxSource()
        assert source.name == "ThreatFox"


class TestAlienVaultOTXSource:
    """AlienVault OTX 源"""

    def test_source_instantiation(self):
        from app.collector.sources.alienvault_otx import AlienVaultOTXSource
        source = AlienVaultOTXSource()
        assert source.name == "AlienVault OTX"


class TestURLScanSource:
    """urlscan.io 源"""

    def test_source_instantiation(self):
        from app.collector.sources.urlscan import URLScanSource
        source = URLScanSource()
        assert source.name == "urlscan.io"


class TestSourceTypes:
    """源类型枚举 — name 属性验证"""

    def test_cisa_kev_type(self):
        from app.collector.sources.cisa_kev import CISAIKEVSource
        assert CISAIKEVSource.name == "CISA KEV"

    def test_nvd_type(self):
        from app.collector.sources.nvd import NVDSource
        assert NVDSource.name == "NVD"

    def test_anquanke_type(self):
        from app.collector.sources.anquanke_rss import AnquankeRSSSource
        assert AnquankeRSSSource.name == "先知社区"

    def test_nsfocus_type(self):
        from app.collector.sources.nsfocus_rss import NSFOCUSRSSSource
        assert NSFOCUSRSSSource.name == "NSFOCUS"

    def test_sihou_type(self):
        from app.collector.sources.sihou_rss import SihouRSSSource
        assert SihouRSSSource.name == "嘶吼"


class TestScraplingEngine:
    """Scrapling 引擎 — 基础结构"""

    def test_get_default_source_classes(self):
        from app.collector.engine import ScraplingEngine
        sources = ScraplingEngine.get_default_source_classes()
        assert len(sources) >= 10

    def test_source_names_unique(self):
        from app.collector.engine import ScraplingEngine
        sources = ScraplingEngine.get_default_source_classes()
        names = [getattr(s, "name", s.__name__) for s in sources]
        assert len(names) == len(set(names)), f"重复源名: {names}"

    def test_all_sources_have_base_url(self):
        from app.collector.engine import ScraplingEngine
        sources = ScraplingEngine.get_default_source_classes()
        for s in sources:
            name = getattr(s, "name", s.__name__)
            url = getattr(s, "base_url", "")
            assert url and len(url) > 0, f"{name} 缺少 base_url"

    def test_engine_creation(self):
        from app.collector.engine import ScraplingEngine
        from app.collector.sources.cisa_kev import CISAIKEVSource
        engine = ScraplingEngine(source_classes=[CISAIKEVSource], concurrency=1)
        assert engine is not None
