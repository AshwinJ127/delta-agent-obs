from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

FATIGUE_METRICS = ["duration_ms", "total_tokens", "total_tool_calls", "retry_rate", "tool_error_rate"]
FATIGUE_WINDOW_DAYS = 14
MIN_RUNS = 10
GRADIENT_THRESHOLD = 0.02  # >2% relative increase per run = degrading


def compute_fatigue(run, db: Session) -> dict | None:
    """Compute linear regression gradient per metric over last 14 days. Returns None if insufficient history."""
    if not run.features:
        return None

    cutoff = datetime.now(timezone.utc) - timedelta(days=FATIGUE_WINDOW_DAYS)
    Run = run.__class__
    recent = (
        db.query(Run)
        .filter(
            Run.agent_id == run.agent_id,
            Run.run_id != run.run_id,
            Run.created_at >= cutoff,
            Run.features.isnot(None),
        )
        .order_by(Run.created_at.asc())
        .all()
    )

    if len(recent) < MIN_RUNS:
        return None

    gradients = {}
    fatigued = []
    for metric in FATIGUE_METRICS:
        values = [r.features.get(metric) for r in recent if r.features.get(metric) is not None]
        if len(values) < MIN_RUNS:
            continue
        n = len(values)
        x_mean = (n - 1) / 2.0
        y_mean = sum(values) / n
        ss_xx = sum((i - x_mean) ** 2 for i in range(n))
        ss_xy = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        slope = ss_xy / ss_xx if ss_xx != 0 else 0.0
        rel_gradient = slope / y_mean if y_mean != 0 else 0.0
        gradients[metric] = round(rel_gradient, 6)
        if rel_gradient > GRADIENT_THRESHOLD:
            fatigued.append(metric)

    return {
        "gradients": gradients,
        "fatigued_metrics": fatigued,
        "is_fatigued": len(fatigued) >= 2,
        "run_count": len(recent),
    }
