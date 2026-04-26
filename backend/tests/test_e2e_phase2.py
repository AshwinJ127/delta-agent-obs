"""
Comprehensive end-to-end tests for Phase 2 of the agent observability platform.

Groups:
  1. Baseline Computation
  2. Z-Score Scoring
  3. Baseline API
  4. Agents API with Baseline
"""

import math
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


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def create_and_assemble_run(run_id, agent_id, duration_ms=5000, total_tokens=1000,
                             total_tool_calls=2, tool_calls_events=None):
    """Submit events for a run and assemble it. Returns assembled Run."""
    events = [
        {"run_id": run_id, "agent_id": agent_id, "event_type": "run_start",
         "sequence_num": 0, "timestamp": "2026-01-01T00:00:00+00:00",
         "initial_prompt": "test", "agent_version": "1.0"},
    ]
    seq = 1
    for tc in (tool_calls_events or []):
        events.append({**tc, "run_id": run_id, "agent_id": agent_id, "sequence_num": seq,
                        "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00"})
        seq += 1
    events.append({
        "run_id": run_id, "agent_id": agent_id, "event_type": "run_end",
        "sequence_num": seq, "timestamp": f"2026-01-01T00:00:{seq:02d}+00:00",
        "status": "completed", "duration_ms": duration_ms, "total_tokens": total_tokens,
        "total_tool_calls": total_tool_calls, "total_llm_calls": 1,
    })
    resp = client.post("/ingest/events", json={"events": events})
    assert resp.status_code == 200
    with SessionLocal() as db:
        poll_and_assemble(db)
    with SessionLocal() as db:
        return db.query(Run).filter(Run.run_id == run_id).first()


# ---------------------------------------------------------------------------
# Group 1: Baseline Computation
# ---------------------------------------------------------------------------

def test_no_baseline_below_min_samples():
    """9 runs → AgentBaseline table must remain empty (MIN_SAMPLES=10)."""
    agent = "agent-bl-below"
    for i in range(9):
        create_and_assemble_run(f"run-bl-below-{i}", agent)

    with SessionLocal() as db:
        count = db.query(AgentBaseline).filter(AgentBaseline.agent_id == agent).count()
    assert count == 0


def test_baseline_created_at_min_samples():
    """10 runs → baseline rows must exist for the agent."""
    agent = "agent-bl-at"
    for i in range(10):
        create_and_assemble_run(f"run-bl-at-{i}", agent)

    with SessionLocal() as db:
        count = db.query(AgentBaseline).filter(AgentBaseline.agent_id == agent).count()
    assert count > 0


def test_baseline_mean_accuracy():
    """10 runs all with duration_ms=5000 → baseline mean for duration_ms ≈ 5000."""
    agent = "agent-bl-mean"
    for i in range(10):
        create_and_assemble_run(f"run-bl-mean-{i}", agent, duration_ms=5000)

    with SessionLocal() as db:
        row = (db.query(AgentBaseline)
               .filter(AgentBaseline.agent_id == agent,
                       AgentBaseline.metric == "duration_ms")
               .first())
    assert row is not None
    assert row.mean == pytest.approx(5000.0)


def test_baseline_window_limits_to_50_runs():
    """60 runs → sample_count in baseline must be ≤ 50 (WINDOW=50)."""
    agent = "agent-bl-window"
    for i in range(60):
        create_and_assemble_run(f"run-bl-window-{i}", agent)

    with SessionLocal() as db:
        rows = db.query(AgentBaseline).filter(AgentBaseline.agent_id == agent).all()
    assert len(rows) > 0
    for row in rows:
        assert row.sample_count <= 50


# ---------------------------------------------------------------------------
# Group 2: Z-Score Scoring
# ---------------------------------------------------------------------------

def test_no_scores_before_baseline():
    """First 9 runs (below MIN_SAMPLES) → baseline_scores == {} on each assembled run."""
    agent = "agent-score-none"
    for i in range(9):
        run = create_and_assemble_run(f"run-score-none-{i}", agent)
        assert run.baseline_scores == {} or run.baseline_scores is None


def test_scores_appear_after_baseline():
    """After 10 baseline runs, the 11th run should have non-empty baseline_scores."""
    agent = "agent-score-appear"
    for i in range(10):
        create_and_assemble_run(f"run-score-appear-{i}", agent)

    # 11th run
    run11 = create_and_assemble_run("run-score-appear-10", agent)
    assert run11.baseline_scores is not None
    assert isinstance(run11.baseline_scores, dict)
    assert len(run11.baseline_scores) > 0


