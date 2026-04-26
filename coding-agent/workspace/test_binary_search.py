"""
Tests for binary_search_iterative and binary_search_recursive.

Edge cases covered
──────────────────
1.  Empty list                          → -1
2.  Single-element list  (found)        → 0
3.  Single-element list  (not found)    → -1
4.  Two-element list     (found left)   → 0
5.  Two-element list     (found right)  → 1
6.  Target is the first element         → 0
7.  Target is the last element          → last index
8.  Target is the middle element        → mid index
9.  Target not in list  (too small)     → -1
10. Target not in list  (too large)     → -1
11. Target not in list  (in the gap)    → -1
12. Odd-length list                     → correct index
13. Even-length list                    → correct index
14. All identical elements (found)      → a valid index
15. All identical elements (not found)  → -1
16. Negative numbers                    → correct index
17. Mixed negative and positive         → correct index
18. Floating-point numbers              → correct index
19. Strings                             → correct index
20. Large list (1 000 000 elements)     → correct index / -1
"""

import unittest
from binary_search import binary_search_iterative, binary_search_recursive


# ---------------------------------------------------------------------------
# Helper: run the same logical test against both implementations
# ---------------------------------------------------------------------------

class BinarySearchTestBase:
    """Mixin – subclasses must set self.search to the function under test."""

    # ------------------------------------------------------------------
    # 1. Empty list
    # ------------------------------------------------------------------
    def test_empty_list(self):
        self.assertEqual(self.search([], 5), -1)

    # ------------------------------------------------------------------
    # 2 & 3. Single-element list
    # ------------------------------------------------------------------
    def test_single_element_found(self):
        self.assertEqual(self.search([42], 42), 0)

    def test_single_element_not_found(self):
        self.assertEqual(self.search([42], 7), -1)

    # ------------------------------------------------------------------
    # 4 & 5. Two-element list
    # ------------------------------------------------------------------
    def test_two_elements_found_left(self):
        self.assertEqual(self.search([1, 3], 1), 0)

    def test_two_elements_found_right(self):
        self.assertEqual(self.search([1, 3], 3), 1)

    def test_two_elements_not_found(self):
        self.assertEqual(self.search([1, 3], 2), -1)

    # ------------------------------------------------------------------
    # 6 & 7. First / last element
    # ------------------------------------------------------------------
    def test_target_is_first_element(self):
        arr = [1, 3, 5, 7, 9, 11]
        self.assertEqual(self.search(arr, 1), 0)

    def test_target_is_last_element(self):
        arr = [1, 3, 5, 7, 9, 11]
        self.assertEqual(self.search(arr, 11), 5)

    # ------------------------------------------------------------------
    # 8. Target is the exact middle element
    # ------------------------------------------------------------------
    def test_target_is_middle_element_odd(self):
        arr = [2, 4, 6, 8, 10]         # mid = index 2 → value 6
        self.assertEqual(self.search(arr, 6), 2)

    def test_target_is_middle_element_even(self):
        arr = [1, 3, 5, 7, 9, 11]      # lower-mid = index 2 → value 5
        self.assertEqual(self.search(arr, 5), 2)

    # ------------------------------------------------------------------
    # 9–11. Target not present
    # ------------------------------------------------------------------
    def test_target_smaller_than_all(self):
        self.assertEqual(self.search([10, 20, 30], 5), -1)

    def test_target_larger_than_all(self):
        self.assertEqual(self.search([10, 20, 30], 99), -1)

    def test_target_in_gap(self):
        self.assertEqual(self.search([10, 20, 30], 15), -1)

    # ------------------------------------------------------------------
    # 12 & 13. Odd / even length lists
    # ------------------------------------------------------------------
    def test_odd_length_list(self):
        arr = [1, 3, 5, 7, 9]          # 5 elements
        for idx, val in enumerate(arr):
            self.assertEqual(self.search(arr, val), idx)

    def test_even_length_list(self):
        arr = [2, 4, 6, 8, 10, 12]     # 6 elements
        for idx, val in enumerate(arr):
            self.assertEqual(self.search(arr, val), idx)

    # ------------------------------------------------------------------
    # 14 & 15. All identical elements
    # ------------------------------------------------------------------
    def test_all_identical_found(self):
        arr = [7, 7, 7, 7, 7]
        result = self.search(arr, 7)
        # Any valid index is acceptable
        self.assertIn(result, range(len(arr)))

    def test_all_identical_not_found(self):
        self.assertEqual(self.search([7, 7, 7, 7, 7], 3), -1)

    # ------------------------------------------------------------------
    # 16. Negative numbers
    # ------------------------------------------------------------------
    def test_negative_numbers_found(self):
        arr = [-10, -7, -3, -1]
        self.assertEqual(self.search(arr, -7), 1)
        self.assertEqual(self.search(arr, -10), 0)
        self.assertEqual(self.search(arr, -1), 3)

    def test_negative_numbers_not_found(self):
        self.assertEqual(self.search([-10, -7, -3, -1], -5), -1)

    # ------------------------------------------------------------------
    # 17. Mixed negative and positive
    # ------------------------------------------------------------------
    def test_mixed_negative_positive(self):
        arr = [-5, -3, 0, 2, 4, 8]
        self.assertEqual(self.search(arr, -5), 0)
        self.assertEqual(self.search(arr, 0), 2)
        self.assertEqual(self.search(arr, 8), 5)
        self.assertEqual(self.search(arr, 1), -1)

    # ------------------------------------------------------------------
    # 18. Floating-point numbers
    # ------------------------------------------------------------------
    def test_float_numbers_found(self):
        arr = [1.1, 2.2, 3.3, 4.4, 5.5]
        self.assertEqual(self.search(arr, 3.3), 2)
        self.assertEqual(self.search(arr, 1.1), 0)
        self.assertEqual(self.search(arr, 5.5), 4)

    def test_float_numbers_not_found(self):
        self.assertEqual(self.search([1.1, 2.2, 3.3], 2.5), -1)

    # ------------------------------------------------------------------
    # 19. Strings
    # ------------------------------------------------------------------
    def test_strings_found(self):
        arr = ["apple", "banana", "cherry", "date", "elderberry"]
        self.assertEqual(self.search(arr, "cherry"), 2)
        self.assertEqual(self.search(arr, "apple"), 0)
        self.assertEqual(self.search(arr, "elderberry"), 4)

    def test_strings_not_found(self):
        arr = ["apple", "banana", "cherry"]
        self.assertEqual(self.search(arr, "mango"), -1)

    # ------------------------------------------------------------------
    # 20. Large list
    # ------------------------------------------------------------------
    def test_large_list_found(self):
        arr = list(range(0, 2_000_000, 2))   # 1 000 000 even numbers
        self.assertEqual(self.search(arr, 999_998), 499_999)
        self.assertEqual(self.search(arr, 0), 0)
        self.assertEqual(self.search(arr, 1_999_998), 999_999)

    def test_large_list_not_found(self):
        arr = list(range(0, 2_000_000, 2))   # only even numbers
        self.assertEqual(self.search(arr, 999_999), -1)  # odd → absent


# ---------------------------------------------------------------------------
# Concrete test classes – one per implementation
# ---------------------------------------------------------------------------

class TestIterativeBinarySearch(BinarySearchTestBase, unittest.TestCase):
    def setUp(self):
        self.search = binary_search_iterative


class TestRecursiveBinarySearch(BinarySearchTestBase, unittest.TestCase):
    def setUp(self):
        self.search = binary_search_recursive


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main(verbosity=2)
