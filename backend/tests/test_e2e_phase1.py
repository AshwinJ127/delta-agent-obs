"""
Comprehensive end-to-end tests for Phase 1 of the agent observability platform.

Groups:
  1. Ingestion API
  2. Run Assembly
  3. Pathology Detection (all 5 rules)
  4. Runs API
  5. Agents API
"""

import pytest
from datetime import datetime, timezone, timedelta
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


# ---------------------------------------------------------------------------
# Event builder helpers
# ---------------------------------------------------------------------------

def run_start(run_id, agent_id="agent-1", prompt="test", version="1.0"):
    return {
        "run_id": run_id, "agent_id": agent_id, "event_type": "run_start",
        "sequence_num": 0, "timestamp": "2026-01-01T00:00:00+00:00",
        "initial_prompt": prompt, "agent_version": version,
    }


def tool_call(run_id, agent_id, seq, tool_name, success=True, latency_ms=100,
              inputs=None, output=None):
    return {
        "run_id": run_id, "agent_id": agent_id, "event_type": "tool_call",
        "sequence_num": seq, "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00",
        "tool_name": tool_name, "success": success, "latency_ms": latency_ms,
        "inputs": inputs or {}, "output": output or {},
    }


def retry(run_id, agent_id, seq, count=1):
    return {
        "run_id": run_id, "agent_id": agent_id, "event_type": "retry",
        "sequence_num": seq, "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00",
        "retry_count": count,
    }


def llm_call(run_id, agent_id, seq, model="claude-sonnet-4-6",
             prompt_tokens=1000, completion_tokens=200):
    return {
        "run_id": run_id, "agent_id": agent_id, "event_type": "llm_call",
        "sequence_num": seq, "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00",
        "model": model, "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens, "latency_ms": 500, "success": True,
    }


def run_end(run_id, agent_id, seq, status="completed", duration_ms=5000,
            total_tokens=1000, total_tool_calls=1, total_llm_calls=1):
    return {
        "run_id": run_id, "agent_id": agent_id, "event_type": "run_end",
        "sequence_num": seq, "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00",
        "status": status, "duration_ms": duration_ms, "total_tokens": total_tokens,
        "total_tool_calls": total_tool_calls, "total_llm_calls": total_llm_calls,
    }


def _ingest(events: list) -> dict:
    resp = client.post("/ingest/events", json={"events": events})
    assert resp.status_code == 200, resp.text
    return resp.json()


def _assemble() -> int:
    with SessionLocal() as db:
        return poll_and_assemble(db)


def _build_and_assemble(events: list) -> None:
    _ingest(events)
    _assemble()


# ---------------------------------------------------------------------------
# Group 1: Ingestion API
# ---------------------------------------------------------------------------

def test_ingest_returns_accepted_count():
    events = [
        run_start("run-ingest-1"),
        tool_call("run-ingest-1", "agent-1", 1, "search"),
        run_end("run-ingest-1", "agent-1", 2),
    ]
    resp = client.post("/ingest/events", json={"events": events})
    assert resp.status_code == 200
    assert resp.json()["accepted"] == 3


def test_ingest_rejects_empty_events():
    resp = client.post("/ingest/events", json={"events": []})
    assert resp.status_code == 422


def test_ingest_stores_all_fields():
    event = {
        "run_id": "run-fields", "agent_id": "agent-fields",
        "event_type": "tool_call", "sequence_num": 1,
        "timestamp": "2026-01-01T00:00:01+00:00",
        "tool_name": "write_file", "latency_ms": 250, "success": True,
        "inputs": {"path": "/tmp/out.txt"}, "output": {"bytes_written": 42},
    }
    resp = client.post("/ingest/events", json={"events": [event]})
    assert resp.status_code == 200

    with SessionLocal() as db:
        stored = db.query(Event).filter_by(run_id="run-fields").first()

    assert stored is not None
    assert stored.event_type == "tool_call"
    assert stored.agent_id == "agent-fields"
    assert stored.sequence_num == 1
    assert stored.payload["tool_name"] == "write_file"
    assert stored.payload["latency_ms"] == 250
    assert stored.payload["inputs"] == {"path": "/tmp/out.txt"}


# ---------------------------------------------------------------------------
# Group 2: Run Assembly
# ---------------------------------------------------------------------------

def test_assembly_creates_run_from_complete_events():
    events = [
        run_start("run-asm-1"),
        tool_call("run-asm-1", "agent-1", 1, "search"),
        run_end("run-asm-1", "agent-1", 2),
    ]
    _ingest(events)
    n = _assemble()
    assert n == 1

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-asm-1").first()

    assert run is not None
    assert run.run_id == "run-asm-1"
    assert run.agent_id == "agent-1"


