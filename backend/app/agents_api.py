from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .db import get_db
from .models import Run

router = APIRouter()


@router.get("/agents/{agent_id}/metrics")
def get_agent_metrics(agent_id: str, limit: int = 100, db: Session = Depends(get_db)):
    """Return time-series of key metrics for the last `limit` runs of this agent."""
    # Check if agent exists by querying for any run with this agent_id
    agent_exists = db.query(Run).filter(Run.agent_id == agent_id).first()
    if agent_exists is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    runs = (
        db.query(Run)
        .filter(Run.agent_id == agent_id, Run.features.isnot(None))
        .order_by(Run.created_at.asc())
        .limit(limit)
        .all()
    )

    def metric(run, key):
        val = (run.features or {}).get(key)
        return round(val, 2) if val is not None else None

    return {
        "agent_id": agent_id,
        "data": [
            {
                "run_id": r.run_id,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "status": r.status,
                "duration_ms": metric(r, "duration_ms"),
                "total_tokens": metric(r, "total_tokens"),
                "total_tool_calls": metric(r, "total_tool_calls"),
                "retry_rate": metric(r, "retry_rate"),
                "tool_error_rate": metric(r, "tool_error_rate"),
                "drift_score": r.drift_score,
                "is_fatigued": (r.fatigue_data or {}).get("is_fatigued", False),
                "anomaly_count": len([
                    p for p in (r.pathologies or [])
                    if p.get("pathology_type") not in ("", None)
                ]),
            }
            for r in runs
        ],
    }


@router.get("/agents/{agent_id}/signal_strength")
def get_signal_strength(agent_id: str, db: Session = Depends(get_db)):
    """Return activation status of each signal layer for this agent."""
    run_count = db.query(Run).filter(Run.agent_id == agent_id).count()

    layers = [
        {"name": "Structural Pathology", "track": 1, "threshold": 0, "active": True,
         "description": "Cycle detection, repetition, novel terminals"},
        {"name": "Absolute Thresholds", "track": 1, "threshold": 0, "active": True,
         "description": "Retry rate, context window, identical tool calls"},
        {"name": "Syndromic Baselines", "track": 2, "threshold": 5, "active": run_count >= 5,
         "description": "Z-score anomaly detection per metric"},
        {"name": "Drift Detection", "track": 2, "threshold": 5, "active": run_count >= 5,
         "description": "Cosine distance from agent behavioral mean"},
        {"name": "Fatigue Tracking", "track": 2, "threshold": 10, "active": run_count >= 10,
         "description": "Linear regression on rolling metric trends"},
        {"name": "Conformance Scoring", "track": 2, "threshold": 15, "active": run_count >= 15,
         "description": "Markov chain process model adherence"},
    ]

    inactive = [l for l in layers if not l["active"] and l["threshold"] > 0]
    next_threshold = inactive[0]["threshold"] if inactive else None

    return {
        "agent_id": agent_id,
        "run_count": run_count,
        "layers": layers,
        "next_activation_at": next_threshold,
        "runs_until_next": max(0, next_threshold - run_count) if next_threshold else 0,
    }
