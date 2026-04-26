"""
Binary Search Implementation
Returns the index of `target` in a sorted list `arr`, or -1 if not found.
Two flavours are provided:
  - binary_search_iterative  – O(log n) time, O(1) space
  - binary_search_recursive  – O(log n) time, O(log n) space (call stack)
"""


def binary_search_iterative(arr: list, target) -> int:
    """
    Iterative binary search.

    Parameters
    ----------
    arr    : Sorted list of comparable elements.
    target : The value to search for.

    Returns
    -------
    int : Index of `target` in `arr`, or -1 if not present.
    """
    low, high = 0, len(arr) - 1

    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1

    return -1


def binary_search_recursive(arr: list, target, low: int = 0, high: int = None) -> int:
    """
    Recursive binary search.

    Parameters
    ----------
    arr    : Sorted list of comparable elements.
    target : The value to search for.
    low    : Lower bound index (default 0).
    high   : Upper bound index (default len(arr) - 1).

    Returns
    -------
    int : Index of `target` in `arr`, or -1 if not present.
    """
    if high is None:
        high = len(arr) - 1

    if low > high:          # Base case: search space exhausted
        return -1

    mid = (low + high) // 2

    if arr[mid] == target:
        return mid
    elif arr[mid] < target:
        return binary_search_recursive(arr, target, mid + 1, high)
    else:
        return binary_search_recursive(arr, target, low, mid - 1)
