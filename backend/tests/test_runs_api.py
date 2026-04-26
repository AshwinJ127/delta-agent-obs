import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import engine, SessionLocal
from app.models import Run, Event, AgentBaseline
from datetime import datetime, timezone

@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        conn.execute(Run.__table__.delete())
        conn.execute(Event.__table__.delete())
        conn.execute(AgentBaseline.__table__.delete())
    yield

def _seed_run(run_id: str, agent_id: str, status: str = "completed") -> None:
    with SessionLocal() as db:
        db.add(Run(run_id=run_id, agent_id=agent_id, agent_version="1.0", status=status,
                   started_at=datetime.now(timezone.utc), total_tokens=500,
                   total_tool_calls=2, total_llm_calls=1, run_metadata={}, raw_events=[]))
        db.commit()

def test_list_runs_returns_all_runs_for_agent():
    _seed_run("r1", "agent-a")
    _seed_run("r2", "agent-a")
    _seed_run("r3", "agent-b")
    client = TestClient(app)
    response = client.get("/runs?agent_id=agent-a")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["runs"]) == 2
    assert all(r["agent_id"] == "agent-a" for r in data["runs"])

def test_list_runs_supports_pagination():
    for i in range(10):
        _seed_run(f"r{i}", "agent-a")
    client = TestClient(app)
    r1 = client.get("/runs?agent_id=agent-a&limit=3&offset=0").json()["runs"]
    r2 = client.get("/runs?agent_id=agent-a&limit=3&offset=3").json()["runs"]
    assert len(r1) == 3
    assert {x["run_id"] for x in r1}.isdisjoint({x["run_id"] for x in r2})

def test_get_run_returns_full_record():
    _seed_run("r-detail", "agent-a")
    client = TestClient(app)
    response = client.get("/runs/r-detail")
    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == "r-detail"
    assert data["total_tokens"] == 500

def test_get_run_returns_404_for_unknown_run():
    client = TestClient(app)
    response = client.get("/runs/nonexistent-run-id")
    assert response.status_code == 404

def test_get_run_detail_includes_baseline_scores():
    _seed_run("r-baseline", "agent-a")
    client = TestClient(app)
    response = client.get("/runs/r-baseline")
    assert response.status_code == 200
    data = response.json()
    assert "baseline_scores" in data
    assert data["baseline_scores"] == {}

def test_get_agent_baseline_returns_metrics():
    with SessionLocal() as db:
        db.add(AgentBaseline(agent_id="agent-a", metric="total_tokens",
                             mean=500.0, stddev=50.0, sample_count=10))
        db.commit()
    client = TestClient(app)
    response = client.get("/agents/agent-a/baseline")
    assert response.status_code == 200
    data = response.json()
    assert data["agent_id"] == "agent-a"
    assert "metrics" in data
    assert "total_tokens" in data["metrics"]
    m = data["metrics"]["total_tokens"]
    assert m["mean"] == 500.0
    assert m["stddev"] == 50.0
    assert m["sample_count"] == 10

def test_list_agents_includes_baseline_anomaly_count():
    _seed_run("r-agents", "agent-a")
    client = TestClient(app)
    response = client.get("/agents")
    assert response.status_code == 200
    agents = response.json()
    assert len(agents) == 1
    assert "baseline_anomaly_count" in agents[0]
    assert agents[0]["baseline_anomaly_count"] == 0


def test_similar_runs_404_for_unknown():
    client = TestClient(app)
    response = client.get("/runs/nonexistent/similar")
    assert response.status_code == 404


def test_similar_runs_empty_when_no_vector():
    with SessionLocal() as db:
        db.add(Run(run_id="r-novector", agent_id="agent-a", agent_version="1.0",
                   status="completed", started_at=datetime.now(timezone.utc),
                   total_tokens=100, total_tool_calls=1, total_llm_calls=1,
                   run_metadata={}, raw_events=[], feature_vector=None))
        db.commit()
    client = TestClient(app)
    response = client.get("/runs/r-novector/similar")
    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == "r-novector"
    assert data["similar"] == []


def test_similar_runs_ranks_by_similarity():
    with SessionLocal() as db:
        for run_id, vec in [
            ("r-a", [2.0, 0, 0, 0, 0, 0]),
            ("r-b", [1.8, 0, 0, 0, 0, 0]),
            ("r-c", [0.1, 1.0, 0, 0, 0, 0]),
        ]:
            db.add(Run(run_id=run_id, agent_id="agent-sim", agent_version="1.0",
                       status="completed", started_at=datetime.now(timezone.utc),
                       total_tokens=100, total_tool_calls=1, total_llm_calls=1,
                       run_metadata={}, raw_events=[], feature_vector=vec))
        db.commit()
    client = TestClient(app)
    response = client.get("/runs/r-a/similar")
    assert response.status_code == 200
    data = response.json()
    similar = data["similar"]
    assert len(similar) == 2
    ids = [r["run_id"] for r in similar]
    assert ids.index("r-b") < ids.index("r-c")
    for r in similar:
        assert 0 < r["similarity"] <= 1
