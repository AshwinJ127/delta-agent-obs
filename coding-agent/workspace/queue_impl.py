"""
Thread-safe Producer-Consumer Queue
====================================
A bounded FIFO queue built on top of Python's threading primitives
(Lock + Condition variables) — *without* relying on queue.Queue — so
every synchronisation decision is explicit and easy to follow.

Public API
----------
ProducerConsumerQueue   – the queue itself
Producer                – worker thread that feeds the queue
Consumer                – worker thread that drains the queue
run_pipeline            – convenience orchestrator
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from typing import Any, Callable, Iterable, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(threadName)-18s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Core queue
# ---------------------------------------------------------------------------

_SENTINEL = object()          # unique object used as a "no item" marker


class QueueFullError(Exception):
    """Raised by ``put_nowait`` when the queue has reached its capacity."""


class QueueEmptyError(Exception):
    """Raised by ``get_nowait`` when the queue is empty."""


class ProducerConsumerQueue:
    """
    A bounded, thread-safe FIFO queue.

    Parameters
    ----------
    maxsize:
        Maximum number of items the queue may hold at once.
        ``0`` (default) means *unbounded*.

    How it works
    ------------
    Two :class:`threading.Condition` objects share the same underlying
    :class:`threading.Lock`:

    * ``_not_full``  – producers wait here when the queue is full;
                       consumers notify here after removing an item.
    * ``_not_empty`` – consumers wait here when the queue is empty;
                       producers notify here after adding an item.

    Using a single lock for both conditions guarantees that the queue's
    internal state is never observed in a partially-updated form.
    """

    def __init__(self, maxsize: int = 0) -> None:
        if maxsize < 0:
            raise ValueError("maxsize must be >= 0")

        self._maxsize = maxsize
        self._queue: deque[Any] = deque()

        # One lock shared by both conditions keeps the invariants simple.
        self._lock = threading.Lock()
        self._not_full  = threading.Condition(self._lock)
        self._not_empty = threading.Condition(self._lock)

        # Lifecycle flag: once closed, no new items are accepted.
        self._closed = False

        # Counters (protected by _lock)
        self._put_count = 0
        self._get_count = 0

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def maxsize(self) -> int:
        return self._maxsize

    @property
    def closed(self) -> bool:
        with self._lock:
            return self._closed

    # ------------------------------------------------------------------
    # Internal helpers  (must be called with _lock already held)
    # ------------------------------------------------------------------

    def _is_full(self) -> bool:
        return bool(self._maxsize and len(self._queue) >= self._maxsize)

    def _is_empty(self) -> bool:
        return len(self._queue) == 0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def put(self, item: Any, timeout: Optional[float] = None) -> None:
        """
        Add *item* to the queue, blocking if necessary.

        Parameters
        ----------
        item:
            Any Python object.
        timeout:
            Maximum seconds to wait when the queue is full.
            ``None`` (default) means wait forever.

        Raises
        ------
        QueueFullError
            If *timeout* seconds elapse without room becoming available.
        RuntimeError
            If the queue has been closed.
        """
        deadline = None if timeout is None else time.monotonic() + timeout

        with self._not_full:
            if self._closed:
                raise RuntimeError("Cannot put() on a closed queue")

            # Wait while full
            while self._is_full():
                remaining = None if deadline is None else deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    raise QueueFullError(
                        f"Queue is full (maxsize={self._maxsize}) – "
                        f"timed out after {timeout}s"
                    )
                # wait() releases the lock and reacquires it on wake-up
                timed_out = not self._not_full.wait(remaining)
                if timed_out:
                    raise QueueFullError(
                        f"Queue is full (maxsize={self._maxsize}) – "
                        f"timed out after {timeout}s"
                    )
                if self._closed:
                    raise RuntimeError("Queue was closed while waiting to put()")

            self._queue.append(item)
            self._put_count += 1

        # Notify outside the with-block to minimise lock hold time.
        # (Condition.notify() still requires the lock, so we notify
        #  inside the with-block on _not_empty instead.)
        with self._not_empty:
            self._not_empty.notify()

    def put_nowait(self, item: Any) -> None:
        """Non-blocking ``put``. Raises :class:`QueueFullError` if full."""
        with self._not_full:
            if self._closed:
                raise RuntimeError("Cannot put_nowait() on a closed queue")
            if self._is_full():
                raise QueueFullError(
                    f"Queue is full (maxsize={self._maxsize})"
                )
            self._queue.append(item)
            self._put_count += 1

        with self._not_empty:
            self._not_empty.notify()

    def get(self, timeout: Optional[float] = None) -> Any:
        """
        Remove and return the oldest item, blocking if necessary.

        Parameters
        ----------
        timeout:
            Maximum seconds to wait when the queue is empty.
            ``None`` (default) means wait forever.

        Raises
        ------
        QueueEmptyError
            If *timeout* seconds elapse with no item available *and* the
            queue is not closed.
        StopIteration
            If the queue is both empty *and* closed — signals consumers
            that no more items will ever arrive.
        """
        deadline = None if timeout is None else time.monotonic() + timeout

        with self._not_empty:
            while self._is_empty():
                # If the queue is closed and empty, no items will ever arrive.
                if self._closed:
                    raise StopIteration("Queue is closed and empty")

                remaining = None if deadline is None else deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    raise QueueEmptyError("Queue is empty – timed out")

                timed_out = not self._not_empty.wait(remaining)
                if timed_out:
                    # One last check: maybe the queue was closed while waiting
                    if self._closed and self._is_empty():
                        raise StopIteration("Queue is closed and empty")
                    if self._is_empty():
                        raise QueueEmptyError("Queue is empty – timed out")

            item = self._queue.popleft()
            self._get_count += 1

        with self._not_full:
            self._not_full.notify()

        return item

    def get_nowait(self) -> Any:
        """Non-blocking ``get``. Raises :class:`QueueEmptyError` if empty."""
        with self._not_empty:
            if self._is_empty():
                if self._closed:
                    raise StopIteration("Queue is closed and empty")
                raise QueueEmptyError("Queue is empty")
            item = self._queue.popleft()
            self._get_count += 1

        with self._not_full:
            self._not_full.notify()

        return item

    def close(self) -> None:
        """
        Mark the queue as closed.

        * No new ``put()`` calls will be accepted.
        * Existing items can still be ``get()``-ted.
        * Any thread blocked in ``get()`` is woken up so it can detect
          the closed state and raise :class:`StopIteration`.
        """
        with self._lock:
            self._closed = True
            # Wake every waiting consumer so they can observe _closed.
            self._not_empty.notify_all()
            # Wake every waiting producer so they can raise RuntimeError.
            self._not_full.notify_all()

    def qsize(self) -> int:
        """Return the *approximate* number of items in the queue."""
        with self._lock:
            return len(self._queue)

    def empty(self) -> bool:
        """Return ``True`` if the queue is currently empty."""
        with self._lock:
            return self._is_empty()

    def full(self) -> bool:
        """Return ``True`` if the queue is currently at capacity."""
        with self._lock:
            return self._is_full()

    def stats(self) -> dict[str, int]:
        """Return a snapshot of lifetime put/get counters."""
        with self._lock:
            return {
                "put_count": self._put_count,
                "get_count": self._get_count,
                "current_size": len(self._queue),
            }

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "ProducerConsumerQueue":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Iteration – consume all items until the queue is closed + empty
    # ------------------------------------------------------------------

    def __iter__(self):
        """Iterate until the queue is closed and drained."""
        while True:
            try:
                yield self.get()
            except StopIteration:
                return

    def __repr__(self) -> str:
        with self._lock:
            return (
                f"ProducerConsumerQueue("
                f"maxsize={self._maxsize}, "
                f"qsize={len(self._queue)}, "
                f"closed={self._closed})"
            )


# ---------------------------------------------------------------------------
# Producer worker
# ---------------------------------------------------------------------------

class Producer(threading.Thread):
    """
    A worker thread that feeds items into a :class:`ProducerConsumerQueue`.

    Parameters
    ----------
    queue:
        Target queue.
    items:
        Iterable of items to produce.
    produce_fn:
        Optional transform applied to each item before enqueueing.
        Defaults to the identity function.
    delay:
        Seconds to sleep between successive ``put`` calls (simulates work).
    name:
        Thread name (auto-generated if omitted).
    """

    def __init__(
        self,
        queue: ProducerConsumerQueue,
        items: Iterable[Any],
        *,
        produce_fn: Callable[[Any], Any] = lambda x: x,
        delay: float = 0.0,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or f"Producer-{id(self) % 10_000}", daemon=True)
        self._queue = queue
        self._items = list(items)
        self._produce_fn = produce_fn
        self._delay = delay
        self.produced: list[Any] = []
        self.errors: list[Exception] = []

    def run(self) -> None:
        for raw in self._items:
            item = self._produce_fn(raw)
            try:
                self._queue.put(item)
                self.produced.append(item)
                logger.info("PUT  %r  (queue size ~ %d)", item, self._queue.qsize())
                if self._delay:
                    time.sleep(self._delay)
            except Exception as exc:          # queue closed / full timeout
                self.errors.append(exc)
                logger.warning("PUT failed: %s", exc)
                break


# ---------------------------------------------------------------------------
# Consumer worker
# ---------------------------------------------------------------------------

class Consumer(threading.Thread):
    """
    A worker thread that drains items from a :class:`ProducerConsumerQueue`.

    Parameters
    ----------
    queue:
        Source queue.
    consume_fn:
        Called with each dequeued item (e.g. write to DB, print, …).
        Defaults to a no-op.
    delay:
        Seconds to sleep between successive ``get`` calls (simulates work).
    name:
        Thread name (auto-generated if omitted).
    """

    def __init__(
        self,
        queue: ProducerConsumerQueue,
        *,
        consume_fn: Callable[[Any], None] = lambda _: None,
        delay: float = 0.0,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or f"Consumer-{id(self) % 10_000}", daemon=True)
        self._queue = queue
        self._consume_fn = consume_fn
        self._delay = delay
        self.consumed: list[Any] = []
        self.errors: list[Exception] = []

    def run(self) -> None:
        for item in self._queue:          # uses __iter__ / StopIteration
            try:
                self._consume_fn(item)
                self.consumed.append(item)
                logger.info("GOT  %r  (queue size ~ %d)", item, self._queue.qsize())
                if self._delay:
                    time.sleep(self._delay)
            except Exception as exc:
                self.errors.append(exc)
                logger.warning("Consume callback failed: %s", exc)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def run_pipeline(
    items: Iterable[Any],
    *,
    num_producers: int = 1,
    num_consumers: int = 2,
    maxsize: int = 10,
    produce_fn: Callable[[Any], Any] = lambda x: x,
    consume_fn: Callable[[Any], None] = lambda _: None,
    producer_delay: float = 0.0,
    consumer_delay: float = 0.0,
) -> dict[str, Any]:
    """
    Convenience function: spin up *num_producers* + *num_consumers* threads,
    pipe *items* through them, and return a summary dict.

    The item list is split evenly across producers.  The queue is closed
    once all producers have finished, which signals consumers to stop.

    Returns
    -------
    dict with keys ``produced``, ``consumed``, ``stats``, ``errors``.
    """
    all_items = list(items)

    # Split items across producers
    chunks: list[list[Any]] = [[] for _ in range(num_producers)]
    for i, item in enumerate(all_items):
        chunks[i % num_producers].append(item)

    q: ProducerConsumerQueue = ProducerConsumerQueue(maxsize=maxsize)

    producers = [
        Producer(q, chunk, produce_fn=produce_fn, delay=producer_delay,
                 name=f"Producer-{i+1}")
        for i, chunk in enumerate(chunks)
    ]
    consumers = [
        Consumer(q, consume_fn=consume_fn, delay=consumer_delay,
                 name=f"Consumer-{i+1}")
        for i in range(num_consumers)
    ]

    # Start everyone
    for t in consumers + producers:
        t.start()

    # Wait for all producers to finish, then close the queue
    for p in producers:
        p.join()
    q.close()

    # Wait for consumers to drain and exit
    for c in consumers:
        c.join()

    produced = [item for p in producers for item in p.produced]
    consumed = [item for c in consumers for item in c.consumed]
    errors   = [err  for p in producers for err  in p.errors] + \
               [err  for c in consumers for err  in c.errors]

    return {
        "produced": produced,
        "consumed": consumed,
        "stats":    q.stats(),
        "errors":   errors,
    }
