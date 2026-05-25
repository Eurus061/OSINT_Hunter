import pytest

from app.state import make_initial_state
from app.nodes.normalize_node import normalize_node, should_continue
from app.nodes.finish_node import finish_node


@pytest.mark.asyncio
async def test_normalize_empty():
    state = make_initial_state(keywords=["test"])
    result = await normalize_node(state)
    assert result["normalized_items"] == []
    assert result["duplicate_count"] == 0


@pytest.mark.asyncio
async def test_normalize_with_data():
    state = make_initial_state(keywords=["ransomware"])
    state["raw_items"] = [{
        "source_name": "TestSource",
        "source_url": "https://example.com/1",
        "title": "Test CVE Alert",
        "content": "CVE-2024-1234 affects server at 10.0.0.1. "
                   "Malicious domain evil.com detected. "
                   "Hash: a" * 32,
        "published_at": "2024-01-15T00:00:00Z",
        "language": "en",
    }]
    result = await normalize_node(state)
    assert len(result["normalized_items"]) == 1
    item = result["normalized_items"][0]
    assert "CVE-2024-1234" in str(item["extracted_iocs"]["cves"])
    assert "evil.com" in item["extracted_iocs"]["domains"]


@pytest.mark.asyncio
async def test_should_continue_with_data():
    state = make_initial_state(keywords=["test"])
    state["normalized_items"] = [{"uid": "abc"}]
    assert should_continue(state) == "translate"


@pytest.mark.asyncio
async def test_should_continue_empty():
    state = make_initial_state(keywords=["test"])
    state["normalized_items"] = []
    assert should_continue(state) == "finish"


@pytest.mark.asyncio
async def test_finish_node():
    state = make_initial_state(keywords=["test"])
    result = await finish_node(state)
    assert result["current_step"] == "finished"
