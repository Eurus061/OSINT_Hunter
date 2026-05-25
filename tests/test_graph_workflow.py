"""P1: Graph 工作流集成测试 — mock 全部外部依赖"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.state import make_initial_state
from app.graph import build_graph


@pytest.mark.asyncio
class TestGraphWorkflow:
    """图编排集成测试"""

    @pytest.fixture
    def mock_all_external(self, monkeypatch, tmp_path):
        """Mock 所有外部依赖: HTTP, LLM, DB, FS"""
        from app.config import settings
        settings.report_dir = str(tmp_path)

        # Mock all LLM calls
        mock_llm = AsyncMock()
        mock_llm.content = "Mocked LLM response for testing"

        mock_llm_json = AsyncMock()
        mock_llm_json.content = (
            '{"summary_cn":"测试摘要","threat_actors":[],"attack_type":"malware",'
            '"severity":"medium","confidence":"medium","target_industries":[],'
            '"target_regions":[],"ttps":[],"iocs_from_text":{"ips":[],"domains":[],"urls":[],"hashes":[]}}'
        )

        from app.llm import chat_models

        call_count = [0]
        async def sequential_llm(prompt):
            call_count[0] += 1
            if call_count[0] <= 1:
                return mock_llm_json
            else:
                mock_batch = AsyncMock()
                mock_batch.content = (
                    '{"overall_assessment":"测试态势","key_events":[],'
                    '"emerging_threats":[],"most_active_actors":[],'
                    '"common_ttps":[],"high_confidence_findings":[],"information_gaps":[]}'
                )
                return mock_batch

        mock_json_combined = AsyncMock()
        mock_json_combined.ainvoke = sequential_llm

        monkeypatch.setattr(chat_models, "get_llm", lambda **kw: mock_llm)
        monkeypatch.setattr(chat_models, "get_llm_json_mode", lambda: mock_json_combined)

        # Mock DB
        async def mock_save(items, task_id=None):
            return len(items)

        async def mock_update(task_id, status, **kwargs):
            pass

        from app.nodes import report_node as rn
        monkeypatch.setattr(rn, "save_intel_batch", mock_save)
        monkeypatch.setattr(rn, "update_task", mock_update)

        return {"llm": mock_llm, "llm_json": mock_llm_json}

    async def test_build_graph_structure(self):
        """验证图的结构正确"""
        workflow = build_graph()
        compiled = workflow.compile()
        nodes = list(compiled.get_graph().nodes.keys())
        assert "crawl" in nodes
        assert "normalize" in nodes
        assert "translate" in nodes
        assert "analyze" in nodes
        assert "report" in nodes
        assert "finish" in nodes

    async def test_normalize_to_finish_path(self):
        """无数据路径: normalize → finish → END"""
        from app.nodes.normalize_node import should_continue
        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = []
        assert should_continue(state) == "finish"

    async def test_normalize_to_translate_path(self):
        """有数据路径: normalize → translate → ..."""
        from app.nodes.normalize_node import should_continue
        state = make_initial_state(keywords=["test"])
        state["normalized_items"] = [{"uid": "abc"}]
        assert should_continue(state) == "translate"

    async def test_finish_node(self):
        from app.nodes.finish_node import finish_node
        state = make_initial_state(keywords=["test"])
        result = await finish_node(state)
        assert result["current_step"] == "finished"

    async def test_node_order_in_stream(self, mock_all_external):
        """验证 astream 事件中的节点执行顺序"""
        # 注入 mock HTTP 响应 (空列表 — 正常路径会走 finish)
        pass  # 此测试需要完整的 mock HTTP 响应
