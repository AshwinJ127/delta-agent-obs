import dataclasses
from agent_obs.events import (
    RunStartEvent, LLMCallEvent, ToolCallEvent, RetryEvent, RunEndEvent
)

def test_run_start_event_serializes_to_dict():
    event = RunStartEvent(
        run_id="run-1",
        agent_id="my-agent",
        agent_version="1.0",
        timestamp="2026-01-01T00:00:00+00:00",
        sequence_num=0,
    )
    d = dataclasses.asdict(event)
    assert d["event_type"] == "run_start"
    assert d["run_id"] == "run-1"
    assert d["agent_id"] == "my-agent"
    assert d["metadata"] == {}

def test_tool_call_event_has_required_fields():
    event = ToolCallEvent(
        run_id="run-1",
        agent_id="my-agent",
        sequence_num=2,
        timestamp="2026-01-01T00:00:01+00:00",
        tool_name="search",
        latency_ms=120,
        success=True,
    )
    d = dataclasses.asdict(event)
    assert d["event_type"] == "tool_call"
    assert d["tool_name"] == "search"
    assert d["inputs"] is None
    assert d["inputs_hash"] is None

def test_llm_call_event_tracks_tokens():
    event = LLMCallEvent(
        run_id="run-1",
        agent_id="my-agent",
        sequence_num=1,
        timestamp="2026-01-01T00:00:00+00:00",
        model="claude-sonnet-4-6",
        prompt_tokens=500,
        completion_tokens=150,
        latency_ms=800,
        success=True,
    )
    d = dataclasses.asdict(event)
    assert d["prompt_tokens"] == 500
    assert d["completion_tokens"] == 150

def test_run_end_event_has_totals():
    event = RunEndEvent(
        run_id="run-1",
        agent_id="my-agent",
        sequence_num=5,
        timestamp="2026-01-01T00:00:10+00:00",
        status="completed",
        duration_ms=10000,
        total_tokens=650,
        total_tool_calls=3,
        total_llm_calls=2,
    )
    d = dataclasses.asdict(event)
    assert d["status"] == "completed"
    assert d["total_tokens"] == 650
