"""LLM 拦截器 — 录制/回放 ChatOpenAI.ainvoke 调用"""

import hashlib
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class LLMRecordingWrapper:
    """录制模式: 包装真实 LLM 调用并记录 prompt/response 对"""

    def __init__(self, real_llm, node_name: str, on_record: Callable):
        self._real_llm = real_llm
        self._node_name = node_name
        self._on_record = on_record
        self._call_seq = 0

    async def ainvoke(self, prompt: Any) -> Any:
        import time

        prompt_text = self._extract_text(prompt)
        start = time.time()
        error = None
        response_content = ""

        try:
            result = await self._real_llm.ainvoke(prompt)
            response_content = result.content if hasattr(result, "content") else str(result)
        except Exception as e:
            error = str(e)
            response_content = ""
            # 返回一个假响应以便流程继续
            from unittest.mock import MagicMock
            result = MagicMock()
            result.content = ""
            result.usage_metadata = {}

        elapsed = int((time.time() - start) * 1000)
        self._call_seq += 1

        record = {
            "call_type": "llm_invoke",
            "call_id": f"llm_{self._node_name}_{self._call_seq:04d}",
            "node_name": self._node_name,
            "timestamp": start,
            "request": {
                "model": getattr(self._real_llm, "model_name", "unknown"),
                "temperature": getattr(self._real_llm, "temperature", None),
                "prompt_text": prompt_text,
                "prompt_hash": hashlib.sha256(prompt_text[:200].encode()).hexdigest()[:8],
            },
            "response": {
                "content": response_content,
                "finish_reason": "stop",
                "elapsed_ms": elapsed,
            },
            "error": error,
        }
        self._on_record(record)
        return result

    @staticmethod
    def _extract_text(prompt: Any) -> str:
        if isinstance(prompt, str):
            return prompt
        if hasattr(prompt, "content"):
            return prompt.content
        if isinstance(prompt, list):
            parts = []
            for msg in prompt:
                if hasattr(msg, "content"):
                    parts.append(str(msg.content))
                elif isinstance(msg, dict):
                    parts.append(str(msg.get("content", "")))
                else:
                    parts.append(str(msg))
            return " ".join(parts)
        return str(prompt)[:5000]


class LLMReplayStub:
    """回放模式: 从 trace 中查找并返回录制的 LLM 响应"""

    def __init__(self, records: list[dict], node_name: str):
        self._records = [r for r in records
                         if r.get("call_type") == "llm_invoke"
                         and r.get("node_name") == node_name]
        self._index = 0

    async def ainvoke(self, prompt: Any) -> Any:
        from unittest.mock import MagicMock

        if self._index >= len(self._records):
            logger.warning(f"[LLM Replay] 无更多录制响应, index={self._index}")
            result = MagicMock()
            result.content = ""
            result.usage_metadata = {}
            return result

        record = self._records[self._index]
        self._index += 1

        error = record.get("error")
        if error:
            logger.warning(f"[LLM Replay] 录制中包含错误: {error}")
            result = MagicMock()
            result.content = ""
            result.usage_metadata = {}
            return result

        content = record.get("response", {}).get("content", "")
        result = MagicMock()
        result.content = content
        result.usage_metadata = {}
        return result


class LLMRecorder:
    """轻量 LLM 录制器 — 不依赖真实 LLM，直接记录 prompt"""

    def __init__(self, node_name: str, on_record: Callable):
        self._node_name = node_name
        self._on_record = on_record
        self._call_seq = 0
        self._fixed_response = None

    def set_fixed_response(self, content: str):
        self._fixed_response = content

    async def ainvoke(self, prompt: Any):
        import time
        from unittest.mock import MagicMock

        prompt_text = self._extract_text(prompt)
        start = time.time()
        content = self._fixed_response or ""

        record = {
            "call_type": "llm_invoke",
            "call_id": f"llm_{self._node_name}_{self._call_seq:04d}",
            "node_name": self._node_name,
            "timestamp": start,
            "request": {
                "prompt_text": prompt_text,
                "prompt_hash": hashlib.sha256(prompt_text[:200].encode()).hexdigest()[:8],
            },
            "response": {"content": content},
            "error": None,
        }
        self._on_record(record)
        self._call_seq += 1

        result = MagicMock()
        result.content = content
        result.usage_metadata = {}
        return result

    @staticmethod
    def _extract_text(prompt: Any) -> str:
        if isinstance(prompt, str):
            return prompt
        if hasattr(prompt, "content"):
            return prompt.content
        return str(prompt)[:5000]
