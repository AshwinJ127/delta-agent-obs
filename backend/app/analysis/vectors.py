import math

VECTOR_METRICS = [
    "duration_ms", "total_tokens", "total_tool_calls",
    "retry_rate", "tool_error_rate", "tool_latency_mean_ms",
]

# Typical scale factors for normalization — chosen to put most values in [0, ~2]
_SCALES = {
    "duration_ms": 60_000.0,
    "total_tokens": 20_000.0,
    "total_tool_calls": 5.0,
    "retry_rate": 0.5,
    "tool_error_rate": 0.5,
    "tool_latency_mean_ms": 2_000.0,
}


def compute_feature_vector(run) -> list[float]:
    """Return 6-element normalized feature vector from raw run metrics.

    Uses raw feature values scaled by typical ranges so that all runs —
    including typical ones — produce non-zero vectors suitable for cosine
    similarity. Z-scores are not used here because typical runs (z≈0) would
    all collapse to zero vectors, making cosine distance meaningless.
    """
    features = run.features or {}
    vec = []
    for m in VECTOR_METRICS:
        raw = features.get(m)
        if raw is None and m == "duration_ms":
            raw = run.duration_ms
        val = float(raw or 0.0) / _SCALES[m]
        vec.append(val)
    return vec


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity in [-1, 1]. Returns 0.0 if either vector is all zeros."""
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)
