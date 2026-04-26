import pytest
from app.db import engine, SessionLocal
from app.models import Run, Event
from app.assembler import poll_and_assemble

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
        conn.execute(Event.__table__.delete())
    yield

def test_assembled_run_has_features_and_pathologies():
    with SessionLocal() as db:
        db.add_all([
            Event(run_id="r-analysis", agent_id="a1", event_type="run_start", sequence_num=0,
                  payload={"run_id": "r-analysis", "agent_id": "a1", "event_type": "run_start",
                           "sequence_num": 0, "agent_version": "1.0",
                           "timestamp": "2026-01-01T00:00:00+00:00", "metadata": {}}),
            Event(run_id="r-analysis", agent_id="a1", event_type="tool_call", sequence_num=1,
                  payload={"run_id": "r-analysis", "agent_id": "a1", "event_type": "tool_call",
                           "sequence_num": 1, "tool_name": "search",
                           "timestamp": "2026-01-01T00:00:01+00:00",
                           "latency_ms": 100, "success": True, "inputs": {"q": "test"}}),
            Event(run_id="r-analysis", agent_id="a1", event_type="run_end", sequence_num=2,
                  payload={"run_id": "r-analysis", "agent_id": "a1", "event_type": "run_end",
                           "sequence_num": 2, "timestamp": "2026-01-01T00:00:02+00:00",
                           "status": "completed", "duration_ms": 2000,
                           "total_tokens": 0, "total_tool_calls": 1, "total_llm_calls": 0}),
        ])
        db.commit()

    with SessionLocal() as db:
        poll_and_assemble(db)

    with SessionLocal() as db:
        run = db.query(Run).filter_by(run_id="r-analysis").first()
    assert run.features is not None
    assert isinstance(run.features, dict)
    assert "has_cycle" in run.features
    assert run.pathologies is not None
    assert isinstance(run.pathologies, list)
