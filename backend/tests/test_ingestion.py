import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import engine, SessionLocal
from app.models import Event

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Event.__table__.delete())
    yield

def test_ingest_single_event_returns_accepted_count():
    client = TestClient(app)
    payload = {"events": [{"run_id": "run-abc", "agent_id": "my-agent",
        "event_type": "run_start", "sequence_num": 0,
        "timestamp": "2026-01-01T00:00:00+00:00",
        "initial_prompt": "do something", "metadata": {}}]}
    response = client.post("/ingest/events", json=payload)
    assert response.status_code == 200
    assert response.json()["accepted"] == 1

def test_ingest_stores_events_in_database():
    client = TestClient(app)
    payload = {"events": [{"run_id": "run-xyz", "agent_id": "my-agent",
        "event_type": "tool_call", "sequence_num": 1,
        "timestamp": "2026-01-01T00:00:01+00:00",
        "tool_name": "search", "latency_ms": 100, "success": True}]}
    client.post("/ingest/events", json=payload)
    with SessionLocal() as db:
        events = db.query(Event).filter_by(run_id="run-xyz").all()
    assert len(events) == 1
    assert events[0].event_type == "tool_call"
    assert events[0].payload["tool_name"] == "search"

def test_ingest_batch_of_events():
    client = TestClient(app)
    events = [{"run_id": "run-batch", "agent_id": "a", "event_type": "run_start",
               "sequence_num": i, "timestamp": "2026-01-01T00:00:00+00:00"}
              for i in range(5)]
    response = client.post("/ingest/events", json={"events": events})
    assert response.json()["accepted"] == 5

def test_ingest_rejects_empty_payload():
    client = TestClient(app)
    response = client.post("/ingest/events", json={"events": []})
    assert response.status_code == 422
