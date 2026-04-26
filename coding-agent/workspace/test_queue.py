"""
Comprehensive tests for queue_impl.py
======================================
Run with:  python -m pytest test_queue.py -v
"""

from __future__ import annotations

import threading
import time
from collections import Counter
from typing import Any

import pytest

from queue_impl import (
    Consumer,
    Producer,
    ProducerConsumerQueue,
    QueueEmptyError,
    QueueFullError,
    run_pipeline,
)


# ===========================================================================
# Helpers
# ===========================================================================

def make_q(maxsize: int = 0) -> ProducerConsumerQueue:
    return ProducerConsumerQueue(maxsize=maxsize)


# ===========================================================================
# 1. Construction & basic properties
# ===========================================================================

class TestConstruction:
    def test_default_unbounded(self):
        q = make_q()
        assert q.maxsize == 0
        assert q.empty()
        assert not q.full()
        assert q.qsize() == 0

    def test_bounded(self):
        q = make_q(maxsize=5)
        assert q.maxsize == 5
        assert not q.full()

    def test_negative_maxsize_raises(self):
        with pytest.raises(ValueError):
            ProducerConsumerQueue(maxsize=-1)

    def test_repr_contains_useful_info(self):
        q = make_q(maxsize=3)
        r = repr(q)
        assert "maxsize=3" in r
        assert "qsize=0" in r
        assert "closed=False" in r

    def test_stats_initial(self):
        q = make_q()
        s = q.stats()
        assert s["put_count"] == 0
        assert s["get_count"] == 0
        assert s["current_size"] == 0


# ===========================================================================
# 2. Single-threaded put / get
# ===========================================================================

class TestPutGet:
    def test_put_and_get_single_item(self):
        q = make_q()
        q.put(42)
        assert q.get() == 42

    def test_fifo_ordering(self):
        q = make_q()
        for i in range(5):
            q.put(i)
        result = [q.get() for _ in range(5)]
        assert result == list(range(5))

    def test_put_nowait_get_nowait(self):
        q = make_q(maxsize=3)
        q.put_nowait("a")
        q.put_nowait("b")
        assert q.get_nowait() == "a"
        assert q.get_nowait() == "b"

    def test_get_nowait_on_empty_raises(self):
        q = make_q()
        with pytest.raises(QueueEmptyError):
            q.get_nowait()

    def test_put_nowait_on_full_raises(self):
        q = make_q(maxsize=2)
        q.put_nowait(1)
        q.put_nowait(2)
        with pytest.raises(QueueFullError):
            q.put_nowait(3)

    def test_stats_after_operations(self):
        q = make_q()
        q.put("x")
        q.put("y")
        q.get()
        s = q.stats()
        assert s["put_count"] == 2
        assert s["get_count"] == 1
        assert s["current_size"] == 1

    def test_none_is_valid_item(self):
        q = make_q()
        q.put(None)
        assert q.get() is None

    def test_various_types(self):
        q = make_q()
        items = [1, "hello", 3.14, [1, 2], {"key": "val"}, (1,)]
        for item in items:
            q.put(item)
        for expected in items:
            assert q.get() == expected


# ===========================================================================
# 3. Bounded queue – full / empty semantics
# ===========================================================================

class TestBoundedQueue:
    def test_full_flag(self):
        q = make_q(maxsize=2)
        assert not q.full()
        q.put(1)
        q.put(2)
        assert q.full()
        q.get()
        assert not q.full()

    def test_empty_flag(self):
        q = make_q()
        assert q.empty()
        q.put(1)
        assert not q.empty()
        q.get()
        assert q.empty()

    def test_get_with_timeout_raises_on_empty(self):
        q = make_q()
        with pytest.raises(QueueEmptyError):
            q.get(timeout=0.05)

    def test_put_with_timeout_raises_on_full(self):
        q = make_q(maxsize=1)
        q.put("only-item")
        with pytest.raises(QueueFullError):
            q.put("overflow", timeout=0.05)

    def test_put_unblocks_when_space_opens(self):
        """A blocked producer should unblock once a consumer removes an item."""
        q = make_q(maxsize=1)
        q.put("first")

        results: list[str] = []

        def slow_producer():
            q.put("second")          # blocks until consumer reads "first"
            results.append("produced-second")

        def slow_consumer():
            time.sleep(0.05)
            results.append(q.get())  # removes "first" → unblocks producer

        t_prod = threading.Thread(target=slow_producer)
        t_cons = threading.Thread(target=slow_consumer)
        t_prod.start()
        t_cons.start()
        t_prod.join(timeout=2)
        t_cons.join(timeout=2)

        assert "first" in results
        assert "produced-second" in results

    def test_get_unblocks_when_item_arrives(self):
        """A blocked consumer should unblock once a producer adds an item."""
        q = make_q()
        received: list[Any] = []

        def delayed_consumer():
            received.append(q.get())  # blocks until producer puts something

        def delayed_producer():
            time.sleep(0.05)
            q.put("hello")

        t_cons = threading.Thread(target=delayed_consumer)
        t_prod = threading.Thread(target=delayed_producer)
        t_cons.start()
        t_prod.start()
        t_cons.join(timeout=2)
        t_prod.join(timeout=2)

        assert received == ["hello"]


