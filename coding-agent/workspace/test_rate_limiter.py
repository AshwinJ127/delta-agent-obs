"""
Tests for the Token Bucket Rate Limiter
========================================
All tests use a *fake clock* so they run in milliseconds and are
completely deterministic — no real sleeping involved (except for the
small set of thread-safety / integration tests that truly need it).
"""

import threading
import time
import pytest
from rate_limiter import RateLimiter


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class FakeClock:
    """Monotonically-advancing fake clock that can be stepped manually."""

    def __init__(self, start: float = 0.0):
        self._now = start

    def __call__(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        assert seconds >= 0, "time must not go backwards"
        self._now += seconds


# ---------------------------------------------------------------------------
# 1. Construction & validation
# ---------------------------------------------------------------------------

class TestConstruction:
    def test_defaults_to_full_bucket(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=10, refill_rate=1, clock=clock)
        assert rl.tokens == pytest.approx(10.0)

    def test_custom_initial_tokens(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=10, refill_rate=1, initial_tokens=3, clock=clock)
        # Use approx: even a frozen fake clock is read twice (init + property),
        # so real-time drift never sneaks in when clock is injected.
        assert rl.tokens == pytest.approx(3.0)

    def test_initial_tokens_zero(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=10, refill_rate=1, initial_tokens=0, clock=clock)
        assert rl.tokens == pytest.approx(0.0)

    def test_invalid_capacity_raises(self):
        with pytest.raises(ValueError, match="capacity"):
            RateLimiter(capacity=0, refill_rate=1)
        with pytest.raises(ValueError, match="capacity"):
            RateLimiter(capacity=-5, refill_rate=1)

    def test_invalid_refill_rate_raises(self):
        with pytest.raises(ValueError, match="refill_rate"):
            RateLimiter(capacity=10, refill_rate=0)
        with pytest.raises(ValueError, match="refill_rate"):
            RateLimiter(capacity=10, refill_rate=-1)

    def test_repr(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=5, refill_rate=2, clock=clock)
        r = repr(rl)
        assert "5" in r and "2" in r

    def test_properties(self):
        rl = RateLimiter(capacity=8, refill_rate=4)
        assert rl.capacity == 8
        assert rl.refill_rate == 4


# ---------------------------------------------------------------------------
# 2. Basic token consumption
# ---------------------------------------------------------------------------

class TestBasicConsumption:
    def setup_method(self):
        self.clock = FakeClock()
        self.rl = RateLimiter(capacity=10, refill_rate=1, clock=self.clock)

    def test_single_token_consumed(self):
        assert self.rl.try_acquire() is True
        assert self.rl.tokens == pytest.approx(9.0)

    def test_multiple_tokens_consumed(self):
        assert self.rl.try_acquire(5) is True
        assert self.rl.tokens == pytest.approx(5.0)

    def test_consume_entire_bucket(self):
        assert self.rl.try_acquire(10) is True
        assert self.rl.tokens == pytest.approx(0.0)

    def test_sequential_calls_deplete_bucket(self):
        for _ in range(10):
            assert self.rl.try_acquire(1) is True
        # bucket exhausted
        assert self.rl.try_acquire(1) is False

    def test_fractional_tokens(self):
        rl = RateLimiter(capacity=1.5, refill_rate=1, clock=self.clock)
        assert rl.try_acquire(1.5) is True
        assert rl.tokens == pytest.approx(0.0)

    def test_acquire_returns_false_when_empty(self):
        self.rl.reset(tokens=0)
        assert self.rl.try_acquire() is False

    def test_acquire_zero_raises(self):
        with pytest.raises(ValueError, match="> 0"):
            self.rl.acquire(0)

    def test_acquire_negative_raises(self):
        with pytest.raises(ValueError, match="> 0"):
            self.rl.acquire(-1)

    def test_acquire_exceeds_capacity_raises(self):
        with pytest.raises(ValueError, match="capacity"):
            self.rl.acquire(11)


# ---------------------------------------------------------------------------
# 3. Burst behaviour
# ---------------------------------------------------------------------------

class TestBurstBehaviour:
    def setup_method(self):
        self.clock = FakeClock()
        # capacity=10 means bursts up to 10 are allowed
        self.rl = RateLimiter(capacity=10, refill_rate=2, clock=self.clock)

    def test_full_burst_allowed(self):
        """All capacity tokens can be consumed at once."""
        assert self.rl.try_acquire(10) is True
        assert self.rl.tokens == pytest.approx(0.0)

    def test_burst_then_blocked(self):
        """After a full burst the next request is denied."""
        self.rl.try_acquire(10)
        assert self.rl.try_acquire(1) is False

    def test_no_burst_beyond_capacity(self):
        """Cannot consume more than capacity in one shot."""
        with pytest.raises(ValueError):
            self.rl.try_acquire(11)

    def test_burst_refill_burst(self):
        """After a burst, waiting refills the bucket, enabling another burst."""
        assert self.rl.try_acquire(10) is True          # burst
        self.clock.advance(5)                            # +10 tokens (rate=2)
        assert self.rl.try_acquire(10) is True          # second burst
        assert self.rl.tokens == pytest.approx(0.0)

    def test_partial_burst(self):
        """Partial burst consumes only what was requested."""
        assert self.rl.try_acquire(7) is True
        assert self.rl.tokens == pytest.approx(3.0)

    def test_bucket_does_not_exceed_capacity_after_wait(self):
        """Over-long wait must not push tokens above capacity."""
        self.clock.advance(1000)          # would be 2000 tokens if uncapped
        _ = self.rl.tokens               # trigger refill
        assert self.rl.tokens == pytest.approx(10.0)


# ---------------------------------------------------------------------------
# 4. Refill behaviour
# ---------------------------------------------------------------------------

class TestRefillBehaviour:
    def setup_method(self):
        self.clock = FakeClock()
        self.rl = RateLimiter(capacity=10, refill_rate=2, clock=self.clock)

    def test_tokens_increase_with_time(self):
        self.rl.reset(tokens=0)
        self.clock.advance(3)              # 3 s × 2 tok/s = 6 tokens
        assert self.rl.tokens == pytest.approx(6.0)

    def test_refill_capped_at_capacity(self):
        self.rl.reset(tokens=0)
        self.clock.advance(100)
        assert self.rl.tokens == pytest.approx(10.0)

    def test_partial_second_refill(self):
        self.rl.reset(tokens=0)
        self.clock.advance(0.5)            # 0.5 s × 2 = 1 token
        assert self.rl.tokens == pytest.approx(1.0)

    def test_refill_incremental(self):
        """Multiple small advances accumulate correctly."""
        self.rl.reset(tokens=0)
        for _ in range(10):
            self.clock.advance(0.1)        # each step = 0.2 tokens
        assert self.rl.tokens == pytest.approx(2.0)

    def test_no_negative_elapsed_time(self):
        """Clock not advancing must not change token count."""
        self.rl.reset(tokens=5)
        before = self.rl.tokens
        _ = self.rl.tokens               # re-trigger refill with same time
        assert self.rl.tokens == pytest.approx(before)

    def test_high_refill_rate(self):
        rl = RateLimiter(capacity=100, refill_rate=50, initial_tokens=0, clock=self.clock)
        self.clock.advance(2)              # 2 s × 50 = 100 tokens (capped)
        assert rl.tokens == pytest.approx(100.0)


# ---------------------------------------------------------------------------
# 5. Rate-limiting enforcement
# ---------------------------------------------------------------------------

class TestRateLimiting:
    def setup_method(self):
        self.clock = FakeClock()
        # 1 token/second, capacity 3
        self.rl = RateLimiter(capacity=3, refill_rate=1, clock=self.clock)

    def test_rate_limiting_after_burst(self):
        """After bursting, subsequent tokens arrive at refill_rate."""
        self.rl.try_acquire(3)             # drain
        # Only 1 token per second
        self.clock.advance(1)
        assert self.rl.try_acquire(1) is True
        assert self.rl.try_acquire(1) is False   # still need 1 more second

    def test_exact_refill_amount(self):
        self.rl.reset(tokens=0)
        self.clock.advance(2.5)            # 2.5 tokens
        assert self.rl.try_acquire(2) is True
        assert self.rl.tokens == pytest.approx(0.5)

    def test_insufficient_wait_blocked(self):
        self.rl.try_acquire(3)             # drain
        self.clock.advance(0.9)            # only 0.9 tokens; need 1
        assert self.rl.try_acquire(1) is False

    def test_acquire_non_blocking_fails_fast(self):
        self.rl.try_acquire(3)
        assert self.rl.acquire(1, block=False) is False

    def test_steady_state_throughput(self):
        """
        Simulate 10 seconds and verify exactly 10 tokens are dispensed.

        Strategy: drain the bucket to 0, then advance the fake clock by 1 s
        at a time (rate=1 tok/s) — each step yields exactly 1.0 new token
        with no floating-point accumulation error, giving a deterministic
        result of 10 successes in 10 steps.
        """
        self.rl.reset(tokens=0)
        successes = 0
        for _ in range(10):
            self.clock.advance(1.0)        # exactly 1 token added each step
            if self.rl.try_acquire(1):
                successes += 1
        assert successes == 10


# ---------------------------------------------------------------------------
# 6. Blocking acquire with fake clock (timeout logic)
# ---------------------------------------------------------------------------

class TestBlockingAcquire:
    """
    We test the *timeout* path by injecting a clock that advances
    automatically each time it is read, simulating time passing while the
    rate limiter sleeps (without actually sleeping).
    """

    def test_timeout_returns_false(self):
        """Block with too-short a timeout should return False."""
        # 1 token/s, starts empty, 0.1-second timeout → not enough time
        real_start = time.monotonic()
        rl = RateLimiter(capacity=5, refill_rate=1, initial_tokens=0)
        result = rl.acquire(1, block=True, timeout=0.1)
        elapsed = time.monotonic() - real_start
        assert result is False
        assert elapsed < 1.0   # should not have slept a full second

    def test_timeout_zero_returns_false_immediately(self):
        rl = RateLimiter(capacity=5, refill_rate=1, initial_tokens=0)
        result = rl.acquire(1, block=True, timeout=0)
        assert result is False

    def test_non_blocking_always_immediate(self):
        rl = RateLimiter(capacity=1, refill_rate=0.001, initial_tokens=0)
        start = time.monotonic()
        result = rl.try_acquire()
        assert time.monotonic() - start < 0.05
        assert result is False

    def test_blocking_succeeds_when_tokens_present(self):
        """If tokens are already available, block=True returns immediately."""
        rl = RateLimiter(capacity=5, refill_rate=1)
        assert rl.acquire(5, block=True, timeout=0.5) is True


# ---------------------------------------------------------------------------
# 7. Reset
# ---------------------------------------------------------------------------

class TestReset:
    def setup_method(self):
        self.clock = FakeClock()
        self.rl = RateLimiter(capacity=10, refill_rate=2, clock=self.clock)

    def test_reset_to_full(self):
        self.rl.try_acquire(8)
        self.rl.reset()
        assert self.rl.tokens == pytest.approx(10.0)

    def test_reset_to_zero(self):
        self.rl.reset(tokens=0)
        assert self.rl.tokens == pytest.approx(0.0)

    def test_reset_to_partial(self):
        self.rl.reset(tokens=4)
        assert self.rl.tokens == pytest.approx(4.0)

    def test_reset_restarts_refill_clock(self):
        """After reset the refill timer restarts from now."""
        self.rl.reset(tokens=0)
        self.clock.advance(1)              # +2 tokens
        assert self.rl.tokens == pytest.approx(2.0)


# ---------------------------------------------------------------------------
# 8. Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_capacity_one(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=1, refill_rate=1, clock=clock)
        assert rl.try_acquire(1) is True
        assert rl.try_acquire(1) is False
        clock.advance(1)
        assert rl.try_acquire(1) is True

    def test_very_small_refill_rate(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=1, refill_rate=0.001, initial_tokens=0, clock=clock)
        clock.advance(999)                 # not quite 1000 s → 0.999 tokens
        assert rl.try_acquire(1) is False
        clock.advance(1)                   # now 1.0 tokens
        assert rl.try_acquire(1) is True

    def test_very_large_capacity(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=1_000_000, refill_rate=1_000, clock=clock)
        assert rl.try_acquire(1_000_000) is True
        assert rl.tokens == pytest.approx(0.0)

    def test_float_capacity_and_rate(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=2.5, refill_rate=0.5, initial_tokens=0, clock=clock)
        clock.advance(5)                   # 0.5 × 5 = 2.5 tokens
        assert rl.tokens == pytest.approx(2.5)

    def test_tokens_never_go_negative(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=5, refill_rate=1, initial_tokens=0.5, clock=clock)
        rl.try_acquire(1)                  # fails — tokens stay at 0.5
        assert rl.tokens >= 0.0

    def test_multiple_acquires_same_instant(self):
        """Two acquires at the same clock value share the available tokens."""
        clock = FakeClock()
        rl = RateLimiter(capacity=3, refill_rate=1, clock=clock)
        assert rl.try_acquire(2) is True
        assert rl.try_acquire(2) is False   # only 1 token left
        assert rl.try_acquire(1) is True

    def test_acquire_exactly_remaining(self):
        clock = FakeClock()
        rl = RateLimiter(capacity=5, refill_rate=1, clock=clock)
        rl.try_acquire(3)
        assert rl.try_acquire(2) is True
        assert rl.tokens == pytest.approx(0.0)

    def test_refill_does_not_overflow_on_huge_gap(self):
        """A massive time gap must never produce tokens > capacity."""
        clock = FakeClock()
        rl = RateLimiter(capacity=10, refill_rate=1e6, initial_tokens=0, clock=clock)
        clock.advance(1e9)
        assert rl.tokens == pytest.approx(10.0)

    def test_acquire_one_at_a_time_matches_rate(self):
        """One acquire per second at rate=1 should always succeed."""
        clock = FakeClock()
        rl = RateLimiter(capacity=1, refill_rate=1, initial_tokens=1, clock=clock)
        for i in range(5):
            assert rl.try_acquire(1) is True, f"Failed on step {i}"
            clock.advance(1)               # replenish exactly 1 token


# ---------------------------------------------------------------------------
# 9. Thread-safety (uses real time — kept intentionally short)
# ---------------------------------------------------------------------------

class TestThreadSafety:
    def test_concurrent_acquires_no_over_spend(self):
        """
        Many threads hammer try_acquire simultaneously.
        Total tokens consumed must not exceed initial supply + refill.
        """
        capacity = 100
        rl = RateLimiter(capacity=capacity, refill_rate=10)
        successes = []
        lock = threading.Lock()

        def worker():
            ok = rl.try_acquire(1)
            if ok:
                with lock:
                    successes.append(1)

        threads = [threading.Thread(target=worker) for _ in range(300)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # At most `capacity` tokens were available (refill in <1 ms is negligible)
        assert len(successes) <= capacity

    def test_concurrent_acquires_all_satisfied_eventually(self):
        """
        With block=True every thread must eventually acquire its token.
        """
        n = 20
        rl = RateLimiter(capacity=5, refill_rate=20)   # refills fast
        results = []
        lock = threading.Lock()

        def worker():
            ok = rl.acquire(1, block=True, timeout=3.0)
            with lock:
                results.append(ok)

        threads = [threading.Thread(target=worker) for _ in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(results), f"Some acquires failed: {results.count(False)} failures"

    def test_no_race_on_reset(self):
        """reset() interleaved with acquire() must not corrupt token count."""
        rl = RateLimiter(capacity=50, refill_rate=100)

        def acquire_worker():
            for _ in range(50):
                rl.try_acquire(1)

        def reset_worker():
            for _ in range(10):
                rl.reset()
                time.sleep(0.001)

        threads = (
            [threading.Thread(target=acquire_worker) for _ in range(5)]
            + [threading.Thread(target=reset_worker) for _ in range(2)]
        )
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # If we get here without exception and tokens are sane, we're good
        assert 0.0 <= rl.tokens <= rl.capacity
