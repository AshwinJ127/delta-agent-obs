import uuid
import pytest
from datetime import datetime, timezone
from app.models import Run
from app.analysis.conformance import compute_conformance_score


def _make_run(agent_id="agent-conformance", raw_events=None):
    return Run(
        run_id=str(uuid.uuid4()),
        agent_id=agent_id,
        status="completed",
        raw_events=raw_events or [],
        created_at=datetime.now(timezone.utc),
    )


def _tool_events(tools: list, agent_id="agent-conformance", run_id=None):
    run_id = run_id or str(uuid.uuid4())
    events = [
        {"event_type": "run_start", "agent_id": agent_id, "run_id": run_id,
         "timestamp": "2026-01-01T00:00:00+00:00"},
    ]
    for i, tool in enumerate(tools):
        events.append({"event_type": "tool_call", "tool_name": tool,
                        "timestamp": f"2026-01-01T00:00:0{i+1}+00:00"})
    events.append({"event_type": "run_end", "status": "completed", "duration_ms": 1000,
                   "total_tokens": 100, "total_tool_calls": len(tools), "total_llm_calls": 1,
                   "timestamp": "2026-01-01T00:01:00+00:00"})
    return events


def test_conformance_none_with_insufficient_history(db):
    agent = "agent-conf-insufficient"
    # Only 10 historical runs — below the minimum of 15
    for _ in range(10):
        run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
        db.add(run)
    db.commit()

    run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
    db.add(run)
    db.commit()

    result = compute_conformance_score(run, db)
    assert result is None


def test_conformance_none_when_no_raw_events(db):
    agent = "agent-conf-no-events"
    for _ in range(20):
        run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
        db.add(run)
    db.commit()

    run = _make_run(agent_id=agent, raw_events=[])
    db.add(run)
    db.commit()

    result = compute_conformance_score(run, db)
    assert result is None


def test_conformance_high_for_typical_sequence(db):
    agent = "agent-conf-typical"
    for _ in range(15):
        run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
        db.add(run)
    db.commit()

    run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
    db.add(run)
    db.commit()

    result = compute_conformance_score(run, db)
    assert result is not None
    assert result >= 0.5


def test_conformance_not_none_for_atypical_sequence(db):
    agent = "agent-conf-atypical"
    for _ in range(15):
        run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "respond"], agent_id=agent))
        db.add(run)
    db.commit()

    # Atypical: search → analyze → respond
    run = _make_run(agent_id=agent, raw_events=_tool_events(["search", "analyze", "respond"], agent_id=agent))
    db.add(run)
    db.commit()

    result = compute_conformance_score(run, db)
    assert isinstance(result, float)