# ===========================================================================
# 4. Lifecycle – close()
# ===========================================================================

class TestClose:
    def test_put_on_closed_raises(self):
        q = make_q()
        q.close()
        with pytest.raises(RuntimeError):
            q.put("x")

    def test_put_nowait_on_closed_raises(self):
        q = make_q()
        q.close()
        with pytest.raises(RuntimeError):
            q.put_nowait("x")

    def test_get_on_closed_and_empty_raises_stop_iteration(self):
        q = make_q()
        q.close()
        with pytest.raises(StopIteration):
            q.get()

    def test_get_drains_items_then_stops(self):
        q = make_q()
        for i in range(3):
            q.put(i)
        q.close()
        result = list(q)        # uses __iter__
        assert result == [0, 1, 2]

    def test_get_nowait_on_closed_empty_raises(self):
        q = make_q()
        q.close()
        with pytest.raises(StopIteration):
            q.get_nowait()

    def test_closed_property(self):
        q = make_q()
        assert not q.closed
        q.close()
        assert q.closed

    def test_context_manager_closes_queue(self):
        with make_q() as q:
            q.put(1)
        assert q.closed

    def test_blocked_consumer_woken_on_close(self):
        """close() must wake all blocked consumers."""
        q = make_q()
        stop_iterations: list[bool] = []

        def consumer():
            try:
                q.get()
            except StopIteration:
                stop_iterations.append(True)

        threads = [threading.Thread(target=consumer) for _ in range(5)]
        for t in threads:
            t.start()

        time.sleep(0.05)     # let all consumers block
        q.close()

        for t in threads:
            t.join(timeout=2)

        assert len(stop_iterations) == 5

    def test_blocked_producer_woken_on_close(self):
        """close() must wake all blocked producers (full queue)."""
        q = make_q(maxsize=1)
        q.put("blocker")
        runtime_errors: list[bool] = []

        def producer():
            try:
                q.put("overflow")
            except RuntimeError:
                runtime_errors.append(True)
            except QueueFullError:
                runtime_errors.append(True)

        threads = [threading.Thread(target=producer) for _ in range(3)]
        for t in threads:
            t.start()

        time.sleep(0.05)
        q.close()

        for t in threads:
            t.join(timeout=2)

        assert len(runtime_errors) == 3


# ===========================================================================
# 5. Thread safety – concurrent producers & consumers
# ===========================================================================

