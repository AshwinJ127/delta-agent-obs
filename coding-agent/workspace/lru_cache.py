"""
LRU (Least Recently Used) Cache Implementation
================================================
Uses a **doubly-linked list** + **hash map** to achieve O(1) get and put.

How it works
------------
- Hash map  : key → node  (O(1) look-up)
- Doubly-linked list : tracks recency order
    • HEAD (sentinel) ← most-recently used end
    • TAIL (sentinel) ← least-recently used end

On every access (get / put) the touched node is moved to the HEAD side.
When the cache is full, the node just before TAIL is evicted.
"""

from __future__ import annotations


# ── Internal node of the doubly-linked list ───────────────────────────────────

class _Node:
    """A single node in the doubly-linked list."""

    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key=0, value=0):
        self.key   = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None


# ── LRU Cache ─────────────────────────────────────────────────────────────────

class LRUCache:
    """
    Least-Recently-Used cache with O(1) ``get`` and ``put``.

    Parameters
    ----------
    capacity : int
        Maximum number of key-value pairs the cache can hold (must be ≥ 1).

    Examples
    --------
    >>> cache = LRUCache(2)
    >>> cache.put(1, 1)
    >>> cache.put(2, 2)
    >>> cache.get(1)        # returns 1  (key 1 is now most-recent)
    1
    >>> cache.put(3, 3)     # evicts key 2 (least-recently used)
    >>> cache.get(2)        # returns -1 (not found)
    -1
    >>> cache.put(4, 4)     # evicts key 1
    >>> cache.get(1)        # returns -1
    -1
    >>> cache.get(3)        # returns 3
    3
    >>> cache.get(4)        # returns 4
    4
    """

    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")

        self._capacity: int        = capacity
        self._map: dict[int, _Node] = {}          # key → node

        # Sentinel nodes – they never hold real data
        self._head = _Node()   # MRU sentinel (left)
        self._tail = _Node()   # LRU sentinel (right)
        self._head.next = self._tail
        self._tail.prev = self._head

    # ── public API ────────────────────────────────────────────────────────────

    def get(self, key: int) -> int:
        """
        Return the value for *key* if it exists, otherwise -1.
        Marks the key as most-recently used.

        Time complexity : O(1)
        """
        if key not in self._map:
            return -1

        node = self._map[key]
        self._move_to_front(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        """
        Insert or update *key* with *value*.
        If the cache is at capacity the least-recently-used key is evicted.

        Time complexity : O(1)
        """
        if key in self._map:
            # Update existing node and refresh its recency
            node = self._map[key]
            node.value = value
            self._move_to_front(node)
        else:
            # Evict LRU entry if we are at capacity
            if len(self._map) == self._capacity:
                self._evict_lru()

            # Insert new node at the MRU position
            node = _Node(key, value)
            self._map[key] = node
            self._insert_at_front(node)

    # ── helpers ───────────────────────────────────────────────────────────────

    def _insert_at_front(self, node: _Node) -> None:
        """Link *node* right after the HEAD sentinel (MRU position)."""
        node.prev       = self._head
        node.next       = self._head.next
        self._head.next.prev = node
        self._head.next      = node

    def _remove(self, node: _Node) -> None:
        """Unlink *node* from the doubly-linked list."""
        node.prev.next = node.next
        node.next.prev = node.prev

    def _move_to_front(self, node: _Node) -> None:
        """Move an already-linked *node* to the MRU position."""
        self._remove(node)
        self._insert_at_front(node)

    def _evict_lru(self) -> None:
        """Remove the least-recently-used node (just before TAIL sentinel)."""
        lru_node = self._tail.prev
        self._remove(lru_node)
        del self._map[lru_node.key]

    # ── convenience ───────────────────────────────────────────────────────────

    def __len__(self) -> int:
        """Number of entries currently in the cache."""
        return len(self._map)

    def __contains__(self, key: int) -> bool:
        return key in self._map

    def __repr__(self) -> str:
        """Show the cache contents from MRU → LRU."""
        items = []
        cur = self._head.next
        while cur is not self._tail:
            items.append(f"{cur.key}:{cur.value}")
            cur = cur.next
        return f"LRUCache(capacity={self._capacity}, items=[{', '.join(items)}])"
