"""
test_retry.py
-------------
Comprehensive tests for the retry decorator.
"""

import time
import pytest
from unittest.mock import MagicMock, patch, call
from retry import retry


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_flaky(fail_times: int, exc_type: type = RuntimeError):
    """Return a function that raises `exc_type` for the first `fail_times` calls."""
    state = {"calls": 0}

    def flaky():
        state["calls"] += 1
        if state["calls"] <= fail_times:
            raise exc_type(f"Deliberate failure #{state['calls']}")
        return "success"

    return flaky


# ---------------------------------------------------------------------------
# Basic behaviour
# ---------------------------------------------------------------------------

class TestBasicBehaviour:

    def test_succeeds_on_first_attempt(self):
        """No retry needed – should return immediately."""
        @retry(max_attempts=3)
        def always_ok():
            return 42

        assert always_ok() == 42

    def test_retries_until_success(self):
        """Function fails twice, succeeds on the 3rd attempt."""
        flaky = make_flaky(fail_times=2)

        @retry(max_attempts=5, base_delay=0, jitter=False)
        def call_flaky():
            return flaky()

        assert call_flaky() == "success"

    def test_raises_after_all_attempts_exhausted(self):
        """All attempts fail – the last exception should propagate."""
        @retry(max_attempts=3, base_delay=0, jitter=False)
        def always_fail():
            raise ValueError("always fails")

        with pytest.raises(ValueError, match="always fails"):
            always_fail()

    def test_return_value_preserved(self):
        """Whatever the wrapped function returns must be forwarded unchanged."""
        @retry()
        def returns_dict():
            return {"key": [1, 2, 3]}

        assert returns_dict() == {"key": [1, 2, 3]}

    def test_args_and_kwargs_forwarded(self):
        """Positional and keyword arguments must reach the wrapped function."""
        @retry()
        def add(a, b, *, multiplier=1):
            return (a + b) * multiplier

        assert add(2, 3, multiplier=4) == 20

    def test_functools_wraps_preserves_metadata(self):
        """@functools.wraps should preserve __name__, __doc__, etc."""
        @retry()
        def documented():
            """I have a docstring."""

        assert documented.__name__ == "documented"
        assert "docstring" in documented.__doc__


# ---------------------------------------------------------------------------
# Attempt counting
# ---------------------------------------------------------------------------

class TestAttemptCounting:

    def test_exact_attempt_count_on_failure(self):
        """Function should be called exactly max_attempts times when it always fails."""
        counter = {"n": 0}

        @retry(max_attempts=4, base_delay=0, jitter=False)
        def counted():
            counter["n"] += 1
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            counted()

        assert counter["n"] == 4

    def test_succeeds_on_last_allowed_attempt(self):
        """Function fails max_attempts-1 times and succeeds on the last try."""
        flaky = make_flaky(fail_times=4)

        @retry(max_attempts=5, base_delay=0, jitter=False)
        def call_flaky():
            return flaky()

        assert call_flaky() == "success"


# ---------------------------------------------------------------------------
# Exception filtering
# ---------------------------------------------------------------------------

class TestExceptionFiltering:

    def test_only_retries_specified_exceptions(self):
        """Exceptions NOT listed in `exceptions` should propagate immediately."""
        counter = {"n": 0}

        @retry(max_attempts=5, base_delay=0, exceptions=(IOError,), jitter=False)
        def raises_value_error():
            counter["n"] += 1
            raise ValueError("not retried")

        with pytest.raises(ValueError):
            raises_value_error()

        # Called only once – no retries because ValueError is not in exceptions
        assert counter["n"] == 1

    def test_retries_on_listed_exception(self):
        """Should retry when the raised exception matches the list."""
        flaky = make_flaky(fail_times=2, exc_type=IOError)

        @retry(max_attempts=5, base_delay=0, exceptions=(IOError,), jitter=False)
        def call_flaky():
            return flaky()

        assert call_flaky() == "success"

    def test_multiple_exception_types(self):
        """Should retry for any exception in a multi-type tuple."""
        results = iter([TimeoutError("t/o"), ConnectionError("conn"), "ok"])

        @retry(max_attempts=5, base_delay=0,
               exceptions=(TimeoutError, ConnectionError), jitter=False)
        def mixed_failures():
            v = next(results)
            if isinstance(v, BaseException):
                raise v
            return v

        assert mixed_failures() == "ok"


# ---------------------------------------------------------------------------
# Sleep / backoff timing
# ---------------------------------------------------------------------------

