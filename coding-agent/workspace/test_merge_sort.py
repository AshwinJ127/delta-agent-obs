"""
Tests for merge_sort.py
------------------------
Covers both the functional (merge_sort) and in-place (merge_sort_inplace)
variants across a wide range of scenarios.
"""

import random
import unittest

from merge_sort import merge_sort, merge_sort_inplace


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def inplace_sorted(arr):
    """Run merge_sort_inplace and return the mutated list (convenience wrapper)."""
    result = list(arr)            # work on a copy so the original test data is safe
    merge_sort_inplace(result)
    return result


# ---------------------------------------------------------------------------
# Test suite
# ---------------------------------------------------------------------------

class TestMergeSortBasic(unittest.TestCase):
    """Fundamental correctness tests."""

    # ── Empty / trivial inputs ───────────────────────────────────────────────

    def test_empty_list(self):
        self.assertEqual(merge_sort([]), [])

    def test_single_element(self):
        self.assertEqual(merge_sort([42]), [42])

    def test_two_elements_sorted(self):
        self.assertEqual(merge_sort([1, 2]), [1, 2])

    def test_two_elements_unsorted(self):
        self.assertEqual(merge_sort([2, 1]), [1, 2])

    # ── Already-sorted inputs ────────────────────────────────────────────────

    def test_already_sorted(self):
        arr = [1, 2, 3, 4, 5]
        self.assertEqual(merge_sort(arr), [1, 2, 3, 4, 5])

    def test_reverse_sorted(self):
        arr = [5, 4, 3, 2, 1]
        self.assertEqual(merge_sort(arr), [1, 2, 3, 4, 5])

    # ── Duplicates ───────────────────────────────────────────────────────────

    def test_all_identical(self):
        arr = [7, 7, 7, 7]
        self.assertEqual(merge_sort(arr), [7, 7, 7, 7])

    def test_some_duplicates(self):
        arr = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3]
        self.assertEqual(merge_sort(arr), sorted(arr))

    # ── Negative numbers ─────────────────────────────────────────────────────

    def test_all_negative(self):
        arr = [-3, -1, -4, -1, -5]
        self.assertEqual(merge_sort(arr), sorted(arr))

    def test_mixed_sign(self):
        arr = [-10, 5, -3, 0, 8, -1, 2]
        self.assertEqual(merge_sort(arr), sorted(arr))

    # ── Floats ───────────────────────────────────────────────────────────────

    def test_floats(self):
        arr = [3.14, 2.71, 1.41, 1.73, 0.57]
        self.assertEqual(merge_sort(arr), sorted(arr))

    def test_mixed_int_float(self):
        arr = [3, 1.5, 2, 0.5, 4.0]
        self.assertEqual(merge_sort(arr), sorted(arr))

    # ── Strings ──────────────────────────────────────────────────────────────

    def test_strings(self):
        arr = ["banana", "apple", "cherry", "date", "avocado"]
        self.assertEqual(merge_sort(arr), sorted(arr))

    def test_single_char_strings(self):
        arr = list("dcba")
        self.assertEqual(merge_sort(arr), list("abcd"))


class TestMergeSortProperties(unittest.TestCase):
    """Property-based style tests using random data."""

    def _check(self, arr):
        """Assert merge_sort output matches Python's built-in sort."""
        self.assertEqual(merge_sort(arr), sorted(arr))

    def test_random_integers_small(self):
        random.seed(0)
        for _ in range(50):
            arr = [random.randint(-100, 100) for _ in range(random.randint(0, 20))]
            self._check(arr)

    def test_random_integers_medium(self):
        random.seed(1)
        arr = [random.randint(-1000, 1000) for _ in range(500)]
        self._check(arr)

    def test_random_integers_large(self):
        random.seed(2)
        arr = [random.randint(-10_000, 10_000) for _ in range(5_000)]
        self._check(arr)

    def test_random_floats(self):
        random.seed(3)
        arr = [random.uniform(-1.0, 1.0) for _ in range(300)]
        self._check(arr)


