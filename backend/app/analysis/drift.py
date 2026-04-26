from sqlalchemy.orm import Session
from ..models import Run
from .vectors import cosine_similarity, VECTOR_METRICS

DRIFT_WINDOW = 50

def compute_drift_score(run: Run, db: Session) -> float | None:
    """Cosine distance from agent mean vector. Returns None if insufficient history."""
    if not run.feature_vector or not any(v != 0.0 for v in run.feature_vector):
        return None

    recent = (
        db.query(Run)
        .filter(
            Run.agent_id == run.agent_id,
            Run.run_id != run.run_id,
            Run.feature_vector.isnot(None),
        )
        .order_by(Run.created_at.desc())
        .limit(DRIFT_WINDOW)
        .all()
    )
    # Only use runs that have real (non-zero) feature vectors — zero vectors
    # appear on runs assembled before baselines were established and would
    # corrupt the mean, producing spurious drift=1.0 readings.
    recent = [r for r in recent if any(v != 0.0 for v in r.feature_vector)]

    if len(recent) < 5:
        return None

    n = len(recent)
    mean_vec = [
        sum(r.feature_vector[i] for r in recent) / n
        for i in range(len(VECTOR_METRICS))
    ]
    sim = cosine_similarity(run.feature_vector, mean_vec)
    return round(1.0 - sim, 4)
