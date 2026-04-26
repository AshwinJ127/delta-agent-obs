import uuid
from datetime import datetime, timedelta, timezone

from app.models import Run
from app.analysis.fatigue import compute_fatigue


def _make_run(agent_id="agent-fatigue", features=None, created_at=None):
    return Run(
        run_id=str(uuid.uuid4()),
        agent_id=agent_id,
        status="completed",
        features=features,
        created_at=created_at or datetime.now(timezone.utc),
    )


def test_fatigue_none_with_insufficient_history(db):
    # Only 5 historical runs — below the minimum of 10
    agent_id = f"agent-fatigue-insuf-{uuid.uuid4()}"
    for i in range(5):
        ts = datetime.now(timezone.utc) - timedelta(days=i)
        db.add(_make_run(agent_id=agent_id, features={"duration_ms": 1000, "total_tokens": 500}, created_at=ts))
    db.commit()

    run = _make_run(agent_id=agent_id, features={"duration_ms": 1000, "total_tokens": 500})
    db.add(run)
    db.commit()

    result = compute_fatigue(run, db)
    assert result is None


def test_fatigue_none_when_no_features(db):
    agent_id = f"agent-fatigue-nofeat-{uuid.uuid4()}"
    for i in range(10):
        ts = datetime.now(timezone.utc) - timedelta(days=i)
        db.add(_make_run(agent_id=agent_id, features={"duration_ms": 1000, "total_tokens": 500}, created_at=ts))
    db.commit()

    run = _make_run(agent_id=agent_id, features=None)
    db.add(run)
    db.commit()

    result = compute_fatigue(run, db)
    assert result is None


def test_fatigue_detects_rising_trend(db):
    # 12 runs over the last 13 days with steadily rising duration_ms and total_tokens
    agent_id = f"agent-fatigue-rising-{uuid.uuid4()}"
    n = 12
    for i in range(n):
        ts = datetime.now(timezone.utc) - timedelta(days=13 - i)
        features = {
            "duration_ms": 1000 + i * 167,   # 1000 → ~2837, clear upward slope
            "total_tokens": 500 + i * 83,     # 500 → ~1413, clear upward slope
        }
        db.add(_make_run(agent_id=agent_id, features=features, created_at=ts))
    db.commit()

    run = _make_run(agent_id=agent_id, features={"duration_ms": 3000, "total_tokens": 1500})
    db.add(run)
    db.commit()

    result = compute_fatigue(run, db)
    assert result is not None
    assert result["is_fatigued"] is True


def test_fatigue_not_triggered_flat_metrics(db):
    # 12 runs all with identical feature values — slope = 0
    agent_id = f"agent-fatigue-flat-{uuid.uuid4()}"
    for i in range(12):
        ts = datetime.now(timezone.utc) - timedelta(days=13 - i)
        db.add(_make_run(agent_id=agent_id, features={"duration_ms": 1000, "total_tokens": 500}, created_at=ts))
    db.commit()

    run = _make_run(agent_id=agent_id, features={"duration_ms": 1000, "total_tokens": 500})
    db.add(run)
    db.commit()

    result = compute_fatigue(run, db)
    assert result is not None
    assert result["is_fatigued"] is False