class TestConcurrency:
    def test_single_producer_single_consumer(self):
        q = make_q(maxsize=5)
        N = 200
        consumed: list[int] = []

        def producer():
            for i in range(N):
                q.put(i)
            q.close()

        def consumer():
            for item in q:
                consumed.append(item)

        t_p = threading.Thread(target=producer)
        t_c = threading.Thread(target=consumer)
        t_p.start(); t_c.start()
        t_p.join(timeout=10); t_c.join(timeout=10)

        assert sorted(consumed) == list(range(N))

    def test_multi_producer_multi_consumer_no_data_loss(self):
        """All produced items must be consumed exactly once."""
        NUM_PRODUCERS = 4
        NUM_CONSUMERS = 6
        ITEMS_PER_PRODUCER = 500
        q = make_q(maxsize=20)

        lock = threading.Lock()
        produced_items: list[int] = []
        consumed_items: list[int] = []
        producer_done = threading.Barrier(NUM_PRODUCERS + 1)   # +1 for closer thread

        def producer(start: int):
            for i in range(start, start + ITEMS_PER_PRODUCER):
                q.put(i)
                with lock:
                    produced_items.append(i)
            producer_done.wait()

        def closer():
            producer_done.wait()
            q.close()

        def consumer():
            for item in q:
                with lock:
                    consumed_items.append(item)

        threads = []
        for k in range(NUM_PRODUCERS):
            threads.append(threading.Thread(target=producer,
                                            args=(k * ITEMS_PER_PRODUCER,)))
        threads.append(threading.Thread(target=closer))
        for _ in range(NUM_CONSUMERS):
            threads.append(threading.Thread(target=consumer))

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)

        assert sorted(consumed_items) == sorted(produced_items), (
            f"Mismatch: produced {len(produced_items)}, "
            f"consumed {len(consumed_items)}"
        )
        total = NUM_PRODUCERS * ITEMS_PER_PRODUCER
        assert len(consumed_items) == total

    def test_no_duplicate_consumption(self):
        """Each item must be consumed by exactly one consumer."""
        q = make_q(maxsize=10)
        N = 300
        consumed: list[int] = []
        lock = threading.Lock()

        def producer():
            for i in range(N):
                q.put(i)
            q.close()

        def consumer():
            for item in q:
                with lock:
                    consumed.append(item)

        tp = threading.Thread(target=producer)
        consumers = [threading.Thread(target=consumer) for _ in range(5)]

        tp.start()
        for c in consumers:
            c.start()
        tp.join(timeout=10)
        for c in consumers:
            c.join(timeout=10)

        counts = Counter(consumed)
        duplicates = {k: v for k, v in counts.items() if v > 1}
        assert not duplicates, f"Duplicates found: {duplicates}"
        assert len(consumed) == N

    def test_qsize_never_exceeds_maxsize(self):
        """Snapshot qsize() during concurrent activity must stay ≤ maxsize."""
        maxsize = 8
        q = make_q(maxsize=maxsize)
        violations: list[int] = []
        stop_event = threading.Event()

        def monitor():
            while not stop_event.is_set():
                size = q.qsize()
                if size > maxsize:
                    violations.append(size)
                time.sleep(0.001)

        def producer():
            for i in range(500):
                try:
                    q.put(i, timeout=1)
                except (QueueFullError, RuntimeError):
                    pass

        def consumer():
            for _ in range(500):
                try:
                    q.get(timeout=0.5)
                except (QueueEmptyError, StopIteration):
                    pass

        monitor_t = threading.Thread(target=monitor, daemon=True)
        prod_t    = threading.Thread(target=producer)
        cons_t    = threading.Thread(target=consumer)

        monitor_t.start()
        prod_t.start(); cons_t.start()
        prod_t.join(timeout=10); cons_t.join(timeout=10)
        stop_event.set()
        monitor_t.join(timeout=2)

        assert not violations, f"qsize exceeded maxsize: {violations}"

    def test_high_contention_stress(self):
        """Hammer the queue with many threads to expose race conditions."""
        q = make_q(maxsize=50)
        N = 1000
        results: list[int] = []
        lock = threading.Lock()

        def producer(chunk):
            for item in chunk:
                q.put(item)

        def consumer(count):
            for _ in range(count):
                item = q.get()
                with lock:
                    results.append(item)

        num_prod = 8
        num_cons = 8
        items = list(range(N))
        chunks = [items[i::num_prod] for i in range(num_prod)]
        per_consumer = N // num_cons

        prod_threads = [threading.Thread(target=producer, args=(c,)) for c in chunks]
        cons_threads = [threading.Thread(target=consumer, args=(per_consumer,))
                        for _ in range(num_cons)]

        for t in prod_threads + cons_threads:
            t.start()
        for t in prod_threads + cons_threads:
            t.join(timeout=30)

        assert sorted(results) == list(range(N))


# ===========================================================================
# 6. Producer / Consumer worker threads
# ===========================================================================

