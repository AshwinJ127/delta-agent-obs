import pytest
from fibonacci import fibonacci


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# First 21 Fibonacci numbers (index 0-20) used as a ground-truth reference.
KNOWN_VALUES = [
    (0,  0),
    (1,  1),
    (2,  1),
    (3,  2),
    (4,  3),
    (5,  5),
    (6,  8),
    (7,  13),
    (8,  21),
    (9,  34),
    (10, 55),
    (11, 89),
    (12, 144),
    (13, 233),
    (14, 377),
    (15, 610),
    (16, 987),   # fixed: was 985
    (17, 1597),
    (18, 2584),
    (19, 4181),
    (20, 6765),
]


# ---------------------------------------------------------------------------
# Base-case tests
# ---------------------------------------------------------------------------

class TestBaseCases:
    def test_fibonacci_0(self):
        assert fibonacci(0) == 0

    def test_fibonacci_1(self):
        assert fibonacci(1) == 1


# ---------------------------------------------------------------------------
# Known-value tests
# ---------------------------------------------------------------------------

class TestKnownValues:
    @pytest.mark.parametrize("n, expected", KNOWN_VALUES)
    def test_known_values(self, n, expected):
        assert fibonacci(n) == expected


# ---------------------------------------------------------------------------
# Recurrence-relation test
# ---------------------------------------------------------------------------

class TestRecurrenceRelation:
    @pytest.mark.parametrize("n", range(2, 30))
    def test_recurrence(self, n):
        """F(n) must equal F(n-1) + F(n-2) for all n >= 2."""
        assert fibonacci(n) == fibonacci(n - 1) + fibonacci(n - 2)


# ---------------------------------------------------------------------------
# Large-value test (verifies memoization makes it tractable)
# ---------------------------------------------------------------------------

class TestLargeValues:
    def test_fibonacci_50(self):
        assert fibonacci(50) == 12_586_269_025

    def test_fibonacci_100(self):
        assert fibonacci(100) == 354_224_848_179_261_915_075

    def test_fibonacci_500(self):
        # Just verify it returns an integer and completes quickly
        result = fibonacci(500)
        assert isinstance(result, int)
        assert result > 0

    def test_fibonacci_1000(self):
        result = fibonacci(1000)
        assert isinstance(result, int)
        assert result > 0


# ---------------------------------------------------------------------------
# Memoization correctness test
# ---------------------------------------------------------------------------

class TestMemoization:
    def test_shared_memo_is_used(self):
        """Results stored in memo must be returned on subsequent calls."""
        memo = {}
        result1 = fibonacci(10, memo)
        # After the first call the memo must contain intermediate results
        assert 10 in memo
        assert memo[10] == 55
        # A second call with the same memo should return the cached value
        result2 = fibonacci(10, memo)
        assert result1 == result2 == 55

    def test_independent_calls_agree(self):
        """Two calls without a shared memo must still produce equal results."""
        assert fibonacci(15) == fibonacci(15)

    def test_memo_populated_for_intermediates(self):
        """Computing F(6) should populate the memo for 2..6."""
        memo = {}
        fibonacci(6, memo)
        for k in range(2, 7):
            assert k in memo, f"Expected key {k} in memo after computing F(6)"


# ---------------------------------------------------------------------------
# Input-validation tests
# ---------------------------------------------------------------------------

class TestInputValidation:
    def test_negative_raises_value_error(self):
        with pytest.raises(ValueError, match="non-negative"):
            fibonacci(-1)

    def test_large_negative_raises_value_error(self):
        with pytest.raises(ValueError):
            fibonacci(-100)

    def test_float_raises_type_error(self):
        with pytest.raises(TypeError, match="integer"):
            fibonacci(3.0)  # type: ignore[arg-type]

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            fibonacci("5")  # type: ignore[arg-type]

    def test_none_raises_type_error(self):
        with pytest.raises(TypeError):
            fibonacci(None)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Return-type test
# ---------------------------------------------------------------------------

class TestReturnType:
    @pytest.mark.parametrize("n", [0, 1, 5, 20, 50])
    def test_returns_int(self, n):
        assert isinstance(fibonacci(n), int)
