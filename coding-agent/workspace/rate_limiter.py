"""
Token Bucket Rate Limiter
=========================
A thread-safe implementation of the token bucket algorithm.

How it works
------------
* The bucket holds up to `capacity` tokens.
* Tokens are added continuously at `refill_rate` tokens-per-second.
* Each call to `acquire(n)` tries to consume n tokens atomically.
* If enough tokens are available the call succeeds immediately.
* If not, the caller can optionally block until the tokens arrive.
"""

from __future__ import annotations

import threading
import time
from typing import Optional


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity:
        Maximum number of tokens the bucket can hold (= maximum burst size).
    refill_rate:
        Tokens added to the bucket per second.
    initial_tokens:
        Starting token count.  Defaults to *capacity* (full bucket).
    clock:
        Callable that returns the current time in seconds.  Defaults to
        ``time.monotonic``.  Injecting a fake clock makes unit-testing easy
        without actual sleeping.
    """

    def __init__(
        self,
        capacity: float,
        refill_rate: float,
        initial_tokens: Optional[float] = None,
        clock=None,
    ) -> None:
        if capacity <= 0:
            raise ValueError(f"capacity must be > 0, got {capacity!r}")
        if refill_rate <= 0:
            raise ValueError(f"refill_rate must be > 0, got {refill_rate!r}")

        self._capacity = float(capacity)
        self._refill_rate = float(refill_rate)
        self._tokens = float(capacity if initial_tokens is None else initial_tokens)
        self._clock = clock or time.monotonic
        self._last_refill: float = self._clock()
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    @property
    def capacity(self) -> float:
        return self._capacity

    @property
    def refill_rate(self) -> float:
        return self._refill_rate

    @property
    def tokens(self) -> float:
        """Current token count (after applying any pending refill)."""
        with self._lock:
            self._refill()
            return self._tokens

    def acquire(self, tokens: float = 1.0, block: bool = True, timeout: Optional[float] = None) -> bool:
        """Try to consume *tokens* from the bucket.

        Parameters
        ----------
        tokens:
            Number of tokens to consume (default 1).
        block:
            If *True* (default) and there are not enough tokens, sleep until
            they become available (or until *timeout* elapses).
        timeout:
            Maximum seconds to wait when *block* is *True*.  ``None`` means
            wait forever.

        Returns
        -------
        bool
            ``True`` if the tokens were successfully consumed, ``False`` if
            the request timed out or *block* is *False* and tokens were
            insufficient.

        Raises
        ------
        ValueError
            If *tokens* is not in the range ``(0, capacity]``.
        """
        if tokens <= 0:
            raise ValueError(f"tokens must be > 0, got {tokens!r}")
        if tokens > self._capacity:
            raise ValueError(
                f"tokens ({tokens}) exceeds bucket capacity ({self._capacity}); "
                "a single request can never be satisfied"
            )

        deadline = None if timeout is None else self._clock() + timeout

        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True

                if not block:
                    return False

                # How long until enough tokens accumulate?
                deficit = tokens - self._tokens
                wait = deficit / self._refill_rate

            # Check timeout *before* sleeping
            if deadline is not None:
                remaining = deadline - self._clock()
                if remaining <= 0:
                    return False
                wait = min(wait, remaining)

            time.sleep(wait)

    def try_acquire(self, tokens: float = 1.0) -> bool:
        """Non-blocking acquire.  Convenience alias for ``acquire(block=False)``."""
        return self.acquire(tokens, block=False)

    def reset(self, tokens: Optional[float] = None) -> None:
        """Reset the bucket.

        Parameters
        ----------
        tokens:
            Token count to reset to.  Defaults to full capacity.
        """
        with self._lock:
            self._tokens = float(self._capacity if tokens is None else tokens)
            self._last_refill = self._clock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _refill(self) -> None:
        """Add tokens proportional to the time elapsed since last refill.

        Must be called while holding ``self._lock``.
        """
        now = self._clock()
        elapsed = now - self._last_refill
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + elapsed * self._refill_rate)
            self._last_refill = now

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"RateLimiter(capacity={self._capacity}, "
            f"refill_rate={self._refill_rate}, "
            f"tokens={self._tokens:.3f})"
        )