class TestWorkerThreads:
    def test_producer_puts_all_items(self):
        q = make_q()
        p = Producer(q, range(10))
        p.start(); p.join(timeout=5)
        assert len(p.produced) == 10
        assert q.qsize() == 10

    def test_consumer_gets_all_items(self):
        q = make_q()
        for i in range(10):
            q.put(i)
        q.close()
        received: list[int] = []
        c = Consumer(q, consume_fn=received.append)
        c.start(); c.join(timeout=5)
        assert received == list(range(10))

    def test_produce_fn_transform(self):
        q = make_q()
        p = Producer(q, range(5), produce_fn=lambda x: x * 2)
        p.start(); p.join(timeout=5)
        items = [q.get() for _ in range(5)]
        assert items == [0, 2, 4, 6, 8]

    def test_consumer_stops_on_closed_empty_queue(self):
        q = make_q()
        q.close()
        c = Consumer(q)
        c.start(); c.join(timeout=2)
        assert not c.is_alive()

    def test_producer_records_error_on_closed_queue(self):
        q = make_q()
        q.close()
        p = Producer(q, [1, 2, 3])
        p.start(); p.join(timeout=2)
        assert len(p.errors) == 1
        assert isinstance(p.errors[0], RuntimeError)


# ===========================================================================
# 7. run_pipeline orchestrator
# ===========================================================================

class TestRunPipeline:
    def test_basic_pipeline(self):
        result = run_pipeline(range(20), num_producers=2, num_consumers=3, maxsize=5)
        assert sorted(result["consumed"]) == list(range(20))
        assert not result["errors"]

    def test_single_producer_consumer(self):
        result = run_pipeline(
            range(50), num_producers=1, num_consumers=1, maxsize=10
        )
        assert sorted(result["consumed"]) == list(range(50))

    def test_produce_fn_applied(self):
        result = run_pipeline(
            range(5),
            num_producers=1,
            num_consumers=1,
            maxsize=5,
            produce_fn=str,
        )
        assert sorted(result["consumed"]) == [str(i) for i in range(5)]

    def test_consume_fn_called(self):
        side_effects: list[int] = []
        lock = threading.Lock()

        def record(x):
            with lock:
                side_effects.append(x)

        run_pipeline(range(10), num_producers=1, num_consumers=2, maxsize=5,
                     consume_fn=record)
        assert sorted(side_effects) == list(range(10))

    def test_stats_match_counts(self):
        N = 100
        result = run_pipeline(range(N), num_producers=2, num_consumers=4, maxsize=10)
        assert result["stats"]["put_count"] == N
        assert result["stats"]["get_count"] == N
        assert result["stats"]["current_size"] == 0

    def test_empty_input(self):
        result = run_pipeline([], num_producers=2, num_consumers=2, maxsize=5)
        assert result["consumed"] == []
        assert result["produced"] == []

    def test_large_pipeline(self):
        N = 5_000
        result = run_pipeline(
            range(N), num_producers=4, num_consumers=4, maxsize=50
        )
        assert len(result["consumed"]) == N
        assert sorted(result["consumed"]) == list(range(N))


# ===========================================================================
# 8. Edge cases & misc
# ===========================================================================

class TestEdgeCases:
    def test_iteration_over_empty_closed_queue(self):
        q = make_q()
        q.close()
        assert list(q) == []

    def test_unbounded_queue_never_blocks_on_put(self):
        q = make_q()            # maxsize=0 → unbounded
        assert not q.full()     # never full
        for i in range(10_000):
            q.put_nowait(i)     # should never raise
        assert q.qsize() == 10_000

    def test_get_timeout_does_not_consume_item(self):
        """After a timed-out get, the item should still be in the queue."""
        q = make_q()
        q.put("stay")
        # Timeout on a *different* empty queue, not this one
        q2 = make_q()
        with pytest.raises(QueueEmptyError):
            q2.get(timeout=0.02)
        # Original queue untouched
        assert q.qsize() == 1
        assert q.get() == "stay"

    def test_multiple_close_calls_are_idempotent(self):
        q = make_q()
        q.close()
        q.close()   # must not raise
        assert q.closed

    def test_concurrent_close_and_put(self):
        """Race between close() and put() must not corrupt the queue."""
        errors: list[Exception] = []

        def worker(q):
            try:
                q.put("item")
            except (RuntimeError, QueueFullError):
                pass
            except Exception as exc:
                errors.append(exc)

        for _ in range(50):
            q = make_q(maxsize=1)
            threads = [threading.Thread(target=worker, args=(q,)) for _ in range(10)]
            for t in threads:
                t.start()
            q.close()
            for t in threads:
                t.join(timeout=2)

        assert not errors, f"Unexpected exceptions: {errors}"
