"""End-to-end test for conformance score wired into assembler and API (4D-T3)."""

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


def _run_events(run_id, agent_id, tools=None, seq_offset=0):
    tools = tools or ["search", "respond"]
    events = [
        {"run_id": run_id, "agent_id": agent_id, "event_type": "run_start",
         "sequence_num": seq_offset, "timestamp": "2026-01-01T00:00:00+00:00",
         "initial_prompt": "test", "agent_version": "1.0"},
    ]
    for i, tool in enumerate(tools):
        events.append({
            "run_id": run_id, "agent_id": agent_id, "event_type": "tool_call",
            "sequence_num": seq_offset + 1 + i, "timestamp": f"2026-01-01T00:00:0{i+1}+00:00",
            "tool_name": tool, "success": True, "latency_ms": 100, "inputs": {}, "output": {},
        })
    events.append({
        "run_id": run_id, "agent_id": agent_id, "event_type": "run_end",
        "sequence_num": seq_offset + 1 + len(tools), "timestamp": "2026-01-01T00:00:10+00:00",
        "status": "completed", "duration_ms": 3000, "total_tokens": 600,
        "total_tool_calls": len(tools), "total_llm_calls": 1,
    })
    return events


def _ingest_and_assemble(events):
    resp = client.post("/ingest/events", json={"events": events})
    assert resp.status_code == 200
    with SessionLocal() as db:
        poll_and_assemble(db)


def test_conformance_in_run_summary():
    """GET /runs response includes conformance_score key for each run."""
    agent = "agent-conformance-e2e"
    _ingest_and_assemble(_run_events("run-conf-e2e-1", agent))

    resp = client.get(f"/runs?agent_id={agent}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["runs"]) == 1
    run = data["runs"][0]
    assert "conformance_score" in run
    # Only 1 run — fewer than 15 required, so conformance_score should be None
    assert run["conformance_score"] is None
