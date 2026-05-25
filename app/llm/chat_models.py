"""
DeepSeek LLM 核心适配层
实现限流、重试、缓存及监控逻辑
"""

import logging
import asyncio
from typing import Any, Optional
from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_core.caches import InMemoryCache
from langchain_core.globals import set_llm_cache
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
import openai

from app.config import settings

logger = logging.getLogger(__name__)

# 全局限流信号量
_llm_semaphore = asyncio.Semaphore(settings.llm_max_concurrency)

# 设置 LangChain 全局缓存
if settings.llm_cache_enabled:
    set_llm_cache(InMemoryCache())


class DeepSeekLLM:
    """封装 DeepSeek v4-pro 调用的稳定层"""

    def __init__(
        self,
        temperature: Optional[float] = None,
        json_mode: bool = False,
        streaming: bool = False,
    ):
        self.temperature = temperature if temperature is not None else settings.llm_temperature
        self.json_mode = json_mode
        self.streaming = streaming
        
        # 初始化底层客户端
        model_kwargs = {}
        if json_mode:
            model_kwargs["response_format"] = {"type": "json_object"}

        self.client = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            temperature=self.temperature,
            max_tokens=settings.llm_max_tokens if not json_mode else 2048,
            streaming=self.streaming,
            model_kwargs=model_kwargs,
            timeout=60,
        )

    @retry(
        retry=retry_if_exception_type((openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError)),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(settings.llm_retry_attempts),
        before_sleep=lambda retry_state: logger.warning(
            f"LLM 调用异常，正在进行第 {retry_state.attempt_number} 次重试..."
        ),
    )
    async def ainvoke(self, prompt: str | list[Any], **kwargs) -> Any:
        """带限流和重试的异步调用"""
        async with _llm_semaphore:
            try:
                response = await self.client.ainvoke(prompt, **kwargs)
                # 记录 Token 消耗
                usage = getattr(response, "usage_metadata", {})
                if usage:
                    logger.info(
                        f"[LLM Usage] Model: {settings.llm_model}, "
                        f"Prompt: {usage.get('input_tokens', 0)}, "
                        f"Completion: {usage.get('output_tokens', 0)}, "
                        f"Total: {usage.get('total_tokens', 0)}"
                    )
                return response
            except Exception as e:
                # 兜底：如果 API 彻底失败，且在某些非关键节点，可以返回空响应
                logger.error(f"DeepSeek API 最终调用失败: {e}")
                # 为了不中断整个图流程，我们抛出异常由上层节点捕获处理，
                # 但在这里记录更详细的错误
                raise


@lru_cache(maxsize=10)
def get_llm(temperature: float | None = None) -> DeepSeekLLM:
    return DeepSeekLLM(temperature=temperature)


@lru_cache(maxsize=1)
def get_llm_json_mode() -> DeepSeekLLM:
    return DeepSeekLLM(temperature=0.0, json_mode=True)
