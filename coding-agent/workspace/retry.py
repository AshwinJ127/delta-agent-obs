"""
retry.py
--------
A retry decorator with exponential backoff and jitter.

Usage
-----
@retry(max_attempts=5, base_delay=0.5, max_delay=30.0, exceptions=(IOError,))
def flaky_function():
    ...
"""

import time
import random
import logging
import functools
from typing import Callable, Tuple, Type

logger = logging.getLogger(__name__)


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    on_retry: Callable | None = None,
) -> Callable:
    """
    A decorator that retries a function on failure using exponential backoff
    with optional full jitter.

    Parameters
    ----------
    max_attempts : int
        Total number of attempts (including the first call). Must be >= 1.
    base_delay : float
        Initial delay in seconds before the first retry.
    max_delay : float
        Maximum delay in seconds between retries.
    backoff_factor : float
        Multiplier applied to the delay after each failed attempt.
        Delay for attempt n = min(base_delay * backoff_factor ** (n-1), max_delay)
    jitter : bool
        When True, applies "full jitter" by sampling the sleep time uniformly
        from [0, calculated_delay], which spreads retry storms across clients.
    exceptions : tuple of Exception types
        Only retry when one of these exception types is raised. Any other
        exception propagates immediately.
    on_retry : callable or None
        Optional hook called before every retry with signature:
            on_retry(attempt: int, max_attempts: int, delay: float, exc: Exception)
        Useful for logging / metrics.

    Returns
    -------
    Callable
        The decorated function.

    Raises
    ------
    The last exception raised by the wrapped function after all attempts
    are exhausted, or any exception not listed in `exceptions`.
    """
    if max_attempts < 1:
        raise ValueError(f"max_attempts must be >= 1, got {max_attempts}")
    if base_delay < 0:
        raise ValueError(f"base_delay must be >= 0, got {base_delay}")
    if max_delay < base_delay:
        raise ValueError(f"max_delay ({max_delay}) must be >= base_delay ({base_delay})")
    if backoff_factor < 1:
        raise ValueError(f"backoff_factor must be >= 1, got {backoff_factor}")

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception: BaseException | None = None

            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)

                except exceptions as exc:
                    last_exception = exc

                    if attempt == max_attempts:
                        logger.error(
                            "[retry] %s failed after %d/%d attempts. "
                            "No more retries. Error: %s",
                            func.__qualname__, attempt, max_attempts, exc,
                        )
                        raise

                    # Exponential backoff: base_delay * factor^(attempt-1)
                    calculated_delay = min(
                        base_delay * (backoff_factor ** (attempt - 1)),
                        max_delay,
                    )
                    sleep_time = random.uniform(0, calculated_delay) if jitter else calculated_delay

                    logger.warning(
                        "[retry] %s failed on attempt %d/%d. "
                        "Retrying in %.3fs. Error: %s",
                        func.__qualname__, attempt, max_attempts, sleep_time, exc,
                    )

                    if on_retry is not None:
                        on_retry(attempt, max_attempts, sleep_time, exc)

                    time.sleep(sleep_time)

            # Should never reach here, but satisfies type checkers.
            raise last_exception  # type: ignore[misc]

        return wrapper

    return decorator