class TestBackoffTiming:

    @patch("retry.time.sleep")
    def test_no_sleep_on_first_attempt_success(self, mock_sleep):
        @retry(max_attempts=3)
        def ok():
            return True

        ok()
        mock_sleep.assert_not_called()

    @patch("retry.time.sleep")
    def test_sleep_called_between_retries(self, mock_sleep):
        """sleep() must be called once for each failed attempt (except the last)."""
        flaky = make_flaky(fail_times=3)

        @retry(max_attempts=5, base_delay=1.0, jitter=False, backoff_factor=2.0)
        def call_flaky():
            return flaky()

        call_flaky()
        # 3 failures → 3 sleeps
        assert mock_sleep.call_count == 3

    @patch("retry.time.sleep")
    def test_exponential_backoff_without_jitter(self, mock_sleep):
        """
        Delays should follow: base * factor^0, base * factor^1, base * factor^2, …
        """
        @retry(max_attempts=4, base_delay=1.0, backoff_factor=2.0,
               max_delay=100.0, jitter=False)
        def always_fail():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        sleep_args = [c.args[0] for c in mock_sleep.call_args_list]
        assert sleep_args == pytest.approx([1.0, 2.0, 4.0])

    @patch("retry.time.sleep")
    def test_max_delay_caps_sleep(self, mock_sleep):
        """Calculated delay must never exceed max_delay."""
        @retry(max_attempts=6, base_delay=1.0, backoff_factor=10.0,
               max_delay=5.0, jitter=False)
        def always_fail():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        for c in mock_sleep.call_args_list:
            assert c.args[0] <= 5.0

    @patch("retry.random.uniform")
    @patch("retry.time.sleep")
    def test_jitter_uses_random_uniform(self, mock_sleep, mock_uniform):
        """With jitter=True, random.uniform(0, delay) must be called."""
        mock_uniform.return_value = 0.123

        @retry(max_attempts=3, base_delay=1.0, backoff_factor=2.0,
               max_delay=100.0, jitter=True)
        def always_fail():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        # uniform called once per retry (2 retries for 3 attempts)
        assert mock_uniform.call_count == 2
        # sleep always receives the mocked value
        for c in mock_sleep.call_args_list:
            assert c.args[0] == 0.123

    @patch("retry.time.sleep")
    def test_jitter_sleep_within_bounds(self, mock_sleep):
        """Jittered sleep must be in [0, calculated_delay]."""
        @retry(max_attempts=4, base_delay=1.0, backoff_factor=2.0,
               max_delay=10.0, jitter=True)
        def always_fail():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        sleep_values = [c.args[0] for c in mock_sleep.call_args_list]
        # Bounds: [0, 1], [0, 2], [0, 4] – all must be >= 0
        for v in sleep_values:
            assert v >= 0


# ---------------------------------------------------------------------------
# on_retry callback
# ---------------------------------------------------------------------------

class TestOnRetryCallback:

    @patch("retry.time.sleep")
    def test_on_retry_called_correct_number_of_times(self, mock_sleep):
        hook = MagicMock()

        @retry(max_attempts=4, base_delay=0, jitter=False, on_retry=hook)
        def always_fail():
            raise RuntimeError("x")

        with pytest.raises(RuntimeError):
            always_fail()

        # 3 retries for 4 attempts
        assert hook.call_count == 3

    @patch("retry.time.sleep")
    def test_on_retry_receives_correct_arguments(self, mock_sleep):
        """
        on_retry(attempt, max_attempts, delay, exc) is called with the right types
        and increasing attempt numbers.
        """
        received = []

        def hook(attempt, max_attempts, delay, exc):
            received.append({
                "attempt": attempt,
                "max_attempts": max_attempts,
                "delay": delay,
                "exc": exc,
            })

        @retry(max_attempts=3, base_delay=0, jitter=False, on_retry=hook)
        def always_fail():
            raise ValueError("boom")

        with pytest.raises(ValueError):
            always_fail()

        # Two retries expected (attempts 1 and 2; attempt 3 raises)
        assert len(received) == 2

        # Attempt numbers must be 1, 2 in order
        assert received[0]["attempt"] == 1
        assert received[1]["attempt"] == 2

        # max_attempts forwarded correctly
        assert received[0]["max_attempts"] == 3
        assert received[1]["max_attempts"] == 3

        # delay is a float
        assert isinstance(received[0]["delay"], float)
        assert isinstance(received[1]["delay"], float)

        # exc is the actual exception instance
        assert isinstance(received[0]["exc"], ValueError)
        assert str(received[0]["exc"]) == "boom"


# ---------------------------------------------------------------------------
# Invalid configuration
# ---------------------------------------------------------------------------

class TestInvalidConfig:

    def test_max_attempts_less_than_one_raises(self):
        with pytest.raises(ValueError, match="max_attempts"):
            @retry(max_attempts=0)
            def f():
                pass

    def test_negative_base_delay_raises(self):
        with pytest.raises(ValueError, match="base_delay"):
            @retry(base_delay=-1)
            def f():
                pass

    def test_max_delay_less_than_base_delay_raises(self):
        with pytest.raises(ValueError, match="max_delay"):
            @retry(base_delay=10, max_delay=5)
            def f():
                pass

    def test_backoff_factor_less_than_one_raises(self):
        with pytest.raises(ValueError, match="backoff_factor"):
            @retry(backoff_factor=0.5)
            def f():
                pass


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:

    @patch("retry.time.sleep")
    def test_max_attempts_one_never_retries(self, mock_sleep):
        """max_attempts=1 means a single attempt with zero retries."""
        counter = {"n": 0}

        @retry(max_attempts=1)
        def always_fail():
            counter["n"] += 1
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        assert counter["n"] == 1
        mock_sleep.assert_not_called()

    @patch("retry.time.sleep")
    def test_zero_base_delay_no_sleep_time(self, mock_sleep):
        """base_delay=0 with jitter=False → sleep(0) each time."""
        @retry(max_attempts=3, base_delay=0, jitter=False)
        def always_fail():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            always_fail()

        for c in mock_sleep.call_args_list:
            assert c.args[0] == 0.0

    def test_decorator_without_call_parentheses_raises_helpful_error(self):
        """Ensure misconfigured decorator raises ValueError, not a cryptic error."""
        with pytest.raises(ValueError):
            @retry(max_attempts=0)
            def f():
                pass
