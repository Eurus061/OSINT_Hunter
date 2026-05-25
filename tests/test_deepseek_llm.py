import pytest
import asyncio
from unittest.mock import MagicMock, patch
from app.llm.chat_models import get_llm, DeepSeekLLM
from app.config import settings

@pytest.mark.asyncio
async def test_llm_ainvoke_success():
    """测试 LLM 异步调用成功"""
    mock_response = MagicMock()
    mock_response.content = "测试回复"
    mock_response.usage_metadata = {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    
    with patch("langchain_openai.ChatOpenAI.ainvoke", return_value=mock_response):
        llm = get_llm()
        resp = await llm.ainvoke("你好")
        assert resp.content == "测试回复"
        assert llm.client.model_name == settings.llm_model

@pytest.mark.asyncio
async def test_llm_concurrency_control():
    """测试限流信号量是否起作用"""
    # 模拟一个慢速 API
    async def slow_invoke(*args, **kwargs):
        await asyncio.sleep(0.5)
        mock_resp = MagicMock()
        mock_resp.content = "done"
        mock_resp.usage_metadata = {}
        return mock_resp

    with patch("langchain_openai.ChatOpenAI.ainvoke", side_effect=slow_invoke):
        llm = get_llm()
        # 同时发起多个请求，超过信号量限制
        tasks = [llm.ainvoke(f"task {i}") for i in range(5)]
        
        start_time = asyncio.get_event_loop().time()
        await asyncio.gather(*tasks)
        end_time = asyncio.get_event_loop().time()
        
        # settings.llm_max_concurrency 是 3，调用 5 次，应该至少分两批，耗时 > 1s
        # 实际因为 gather 是并发发起的，信号量会限制同时进入 slow_invoke 的任务数
        assert end_time - start_time >= 0.9

@pytest.mark.asyncio
async def test_llm_retry_logic():
    """测试重试逻辑"""
    import openai
    from unittest.mock import AsyncMock
    
    # 前两次失败，第三次成功
    success_resp = MagicMock()
    success_resp.content = "success"
    success_resp.usage_metadata = {}

    mock_call = AsyncMock(side_effect=[
        openai.RateLimitError("Rate limit", response=MagicMock(), body={}),
        openai.APIConnectionError(request=MagicMock()),
        success_resp
    ])
    
    with patch("langchain_openai.ChatOpenAI.ainvoke", mock_call):
        llm = DeepSeekLLM(temperature=0.1)
        resp = await llm.ainvoke("test retry")
        assert resp.content == "success"
        assert mock_call.call_count == 3
