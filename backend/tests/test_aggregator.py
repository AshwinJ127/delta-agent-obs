import types
from app.analysis.aggregator import compute_severity


def make_run(**kwargs):
    defaults = dict(pathologies=[], baseline_scores=None, drift_score=None, fatigue_data=None, conformance_score=None)
    defaults.update(kwargs)
    return types.SimpleNamespace(**defaults)


def test_severity_normal_for_clean_run():
    run = make_run()
    score, tier = compute_severity(run)
    assert tier == "normal"
    assert score < 0.25


def test_severity_watch_for_single_pathology():
    run = make_run(pathologies=[{"pathology_type": "retry_storm"}])
    score, tier = compute_severity(run)
    expected = round(0.40 * (1 / 3.0), 4)
    assert score == expected


def test_severity_critical_for_many_pathologies_and_high_z():
    # 3 pathologies (signal=1.0) + z=3.0 (signal=1.0) + fatigued + low conformance + high drift
    # score = 0.40 + 0.25 + 0.15 + 0.10 + 0.10 = 1.0 -> critical
    run = make_run(
        pathologies=[
            {"pathology_type": "retry_storm"},
            {"pathology_type": "tool_thrash"},
            {"pathology_type": "context_overflow"},
        ],
        baseline_scores={"duration_ms": 3.0},
        drift_score=1.0,
        fatigue_data={"is_fatigued": True},
        conformance_score=0.0,
    )
    score, tier = compute_severity(run)
    assert tier == "critical"


def test_severity_drift_contributes():
    run = make_run(drift_score=1.5)
    score, tier = compute_severity(run)
    assert score > 0.0
    assert score < 0.25
