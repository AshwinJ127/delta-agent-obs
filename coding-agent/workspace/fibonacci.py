def fibonacci(n: int, memo: dict = None) -> int:
    """
    Compute the nth Fibonacci number using memoization.

    The Fibonacci sequence is defined as:
        F(0) = 0
        F(1) = 1
        F(n) = F(n-1) + F(n-2)  for n >= 2

    Results are stored in *memo* so that repeated or incremental calls
    (e.g. computing F(10) after F(8)) reuse previously computed values
    instead of recomputing them from scratch.  The core loop is iterative,
    so the function works correctly for arbitrarily large n without hitting
    Python's recursion limit.

    Args:
        n:    The index (0-based) of the Fibonacci number to compute.
              Must be a non-negative integer.
        memo: Optional dictionary used as a persistent cache.  Pass the
              same dict across multiple calls to share cached work:

                  cache = {}
                  fibonacci(100, cache)   # populates cache for F(0)..F(100)
                  fibonacci(101, cache)   # only computes one new value

              When omitted a fresh dict is created and used internally.

    Returns:
        The nth Fibonacci number (a non-negative integer).

    Raises:
        TypeError:  If *n* is not an integer.
        ValueError: If *n* is negative.

    Examples:
        >>> fibonacci(0)
        0
        >>> fibonacci(1)
        1
        >>> fibonacci(10)
        55
        >>> fibonacci(50)
        12586269025
    """
    if not isinstance(n, int):
        raise TypeError(f"n must be an integer, got {type(n).__name__!r}")
    if n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n}")

    if memo is None:
        memo = {}

    # Seed the two base cases into the memo so the loop below is uniform.
    memo.setdefault(0, 0)
    memo.setdefault(1, 1)

    # Fill the memo table iteratively from the lowest un-cached index up to n.
    # If memo already contains n (from a previous call) this loop is a no-op.
    if n not in memo:
        # Find the highest index already cached so we resume from there.
        start = max(k for k in memo if isinstance(k, int))
        for i in range(start + 1, n + 1):
            memo[i] = memo[i - 1] + memo[i - 2]

    return memo[n]
