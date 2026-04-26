from datetime import datetime, timezone, timedelta
import pytest
from app.db import engine, SessionLocal
from app.models import Event, Run
from app.assembler import poll_and_assemble

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
        conn.execute(Event.__table__.delete())
    yield

def _insert_events(events: list) -> None:
    with SessionLocal() as db:
        rows = [Event(run_id=e["run_id"], agent_id=e.get("agent_id", "test-agent"),
                      event_type=e["event_type"], sequence_num=e["sequence_num"], payload=e)
                for e in events]
        db.add_all(rows)
        db.commit()

def test_assembler_builds_run_from_complete_events():
    _insert_events([
        {"run_id": "r1", "event_type": "run_start", "sequence_num": 0,
         "agent_id": "a1", "agent_version": "1.0", "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"run_id": "r1", "event_type": "tool_call", "sequence_num": 1,
         "agent_id": "a1", "tool_name": "search", "timestamp": "2026-01-01T00:00:01+00:00",
         "latency_ms": 100, "success": True},
        {"run_id": "r1", "event_type": "run_end", "sequence_num": 2,
         "agent_id": "a1", "timestamp": "2026-01-01T00:00:02+00:00",
         "status": "completed", "duration_ms": 2000,
         "total_tokens": 300, "total_tool_calls": 1, "total_llm_calls": 0},
    ])
    with SessionLocal() as db:
        assembled = poll_and_assemble(db)
    assert assembled == 1
    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="r1").first()
    assert run is not None
    assert run.status == "completed"
    assert run.total_tool_calls == 1
    assert run.total_tokens == 300
    assert len(run.raw_events) == 3

def test_assembler_marks_events_as_processed():
    _insert_events([
        {"run_id": "r2", "event_type": "run_start", "sequence_num": 0,
         "agent_id": "a1", "agent_version": "1.0", "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"run_id": "r2", "event_type": "run_end", "sequence_num": 1,
         "agent_id": "a1", "timestamp": "2026-01-01T00:00:05+00:00",
         "status": "completed", "duration_ms": 5000,
         "total_tokens": 100, "total_tool_calls": 0, "total_llm_calls": 1},
    ])
    with SessionLocal() as db:
        poll_and_assemble(db)
    with SessionLocal() as db:
        unprocessed = db.query(Event).filter_by(run_id="r2", processed=False).count()
    assert unprocessed == 0

def test_assembler_does_not_assemble_incomplete_run():
    _insert_events([
        {"run_id": "r3", "event_type": "run_start", "sequence_num": 0,
         "agent_id": "a1", "agent_version": "1.0", "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"run_id": "r3", "event_type": "tool_call", "sequence_num": 1,
         "agent_id": "a1", "tool_name": "search",
         "timestamp": datetime.now(timezone.utc).isoformat(),
         "latency_ms": 100, "success": True},
    ])
    with SessionLocal() as db:
        assembled = poll_and_assemble(db)
    assert assembled == 0

def test_assembler_marks_stale_run_as_timed_out():
    old_time = (datetime.now(timezone.utc) - timedelta(seconds=700)).isoformat()
    _insert_events([
        {"run_id": "r4", "event_type": "run_start", "sequence_num": 0,
         "agent_id": "a1", "agent_version": "1.0", "timestamp": old_time, "metadata": {}},
    ])
    with SessionLocal() as db:
        db.query(Event).filter_by(run_id="r4").update(
            {"received_at": datetime.now(timezone.utc) - timedelta(seconds=700)})
        db.commit()
    with SessionLocal() as db:
        assembled = poll_and_assemble(db)
    assert assembled == 1
    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="r4").first()
    assert run.status == "timed_out"
