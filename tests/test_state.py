"""P1: AgentState 创建 + 不变式测试"""

import pytest

from app.state import make_initial_state, AgentState


class TestMakeInitialState:
    """make_initial_state() 工厂函数"""

    def test_default_values(self):
        state = make_initial_state(keywords=["test"])
        assert state["keywords"] == ["test"]
        assert state["time_range"] == "24h"
        assert state["target_type"] == "all"
        assert state["raw_items"] == []
        assert state["normalized_items"] == []
        assert state["translated_items"] == []
        assert state["analysis_result"] == {}
        assert state["report"] == ""
        assert state["report_path"] == ""
        assert state["task_id"] == ""
        assert state["total_crawled"] == 0
        assert state["new_items_count"] == 0
        assert state["duplicate_count"] == 0
        assert state["sources_used"] == []
        assert state["error"] == ""
        assert state["crawl_errors"] == []
        assert state["warnings"] == []
        assert state["current_step"] == "init"

    def test_custom_time_range(self):
        state = make_initial_state(keywords=["ransomware"], time_range="7d")
        assert state["time_range"] == "7d"

    def test_custom_target_type(self):
        state = make_initial_state(keywords=["ransomware"], target_type="ioc")
        assert state["target_type"] == "ioc"

    def test_multiple_keywords(self):
        state = make_initial_state(keywords=["a", "b", "c"])
        assert len(state["keywords"]) == 3

    def test_state_is_typed(self):
        state = make_initial_state(keywords=["test"])
        assert isinstance(state, dict)

    def test_state_fields_exist(self):
        """字段存在性不变式: 所有预期的字段都必须存在"""
        expected_fields = {
            "keywords", "time_range", "target_type",
            "raw_items", "normalized_items", "translated_items",
            "analysis_result", "report", "report_path", "task_id",
            "total_crawled", "new_items_count", "duplicate_count",
            "sources_used", "error", "crawl_errors", "warnings",
            "current_step",
        }
        state = make_initial_state(keywords=["test"])
        for field in expected_fields:
            assert field in state, f"缺少字段: {field}"

    def test_empty_keywords_allowed(self):
        state = make_initial_state(keywords=[])
        assert state["keywords"] == []
