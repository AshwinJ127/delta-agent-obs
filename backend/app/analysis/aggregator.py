def compute_severity(run) -> tuple[float, str]:
    """Combine all signal layers into a severity score and tier."""

    # Track 1: pathologies (always active)
    pathology_count = len(run.pathologies or [])
    pathology_signal = min(pathology_count / 3.0, 1.0)

    # Track 2: baseline z-scores
    scores = run.baseline_scores or {}
    if scores:
        max_z = max(abs(v) for v in scores.values() if v is not None)
        baseline_signal = min(max_z / 3.0, 1.0)
    else:
        baseline_signal = 0.0

    # Track 2: drift
    drift_signal = min((run.drift_score or 0.0) / 1.0, 1.0)

    # Track 2: fatigue
    fatigue_signal = 1.0 if (run.fatigue_data or {}).get("is_fatigued") else 0.0

    # Track 2: conformance (inverted — low conformance = high signal)
    if run.conformance_score is not None:
        conformance_signal = 1.0 - run.conformance_score
    else:
        conformance_signal = 0.0

    score = round(min(
        0.40 * pathology_signal
        + 0.25 * baseline_signal
        + 0.15 * drift_signal
        + 0.10 * fatigue_signal
        + 0.10 * conformance_signal,
        1.0
    ), 4)

    if score >= 0.85:
        tier = "critical"
    elif score >= 0.70:
        tier = "alert"
    elif score >= 0.50:
        tier = "warning"
    elif score >= 0.25:
        tier = "watch"
    else:
        tier = "normal"

    return score, tier
