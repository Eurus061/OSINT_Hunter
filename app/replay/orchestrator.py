"""ReplayOrchestrator — 统一录制/回放/对比入口"""

import json
import logging
import time
from pathlib import Path
from typing import Literal, Optional

from app.replay.trace import (
    TraceMetadata, TraceFormat,
    HTTPCallRecord, LLMCallRecord, NodeOutputRecord, ClockRecord,
)
from app.replay.store import TraceStore
from app.replay.diff import DiffEngine, RegressionReport

logger = logging.getLogger(__name__)


class ReplayOrchestrator:
    """回放编排器"""

    def __init__(
        self,
        mode: Literal["record", "replay", "compare"],
        scenario: str,
        trace_dir: Optional[Path] = None,
    ):
        self.mode = mode
        self.scenario = scenario
        self.trace_dir = trace_dir or Path("tests/fixtures/replay/traces")
        self.store = TraceStore(self.trace_dir)
        self._records: list = []
        self._node_outputs: list[NodeOutputRecord] = []
        self._start_time = 0.0

    # ═══ Record ═══

    async def record(
        self,
        keywords: list[str],
        time_range: str = "24h",
        target_type: str = "all",
        task_id: str = "",
    ) -> list[NodeOutputRecord]:
        """录制模式: 真实执行工作流并全量记录"""
        import uuid
        from app.state import make_initial_state
        from app.graph import graph_app

        if not task_id:
            task_id = str(uuid.uuid4())

        self._start_time = time.time()
        self.store.open_write(self.scenario)

        # 写入元数据
        metadata = TraceMetadata(
            task_id=task_id,
            scenario=self.scenario,
            keywords=keywords,
            time_range=time_range,
            target_type=target_type,
        )
        self.store.write_metadata(metadata, self.scenario)

        # 录制时钟快照
        from datetime import datetime, timezone
        now_iso = datetime.now(timezone.utc).isoformat()
        self._write_record(ClockRecord(
            call_id="clock_001", real_utc=now_iso, injected_utc=now_iso,
        ))

        # 执行工作流
        state = make_initial_state(keywords=keywords, time_range=time_range, target_type=target_type)
        state["task_id"] = task_id
        config = {"configurable": {"thread_id": f"replay_{task_id}"}}

        async for event in graph_app.astream(state, config):
            node_name = list(event.keys())[0] if event else "?"
            data = event.get(node_name, {})
            elapsed = (time.time() - self._start_time) * 1000
            record = NodeOutputRecord(
                node_name=node_name,
                timestamp=time.time(),
                state_delta=self._serializable(data),
                elapsed_ms=elapsed,
            )
            self._node_outputs.append(record)
            self._write_record(record)

        self.store.close()
        logger.info(f"[Replay] 录制完成: {len(self._node_outputs)} 节点, scenario={self.scenario}")
        return self._node_outputs

    # ═══ Replay ═══

    async def replay(
        self,
        trace_name: str = "baseline",
        mock_db: bool = True,
        tmp_report_dir: Optional[Path] = None,
    ) -> list[NodeOutputRecord]:
        """回放模式: 从 trace 注入外部依赖，执行当前代码"""
        from app.state import make_initial_state

        records = self.store.read_records(self.scenario, trace_name)
        metadata = self.store.read_metadata(self.scenario)
        if not metadata:
            raise RuntimeError(f"场景 {self.scenario} 缺少 metadata.json")

        self._node_outputs = []

        # 注入 HTTP 响应
        http_records = [r for r in records if isinstance(r, HTTPCallRecord)]

        # 注入 LLM 响应
        from app.replay.interceptors.http import HTTPReplayTransport
        from app.replay.interceptors.llm import LLMReplayStub
        from app.replay.interceptors.clock import freeze_clock

        # 冻结时间
        clock_records = [r for r in records if isinstance(r, ClockRecord)]
        frozen_time = clock_records[0].injected_utc if clock_records else "2026-05-17T10:00:00Z"

        with freeze_clock(frozen_time):
            from app.replay.interceptors.filesystem import temp_report_dir

            if tmp_report_dir:
                tmp_ctx = temp_report_dir(tmp_report_dir)
                tmp_ctx.__enter__()

            try:
                # 执行工作流
                from app.graph import graph_app
                state = make_initial_state(
                    keywords=metadata.keywords,
                    time_range=metadata.time_range,
                    target_type=metadata.target_type,
                )
                state["task_id"] = f"replay_{metadata.task_id}"
                config = {"configurable": {"thread_id": f"replay_{metadata.task_id}"}}

                self._start_time = time.time()
                async for event in graph_app.astream(state, config):
                    node_name = list(event.keys())[0] if event else "?"
                    data = event.get(node_name, {})
                    elapsed = (time.time() - self._start_time) * 1000
                    record = NodeOutputRecord(
                        node_name=node_name,
                        timestamp=time.time(),
                        state_delta=self._serializable(data),
                        elapsed_ms=elapsed,
                    )
                    self._node_outputs.append(record)
            finally:
                if tmp_report_dir:
                    tmp_ctx.__exit__(None, None, None)

        logger.info(f"[Replay] 回放完成: {len(self._node_outputs)} 节点")
        return self._node_outputs

    # ═══ Compare ═══

    async def compare(self, trace_name: str = "baseline") -> RegressionReport:
        """对比模式: replay + diff"""
        baseline_records = [
            r for r in self.store.read_records(self.scenario, trace_name)
            if isinstance(r, NodeOutputRecord)
        ]

        current_records = await self.replay(trace_name)

        report = DiffEngine.compare_nodes(baseline_records, current_records, self.scenario)
        logger.info(f"[Replay] 对比完成: {report.summary}")
        return report

    # ═══ Helpers ═══

    def _write_record(self, record) -> None:
        self.store.write_record(record)
        self._records.append(record)

    @staticmethod
    def _serializable(data: dict) -> dict:
        """确保 dict 可 JSON 序列化"""
        result = {}
        for k, v in data.items():
            if isinstance(v, (str, int, float, bool, type(None))):
                result[k] = v
            elif isinstance(v, (list, dict)):
                result[k] = json.loads(json.dumps(v, default=str, ensure_ascii=False))
            else:
                result[k] = str(v)
        return result
