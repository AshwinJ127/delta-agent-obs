"""End-to-end tests for drift score wired into assembler and API (3C-T2)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db import engine, SessionLocal
from app.models import Run, Event, AgentBaseline
from app.assembler import poll_and_assemble

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
        conn.execute(Event.__table__.delete())
        conn.execute(AgentBaseline.__table__.delete())
    yield


def _run_events(run_id, agent_id, seq_offset=0):
    return [
        {"run_id": run_id, "agent_id": agent_id, "event_type": "run_start",
         "sequence_num": seq_offset, "timestamp": "2026-01-01T00:00:00+00:00",
         "initial_prompt": "test", "agent_version": "1.0"},
        {"run_id": run_id, "agent_id": agent_id, "event_type": "llm_call",
         "sequence_num": seq_offset + 1, "timestamp": "2026-01-01T00:00:01+00:00",
         "model": "claude-sonnet-4-6", "prompt_tokens": 500, "completion_tokens": 100,
         "latency_ms": 300, "success": True},
        {"run_id": run_id, "agent_id": agent_id, "event_type": "tool_call",
         "sequence_num": seq_offset + 2, "timestamp": "2026-01-01T00:00:02+00:00",
         "tool_name": "search", "success": True, "latency_ms": 100, "inputs": {}, "output": {}},
        {"run_id": run_id, "agent_id": agent_id, "event_type": "run_end",
         "sequence_num": seq_offset + 3, "timestamp": "2026-01-01T00:00:03+00:00",
         "status": "completed", "duration_ms": 3000, "total_tokens": 600,
         "total_tool_calls": 1, "total_llm_calls": 1},
    ]


def _ingest_and_assemble(events):
    resp = client.post("/ingest/events", json={"events": events})
    assert resp.status_code == 200
    with SessionLocal() as db:
        poll_and_assemble(db)


def test_drift_score_in_run_list():
    """GET /runs response includes drift_score key for each run."""
    agent = "agent-drift-list"
    _ingest_and_assemble(_run_events("run-drift-list-1", agent))

    resp = client.get(f"/runs?agent_id={agent}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["runs"]) == 1
    run = data["runs"][0]
    assert "drift_score" in run
    # Only 1 run, so drift_score should be null (insufficient history)
    assert run["drift_score"] is None


def test_drift_score_in_run_detail():
    """GET /runs/{id} includes drift_score key."""
    agent = "agent-drift-detail"
    _ingest_and_assemble(_run_events("run-drift-detail-1", agent))

    resp = client.get("/runs/run-drift-detail-1")
    assert resp.status_code == 200
    data = resp.json()
    assert "drift_score" in data
    # Only 1 run, so drift_score should be null (insufficient history)
    assert data["drift_score"] is None


def test_drift_score_non_null_with_sufficient_history():
    """drift_score is a float when >= 5 prior runs exist for the agent."""
    agent = "agent-drift-history"
    # Ingest 6 runs so the 6th has 5 prior runs available
    for i in range(1, 7):
        _ingest_and_assemble(_run_events(f"run-drift-hist-{i}", agent))

    resp = client.get(f"/runs?agent_id={agent}")
    assert resp.status_code == 200
    runs = resp.json()["runs"]
    # Most recent run (first in desc order) should have a drift_score
    most_recent = runs[0]
    assert "drift_score" in most_recent
    assert most_recent["drift_score"] is not None
    assert isinstance(most_recent["drift_score"], float)
    assert 0.0 <= most_recent["drift_score"] <= 1.0
