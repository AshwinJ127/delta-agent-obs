"""
Comprehensive tests for the BinarySearchTree implementation.
"""

import pytest
from bst import BinarySearchTree


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_tree(*values):
    """Create a BST pre-loaded with *values*."""
    bst = BinarySearchTree()
    for v in values:
        bst.insert(v)
    return bst


# ---------------------------------------------------------------------------
# Empty tree
# ---------------------------------------------------------------------------

class TestEmptyTree:
    def test_inorder_empty(self):
        bst = BinarySearchTree()
        assert bst.inorder() == []

    def test_search_empty(self):
        bst = BinarySearchTree()
        assert bst.search(10) is False


# ---------------------------------------------------------------------------
# Insert
# ---------------------------------------------------------------------------

class TestInsert:
    def test_single_insert(self):
        bst = build_tree(5)
        assert bst.inorder() == [5]

    def test_multiple_inserts_sorted(self):
        bst = build_tree(5, 3, 7, 1, 4, 6, 8)
        assert bst.inorder() == [1, 3, 4, 5, 6, 7, 8]

    def test_insert_ascending_order(self):
        """Inserting in sorted order creates a right-skewed tree; traversal still correct."""
        bst = build_tree(1, 2, 3, 4, 5)
        assert bst.inorder() == [1, 2, 3, 4, 5]

    def test_insert_descending_order(self):
        """Inserting in reverse order creates a left-skewed tree; traversal still correct."""
        bst = build_tree(5, 4, 3, 2, 1)
        assert bst.inorder() == [1, 2, 3, 4, 5]

    def test_duplicate_values_ignored(self):
        """Inserting duplicate values should not change the tree."""
        bst = build_tree(5, 3, 7)
        bst.insert(3)
        bst.insert(7)
        bst.insert(5)
        assert bst.inorder() == [3, 5, 7]

    def test_negative_values(self):
        bst = build_tree(-10, -3, -7, 0, 5)
        assert bst.inorder() == [-10, -7, -3, 0, 5]

    def test_mixed_values(self):
        bst = build_tree(0, -5, 5, -10, -1, 1, 10)
        assert bst.inorder() == [-10, -5, -1, 0, 1, 5, 10]


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

class TestSearch:
    def test_search_root(self):
        bst = build_tree(10)
        assert bst.search(10) is True

    def test_search_left_child(self):
        bst = build_tree(10, 5, 15)
        assert bst.search(5) is True

    def test_search_right_child(self):
        bst = build_tree(10, 5, 15)
        assert bst.search(15) is True

    def test_search_deep_node(self):
        bst = build_tree(10, 5, 15, 3, 7, 12, 20)
        assert bst.search(12) is True
        assert bst.search(3) is True
        assert bst.search(20) is True

    def test_search_missing_value(self):
        bst = build_tree(10, 5, 15)
        assert bst.search(99) is False

    def test_search_negative(self):
        bst = build_tree(-5, -10, 0)
        assert bst.search(-10) is True
        assert bst.search(-5) is True
        assert bst.search(0) is True
        assert bst.search(1) is False


# ---------------------------------------------------------------------------
# In-order traversal
# ---------------------------------------------------------------------------

class TestInorder:
    def test_inorder_single_node(self):
        bst = build_tree(42)
        assert bst.inorder() == [42]

    def test_inorder_returns_sorted(self):
        import random
        values = random.sample(range(-100, 100), 30)
        bst = build_tree(*values)
        assert bst.inorder() == sorted(set(values))

    def test_inorder_does_not_mutate_tree(self):
        bst = build_tree(5, 3, 7)
        _ = bst.inorder()
        assert bst.inorder() == [3, 5, 7]  # calling twice gives same result


# ---------------------------------------------------------------------------
# Integration
# ---------------------------------------------------------------------------

class TestIntegration:
    def test_insert_then_search(self):
        bst = BinarySearchTree()
        for v in [50, 25, 75, 10, 30, 60, 80]:
            bst.insert(v)
        for v in [50, 25, 75, 10, 30, 60, 80]:
            assert bst.search(v) is True
        for v in [0, 15, 40, 55, 90]:
            assert bst.search(v) is False

    def test_large_tree_inorder(self):
        values = list(range(1, 101))
        import random
        shuffled = values[:]
        random.shuffle(shuffled)
        bst = build_tree(*shuffled)
        assert bst.inorder() == values  # 1 … 100 in order
