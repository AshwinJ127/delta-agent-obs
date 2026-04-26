class QueueUsingTwoStacks:
    """
    A Queue (FIFO) implemented using two stacks (LIFO).

    Core idea:
    ┌─────────────────────────────────────────────────────────┐
    │  inbox  (stack)          outbox  (stack)                │
    │                                                         │
    │  enqueue → push to inbox                                │
    │  dequeue → if outbox is empty, pour inbox into outbox,  │
    │            then pop from outbox                         │
    └─────────────────────────────────────────────────────────┘

    Complexity:
      - enqueue : O(1)
      - dequeue : O(1) amortised  (each element is moved at most once)
      - peek    : O(1) amortised
      - space   : O(n)
    """

    def __init__(self):
        self._inbox: list = []   # newest items on top
        self._outbox: list = []  # oldest items on top (ready to dequeue)

    # ------------------------------------------------------------------ #
    # Public interface                                                     #
    # ------------------------------------------------------------------ #

    def enqueue(self, item) -> None:
        """Add *item* to the back of the queue."""
        self._inbox.append(item)

    def dequeue(self):
        """
        Remove and return the front item of the queue.

        Raises
        ------
        IndexError
            If the queue is empty.
        """
        self._move_if_needed()
        if not self._outbox:
            raise IndexError("dequeue from an empty queue")
        return self._outbox.pop()

    def peek(self):
        """
        Return the front item without removing it.

        Raises
        ------
        IndexError
            If the queue is empty.
        """
        self._move_if_needed()
        if not self._outbox:
            raise IndexError("peek at an empty queue")
        return self._outbox[-1]

    def is_empty(self) -> bool:
        """Return *True* if the queue contains no items."""
        return not self._inbox and not self._outbox

    def __len__(self) -> int:
        """Return the number of items currently in the queue."""
        return len(self._inbox) + len(self._outbox)

    def __repr__(self) -> str:
        # Front of the queue is on the LEFT, back on the RIGHT.
        front_to_back = list(reversed(self._outbox)) + self._inbox
        return f"Queue({front_to_back})"

    # ------------------------------------------------------------------ #
    # Private helpers                                                      #
    # ------------------------------------------------------------------ #

    def _move_if_needed(self) -> None:
        """Pour *inbox* into *outbox* only when *outbox* is empty."""
        if not self._outbox:
            while self._inbox:
                self._outbox.append(self._inbox.pop())
