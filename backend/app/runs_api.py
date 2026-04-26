from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from .db import get_db
from .models import Run, AgentBaseline
from .analysis.vectors import cosine_similarity

router = APIRouter()

@router.get("/runs")
def list_runs(agent_id: str, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    query = db.query(Run).filter(Run.agent_id == agent_id)
    total = query.count()
    runs = query.order_by(Run.created_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "runs": [_run_summary(r) for r in runs]}

@router.get("/runs/{run_id}")
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(Run).filter(Run.run_id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return _run_detail(run)

def _run_summary(run: Run) -> dict:
    return {"run_id": run.run_id, "agent_id": run.agent_id, "agent_version": run.agent_version,
            "status": run.status,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "ended_at": run.ended_at.isoformat() if run.ended_at else None,
            "duration_ms": run.duration_ms, "total_tokens": run.total_tokens,
            "total_tool_calls": run.total_tool_calls, "total_llm_calls": run.total_llm_calls,
            "drift_score": run.drift_score,
            "is_fatigued": (run.fatigue_data or {}).get("is_fatigued", False),
            "conformance_score": run.conformance_score,
            "severity_score": run.severity_score,
            "severity_tier": run.severity_tier or "normal"}

def _run_detail(run: Run) -> dict:
    return {**_run_summary(run), "metadata": run.run_metadata,
            "raw_events": run.raw_events,
            "features": run.features, "pathologies": run.pathologies,
            "baseline_scores": run.baseline_scores or {},
            "fatigue_data": run.fatigue_data}


@router.get("/runs/{run_id}/similar")
def get_similar_runs(run_id: str, limit: int = 5, db: Session = Depends(get_db)):
    run = db.query(Run).filter(Run.run_id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if not run.feature_vector:
        return {"run_id": run_id, "similar": []}

    candidates = (
        db.query(Run)
        .filter(
            Run.agent_id == run.agent_id,
            Run.run_id != run_id,
            Run.feature_vector.isnot(None),
        )
        .all()
    )
    scored = sorted(
        [(cosine_similarity(run.feature_vector, c.feature_vector), c) for c in candidates],
        key=lambda x: x[0], reverse=True,
    )
    return {
        "run_id": run_id,
        "similar": [
            {
                "run_id": c.run_id,
                "similarity": round(sim, 4),
                "status": c.status,
                "started_at": c.started_at.isoformat() if c.started_at else None,
                "pathology_types": [p["pathology_type"] for p in (c.pathologies or [])],
            }
            for sim, c in scored[:limit]
        ],
    }


@router.get("/agents")
def list_agents(db: Session = Depends(get_db)):
    rows = (db.query(Run.agent_id, func.count(Run.id).label("total_runs"),
                     func.max(Run.started_at).label("latest_run_at"))
            .group_by(Run.agent_id).all())
    agents = []
    for row in rows:
        error_count = (db.query(func.count(Run.id))
                       .filter(Run.agent_id == row.agent_id, Run.status.in_(["errored", "timed_out"]))
                       .scalar())
        recent = (db.query(Run).filter(Run.agent_id == row.agent_id, Run.pathologies != None)
                  .order_by(Run.created_at.desc()).limit(50).all())
        has_active = any(r.pathologies and len(r.pathologies) > 0 for r in recent)
        latest_run = (db.query(Run).filter(Run.agent_id == row.agent_id)
                      .order_by(Run.created_at.desc()).first())
        baseline_anomaly_count = 0
        if latest_run and latest_run.baseline_scores:
            baseline_anomaly_count = sum(
                1 for z in latest_run.baseline_scores.values() if abs(z) > 2.0
            )
        worst_tier_row = (
            db.query(Run.severity_tier)
            .filter(Run.agent_id == row.agent_id, Run.severity_tier.isnot(None))
            .order_by(Run.created_at.desc())
            .limit(10)
            .all()
        )
        tier_order = {"critical": 4, "alert": 3, "warning": 2, "watch": 1, "normal": 0}
        worst_tier = max(
            (t[0] for t in worst_tier_row if t[0]),
            key=lambda t: tier_order.get(t, 0),
            default="normal"
        )
        agents.append({"agent_id": row.agent_id, "total_runs": row.total_runs,
                       "latest_run_at": row.latest_run_at.isoformat() if row.latest_run_at else None,
                       "error_rate": error_count / row.total_runs if row.total_runs > 0 else 0.0,
                       "has_active_pathologies": has_active,
                       "baseline_anomaly_count": baseline_anomaly_count,
                       "worst_severity_tier": worst_tier})
    return agents


@router.get("/agents/{agent_id}/baseline")
def get_agent_baseline(agent_id: str, db: Session = Depends(get_db)):
    rows = db.query(AgentBaseline).filter(AgentBaseline.agent_id == agent_id).all()
    return {
        "agent_id": agent_id,
        "metrics": {
            r.metric: {
                "mean": r.mean,
                "stddev": r.stddev,
                "sample_count": r.sample_count,
            }
            for r in rows
        }
    }
