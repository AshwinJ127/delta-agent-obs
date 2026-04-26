import json
from app.analysis.pipeline import analyze_run

def _complete_run_events():
    return [
        {"event_type": "run_start", "sequence_num": 0, "timestamp": "2026-01-01T00:00:00+00:00",
         "agent_id": "a1", "agent_version": "1.0", "metadata": {}},
        {"event_type": "llm_call", "sequence_num": 1, "model": "claude-sonnet-4-6",
         "prompt_tokens": 500, "completion_tokens": 150, "latency_ms": 800, "success": True},
        {"event_type": "tool_call", "sequence_num": 2, "tool_name": "search",
         "latency_ms": 200, "success": True, "inputs": {"q": "test"}},
        {"event_type": "run_end", "sequence_num": 3, "status": "completed",
         "duration_ms": 3000, "total_tokens": 650, "total_tool_calls": 1, "total_llm_calls": 1},
    ]

def test_analyze_run_returns_features_dict():
    result = analyze_run(_complete_run_events(), known_terminal_tools=set())
    assert "features" in result and "pathologies" in result
    assert isinstance(result["features"], dict)
    assert isinstance(result["pathologies"], list)

def test_analyze_run_features_include_graph_and_stats():
    result = analyze_run(_complete_run_events(), known_terminal_tools=set())
    assert "has_cycle" in result["features"]
    assert "retry_rate" in result["features"]
    assert "context_pressure_flagged" in result["features"]

def test_analyze_run_no_pathologies_on_clean_run():
    result = analyze_run(_complete_run_events(), known_terminal_tools={"search"})
    assert len(result["pathologies"]) == 0

def test_analyze_run_detects_cycle_pathology():
    events = [
        {"event_type": "run_start", "sequence_num": 0, "agent_id": "a1",
         "agent_version": "1.0", "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"event_type": "tool_call", "sequence_num": 1, "tool_name": "search",
         "latency_ms": 100, "success": True, "inputs": {"q": "a"}},
        {"event_type": "tool_call", "sequence_num": 2, "tool_name": "summarize",
         "latency_ms": 100, "success": True, "inputs": {}},
        {"event_type": "tool_call", "sequence_num": 3, "tool_name": "search",
         "latency_ms": 100, "success": True, "inputs": {"q": "b"}},
        {"event_type": "tool_call", "sequence_num": 4, "tool_name": "summarize",
         "latency_ms": 100, "success": True, "inputs": {}},
        {"event_type": "run_end", "sequence_num": 5, "status": "completed",
         "duration_ms": 4000, "total_tokens": 0, "total_tool_calls": 4, "total_llm_calls": 0},
    ]
    result = analyze_run(events, known_terminal_tools={"summarize"})
    assert "cycle" in [p["pathology_type"] for p in result["pathologies"]]

def test_pathologies_are_serializable_dicts():
    events = [
        {"event_type": "run_start", "sequence_num": 0, "agent_id": "a1",
         "agent_version": "1.0", "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}},
        *[{"event_type": "tool_call", "sequence_num": i+1, "tool_name": "search",
           "latency_ms": 100, "success": True, "inputs": {"q": "a"}} for i in range(3)],
        {"event_type": "run_end", "sequence_num": 4, "status": "completed",
         "duration_ms": 3000, "total_tokens": 0, "total_tool_calls": 3, "total_llm_calls": 0},
    ]
    result = analyze_run(events, known_terminal_tools={"search"})
    json.dumps(result)  # must not raise
