"""TraceStore — JSON Lines 持久化读写"""

import json
from pathlib import Path
from typing import Optional

from app.replay.trace import (
    TraceMetadata, TraceFormat,
    HTTPCallRecord, LLMCallRecord, NodeOutputRecord,
    ClockRecord, FileWriteRecord, CallType,
)

CALL_TYPE_MAP = {
    CallType.HTTP_REQUEST: HTTPCallRecord,
    CallType.LLM_INVOKE: LLMCallRecord,
    CallType.NODE_OUTPUT: NodeOutputRecord,
    CallType.CLOCK_SNAPSHOT: ClockRecord,
    CallType.FILE_WRITE: FileWriteRecord,
}


class TraceStore:
    """回放 trace 持久化 — 基于 JSON Lines 格式"""

    def __init__(self, trace_dir: Path):
        self.trace_dir = Path(trace_dir)
        self._file = None

    def open_write(self, scenario: str, trace_name: str = "baseline"):
        scenario_dir = self.trace_dir / scenario
        scenario_dir.mkdir(parents=True, exist_ok=True)
        self._file = (scenario_dir / f"{trace_name}.jsonl").open("w", encoding="utf-8")

    def write_record(self, record) -> None:
        if self._file is None:
            raise RuntimeError("TraceStore 未打开写入")
        self._file.write(record.model_dump_json(exclude_none=True) + "\n")
        self._file.flush()

    def write_metadata(self, metadata: TraceMetadata, scenario: str):
        path = self.trace_dir / scenario / "metadata.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(metadata.model_dump_json(indent=2, exclude_none=True), encoding="utf-8")

    def close(self):
        if self._file:
            self._file.close()
            self._file = None

    def read_records(self, scenario: str, trace_name: str = "baseline") -> list:
        path = self.trace_dir / scenario / f"{trace_name}.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"Trace 文件不存在: {path}")
        records = []
        for line in path.read_text(encoding="utf-8").strip().split("\n"):
            if not line.strip():
                continue
            data = json.loads(line)
            call_type = CallType(data["call_type"])
            model_cls = CALL_TYPE_MAP.get(call_type)
            if model_cls:
                records.append(model_cls(**data))
            else:
                records.append(data)
        return records

    def read_metadata(self, scenario: str) -> Optional[TraceMetadata]:
        path = self.trace_dir / scenario / "metadata.json"
        if not path.exists():
            return None
        return TraceMetadata(**json.loads(path.read_text(encoding="utf-8")))

    def exists(self, scenario: str, trace_name: str = "baseline") -> bool:
        return (self.trace_dir / scenario / f"{trace_name}.jsonl").exists()
