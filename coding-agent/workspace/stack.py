class Stack:
    """
    A Last-In, First-Out (LIFO) data structure.

    Supports push, pop, peek, and is_empty operations,
    all running in O(1) amortised time.
    """

    def __init__(self):
        self._data: list = []

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def push(self, item) -> None:
        """Push *item* onto the top of the stack."""
        self._data.append(item)

    def pop(self):
        """
        Remove and return the top item.

        Raises
        ------
        IndexError
            If the stack is empty.
        """
        if self.is_empty():
            raise IndexError("pop from an empty stack")
        return self._data.pop()

    def peek(self):
        """
        Return the top item without removing it.

        Raises
        ------
        IndexError
            If the stack is empty.
        """
        if self.is_empty():
            raise IndexError("peek at an empty stack")
        return self._data[-1]

    def is_empty(self) -> bool:
        """Return ``True`` if the stack contains no items."""
        return len(self._data) == 0

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        """Return the number of items currently in the stack."""
        return len(self._data)

    def __repr__(self) -> str:
        return f"Stack({self._data!r})  ← top"
