"""Scrapling-powered collector engine.

Replaces the old httpx-based CollectorEngine with Scrapling Fetcher-based
source orchestration. Maintains the same async streaming interface for
backward compatibility with the LangGraph pipeline.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import AsyncIterator

from app.collector.base import CrawlRequest, RawIntelItem, SourceError
from app.collector.scrapling_base import BaseIntelSource

logger = logging.getLogger(__name__)


@dataclass
class SourceStats:
    name: str
    items: int
    error: str | None


class ScraplingEngine:
    """Orchestrates concurrent execution of BaseIntelSource subclasses."""

    def __init__(self, source_classes: list[type[BaseIntelSource]], concurrency: int = 6):
        self._source_classes = source_classes
        self._semaphore = asyncio.Semaphore(concurrency)
        self.errors: list[SourceError] = []
        self.stats: list[SourceStats] = []

    async def collect(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]:
        self.errors.clear()
        self.stats.clear()

        queue: asyncio.Queue[RawIntelItem | None] = asyncio.Queue(maxsize=500)

        async def _run_source(source_cls: type[BaseIntelSource]):
            async with self._semaphore:
                name = getattr(source_cls, "name", source_cls.__name__)
                item_count = 0
                try:
                    source = source_cls(request)
                    async with asyncio.timeout(request.crawl_timeout):
                        async for item in source.search():
                            await queue.put(item)
                            item_count += 1
                    self.stats.append(SourceStats(name=name, items=item_count, error=None))
                except asyncio.TimeoutError:
                    err_msg = f"Timeout ({request.crawl_timeout}s)"
                    self.errors.append(SourceError(source_name=name, keyword="*", error=err_msg))
                    self.stats.append(SourceStats(name=name, items=item_count, error=err_msg))
                    logger.warning(f"[{name}] {err_msg}")
                except Exception as e:
                    err_msg = str(e)[:200]
                    self.errors.append(SourceError(source_name=name, keyword="*", error=err_msg))
                    self.stats.append(SourceStats(name=name, items=item_count, error=err_msg))
                    logger.error(f"[{name}] {err_msg}")
                finally:
                    await queue.put(None)  # sentinel

        workers = [asyncio.create_task(_run_source(sc)) for sc in self._source_classes]
        completed = 0

        while completed < len(workers):
            try:
                item = await asyncio.wait_for(queue.get(), timeout=0.5)
                if item is None:
                    completed += 1
                else:
                    yield item
            except asyncio.TimeoutError:
                continue

        await asyncio.gather(*workers, return_exceptions=True)

    @staticmethod
    def get_default_source_classes() -> list[type[BaseIntelSource]]:
        """Return all default intelligence source classes."""
        from app.collector.sources.cisa_kev import CISAIKEVSource
        from app.collector.sources.bleepingcomputer import BleepingComputerSource
        from app.collector.sources.thehackernews import TheHackerNewsSource
        from app.collector.sources.circleid import CircleIDSource
        from app.collector.sources.hackread import HackReadSource
        from app.collector.sources.recordedfuture import RecordedFutureSource
        from app.collector.sources.cisco_rss import CiscoRSSSource
        from app.collector.sources.msrc_rss import MSRCRSSSource
        from app.collector.sources.fortiguard import FortiGuardSource
        from app.collector.sources.talosintelligence import TalosIntelligenceSource
        from app.collector.sources.unit42 import Unit42Source
        from app.collector.sources.crtsh import CRTshSource
        from app.collector.sources.shodan import ShodanSource

        from app.config import settings

        all_sources: dict[str, type[BaseIntelSource]] = {
            "cisa_kev": CISAIKEVSource,
            "bleepingcomputer": BleepingComputerSource,
            "thehackernews": TheHackerNewsSource,
            "circleid": CircleIDSource,
            "hackread": HackReadSource,
            "recordedfuture": RecordedFutureSource,
            "cisco_rss": CiscoRSSSource,
            "msrc_rss": MSRCRSSSource,
            "fortiguard": FortiGuardSource,
            "talosintelligence": TalosIntelligenceSource,
            "unit42": Unit42Source,
            "crtsh": CRTshSource,
            "shodan": ShodanSource,
        }

        if settings.sources_enabled:
            return [cls for name, cls in all_sources.items() if name in settings.sources_enabled]
        return list(all_sources.values())
