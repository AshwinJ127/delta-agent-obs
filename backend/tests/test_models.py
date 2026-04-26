from sqlalchemy import inspect
from app.db import engine
from app.models import Base, Event, Run

def test_tables_exist_after_migration():
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "events" in tables
    assert "runs" in tables

def test_events_table_has_required_columns():
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("events")}
    assert {"id", "run_id", "agent_id", "event_type", "sequence_num",
            "payload", "received_at", "processed"}.issubset(cols)

def test_runs_table_has_required_columns():
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("runs")}
    assert {"id", "run_id", "agent_id", "agent_version", "status",
            "started_at", "ended_at", "duration_ms", "total_tokens",
            "total_tool_calls", "total_llm_calls", "metadata",
            "raw_events", "created_at"}.issubset(cols)

def test_runs_table_has_feature_vector_column():
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("runs")}
    assert "feature_vector" in cols
