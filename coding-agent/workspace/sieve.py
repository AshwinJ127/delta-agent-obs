def sieve_of_eratosthenes(n: int) -> list[int]:
    """
    Find all prime numbers up to and including n using the Sieve of Eratosthenes.

    Algorithm overview:
      1. Create a boolean list `is_prime[0..n]`, initially all True.
      2. Mark 0 and 1 as not prime.
      3. For every number p starting at 2, if p is still marked prime,
         mark all multiples of p (starting at p*p) as not prime.
      4. Collect every index that is still marked True.

    Args:
        n: Upper bound (inclusive). Must be a non-negative integer.

    Returns:
        A sorted list of all prime numbers in the range [2, n].

    Raises:
        TypeError:  If n is not an integer.
        ValueError: If n is negative.
    """
    if not isinstance(n, int):
        raise TypeError(f"n must be an integer, got {type(n).__name__!r}")
    if n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n}")

    if n < 2:
        return []

    # Initialise every position as a candidate prime
    is_prime = bytearray([1]) * (n + 1)
    is_prime[0] = 0
    is_prime[1] = 0

    p = 2
    while p * p <= n:
        if is_prime[p]:
            # Strike out multiples of p beginning at p²
            is_prime[p * p : n + 1 : p] = bytearray(len(range(p * p, n + 1, p)))
        p += 1

    return [i for i, flag in enumerate(is_prime) if flag]
