from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import AsyncIterator, Optional


class SourceType(Enum):
    API = "api"
    WEB = "web"
    RSS = "rss"


@dataclass
class CrawlRequest:
    keywords: list[str] = field(default_factory=list)
    time_range: str = "24h"
    target_type: Optional[str] = None
    max_items_per_source: int = 50
    crawl_timeout: float = 90.0


@dataclass
class RawIntelItem:
    source_name: str
    source_url: str
    title: str
    content: str
    published_at: str
    raw_data: dict = field(default_factory=dict)
    language: str = "en"


@dataclass
class SourceError:
    source_name: str
    keyword: str
    error: str


class SourceConnector(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def base_url(self) -> str: ...

    @property
    def source_type(self) -> SourceType:
        return SourceType.API

    @abstractmethod
    async def search(self, request: CrawlRequest) -> AsyncIterator[RawIntelItem]: ...

    @property
    def rate_limit_rps(self) -> float:
        return 2.0

    async def health_check(self) -> bool:
        import httpx
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                return (await c.get(self.base_url)).status_code < 500
        except Exception:
            return False
