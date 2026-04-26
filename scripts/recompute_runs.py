"""Recompute drift, conformance, fatigue, and severity for all existing runs."""
import sys
sys.path.insert(0, ".")

from app.db import SessionLocal
from app.models import Run
from app.analysis.vectors import compute_feature_vector
from app.analysis.baseline import score_run
from app.analysis.drift import compute_drift_score
from app.analysis.conformance import compute_conformance_score
from app.analysis.fatigue import compute_fatigue
from app.analysis.aggregator import compute_severity

def recompute_all():
    with SessionLocal() as db:
        runs = db.query(Run).order_by(Run.created_at.asc()).all()
        print(f"Recomputing {len(runs)} runs...")
        for i, run in enumerate(runs):
            run.baseline_scores = score_run(run, db)
            run.feature_vector = compute_feature_vector(run)
            run.drift_score = compute_drift_score(run, db)
            run.conformance_score = compute_conformance_score(run, db)
            run.fatigue_data = compute_fatigue(run, db)
            run.severity_score, run.severity_tier = compute_severity(run)
            db.add(run)
            db.commit()
            drift = f"{run.drift_score:.3f}" if run.drift_score is not None else "—"
            conf = f"{run.conformance_score:.3f}" if run.conformance_score is not None else "—"
            print(f"  [{i+1}/{len(runs)}] {run.run_id[:8]} drift={drift} conf={conf} severity={run.severity_tier}")
        print("Done.")

if __name__ == "__main__":
    recompute_all()
