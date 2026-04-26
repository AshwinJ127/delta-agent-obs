import math
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from ..models import Run, AgentBaseline

BASELINE_METRICS = [
    "duration_ms", "total_tokens", "total_tool_calls",
    "retry_rate", "tool_error_rate", "tool_latency_mean_ms",
]
WINDOW = 50
MIN_SAMPLES = 10

def _get_metric_value(run: Run, metric: str) -> float | None:
    """Extract metric value from run — some come from run fields, others from features."""
    if metric == "duration_ms":
        return float(run.duration_ms) if run.duration_ms is not None else None
    if metric == "total_tokens":
        return float(run.total_tokens) if run.total_tokens is not None else None
    if metric == "total_tool_calls":
        return float(run.total_tool_calls) if run.total_tool_calls is not None else None
    # rest come from run.features dict
    if run.features and metric in run.features:
        v = run.features[metric]
        return float(v) if v is not None else None
    return None


def update_baseline(agent_id: str, db: Session) -> None:
    """Recompute and upsert baseline for agent from last WINDOW completed runs."""
    runs = (
        db.query(Run)
        .filter(Run.agent_id == agent_id, Run.status == "completed")
        .order_by(Run.created_at.desc())
        .limit(WINDOW)
        .all()
    )
    if len(runs) < MIN_SAMPLES:
        return

    for metric in BASELINE_METRICS:
        values = [v for r in runs if (v := _get_metric_value(r, metric)) is not None]
        if len(values) < MIN_SAMPLES:
            continue
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        stddev = math.sqrt(variance)

        stmt = pg_insert(AgentBaseline).values(
            agent_id=agent_id, metric=metric,
            mean=mean, stddev=stddev, sample_count=len(values),
        ).on_conflict_do_update(
            constraint="uq_agent_baseline",
            set_={"mean": mean, "stddev": stddev, "sample_count": len(values)},
        )
        db.execute(stmt)
    db.commit()


def score_run(run: Run, db: Session) -> dict[str, float]:
    """Return {metric: z_score} for each metric. Returns {} if baseline insufficient."""
    baselines = (
        db.query(AgentBaseline)
        .filter(AgentBaseline.agent_id == run.agent_id)
        .all()
    )
    if not baselines:
        return {}

    # check minimum sample count
    if all(b.sample_count < MIN_SAMPLES for b in baselines):
        return {}

    scores: dict[str, float] = {}
    baseline_map = {b.metric: b for b in baselines}

    for metric in BASELINE_METRICS:
        if metric not in baseline_map:
            continue
        b = baseline_map[metric]
        if b.sample_count < MIN_SAMPLES:
            continue
        value = _get_metric_value(run, metric)
        if value is None:
            continue
        if b.stddev == 0.0:
            scores[metric] = 0.0
        else:
            scores[metric] = (value - b.mean) / b.stddev
    return scores