def test_assembly_sets_status_and_timestamps():
    events = [
        run_start("run-asm-2"),
        run_end("run-asm-2", "agent-1", 1, duration_ms=3000),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-asm-2").first()

    assert run.status == "completed"
    assert run.started_at is not None
    assert run.ended_at is not None
    assert run.duration_ms == 3000


def test_assembly_handles_errored_run():
    events = [
        run_start("run-asm-err"),
        run_end("run-asm-err", "agent-1", 1, status="errored", duration_ms=1000,
                total_tokens=100, total_tool_calls=0, total_llm_calls=0),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-asm-err").first()

    assert run is not None
    assert run.status == "errored"


def test_assembly_skips_incomplete_runs():
    # Only run_start, no run_end — should not assemble
    events = [run_start("run-asm-incomplete")]
    _ingest(events)
    n = _assemble()
    assert n == 0

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-asm-incomplete").first()
    assert run is None


def test_assembly_stale_run_assembled_without_end():
    events = [run_start("run-asm-stale")]
    _ingest(events)

    # Backdate received_at to simulate stale events (>60s default timeout)
    old_time = datetime.now(timezone.utc) - timedelta(seconds=700)
    with SessionLocal() as db:
        db.query(Event).filter_by(run_id="run-asm-stale").update({"received_at": old_time})
        db.commit()

    n = _assemble()
    assert n == 1

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-asm-stale").first()

    assert run is not None
    assert run.status == "timed_out"


# ---------------------------------------------------------------------------
# Group 3: Pathology Detection
# ---------------------------------------------------------------------------

def test_cycle_detected():
    # A→B→A forms a cycle
    events = [
        run_start("run-cycle"),
        tool_call("run-cycle", "agent-1", 1, "tool_a"),
        tool_call("run-cycle", "agent-1", 2, "tool_b"),
        tool_call("run-cycle", "agent-1", 3, "tool_a"),
        run_end("run-cycle", "agent-1", 4, total_tool_calls=3),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-cycle").first()

    pathology_types = [p["pathology_type"] for p in run.pathologies]
    assert "cycle" in pathology_types


def test_identical_repeat_detected():
    # identical_call_repeat_count increments when a (tool_name, inputs) signature
    # appears >= 3 times. Use 3 identical calls followed by a distinct terminal tool
    # (to avoid also triggering a cycle via a self-loop).
    shared_inputs = {"query": "find me something"}
    events = [
        run_start("run-idrepeat"),
        tool_call("run-idrepeat", "agent-1", 1, "search", inputs=shared_inputs),
        tool_call("run-idrepeat", "agent-1", 2, "search", inputs=shared_inputs),
        tool_call("run-idrepeat", "agent-1", 3, "search", inputs=shared_inputs),
        tool_call("run-idrepeat", "agent-1", 4, "write_output"),
        run_end("run-idrepeat", "agent-1", 5, total_tool_calls=4),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-idrepeat").first()

    pathology_types = [p["pathology_type"] for p in run.pathologies]
    assert "identical_repeat" in pathology_types


def test_high_retry_rate_detected():
    # 4 retries + 5 tool_calls → retry_rate = 4/(5+4) ≈ 0.44 > 0.3
    events = [run_start("run-retry")]
    for i in range(1, 6):
        events.append(tool_call("run-retry", "agent-1", i, "do_thing"))
    for i in range(6, 10):
        events.append(retry("run-retry", "agent-1", i, count=1))
    events.append(run_end("run-retry", "agent-1", 10, total_tool_calls=5))
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-retry").first()

    pathology_types = [p["pathology_type"] for p in run.pathologies]
    assert "high_retry_rate" in pathology_types


def test_context_pressure_detected():
    # claude-sonnet-4-6 limit = 200000; 170000 > 0.8 * 200000 = 160000
    events = [
        run_start("run-ctx"),
        llm_call("run-ctx", "agent-1", 1, prompt_tokens=170000, completion_tokens=200),
        run_end("run-ctx", "agent-1", 2, total_llm_calls=1, total_tool_calls=0,
                total_tokens=170200),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-ctx").first()

    pathology_types = [p["pathology_type"] for p in run.pathologies]
    assert "context_pressure" in pathology_types


def test_no_pathology_clean_run():
    events = [
        run_start("run-clean"),
        llm_call("run-clean", "agent-1", 1, prompt_tokens=500, completion_tokens=100),
        tool_call("run-clean", "agent-1", 2, "search"),
        run_end("run-clean", "agent-1", 3),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-clean").first()

    assert run.pathologies == []


def test_novel_terminal_detected():
    # First run ends with "save" → "save" becomes a known terminal tool
    events1 = [
        run_start("run-novel-1", agent_id="agent-novel"),
        tool_call("run-novel-1", "agent-novel", 1, "search"),
        tool_call("run-novel-1", "agent-novel", 2, "save"),
        run_end("run-novel-1", "agent-novel", 3, total_tool_calls=2),
    ]
    _build_and_assemble(events1)

    # Second run ends with "delete" — novel terminal
    events2 = [
        run_start("run-novel-2", agent_id="agent-novel"),
        tool_call("run-novel-2", "agent-novel", 1, "search"),
        tool_call("run-novel-2", "agent-novel", 2, "delete"),
        run_end("run-novel-2", "agent-novel", 3, total_tool_calls=2),
    ]
    _build_and_assemble(events2)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-novel-2").first()

    pathology_types = [p["pathology_type"] for p in run.pathologies]
    assert "novel_terminal" in pathology_types


# ---------------------------------------------------------------------------
# Group 4: Runs API
# ---------------------------------------------------------------------------

def test_get_run_detail_returns_features_and_pathologies():
    events = [
        run_start("run-detail-1"),
        tool_call("run-detail-1", "agent-1", 1, "search"),
        run_end("run-detail-1", "agent-1", 2),
    ]
    _build_and_assemble(events)

    resp = client.get("/runs/run-detail-1")
    assert resp.status_code == 200
    data = resp.json()
    assert "features" in data
    assert "pathologies" in data
    assert isinstance(data["features"], dict)
    assert isinstance(data["pathologies"], list)


def test_list_runs_paginates():
    agent = "agent-paginate"
    for i in range(5):
        events = [
            run_start(f"run-pg-{i}", agent_id=agent),
            run_end(f"run-pg-{i}", agent, 1, total_tool_calls=0),
        ]
        _build_and_assemble(events)

    resp = client.get(f"/runs?agent_id={agent}&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5
    assert len(data["runs"]) == 2


def test_get_run_returns_404_for_unknown():
    resp = client.get("/runs/nonexistent-run-xyz")
    assert resp.status_code == 404


def test_run_detail_has_raw_events():
    events = [
        run_start("run-rawevts"),
        tool_call("run-rawevts", "agent-1", 1, "lookup"),
        run_end("run-rawevts", "agent-1", 2),
    ]
    _build_and_assemble(events)

    resp = client.get("/runs/run-rawevts")
    assert resp.status_code == 200
    data = resp.json()
    assert "raw_events" in data
    assert isinstance(data["raw_events"], list)
    assert len(data["raw_events"]) == 3


# ---------------------------------------------------------------------------
# Group 5: Agents API
# ---------------------------------------------------------------------------

def test_agents_list_shows_error_rate():
    agent = "agent-errrate"
    events_ok = [
        run_start("run-errrate-ok", agent_id=agent),
        run_end("run-errrate-ok", agent, 1, status="completed", total_tool_calls=0),
    ]
    events_err = [
        run_start("run-errrate-bad", agent_id=agent),
        run_end("run-errrate-bad", agent, 1, status="errored", total_tool_calls=0,
                total_tokens=0, total_llm_calls=0),
    ]
    _build_and_assemble(events_ok)
    _build_and_assemble(events_err)

    resp = client.get("/agents")
    assert resp.status_code == 200
    agents = resp.json()

    agent_data = next((a for a in agents if a["agent_id"] == agent), None)
    assert agent_data is not None
    assert agent_data["error_rate"] == pytest.approx(0.5)


def test_agents_list_has_active_pathologies_flag():
    agent = "agent-pathflag"
    # Build a run with a cycle pathology
    events = [
        run_start("run-pathflag", agent_id=agent),
        tool_call("run-pathflag", agent, 1, "tool_a"),
        tool_call("run-pathflag", agent, 2, "tool_b"),
        tool_call("run-pathflag", agent, 3, "tool_a"),
        run_end("run-pathflag", agent, 4, total_tool_calls=3),
    ]
    _build_and_assemble(events)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="run-pathflag").first()
    assert run.pathologies, "expected pathologies to be detected for this test to be meaningful"

    resp = client.get("/agents")
    assert resp.status_code == 200
    agents = resp.json()

    agent_data = next((a for a in agents if a["agent_id"] == agent), None)
    assert agent_data is not None
    assert agent_data["has_active_pathologies"] is True


def test_agents_list_empty_when_no_runs():
    resp = client.get("/agents")
    assert resp.status_code == 200
    assert resp.json() == []
