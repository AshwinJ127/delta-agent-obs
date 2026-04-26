import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import engine, SessionLocal
from app.models import Run
from datetime import datetime, timezone

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
    yield

def _seed_run(run_id: str, agent_id: str, status: str = "completed", features: dict = None) -> None:
    with SessionLocal() as db:
        if features is None:
            features = {}
        db.add(Run(
            run_id=run_id,
            agent_id=agent_id,
            agent_version="1.0",
            status=status,
            started_at=datetime.now(timezone.utc),
            total_tokens=500,
            total_tool_calls=2,
            total_llm_calls=1,
            run_metadata={},
            raw_events=[],
            features=features
        ))
        db.commit()

def test_metrics_returns_404_for_unknown_agent():
    client = TestClient(app)
    response = client.get("/agents/nonexistent/metrics")
    assert response.status_code == 404
    assert response.json()["detail"] == "Agent not found"

def test_metrics_returns_time_series_data():
    # Create an agent with 3 runs
    _seed_run("r1", "agent-a", features={
        "duration_ms": 100.5,
        "total_tokens": 500.0,
        "total_tool_calls": 2.0,
        "retry_rate": 0.1,
        "tool_error_rate": 0.05,
    })
    _seed_run("r2", "agent-a", features={
        "duration_ms": 150.75,
        "total_tokens": 600.0,
        "total_tool_calls": 3.0,
        "retry_rate": 0.15,
        "tool_error_rate": 0.08,
    })
    _seed_run("r3", "agent-a", features={
        "duration_ms": 120.25,
        "total_tokens": 550.0,
        "total_tool_calls": 2.5,
        "retry_rate": 0.12,
        "tool_error_rate": 0.06,
    })

    client = TestClient(app)
    response = client.get("/agents/agent-a/metrics")
    assert response.status_code == 200
    data = response.json()

    assert data["agent_id"] == "agent-a"
    assert "data" in data
    assert len(data["data"]) == 3

    # Check first item has all expected keys
    item = data["data"][0]
    assert "run_id" in item
    assert "created_at" in item
    assert "status" in item
    assert "duration_ms" in item
    assert "total_tokens" in item
    assert "total_tool_calls" in item
    assert "retry_rate" in item
    assert "tool_error_rate" in item
    assert "drift_score" in item
    assert "is_fatigued" in item
    assert "anomaly_count" in item

    # Verify values are rounded and as expected
    assert item["run_id"] == "r1"
    assert item["status"] == "completed"
    assert item["duration_ms"] == 100.5
    assert item["total_tokens"] == 500.0
    assert item["retry_rate"] == 0.1
    assert item["is_fatigued"] == False
    assert item["anomaly_count"] == 0


def test_signal_strength_track1_always_active():
    # Agent with 0 runs — only Track 1 layers (threshold=0) should be active
    client = TestClient(app)
    response = client.get("/agents/agent-zero/signal_strength")
    assert response.status_code == 200
    data = response.json()

    assert data["agent_id"] == "agent-zero"
    assert data["run_count"] == 0

    track1_layers = [l for l in data["layers"] if l["threshold"] == 0]
    track2_layers = [l for l in data["layers"] if l["threshold"] > 0]

    assert all(l["active"] for l in track1_layers)
    assert not any(l["active"] for l in track2_layers)

    # next activation should be at 5 runs
    assert data["next_activation_at"] == 5
    assert data["runs_until_next"] == 5


def test_signal_strength_activates_with_run_count():
    # Create agent with 10 runs
    for i in range(10):
        _seed_run(f"run-{i}", "agent-ten")

    client = TestClient(app)
    response = client.get("/agents/agent-ten/signal_strength")
    assert response.status_code == 200
    data = response.json()

    assert data["run_count"] == 10

    layers_by_name = {l["name"]: l for l in data["layers"]}

    # Track 1 always active
    assert layers_by_name["Structural Pathology"]["active"] is True
    assert layers_by_name["Absolute Thresholds"]["active"] is True

    # threshold=5 layers active at 10 runs
    assert layers_by_name["Syndromic Baselines"]["active"] is True
    assert layers_by_name["Drift Detection"]["active"] is True

    # threshold=10 layer active at exactly 10 runs
    assert layers_by_name["Fatigue Tracking"]["active"] is True

    # threshold=15 layer not yet active
    assert layers_by_name["Conformance Scoring"]["active"] is False

    assert data["next_activation_at"] == 15
    assert data["runs_until_next"] == 5
