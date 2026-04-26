"""
test_merge_sorted.py
--------------------
Comprehensive tests for merge_sorted_lists().
"""

import unittest
from merge_sorted import merge_sorted_lists


class TestMergeSortedLists(unittest.TestCase):

    # ------------------------------------------------------------------
    # Basic / happy-path cases
    # ------------------------------------------------------------------

    def test_basic_integers(self):
        """Two normal integer lists merge correctly."""
        self.assertEqual(merge_sorted_lists([1, 3, 5], [2, 4, 6]),
                         [1, 2, 3, 4, 5, 6])

    def test_basic_integers_unequal_length(self):
        """Lists of different lengths merge correctly."""
        self.assertEqual(merge_sorted_lists([1, 2, 3], [4, 5, 6, 7, 8]),
                         [1, 2, 3, 4, 5, 6, 7, 8])

    def test_first_list_all_smaller(self):
        """All elements of list1 come before all elements of list2."""
        self.assertEqual(merge_sorted_lists([1, 2, 3], [10, 20, 30]),
                         [1, 2, 3, 10, 20, 30])

    def test_second_list_all_smaller(self):
        """All elements of list2 come before all elements of list1."""
        self.assertEqual(merge_sorted_lists([10, 20, 30], [1, 2, 3]),
                         [1, 2, 3, 10, 20, 30])

    def test_interleaved_elements(self):
        """Elements from both lists interleave in the result."""
        self.assertEqual(merge_sorted_lists([1, 4, 7], [2, 3, 8]),
                         [1, 2, 3, 4, 7, 8])

    # ------------------------------------------------------------------
    # Duplicate values
    # ------------------------------------------------------------------

    def test_duplicate_values_same_list(self):
        """Duplicates within a single list are preserved."""
        self.assertEqual(merge_sorted_lists([1, 1, 3], [1, 2]),
                         [1, 1, 1, 2, 3])

    def test_duplicate_values_across_lists(self):
        """Identical values across both lists all appear in the result."""
        self.assertEqual(merge_sorted_lists([2, 4, 6], [2, 4, 6]),
                         [2, 2, 4, 4, 6, 6])

    def test_all_same_value(self):
        """Every element in both lists is identical."""
        self.assertEqual(merge_sorted_lists([5, 5, 5], [5, 5]),
                         [5, 5, 5, 5, 5])

    # ------------------------------------------------------------------
    # Edge cases — empty lists
    # ------------------------------------------------------------------

    def test_both_empty(self):
        """Merging two empty lists yields an empty list."""
        self.assertEqual(merge_sorted_lists([], []), [])

    def test_first_empty(self):
        """Merging an empty list with a non-empty list returns a copy of the non-empty list."""
        self.assertEqual(merge_sorted_lists([], [1, 2, 3]), [1, 2, 3])

    def test_second_empty(self):
        """Merging a non-empty list with an empty list returns a copy of the non-empty list."""
        self.assertEqual(merge_sorted_lists([1, 2, 3], []), [1, 2, 3])

    # ------------------------------------------------------------------
    # Edge cases — single element
    # ------------------------------------------------------------------

    def test_single_element_each(self):
        """One element per list, first is smaller."""
        self.assertEqual(merge_sorted_lists([1], [2]), [1, 2])

    def test_single_element_each_reversed(self):
        """One element per list, second is smaller."""
        self.assertEqual(merge_sorted_lists([2], [1]), [1, 2])

    def test_single_element_each_equal(self):
        """One element per list, both equal."""
        self.assertEqual(merge_sorted_lists([3], [3]), [3, 3])

    def test_single_element_vs_many(self):
        """Single-element list merged with a longer list."""
        self.assertEqual(merge_sorted_lists([5], [1, 3, 7, 9]),
                         [1, 3, 5, 7, 9])

    # ------------------------------------------------------------------
    # Negative numbers and floats
    # ------------------------------------------------------------------

    def test_negative_numbers(self):
        """Lists containing negative integers merge correctly."""
        self.assertEqual(merge_sorted_lists([-5, -3, -1], [-4, -2, 0]),
                         [-5, -4, -3, -2, -1, 0])

    def test_mixed_negative_positive(self):
        """Lists spanning negative and positive ranges."""
        self.assertEqual(merge_sorted_lists([-3, 0, 4], [-1, 2, 5]),
                         [-3, -1, 0, 2, 4, 5])

    def test_float_values(self):
        """Floating-point numbers are merged correctly."""
        self.assertEqual(merge_sorted_lists([1.1, 2.5, 3.8], [1.5, 2.5, 4.0]),
                         [1.1, 1.5, 2.5, 2.5, 3.8, 4.0])

    # ------------------------------------------------------------------
    # Strings
    # ------------------------------------------------------------------

    def test_strings(self):
        """Sorted lists of strings merge lexicographically."""
        self.assertEqual(merge_sorted_lists(['apple', 'cherry', 'fig'],
                                            ['banana', 'date', 'grape']),
                         ['apple', 'banana', 'cherry', 'date', 'fig', 'grape'])

    # ------------------------------------------------------------------
    # Result is a new list (no mutation of inputs)
    # ------------------------------------------------------------------

    def test_does_not_mutate_inputs(self):
        """The original lists must remain unchanged after merging."""
        a = [1, 3, 5]
        b = [2, 4, 6]
        _ = merge_sorted_lists(a, b)
        self.assertEqual(a, [1, 3, 5])
        self.assertEqual(b, [2, 4, 6])

    def test_returns_new_list(self):
        """The returned list is a distinct object from both inputs."""
        a = [1, 2]
        b = [3, 4]
        result = merge_sorted_lists(a, b)
        self.assertIsNot(result, a)
        self.assertIsNot(result, b)

    # ------------------------------------------------------------------
    # Correctness via sorted() as an oracle
    # ------------------------------------------------------------------

    def test_large_lists_oracle(self):
        """Compare result against sorted(list1 + list2) for larger inputs."""
        import random
        random.seed(42)
        a = sorted(random.randint(-1000, 1000) for _ in range(500))
        b = sorted(random.randint(-1000, 1000) for _ in range(500))
        self.assertEqual(merge_sorted_lists(a, b), sorted(a + b))

    def test_result_length(self):
        """Result always contains exactly len(list1) + len(list2) elements."""
        a = [1, 3, 5, 7]
        b = [2, 4, 6]
        result = merge_sorted_lists(a, b)
        self.assertEqual(len(result), len(a) + len(b))


if __name__ == "__main__":
    unittest.main(verbosity=2)