class TestMergeSortStability(unittest.TestCase):
    """Merge sort is a stable sort — equal keys must preserve original order."""

    def test_stable_sort(self):
        # Each item is (key, insertion_order); equal keys must keep original order.
        arr = [(1, 'a'), (3, 'b'), (2, 'c'), (1, 'd'), (2, 'e')]
        result = merge_sort(arr)
        # Check sorted by first element
        self.assertEqual([x[0] for x in result], [1, 1, 2, 2, 3])
        # Check stability: among equal first elements, original order is preserved
        ones = [x for x in result if x[0] == 1]
        twos = [x for x in result if x[0] == 2]
        self.assertEqual([x[1] for x in ones], ['a', 'd'])
        self.assertEqual([x[1] for x in twos], ['c', 'e'])


class TestMergeSortImmutability(unittest.TestCase):
    """The functional variant must not mutate its input."""

    def test_original_unchanged(self):
        original = [5, 3, 1, 4, 2]
        copy     = list(original)
        merge_sort(original)
        self.assertEqual(original, copy, "merge_sort must not mutate the input list")

    def test_returns_new_list(self):
        arr    = [1, 2, 3]
        result = merge_sort(arr)
        self.assertIsNot(result, arr, "merge_sort must return a NEW list object")


class TestMergeSortInplace(unittest.TestCase):
    """Tests for the in-place variant."""

    def test_empty(self):
        self.assertEqual(inplace_sorted([]), [])

    def test_single(self):
        self.assertEqual(inplace_sorted([99]), [99])

    def test_two_elements(self):
        self.assertEqual(inplace_sorted([2, 1]), [1, 2])

    def test_already_sorted(self):
        self.assertEqual(inplace_sorted([1, 2, 3, 4, 5]), [1, 2, 3, 4, 5])

    def test_reverse_sorted(self):
        self.assertEqual(inplace_sorted([5, 4, 3, 2, 1]), [1, 2, 3, 4, 5])

    def test_duplicates(self):
        arr = [4, 2, 4, 1, 3, 2]
        self.assertEqual(inplace_sorted(arr), sorted(arr))

    def test_negatives(self):
        arr = [-5, -1, -3, -2, -4]
        self.assertEqual(inplace_sorted(arr), sorted(arr))

    def test_random_large(self):
        random.seed(4)
        arr = [random.randint(-500, 500) for _ in range(1_000)]
        self.assertEqual(inplace_sorted(arr), sorted(arr))

    def test_mutates_original(self):
        """merge_sort_inplace must modify the list it receives."""
        arr = [3, 1, 2]
        merge_sort_inplace(arr)
        self.assertEqual(arr, [1, 2, 3])

    def test_partial_sort(self):
        """merge_sort_inplace can sort a sub-range [lo, hi)."""
        arr = [5, 3, 1, 4, 2]
        merge_sort_inplace(arr, lo=1, hi=4)   # sort only indices 1, 2, 3
        self.assertEqual(arr, [5, 1, 3, 4, 2])


class TestEdgeCases(unittest.TestCase):
    """Miscellaneous edge cases."""

    def test_power_of_two_length(self):
        arr = list(range(16, 0, -1))            # 16 … 1
        self.assertEqual(merge_sort(arr), list(range(1, 17)))

    def test_odd_length(self):
        arr = [9, 3, 7, 1, 5]
        self.assertEqual(merge_sort(arr), [1, 3, 5, 7, 9])

    def test_length_one_off_power_of_two(self):
        arr = list(range(17, 0, -1))
        self.assertEqual(merge_sort(arr), list(range(1, 18)))

    def test_many_duplicates_of_two_values(self):
        arr = [1, 0] * 50
        self.assertEqual(merge_sort(arr), [0] * 50 + [1] * 50)

    def test_presorted_large(self):
        arr = list(range(1000))
        self.assertEqual(merge_sort(arr), arr)

    def test_reverse_large(self):
        arr = list(range(999, -1, -1))
        self.assertEqual(merge_sort(arr), list(range(1000)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
