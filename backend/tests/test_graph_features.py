import pytest
from app.analysis.features.graph import extract_graph_features

def _tool_events(names: list) -> list:
    return [{"event_type": "tool_call", "tool_name": name, "success": True,
             "inputs": {"q": f"query-{i}"}, "sequence_num": i}
            for i, name in enumerate(names)]

def test_no_cycle_in_linear_sequence():
    result = extract_graph_features(_tool_events(["search", "summarize", "write"]))
    assert result["has_cycle"] is False
    assert result["cycle_count"] == 0

def test_cycle_detected_in_repeated_sequence():
    result = extract_graph_features(_tool_events(["search", "summarize", "search", "summarize"]))
    assert result["has_cycle"] is True
    assert result["cycle_count"] >= 1

def test_repetition_score_zero_when_no_repeats():
    result = extract_graph_features(_tool_events(["search", "summarize", "write"]))
    assert result["repeated_tool_count"] == 0

def test_repetition_detects_same_tool_same_inputs_three_times():
    events = [{"event_type": "tool_call", "tool_name": "search", "success": True,
               "inputs": {"q": "same"}, "sequence_num": i} for i in range(3)]
    result = extract_graph_features(events)
    assert result["identical_call_repeat_count"] >= 1

def test_tool_diversity_ratio():
    result = extract_graph_features(_tool_events(["search", "search", "search", "summarize"]))
    assert abs(result["tool_diversity_ratio"] - 0.5) < 0.01

def test_terminal_tool_is_last_tool_called():
    result = extract_graph_features(_tool_events(["search", "summarize", "write"]))
    assert result["terminal_tool"] == "write"

def test_empty_events_returns_zero_features():
    result = extract_graph_features([])
    assert result["has_cycle"] is False
    assert result["total_tool_calls"] == 0
    assert result["terminal_tool"] is None
