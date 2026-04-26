import types
import pytest
from app.analysis.vectors import compute_feature_vector, cosine_similarity, VECTOR_METRICS, _SCALES


def make_run(features=None, duration_ms=None):
    return types.SimpleNamespace(features=features, duration_ms=duration_ms)


def test_compute_vector_uses_raw_features():
    features = {
        "duration_ms": 60000,
        "total_tokens": 20000,
        "total_tool_calls": 5,
        "retry_rate": 0.5,
        "tool_error_rate": 0.5,
        "tool_latency_mean_ms": 2000,
    }
    run = make_run(features=features)
    vec = compute_feature_vector(run)
    expected = [features[m] / _SCALES[m] for m in VECTOR_METRICS]
    assert vec == pytest.approx(expected)


def test_compute_vector_zeros_when_no_features():
    run = make_run(features=None, duration_ms=None)
    vec = compute_feature_vector(run)
    assert vec == [0.0] * len(VECTOR_METRICS)


def test_compute_vector_partial_features():
    features = {"duration_ms": 30000, "total_tokens": 10000}
    run = make_run(features=features)
    vec = compute_feature_vector(run)
    assert vec[0] == pytest.approx(30000 / _SCALES["duration_ms"])
    assert vec[1] == pytest.approx(10000 / _SCALES["total_tokens"])
    assert vec[2] == 0.0  # total_tool_calls missing
    assert vec[3] == 0.0  # retry_rate missing


def test_compute_vector_falls_back_to_duration_ms_field():
    # If features dict has no duration_ms, falls back to run.duration_ms
    run = make_run(features={}, duration_ms=45000)
    vec = compute_feature_vector(run)
    assert vec[0] == pytest.approx(45000 / _SCALES["duration_ms"])


def test_cosine_similarity_identical():
    v = [1.0, 2.0, 3.0]
    assert cosine_similarity(v, v) == pytest.approx(1.0)


def test_cosine_similarity_opposite():
    assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)


def test_cosine_similarity_orthogonal():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_similarity_zero_vector():
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
