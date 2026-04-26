import uuid
import pytest
from datetime import datetime, timezone
from app.models import Run
from app.analysis.drift import compute_drift_score


def _make_run(agent_id="agent-drift", vector=None):
    return Run(
        run_id=str(uuid.uuid4()),
        agent_id=agent_id,
        status="completed",
        feature_vector=vector,
        created_at=datetime.now(timezone.utc),
    )


def test_drift_none_with_insufficient_history(db):
    # Only 4 historical runs — below the minimum of 5
    for _ in range(4):
        db.add(_make_run(vector=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    db.commit()

    run = _make_run(vector=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    db.add(run)
    db.commit()

    result = compute_drift_score(run, db)
    assert result is None


def test_drift_zero_for_identical_vector(db):
    vec = [1.0, 2.0, 3.0, 0.5, 0.1, 100.0]
    for _ in range(5):
        db.add(_make_run(vector=vec))
    db.commit()

    run = _make_run(vector=vec)
    db.add(run)
    db.commit()

    result = compute_drift_score(run, db)
    assert result is not None
    assert result == pytest.approx(0.0, abs=1e-4)


def test_drift_positive_for_different_vector(db):
    # Historical runs clustered at one pole
    for _ in range(5):
        db.add(_make_run(vector=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    db.commit()

    # Query run points in a very different direction
    run = _make_run(vector=[0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    db.add(run)
    db.commit()

    result = compute_drift_score(run, db)
    assert result is not None
    assert result > 0


def test_drift_none_when_no_feature_vector(db):
    for _ in range(5):
        db.add(_make_run(vector=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    db.commit()

    run = _make_run(vector=None)
    db.add(run)
    db.commit()

    result = compute_drift_score(run, db)
    assert result is None
