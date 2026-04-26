import uuid
import pytest
from datetime import datetime, timezone
from sqlalchemy import text
from app.models import Run, AgentBaseline
from app.analysis.baseline import update_baseline, score_run, MIN_SAMPLES, WINDOW


@pytest.fixture(autouse=True)
def clean_runs(db):
    db.execute(text("DELETE FROM runs"))
    db.commit()
    yield
    db.execute(text("DELETE FROM runs"))
    db.commit()


def make_run(db, agent_id, duration_ms, total_tokens=1000, total_tool_calls=5, features=None, status="completed"):
    """Create and persist a Run, returning the ORM object."""
    run = Run(
        run_id=str(uuid.uuid4()),
        agent_id=agent_id,
        status=status,
        started_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        duration_ms=duration_ms,
        total_tokens=total_tokens,
        total_tool_calls=total_tool_calls,
        total_llm_calls=1,
        raw_events=[],
        features=features or {},
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def test_update_baseline_computes_stats(db):
    agent_id = "agent-stats"
    count = MIN_SAMPLES + 5
    for i in range(count):
        make_run(db, agent_id, duration_ms=1000 + i * 10)

    update_baseline(agent_id, db)

    rows = db.query(AgentBaseline).filter_by(agent_id=agent_id, metric="duration_ms").all()
    assert len(rows) == 1
    b = rows[0]
    assert b.sample_count == count
    expected_mean = sum(1000 + i * 10 for i in range(count)) / count
    assert abs(b.mean - expected_mean) < 0.01


def test_update_baseline_requires_min_samples(db):
    agent_id = "agent-few"
    for i in range(MIN_SAMPLES - 1):
        make_run(db, agent_id, duration_ms=500)

    update_baseline(agent_id, db)

    rows = db.query(AgentBaseline).filter_by(agent_id=agent_id).all()
    assert rows == []


def test_score_run_returns_empty_without_baseline(db):
    run = make_run(db, "agent-no-baseline", duration_ms=1000)
    scores = score_run(run, db)
    assert scores == {}


def test_score_run_computes_z_scores(db):
    agent_id = "agent-zscore"
    mean = 1000.0
    stddev = 100.0
    db.add(AgentBaseline(agent_id=agent_id, metric="duration_ms", mean=mean, stddev=stddev, sample_count=MIN_SAMPLES))
    db.commit()

    # run that is 2 stddevs above mean
    run = make_run(db, agent_id, duration_ms=int(mean + 2 * stddev))
    scores = score_run(run, db)

    assert "duration_ms" in scores
    assert abs(scores["duration_ms"] - 2.0) < 0.001


def test_score_run_returns_zero_when_stddev_zero(db):
    agent_id = "agent-zero-stddev"
    db.add(AgentBaseline(agent_id=agent_id, metric="duration_ms", mean=500.0, stddev=0.0, sample_count=MIN_SAMPLES))
    db.commit()

    run = make_run(db, agent_id, duration_ms=500)
    scores = score_run(run, db)

    assert "duration_ms" in scores
    assert scores["duration_ms"] == 0.0