def test_z_score_accuracy():
    """Build a baseline from 10 varied runs, then send a far-outlier and verify |z| > 1.0."""
    agent = "agent-zscore-acc"
    # durations cycling 4000–6000 so stddev is non-zero
    durations = [4000, 4500, 5000, 5500, 6000, 4200, 4800, 5200, 5800, 4600]
    for i, d in enumerate(durations):
        create_and_assemble_run(f"run-zscore-acc-{i}", agent, duration_ms=d)

    mean = sum(durations) / len(durations)
    variance = sum((d - mean) ** 2 for d in durations) / len(durations)
    stddev = math.sqrt(variance)

    # Use a value far from the mean; expected |z| should be >> 1
    outlier_duration = int(mean + 5 * stddev)
    run_out = create_and_assemble_run("run-zscore-acc-outlier", agent,
                                      duration_ms=outlier_duration)

    assert run_out.baseline_scores is not None
    assert "duration_ms" in run_out.baseline_scores
    assert abs(run_out.baseline_scores["duration_ms"]) > 1.0


def test_zero_z_when_stddev_zero():
    """10 identical runs → stddev=0 → 11th run with same value gets z=0.0."""
    agent = "agent-zscore-zero"
    for i in range(10):
        create_and_assemble_run(f"run-zscore-zero-{i}", agent, duration_ms=5000)

    run11 = create_and_assemble_run("run-zscore-zero-10", agent, duration_ms=5000)
    assert run11.baseline_scores is not None
    assert "duration_ms" in run11.baseline_scores
    assert run11.baseline_scores["duration_ms"] == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Group 3: Baseline API
# ---------------------------------------------------------------------------

def test_get_agent_baseline_empty_before_runs():
    """GET /agents/{id}/baseline for an unknown agent → metrics={}."""
    resp = client.get("/agents/no-such-agent-xyz/baseline")
    assert resp.status_code == 200
    data = resp.json()
    assert data["agent_id"] == "no-such-agent-xyz"
    assert data["metrics"] == {}


def test_get_agent_baseline_after_runs():
    """After 10 runs, /agents/{id}/baseline returns non-empty metrics with expected keys."""
    agent = "agent-bl-api"
    for i in range(10):
        create_and_assemble_run(f"run-bl-api-{i}", agent)

    resp = client.get(f"/agents/{agent}/baseline")
    assert resp.status_code == 200
    data = resp.json()
    assert data["agent_id"] == agent
    assert len(data["metrics"]) > 0

    # Each metric entry must have mean, stddev, sample_count
    for metric_name, metric_data in data["metrics"].items():
        assert "mean" in metric_data
        assert "stddev" in metric_data
        assert "sample_count" in metric_data
        assert metric_data["sample_count"] >= 10


def test_run_detail_has_baseline_scores_key():
    """GET /runs/{id} always contains a baseline_scores key, even if it's {}."""
    agent = "agent-bl-key"
    # Single run — no baseline exists yet
    create_and_assemble_run("run-bl-key-0", agent)

    resp = client.get("/runs/run-bl-key-0")
    assert resp.status_code == 200
    data = resp.json()
    assert "baseline_scores" in data
    assert isinstance(data["baseline_scores"], dict)


def test_baseline_scores_populated_after_sufficient_runs():
    """11th run after 10 → /runs/{id} baseline_scores is non-empty."""
    agent = "agent-bl-populated"
    for i in range(10):
        create_and_assemble_run(f"run-bl-populated-{i}", agent)

    create_and_assemble_run("run-bl-populated-10", agent)

    resp = client.get("/runs/run-bl-populated-10")
    assert resp.status_code == 200
    data = resp.json()
    assert "baseline_scores" in data
    assert isinstance(data["baseline_scores"], dict)
    assert len(data["baseline_scores"]) > 0


# ---------------------------------------------------------------------------
# Group 4: Agents API with Baseline
# ---------------------------------------------------------------------------

def test_agents_baseline_anomaly_count_zero_no_baseline():
    """Runs without sufficient baseline → baseline_anomaly_count=0 in /agents."""
    agent = "agent-anomaly-zero"
    for i in range(5):
        create_and_assemble_run(f"run-anomaly-zero-{i}", agent)

    resp = client.get("/agents")
    assert resp.status_code == 200
    agents = resp.json()
    agent_data = next((a for a in agents if a["agent_id"] == agent), None)
    assert agent_data is not None
    assert agent_data["baseline_anomaly_count"] == 0


def test_agents_baseline_anomaly_count_reflects_anomalous_run():
    """10 varied-duration runs build baseline; run with extreme duration → anomaly_count > 0."""
    agent = "agent-anomaly-flag"
    # Use varied durations so stddev > 0; mean ≈ 5000, stddev ≈ 600
    durations = [4000, 4500, 5000, 5500, 6000, 4200, 4800, 5200, 5800, 4600]
    for i, d in enumerate(durations):
        create_and_assemble_run(f"run-anomaly-flag-{i}", agent, duration_ms=d)

    # Send a run at 50,000 ms — many stddevs above the mean
    create_and_assemble_run("run-anomaly-flag-extreme", agent, duration_ms=50000)

    resp = client.get("/agents")
    assert resp.status_code == 200
    agents = resp.json()
    agent_data = next((a for a in agents if a["agent_id"] == agent), None)
    assert agent_data is not None
    assert agent_data["baseline_anomaly_count"] > 0
