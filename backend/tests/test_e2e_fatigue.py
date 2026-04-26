"""End-to-end tests for fatigue wired into assembler and API (4A-T3)."""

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


def test_fatigue_in_run_summary():
    """GET /runs response includes is_fatigued key for each run."""
    agent = "agent-fatigue-list"
    _ingest_and_assemble(_run_events("run-fatigue-list-1", agent))

    resp = client.get(f"/runs?agent_id={agent}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["runs"]) == 1
    run = data["runs"][0]
    assert "is_fatigued" in run
    # Only 1 run — fewer than 10 required, so not fatigued
    assert run["is_fatigued"] is False


def test_fatigue_in_run_detail():
    """GET /runs/{id} includes fatigue_data key."""
    agent = "agent-fatigue-detail"
    _ingest_and_assemble(_run_events("run-fatigue-detail-1", agent))

    resp = client.get("/runs/run-fatigue-detail-1")
    assert resp.status_code == 200
    data = resp.json()
    assert "fatigue_data" in data
    # Only 1 run — fatigue_data should be None (insufficient history)
    assert data["fatigue_data"] is None


def test_severity_in_run_summary():
    """GET /runs includes severity_score and severity_tier keys."""
    agent = "agent-severity-summary"
    _ingest_and_assemble(_run_events("run-severity-summary-1", agent))

    resp = client.get(f"/runs?agent_id={agent}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["runs"]) == 1
    run = data["runs"][0]
    assert "severity_score" in run
    assert "severity_tier" in run
    assert run["severity_tier"] in ("normal", "watch", "warning", "alert", "critical")
