import pytest
from queue_using_two_stacks import QueueUsingTwoStacks


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def make_queue(*items) -> QueueUsingTwoStacks:
    """Return a fresh queue pre-loaded with *items* (left = front)."""
    q = QueueUsingTwoStacks()
    for item in items:
        q.enqueue(item)
    return q


# ─────────────────────────────────────────────
# 1. Initialisation
# ─────────────────────────────────────────────

class TestInit:
    def test_new_queue_is_empty(self):
        assert QueueUsingTwoStacks().is_empty() is True

    def test_new_queue_has_length_zero(self):
        assert len(QueueUsingTwoStacks()) == 0

    def test_repr_empty(self):
        assert repr(QueueUsingTwoStacks()) == "Queue([])"


# ─────────────────────────────────────────────
# 2. Enqueue
# ─────────────────────────────────────────────

class TestEnqueue:
    def test_single_enqueue_makes_queue_non_empty(self):
        q = QueueUsingTwoStacks()
        q.enqueue(1)
        assert not q.is_empty()

    def test_length_grows_with_each_enqueue(self):
        q = QueueUsingTwoStacks()
        for i in range(1, 6):
            q.enqueue(i)
            assert len(q) == i

    def test_enqueue_various_types(self):
        q = QueueUsingTwoStacks()
        q.enqueue("hello")
        q.enqueue(3.14)
        q.enqueue(None)
        q.enqueue([1, 2, 3])
        assert len(q) == 4

    def test_repr_after_enqueue(self):
        q = make_queue(1, 2, 3)
        assert repr(q) == "Queue([1, 2, 3])"


# ─────────────────────────────────────────────
# 3. Dequeue — FIFO order
# ─────────────────────────────────────────────

class TestDequeue:
    def test_fifo_order_three_items(self):
        q = make_queue(1, 2, 3)
        assert q.dequeue() == 1
        assert q.dequeue() == 2
        assert q.dequeue() == 3

    def test_fifo_order_single_item(self):
        q = make_queue(42)
        assert q.dequeue() == 42

    def test_length_shrinks_with_each_dequeue(self):
        q = make_queue(10, 20, 30)
        for expected_len in (2, 1, 0):
            q.dequeue()
            assert len(q) == expected_len

    def test_queue_empty_after_all_dequeued(self):
        q = make_queue(1, 2, 3)
        q.dequeue(); q.dequeue(); q.dequeue()
        assert q.is_empty()

    def test_dequeue_from_empty_raises(self):
        with pytest.raises(IndexError, match="empty queue"):
            QueueUsingTwoStacks().dequeue()

    def test_dequeue_then_enqueue_then_dequeue(self):
        """Interleaved operations must maintain FIFO correctness."""
        q = make_queue(1, 2)
        assert q.dequeue() == 1   # outbox gets [2,1] → pops 1
        q.enqueue(3)              # inbox=[3], outbox=[2]
        assert q.dequeue() == 2   # still pops from outbox
        assert q.dequeue() == 3   # outbox empty → move inbox → pops 3

    def test_dequeue_after_refill(self):
        """Trigger the inbox→outbox transfer more than once."""
        q = QueueUsingTwoStacks()
        # Round 1
        q.enqueue("a"); q.enqueue("b")
        assert q.dequeue() == "a"
        assert q.dequeue() == "b"
        # Round 2  – outbox is now empty; must refill from inbox again
        q.enqueue("c"); q.enqueue("d")
        assert q.dequeue() == "c"
        assert q.dequeue() == "d"


# ─────────────────────────────────────────────
# 4. Peek
# ─────────────────────────────────────────────

class TestPeek:
    def test_peek_returns_front_item(self):
        q = make_queue(10, 20, 30)
        assert q.peek() == 10

    def test_peek_does_not_remove_item(self):
        q = make_queue(10, 20)
        q.peek()
        assert len(q) == 2
        assert q.dequeue() == 10

    def test_peek_empty_raises(self):
        with pytest.raises(IndexError, match="empty queue"):
            QueueUsingTwoStacks().peek()

    def test_peek_after_dequeue(self):
        q = make_queue(1, 2, 3)
        q.dequeue()
        assert q.peek() == 2


# ─────────────────────────────────────────────
# 5. is_empty / __len__
# ─────────────────────────────────────────────

class TestIsEmptyAndLen:
    def test_is_empty_false_when_items_present(self):
        assert make_queue(1).is_empty() is False

    def test_len_correct_after_mixed_operations(self):
        q = QueueUsingTwoStacks()
        q.enqueue(1); q.enqueue(2); q.enqueue(3)  # len=3
        q.dequeue()                                 # len=2
        q.enqueue(4)                                # len=3
        q.dequeue()                                 # len=2
        assert len(q) == 2

    def test_is_empty_after_enqueue_dequeue_cycle(self):
        q = make_queue(99)
        q.dequeue()
        assert q.is_empty()


# ─────────────────────────────────────────────
# 6. __repr__
# ─────────────────────────────────────────────

class TestRepr:
    def test_repr_shows_front_to_back(self):
        q = make_queue("x", "y", "z")
        assert repr(q) == "Queue(['x', 'y', 'z'])"

    def test_repr_after_partial_dequeue(self):
        q = make_queue(1, 2, 3)
        q.dequeue()                      # moves inbox→outbox, pops 1
        assert repr(q) == "Queue([2, 3])"

    def test_repr_after_interleaved_ops(self):
        q = make_queue(1, 2)
        q.dequeue()          # outbox=[2]
        q.enqueue(3)         # inbox=[3]
        # front=2, back=3
        assert repr(q) == "Queue([2, 3])"


# ─────────────────────────────────────────────
# 7. Large / stress test
# ─────────────────────────────────────────────

class TestStress:
    def test_fifo_order_large(self):
        n = 10_000
        q = QueueUsingTwoStacks()
        for i in range(n):
            q.enqueue(i)
        result = [q.dequeue() for _ in range(n)]
        assert result == list(range(n))

    def test_interleaved_large(self):
        """Simulate a realistic stream: enqueue batches, dequeue one-by-one."""
        import collections
        reference = collections.deque()
        q = QueueUsingTwoStacks()

        import random
        random.seed(0)
        for _ in range(2_000):
            # Enqueue a small random batch
            batch = [random.randint(0, 999) for _ in range(random.randint(1, 5))]
            for val in batch:
                q.enqueue(val)
                reference.append(val)
            # Dequeue a random number of items (but not more than available)
            to_remove = random.randint(0, min(len(q), 3))
            for _ in range(to_remove):
                assert q.dequeue() == reference.popleft()

        # Drain the rest
        while reference:
            assert q.dequeue() == reference.popleft()
        assert q.is_empty()
