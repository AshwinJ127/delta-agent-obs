"""
Merge Sort Implementation in Python
------------------------------------
Merge sort is a classic divide-and-conquer sorting algorithm with guaranteed
O(n log n) time complexity in all cases and O(n) auxiliary space.

Algorithm overview:
  1. Divide  – split the list in half recursively until each sub-list has ≤ 1 element.
  2. Conquer – a single-element list is already sorted (base case).
  3. Combine – merge two sorted sub-lists into one sorted list.
"""

from typing import List


# ---------------------------------------------------------------------------
# Core implementation
# ---------------------------------------------------------------------------

def merge_sort(arr: List) -> List:
    """Return a new sorted list produced by merge sort.

    The original list is *not* mutated.

    Args:
        arr: Any list whose elements support the ``<`` (less-than) operator.

    Returns:
        A new list containing the same elements in ascending order.

    Time complexity:  O(n log n) — all cases
    Space complexity: O(n)       — auxiliary arrays during merging
    """
    # Base case: a list of 0 or 1 element is already sorted
    if len(arr) <= 1:
        return list(arr)          # return a copy so the original stays intact

    # ── Divide ──────────────────────────────────────────────────────────────
    mid = len(arr) // 2
    left  = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])

    # ── Combine ─────────────────────────────────────────────────────────────
    return _merge(left, right)


def _merge(left: List, right: List) -> List:
    """Merge two sorted lists into a single sorted list.

    Args:
        left:  A sorted list.
        right: A sorted list.

    Returns:
        A new sorted list containing all elements from both inputs.
    """
    merged = []
    i = j = 0

    # Compare the front elements of each half and take the smaller one
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:   # stable: equal elements from 'left' come first
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    # Append whatever remains (at most one of these will be non-empty)
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


# ---------------------------------------------------------------------------
# In-place variant (sorts the list directly without creating a new one)
# ---------------------------------------------------------------------------

def merge_sort_inplace(arr: List, lo: int = 0, hi: int = None) -> None:
    """Sort *arr* in-place using merge sort (modifies the list directly).

    Args:
        arr: The list to sort (mutated in-place).
        lo:  Start index of the sub-array to sort (default 0).
        hi:  Exclusive end index of the sub-array to sort (default len(arr)).
    """
    if hi is None:
        hi = len(arr)

    if hi - lo <= 1:              # 0 or 1 element — already sorted
        return

    mid = (lo + hi) // 2
    merge_sort_inplace(arr, lo, mid)
    merge_sort_inplace(arr, mid, hi)
    _merge_inplace(arr, lo, mid, hi)


def _merge_inplace(arr: List, lo: int, mid: int, hi: int) -> None:
    """Merge arr[lo:mid] and arr[mid:hi] back into arr[lo:hi] in sorted order."""
    left  = arr[lo:mid]           # temporary copies of each half
    right = arr[mid:hi]

    i = j = 0
    k = lo

    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            arr[k] = left[i];  i += 1
        else:
            arr[k] = right[j]; j += 1
        k += 1

    while i < len(left):
        arr[k] = left[i];  i += 1;  k += 1

    while j < len(right):
        arr[k] = right[j]; j += 1;  k += 1
