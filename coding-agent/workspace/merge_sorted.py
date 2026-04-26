"""
merge_sorted.py
---------------
Merges two already-sorted lists into one sorted list without using sort().
"""


def merge_sorted_lists(list1: list, list2: list) -> list:
    """
    Merge two sorted lists into a single sorted list.

    Uses the classic two-pointer / merge technique from Merge Sort:
      - Compare the front elements of both lists.
      - Append the smaller one to the result and advance that pointer.
      - Once one list is exhausted, append the remainder of the other.

    Time  complexity : O(n + m)  — n = len(list1), m = len(list2)
    Space complexity : O(n + m)  — one new result list

    Parameters
    ----------
    list1 : list
        A sorted list of comparable elements.
    list2 : list
        A sorted list of comparable elements.

    Returns
    -------
    list
        A new sorted list containing all elements from both inputs.
    """
    result = []
    i = 0  # pointer for list1
    j = 0  # pointer for list2

    # Compare elements from both lists and append the smaller one
    while i < len(list1) and j < len(list2):
        if list1[i] <= list2[j]:
            result.append(list1[i])
            i += 1
        else:
            result.append(list2[j])
            j += 1

    # Append any remaining elements from list1
    while i < len(list1):
        result.append(list1[i])
        i += 1

    # Append any remaining elements from list2
    while j < len(list2):
        result.append(list2[j])
        j += 1

    return result
