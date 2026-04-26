"""
Comprehensive tests for the Stack class.
"""

import pytest
from stack import Stack


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def empty_stack():
    """Return a brand-new, empty Stack."""
    return Stack()


@pytest.fixture
def populated_stack():
    """Return a Stack that already contains three integers (bottom→top: 1,2,3)."""
    s = Stack()
    for value in (1, 2, 3):
        s.push(value)
    return s


# ---------------------------------------------------------------------------
# is_empty
# ---------------------------------------------------------------------------

class TestIsEmpty:
    def test_new_stack_is_empty(self, empty_stack):
        assert empty_stack.is_empty() is True

    def test_stack_not_empty_after_push(self, empty_stack):
        empty_stack.push(42)
        assert empty_stack.is_empty() is False

    def test_stack_empty_after_all_items_popped(self, populated_stack):
        populated_stack.pop()
        populated_stack.pop()
        populated_stack.pop()
        assert populated_stack.is_empty() is True


# ---------------------------------------------------------------------------
# push
# ---------------------------------------------------------------------------

class TestPush:
    def test_push_increases_length(self, empty_stack):
        empty_stack.push("a")
        assert len(empty_stack) == 1

    def test_push_multiple_increases_length(self, empty_stack):
        for i in range(5):
            empty_stack.push(i)
        assert len(empty_stack) == 5

    def test_push_none_is_valid(self, empty_stack):
        empty_stack.push(None)
        assert len(empty_stack) == 1
        assert empty_stack.peek() is None

    def test_push_various_types(self, empty_stack):
        """Stack must accept items of any type."""
        items = [1, "hello", 3.14, [1, 2], {"key": "value"}]
        for item in items:
            empty_stack.push(item)
        assert len(empty_stack) == len(items)


# ---------------------------------------------------------------------------
# pop
# ---------------------------------------------------------------------------

class TestPop:
    def test_pop_returns_last_pushed_item(self, empty_stack):
        empty_stack.push(10)
        empty_stack.push(20)
        assert empty_stack.pop() == 20

    def test_pop_lifo_order(self, populated_stack):
        """Items must come back in Last-In, First-Out order."""
        assert populated_stack.pop() == 3
        assert populated_stack.pop() == 2
        assert populated_stack.pop() == 1

    def test_pop_decreases_length(self, populated_stack):
        populated_stack.pop()
        assert len(populated_stack) == 2

    def test_pop_until_empty(self, populated_stack):
        while not populated_stack.is_empty():
            populated_stack.pop()
        assert len(populated_stack) == 0

    def test_pop_empty_stack_raises(self, empty_stack):
        with pytest.raises(IndexError, match="empty stack"):
            empty_stack.pop()

    def test_pop_after_full_drain_raises(self, populated_stack):
        for _ in range(3):
            populated_stack.pop()
        with pytest.raises(IndexError):
            populated_stack.pop()


# ---------------------------------------------------------------------------
# peek
# ---------------------------------------------------------------------------

class TestPeek:
    def test_peek_returns_top_item(self, populated_stack):
        assert populated_stack.peek() == 3

    def test_peek_does_not_remove_item(self, populated_stack):
        populated_stack.peek()
        assert len(populated_stack) == 3

    def test_peek_reflects_latest_push(self, empty_stack):
        empty_stack.push("first")
        empty_stack.push("second")
        assert empty_stack.peek() == "second"

    def test_peek_after_pop_shows_new_top(self, populated_stack):
        populated_stack.pop()           # removes 3
        assert populated_stack.peek() == 2

    def test_peek_empty_stack_raises(self, empty_stack):
        with pytest.raises(IndexError, match="empty stack"):
            empty_stack.peek()


# ---------------------------------------------------------------------------
# __len__
# ---------------------------------------------------------------------------

class TestLen:
    def test_len_empty(self, empty_stack):
        assert len(empty_stack) == 0

    def test_len_after_pushes(self, empty_stack):
        empty_stack.push(1)
        empty_stack.push(2)
        assert len(empty_stack) == 2

    def test_len_after_push_and_pop(self, empty_stack):
        empty_stack.push(1)
        empty_stack.push(2)
        empty_stack.pop()
        assert len(empty_stack) == 1


# ---------------------------------------------------------------------------
# __repr__
# ---------------------------------------------------------------------------

class TestRepr:
    def test_repr_empty(self, empty_stack):
        assert repr(empty_stack) == "Stack([])  ← top"

    def test_repr_with_items(self, empty_stack):
        empty_stack.push(1)
        empty_stack.push(2)
        assert repr(empty_stack) == "Stack([1, 2])  ← top"


# ---------------------------------------------------------------------------
# Integration / edge-case scenarios
# ---------------------------------------------------------------------------

class TestIntegration:
    def test_push_pop_interleaved(self):
        """Interleaving pushes and pops must preserve LIFO semantics."""
        s = Stack()
        s.push(1)
        s.push(2)
        assert s.pop() == 2
        s.push(3)
        assert s.pop() == 3
        assert s.pop() == 1
        assert s.is_empty()

    def test_single_element_peek_then_pop(self):
        s = Stack()
        s.push("only")
        assert s.peek() == "only"
        assert s.pop() == "only"
        assert s.is_empty()

    def test_large_number_of_pushes(self):
        s = Stack()
        n = 10_000
        for i in range(n):
            s.push(i)
        assert len(s) == n
        assert s.peek() == n - 1

    def test_large_number_of_pops(self):
        s = Stack()
        n = 10_000
        for i in range(n):
            s.push(i)
        for expected in range(n - 1, -1, -1):
            assert s.pop() == expected
        assert s.is_empty()

    def test_reuse_after_drain(self):
        """A fully drained stack must behave identically to a fresh one."""
        s = Stack()
        s.push(99)
        s.pop()
        # Now reuse
        s.push("new")
        assert s.peek() == "new"
        assert len(s) == 1
