from app.analysis.features.statistical import extract_statistical_features

def _make_events(tool_calls=None, llm_calls=None, retries=0, run_end=None):
    events = []
    seq = 0
    events.append({"event_type": "run_start", "sequence_num": seq, "timestamp": "2026-01-01T00:00:00+00:00"})
    seq += 1
    for t in (tool_calls or []):
        events.append({"event_type": "tool_call", "sequence_num": seq,
                       "tool_name": t["name"], "latency_ms": t.get("latency_ms", 100),
                       "success": t.get("success", True)})
        seq += 1
    for l in (llm_calls or []):
        events.append({"event_type": "llm_call", "sequence_num": seq,
                       "prompt_tokens": l["prompt_tokens"], "completion_tokens": l["completion_tokens"],
                       "latency_ms": l.get("latency_ms", 500), "model": l.get("model", "claude-sonnet-4-6"),
                       "success": True})
        seq += 1
    for _ in range(retries):
        events.append({"event_type": "retry", "sequence_num": seq, "retry_count": 1})
        seq += 1
    if run_end:
        events.append({"event_type": "run_end", "sequence_num": seq,
                       "status": run_end.get("status", "completed"),
                       "duration_ms": run_end.get("duration_ms", 5000),
                       "total_tokens": run_end.get("total_tokens", 0),
                       "total_tool_calls": run_end.get("total_tool_calls", 0),
                       "total_llm_calls": run_end.get("total_llm_calls", 0)})
    return events

def test_retry_rate_zero_when_no_retries():
    events = _make_events(tool_calls=[{"name": "search"}],
                          run_end={"total_tool_calls": 1, "total_llm_calls": 0, "total_tokens": 0})
    assert extract_statistical_features(events)["retry_rate"] == 0.0

def test_retry_rate_calculated_correctly():
    events = _make_events(tool_calls=[{"name": "s"}, {"name": "s"}, {"name": "s"}], retries=2,
                          run_end={"total_tool_calls": 3, "total_llm_calls": 0, "total_tokens": 0})
    assert abs(extract_statistical_features(events)["retry_rate"] - 0.4) < 0.01

def test_context_pressure_not_flagged_below_threshold():
    events = _make_events(llm_calls=[{"prompt_tokens": 1000, "completion_tokens": 200}],
                          run_end={"total_tokens": 1200, "total_tool_calls": 0, "total_llm_calls": 1})
    result = extract_statistical_features(events)
    assert result["context_pressure_flagged"] is False

def test_context_pressure_flagged_above_threshold():
    events = _make_events(llm_calls=[{"prompt_tokens": 180_000, "completion_tokens": 5_000,
                                       "model": "claude-sonnet-4-6"}],
                          run_end={"total_tokens": 185_000, "total_tool_calls": 0, "total_llm_calls": 1})
    result = extract_statistical_features(events)
    assert result["context_pressure_flagged"] is True
    assert result["max_context_utilization"] > 0.8

def test_tool_error_rate():
    events = _make_events(tool_calls=[{"name": "s", "success": True}, {"name": "s", "success": False},
                                       {"name": "w", "success": True}, {"name": "w", "success": False}],
                          run_end={"total_tool_calls": 4, "total_llm_calls": 0, "total_tokens": 0})
    assert abs(extract_statistical_features(events)["tool_error_rate"] - 0.5) < 0.01

def test_total_steps_count():
    events = _make_events(tool_calls=[{"name": "a"}, {"name": "b"}],
                          llm_calls=[{"prompt_tokens": 100, "completion_tokens": 50}],
                          run_end={"total_tool_calls": 2, "total_llm_calls": 1, "total_tokens": 150})
    assert extract_statistical_features(events)["total_steps"] == 3
