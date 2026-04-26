"""
Comprehensive tests for LRUCache.
"""

import pytest
from lru_cache import LRUCache


# ── Basic get / put ───────────────────────────────────────────────────────────

class TestBasicOperations:

    def test_get_missing_key_returns_minus_one(self):
        cache = LRUCache(2)
        assert cache.get(99) == -1

    def test_put_and_get_single_item(self):
        cache = LRUCache(1)
        cache.put(1, 100)
        assert cache.get(1) == 100

    def test_put_updates_existing_key(self):
        cache = LRUCache(2)
        cache.put(1, 10)
        cache.put(1, 99)          # update
        assert cache.get(1) == 99

    def test_put_multiple_keys(self):
        cache = LRUCache(3)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.put(3, 3)
        assert cache.get(1) == 1
        assert cache.get(2) == 2
        assert cache.get(3) == 3


# ── Eviction behaviour ────────────────────────────────────────────────────────

class TestEviction:

    def test_evicts_least_recently_used(self):
        """Classic LeetCode example."""
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        assert cache.get(1) == 1    # key 1 → MRU
        cache.put(3, 3)             # evicts key 2
        assert cache.get(2) == -1
        cache.put(4, 4)             # evicts key 1
        assert cache.get(1) == -1
        assert cache.get(3) == 3
        assert cache.get(4) == 4

    def test_capacity_one_always_evicts(self):
        cache = LRUCache(1)
        cache.put(1, 1)
        cache.put(2, 2)
        assert cache.get(1) == -1
        assert cache.get(2) == 2

    def test_get_refreshes_recency(self):
        """A get should prevent that key from being evicted next."""
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(1)               # key 1 becomes MRU → key 2 is LRU
        cache.put(3, 3)            # evicts key 2
        assert cache.get(2) == -1
        assert cache.get(1) == 1
        assert cache.get(3) == 3

    def test_update_refreshes_recency(self):
        """A put on an existing key should prevent eviction of that key."""
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.put(1, 10)           # update key 1 → it becomes MRU
        cache.put(3, 3)            # evicts key 2
        assert cache.get(2) == -1
        assert cache.get(1) == 10
        assert cache.get(3) == 3

    def test_eviction_order_across_many_operations(self):
        cache = LRUCache(3)
        for i in range(1, 4):
            cache.put(i, i * 10)   # 1,2,3 in cache
        cache.get(1)               # order now MRU→LRU: 1,3,2
        cache.get(3)               # order: 3,1,2
        cache.put(4, 40)           # evicts 2
        assert cache.get(2) == -1
        assert cache.get(1) == 10
        assert cache.get(3) == 30
        assert cache.get(4) == 40


# ── Size / capacity bookkeeping ───────────────────────────────────────────────

class TestCapacityAndSize:

    def test_len_empty(self):
        assert len(LRUCache(5)) == 0

    def test_len_grows_with_puts(self):
        cache = LRUCache(5)
        for i in range(1, 6):
            cache.put(i, i)
            assert len(cache) == i

    def test_len_does_not_exceed_capacity(self):
        cache = LRUCache(3)
        for i in range(10):
            cache.put(i, i)
        assert len(cache) == 3

    def test_len_unchanged_on_update(self):
        cache = LRUCache(3)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.put(1, 99)           # update, not a new entry
        assert len(cache) == 2

    def test_contains(self):
        cache = LRUCache(2)
        cache.put(7, 77)
        assert 7 in cache
        assert 8 not in cache

    def test_invalid_capacity_raises(self):
        with pytest.raises(ValueError):
            LRUCache(0)
        with pytest.raises(ValueError):
            LRUCache(-5)


# ── Edge cases ────────────────────────────────────────────────────────────────

class TestEdgeCases:

    def test_zero_value(self):
        cache = LRUCache(2)
        cache.put(1, 0)
        assert cache.get(1) == 0   # 0 is a valid value, not "missing"

    def test_negative_value(self):
        cache = LRUCache(2)
        cache.put(1, -42)
        assert cache.get(1) == -42

    def test_large_capacity(self):
        n = 10_000
        cache = LRUCache(n)
        for i in range(n):
            cache.put(i, i * 2)
        for i in range(n):
            assert cache.get(i) == i * 2

    def test_repeated_same_key(self):
        cache = LRUCache(2)
        for v in range(100):
            cache.put(1, v)
        assert cache.get(1) == 99
        assert len(cache) == 1

    def test_repr_shows_mru_to_lru(self):
        cache = LRUCache(3)
        cache.put(1, 10)
        cache.put(2, 20)
        cache.put(3, 30)
        # MRU is 3, then 2, then 1
        assert repr(cache) == "LRUCache(capacity=3, items=[3:30, 2:20, 1:10])"

    def test_repr_after_get(self):
        cache = LRUCache(3)
        cache.put(1, 10)
        cache.put(2, 20)
        cache.put(3, 30)
        cache.get(1)               # 1 moves to MRU
        assert repr(cache) == "LRUCache(capacity=3, items=[1:10, 3:30, 2:20])"
