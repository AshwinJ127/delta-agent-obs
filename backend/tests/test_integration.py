import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import engine, SessionLocal
from app.models import Run, Event
from app.assembler import poll_and_assemble

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
        conn.execute(Event.__table__.delete())
    yield

def test_full_pipeline_sdk_to_api():
    api_client = TestClient(app)
    events = [
        {"run_id": "integration-run-1", "agent_id": "integration-agent", "agent_version": "1.0",
         "event_type": "run_start", "sequence_num": 0, "timestamp": "2026-01-01T00:00:00+00:00",
         "initial_prompt": "find the latest AI research", "metadata": {"env": "test"}},
        {"run_id": "integration-run-1", "agent_id": "integration-agent",
         "event_type": "llm_call", "sequence_num": 1, "timestamp": "2026-01-01T00:00:01+00:00",
         "model": "claude-sonnet-4-6", "prompt_tokens": 800, "completion_tokens": 200,
         "latency_ms": 1200, "success": True},
        {"run_id": "integration-run-1", "agent_id": "integration-agent",
         "event_type": "tool_call", "sequence_num": 2, "timestamp": "2026-01-01T00:00:03+00:00",
         "tool_name": "web_search", "latency_ms": 400, "success": True,
         "inputs": {"query": "latest AI research 2026"}, "output": {"results": ["result1"]}},
        {"run_id": "integration-run-1", "agent_id": "integration-agent",
         "event_type": "run_end", "sequence_num": 3, "timestamp": "2026-01-01T00:00:05+00:00",
         "status": "completed", "duration_ms": 5000, "total_tokens": 1000,
         "total_tool_calls": 1, "total_llm_calls": 1},
    ]
    ingest_resp = api_client.post("/ingest/events", json={"events": events})
    assert ingest_resp.status_code == 200
    assert ingest_resp.json()["accepted"] == 4

    with SessionLocal() as db:
        assembled = poll_and_assemble(db)
    assert assembled == 1

    run_resp = api_client.get("/runs/integration-run-1")
    assert run_resp.status_code == 200
    run = run_resp.json()
    assert run["status"] == "completed"
    assert run["total_tokens"] == 1000
    assert run["total_tool_calls"] == 1
    assert len(run["raw_events"]) == 4

    list_resp = api_client.get("/runs?agent_id=integration-agent")
    assert list_resp.json()["total"] == 1
