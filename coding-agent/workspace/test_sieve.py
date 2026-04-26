import pytest
from sieve import sieve_of_eratosthenes


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def is_prime_naive(num: int) -> bool:
    """Simple trial-division primality check used to cross-validate results."""
    if num < 2:
        return False
    for i in range(2, int(num**0.5) + 1):
        if num % i == 0:
            return False
    return True


# ---------------------------------------------------------------------------
# Edge / boundary cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_zero(self):
        """No primes exist below 2."""
        assert sieve_of_eratosthenes(0) == []

    def test_one(self):
        """1 is not prime."""
        assert sieve_of_eratosthenes(1) == []

    def test_two(self):
        """2 is the smallest (and only even) prime."""
        assert sieve_of_eratosthenes(2) == [2]

    def test_three(self):
        assert sieve_of_eratosthenes(3) == [2, 3]

    def test_four(self):
        """4 is not prime; result should still be [2, 3]."""
        assert sieve_of_eratosthenes(4) == [2, 3]

    def test_upper_bound_is_prime(self):
        """n itself should be included when it is prime."""
        assert sieve_of_eratosthenes(7) == [2, 3, 5, 7]

    def test_upper_bound_is_not_prime(self):
        """n itself should be excluded when it is composite."""
        assert sieve_of_eratosthenes(8) == [2, 3, 5, 7]


# ---------------------------------------------------------------------------
# Known correct results
# ---------------------------------------------------------------------------

class TestKnownResults:
    def test_primes_up_to_10(self):
        assert sieve_of_eratosthenes(10) == [2, 3, 5, 7]

    def test_primes_up_to_20(self):
        assert sieve_of_eratosthenes(20) == [2, 3, 5, 7, 11, 13, 17, 19]

    def test_primes_up_to_30(self):
        assert sieve_of_eratosthenes(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]

    def test_primes_up_to_50(self):
        assert sieve_of_eratosthenes(50) == [
            2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47
        ]

    def test_count_up_to_100(self):
        """There are exactly 25 primes below or equal to 100."""
        assert len(sieve_of_eratosthenes(100)) == 25

    def test_count_up_to_1000(self):
        """There are exactly 168 primes below or equal to 1000."""
        assert len(sieve_of_eratosthenes(1000)) == 168

    def test_count_up_to_10000(self):
        """There are exactly 1229 primes below or equal to 10 000."""
        assert len(sieve_of_eratosthenes(10_000)) == 1229


# ---------------------------------------------------------------------------
# Cross-validation against naïve trial division
# ---------------------------------------------------------------------------

class TestCrossValidation:
    @pytest.mark.parametrize("limit", [50, 200, 500])
    def test_matches_naive(self, limit):
        """Every number returned must be prime; every prime must be returned."""
        sieve_result = sieve_of_eratosthenes(limit)
        naive_result = [i for i in range(limit + 1) if is_prime_naive(i)]
        assert sieve_result == naive_result


# ---------------------------------------------------------------------------
# Result properties
# ---------------------------------------------------------------------------

class TestResultProperties:
    def test_result_is_sorted(self):
        result = sieve_of_eratosthenes(100)
        assert result == sorted(result)

    def test_result_contains_no_duplicates(self):
        result = sieve_of_eratosthenes(100)
        assert len(result) == len(set(result))

    def test_all_elements_are_prime(self):
        result = sieve_of_eratosthenes(200)
        assert all(is_prime_naive(p) for p in result)

    def test_no_prime_is_missing(self):
        limit = 200
        result = sieve_of_eratosthenes(limit)
        result_set = set(result)
        for candidate in range(2, limit + 1):
            if is_prime_naive(candidate):
                assert candidate in result_set, f"{candidate} missing from result"

    def test_result_contains_only_integers(self):
        result = sieve_of_eratosthenes(50)
        assert all(isinstance(p, int) for p in result)


# ---------------------------------------------------------------------------
# Large input / performance smoke test
# ---------------------------------------------------------------------------

class TestLargeInput:
    def test_large_n(self):
        """Sieve up to 1 000 000 — should complete quickly and return 78498 primes."""
        result = sieve_of_eratosthenes(1_000_000)
        assert len(result) == 78_498
        assert result[0] == 2
        assert result[-1] == 999_983   # largest prime ≤ 1 000 000


# ---------------------------------------------------------------------------
# Invalid input / error handling
# ---------------------------------------------------------------------------

class TestInvalidInput:
    def test_negative_raises_value_error(self):
        with pytest.raises(ValueError, match="non-negative"):
            sieve_of_eratosthenes(-1)

    def test_large_negative_raises_value_error(self):
        with pytest.raises(ValueError):
            sieve_of_eratosthenes(-100)

    def test_float_raises_type_error(self):
        with pytest.raises(TypeError, match="integer"):
            sieve_of_eratosthenes(10.0)

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            sieve_of_eratosthenes("10")

    def test_none_raises_type_error(self):
        with pytest.raises(TypeError):
            sieve_of_eratosthenes(None)
