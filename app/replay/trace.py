"""Trace 数据模型 — 回放系统的核心数据结构"""

import hashlib
from enum import Enum
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class TraceFormat(str, Enum):
    V1 = "osint-replay-v1"


class CallType(str, Enum):
    HTTP_REQUEST = "http_request"
    LLM_INVOKE = "llm_invoke"
    NODE_OUTPUT = "node_output"
    CLOCK_SNAPSHOT = "clock_snapshot"
    FILE_WRITE = "file_write"


class TraceMetadata(BaseModel):
    format: TraceFormat = TraceFormat.V1
    task_id: str
    scenario: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    keywords: list[str]
    time_range: str = "24h"
    target_type: str = "all"
    graph_version: str = ""
    python_version: str = ""
    dependencies_hash: str = ""


class HTTPCallRecord(BaseModel):
    call_type: CallType = CallType.HTTP_REQUEST
    call_id: str
    timestamp: float
    source_name: str
    keyword: str = ""
    request: dict = Field(default_factory=dict)
    response: dict = Field(default_factory=dict)
    error: Optional[str] = None

    def match_key(self) -> str:
        url = self.request.get("url", "")
        method = self.request.get("method", "GET")
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        return f"{self.source_name}:{self.keyword}:{method}:{url_hash}"


class LLMCallRecord(BaseModel):
    call_type: CallType = CallType.LLM_INVOKE
    call_id: str
    node_name: str
    timestamp: float
    request: dict = Field(default_factory=dict)
    response: dict = Field(default_factory=dict)
    error: Optional[str] = None

    def prompt_hash(self) -> str:
        prompt = self.request.get("prompt_text", "")
        return hashlib.sha256(prompt[:200].encode()).hexdigest()[:8]

    def match_key(self) -> str:
        return f"llm_{self.node_name}_{self.prompt_hash()}"


class NodeOutputRecord(BaseModel):
    call_type: CallType = CallType.NODE_OUTPUT
    node_name: str
    timestamp: float
    state_delta: dict = Field(default_factory=dict)
    elapsed_ms: float = 0

    def match_key(self) -> str:
        return f"node_{self.node_name}"


class ClockRecord(BaseModel):
    call_type: CallType = CallType.CLOCK_SNAPSHOT
    call_id: str
    real_utc: str
    injected_utc: str


class FileWriteRecord(BaseModel):
    call_type: CallType = CallType.FILE_WRITE
    call_id: str
    relative_path: str
    content_sha256: str
    content: Optional[str] = None
