"""HTTP 拦截器 — 录制/回放 httpx 请求"""

import hashlib
import json
import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class HTTPRecordingTransport:
    """录制模式: 代理真实 HTTP 请求并记录请求/响应对"""

    def __init__(self, on_record: Callable, real_client=None):
        self._on_record = on_record
        self._call_seq = 0
        self._real_client = real_client

    async def request(self, method: str, url: str, **kwargs) -> "FakeResponse":
        import time
        import httpx

        start = time.time()
        error = None
        response_data = {}

        try:
            if self._real_client:
                resp = await self._real_client.request(method, url, **kwargs)
            else:
                async with httpx.AsyncClient(timeout=30) as client:
                    resp = await client.request(method, url, **kwargs)

            try:
                body = resp.json()
            except Exception:
                body = resp.text

            response_data = {
                "status_code": resp.status_code,
                "headers": dict(resp.headers),
                "body": body if isinstance(body, (dict, list)) else {"_text": body},
                "elapsed_ms": int((time.time() - start) * 1000),
            }
        except Exception as e:
            error = str(e)
            response_data = {"status_code": 0, "error": str(e), "elapsed_ms": 0}

        self._call_seq += 1
        record = {
            "call_type": "http_request",
            "call_id": f"http_{self._call_seq:04d}",
            "timestamp": start,
            "source_name": "",
            "keyword": "",
            "request": {
                "method": method,
                "url": url,
                "headers": {k: v for k, v in kwargs.get("headers", {}).items()},
                "params": kwargs.get("params", {}),
                "json_body": kwargs.get("json"),
            },
            "response": response_data,
            "error": error,
        }
        self._on_record(record)

        return FakeResponse(
            status_code=response_data.get("status_code", 500),
            body=response_data.get("body", {}),
        )

    async def get(self, url: str, **kwargs):
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs):
        return await self.request("POST", url, **kwargs)


class HTTPReplayTransport:
    """回放模式: 根据录制的 trace 注入 HTTP 响应"""

    def __init__(self, records: list[dict]):
        self._records = records
        self._index = 0
        self._by_url = self._build_index(records)

    def _build_index(self, records: list[dict]) -> dict:
        idx = {}
        for r in records:
            if r.get("call_type") != "http_request":
                continue
            url = r.get("request", {}).get("url", "")
            method = r.get("request", {}).get("method", "GET")
            key = f"{method}:{url}"
            if key not in idx:
                idx[key] = []
            req_params = r.get("request", {}).get("params", {})
            idx[key].append((req_params, r))
        return idx

    async def request(self, method: str, url: str, **kwargs) -> "FakeResponse":
        key = f"{method}:{url}"
        candidates = self._by_url.get(key, [])

        if not candidates:
            logger.warning(f"[Replay] 未匹配: {key}, 可用: {list(self._by_url.keys())[:5]}")
            return FakeResponse(500, {"_error": f"no replay data for {key}"})

        # 尝试按 params 匹配
        req_params = kwargs.get("params", {})
        best = candidates[0]
        for c_params, record in candidates:
            if c_params == req_params:
                best = record
                break
        else:
            if len(candidates) > 1:
                # fallback: 取当前 index
                idx = min(self._index, len(candidates) - 1)
                best = candidates[idx][1]

        self._index += 1
        resp = best.get("response", {})
        return FakeResponse(
            status_code=resp.get("status_code", 200),
            body=resp.get("body", {}),
        )

    async def get(self, url: str, **kwargs):
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs):
        return await self.request("POST", url, **kwargs)


class FakeResponse:
    """模拟 httpx.Response"""

    def __init__(self, status_code: int, body):
        self.status_code = status_code
        self._body = body

    def json(self):
        if isinstance(self._body, dict) and "_text" in self._body:
            raise ValueError("Not JSON")
        return self._body

    @property
    def text(self):
        if isinstance(self._body, dict):
            text_val = self._body.get("_text", "")
            return text_val if isinstance(text_val, str) else json.dumps(self._body)
        return str(self._body) if self._body else ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")
