import time
import respx
import httpx
import pytest
from agent_obs.client import AgentObsClient

@respx.mock
def test_run_context_manager_emits_start_and_end():
    emitted = []
    def capture(request):
        import json
        data = json.loads(request.content)
        emitted.extend(data["events"])
        return httpx.Response(200, json={"accepted": len(data["events"])})

    respx.post("http://test/ingest/events").mock(side_effect=capture)
    client = AgentObsClient(
        agent_id="test-agent",
        endpoint="http://test",
        agent_version="1.0",
    )
    with client.run(prompt="do something") as ctx:
        pass
    client.flush()

    types = [e["event_type"] for e in emitted]
    assert "run_start" in types
    assert "run_end" in types

@respx.mock
def test_run_context_records_tool_calls():
    emitted = []
    def capture(request):
        import json
        data = json.loads(request.content)
        emitted.extend(data["events"])
        return httpx.Response(200, json={"accepted": len(data["events"])})

    respx.post("http://test/ingest/events").mock(side_effect=capture)
    client = AgentObsClient(agent_id="test-agent", endpoint="http://test")
    with client.run(prompt="search for X") as ctx:
        ctx.record_tool_call(
            tool_name="search",
            inputs={"query": "X"},
            output={"results": ["a"]},
            latency_ms=100,
            success=True,
        )
    client.flush()

    tool_events = [e for e in emitted if e["event_type"] == "tool_call"]
    assert len(tool_events) == 1
    assert tool_events[0]["tool_name"] == "search"
    assert tool_events[0]["inputs"] == {"query": "X"}

@respx.mock
def test_run_context_redacts_content_when_configured():
    emitted = []
    def capture(request):
        import json
        data = json.loads(request.content)
        emitted.extend(data["events"])
        return httpx.Response(200, json={"accepted": len(data["events"])})

    respx.post("http://test/ingest/events").mock(side_effect=capture)
    client = AgentObsClient(agent_id="test-agent", endpoint="http://test", redact_content=True)
    with client.run(prompt="secret prompt") as ctx:
        ctx.record_tool_call(
            tool_name="search",
            inputs={"query": "secret"},
            output="secret output",
            latency_ms=50,
            success=True,
        )
    client.flush()

    start_events = [e for e in emitted if e["event_type"] == "run_start"]
    assert start_events[0]["initial_prompt"] is None
    assert start_events[0]["initial_prompt_hash"] is not None

    tool_events = [e for e in emitted if e["event_type"] == "tool_call"]
    assert tool_events[0]["inputs"] is None
    assert tool_events[0]["inputs_hash"] is not None

@respx.mock
def test_run_context_marks_errored_on_exception():
    emitted = []
    def capture(request):
        import json
        data = json.loads(request.content)
        emitted.extend(data["events"])
        return httpx.Response(200, json={"accepted": len(data["events"])})

    respx.post("http://test/ingest/events").mock(side_effect=capture)
    client = AgentObsClient(agent_id="test-agent", endpoint="http://test")
    with pytest.raises(ValueError):
        with client.run(prompt="do something") as ctx:
            raise ValueError("agent failed")
    client.flush()

    end_events = [e for e in emitted if e["event_type"] == "run_end"]
    assert end_events[0]["status"] == "errored"

@respx.mock
def test_sequence_numbers_are_monotonically_increasing():
    emitted = []
    def capture(request):
        import json
        data = json.loads(request.content)
        emitted.extend(data["events"])
        return httpx.Response(200, json={"accepted": len(data["events"])})

    respx.post("http://test/ingest/events").mock(side_effect=capture)
    client = AgentObsClient(agent_id="test-agent", endpoint="http://test")
    with client.run(prompt="multi-step") as ctx:
        ctx.record_llm_call(model="gpt-4", prompt_tokens=100, completion_tokens=50, latency_ms=500, success=True)
        ctx.record_tool_call(tool_name="search", inputs={}, output={}, latency_ms=100, success=True)
        ctx.record_retry(retry_count=1, reason="timeout")
    client.flush()

    seq_nums = [e["sequence_num"] for e in emitted]
    assert seq_nums == sorted(seq_nums)
    assert len(set(seq_nums)) == len(seq_nums)
