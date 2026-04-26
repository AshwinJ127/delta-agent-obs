import pytest
from trie import Trie


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def trie():
    """Return a fresh, empty Trie."""
    return Trie()


@pytest.fixture()
def populated_trie():
    """Return a Trie pre-loaded with a standard word set."""
    t = Trie()
    for word in ["apple", "app", "application", "apply", "apt",
                 "bat", "ball", "banana", "band", "zoo"]:
        t.insert(word)
    return t


# ---------------------------------------------------------------------------
# insert
# ---------------------------------------------------------------------------

class TestInsert:
    def test_insert_single_word(self, trie):
        trie.insert("hello")
        assert trie.search("hello") is True

    def test_insert_multiple_words(self, trie):
        words = ["cat", "car", "card", "care", "careful"]
        for w in words:
            trie.insert(w)
        for w in words:
            assert trie.search(w) is True

    def test_insert_duplicate_word(self, trie):
        """Inserting the same word twice should not break search."""
        trie.insert("hello")
        trie.insert("hello")
        assert trie.search("hello") is True

    def test_insert_prefix_and_full_word(self, trie):
        """Both a prefix and its extension should be found after insertion."""
        trie.insert("app")
        trie.insert("apple")
        assert trie.search("app") is True
        assert trie.search("apple") is True

    def test_insert_single_character(self, trie):
        trie.insert("a")
        assert trie.search("a") is True

    def test_insert_case_sensitive(self, trie):
        trie.insert("Hello")
        assert trie.search("Hello") is True
        assert trie.search("hello") is False

    def test_insert_with_spaces_and_digits(self, trie):
        trie.insert("abc 123")
        assert trie.search("abc 123") is True

    def test_insert_invalid_type_raises(self, trie):
        with pytest.raises(TypeError):
            trie.insert(123)

    def test_insert_empty_string_raises(self, trie):
        with pytest.raises(ValueError):
            trie.insert("")


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------

class TestSearch:
    def test_search_existing_word(self, populated_trie):
        assert populated_trie.search("apple") is True

    def test_search_non_existing_word(self, populated_trie):
        assert populated_trie.search("apricot") is False

    def test_search_prefix_only_returns_false(self, populated_trie):
        """'appl' is a prefix of 'apple' but was never inserted."""
        assert populated_trie.search("appl") is False

    def test_search_full_word_that_is_prefix(self, populated_trie):
        """'app' was inserted explicitly; it should be found."""
        assert populated_trie.search("app") is True

    def test_search_empty_trie_returns_false(self, trie):
        assert trie.search("anything") is False

    def test_search_word_sharing_prefix(self, populated_trie):
        """Words sharing a prefix must each be independently searchable."""
        assert populated_trie.search("bat") is True
        assert populated_trie.search("ball") is True
        assert populated_trie.search("ba") is False  # never inserted

    def test_search_single_char_word(self, trie):
        trie.insert("z")
        assert trie.search("z") is True
        assert trie.search("a") is False

    def test_search_after_inserting_longer_word(self, trie):
        trie.insert("application")
        assert trie.search("app") is False  # prefix, not inserted

    def test_search_invalid_type_raises(self, trie):
        with pytest.raises(TypeError):
            trie.search(None)

    def test_search_empty_string_raises(self, trie):
        with pytest.raises(ValueError):
            trie.search("")


# ---------------------------------------------------------------------------
# starts_with
# ---------------------------------------------------------------------------

class TestStartsWith:
    def test_starts_with_exact_word(self, populated_trie):
        """A whole word is also a valid prefix."""
        assert populated_trie.starts_with("apple") is True

    def test_starts_with_common_prefix(self, populated_trie):
        assert populated_trie.starts_with("app") is True

    def test_starts_with_single_char(self, populated_trie):
        assert populated_trie.starts_with("a") is True
        assert populated_trie.starts_with("b") is True
        assert populated_trie.starts_with("z") is True

    def test_starts_with_non_existing_prefix(self, populated_trie):
        assert populated_trie.starts_with("xyz") is False

    def test_starts_with_empty_trie_returns_false(self, trie):
        assert trie.starts_with("a") is False

    def test_starts_with_prefix_longer_than_any_word(self, populated_trie):
        assert populated_trie.starts_with("applications123") is False

    def test_starts_with_partial_shared_prefix(self, populated_trie):
        """'ban' is a prefix of 'banana' and 'band'."""
        assert populated_trie.starts_with("ban") is True

    def test_starts_with_after_insert(self, trie):
        assert trie.starts_with("he") is False
        trie.insert("hello")
        assert trie.starts_with("he") is True

    def test_starts_with_invalid_type_raises(self, trie):
        with pytest.raises(TypeError):
            trie.starts_with(["h", "i"])

    def test_starts_with_empty_string_raises(self, trie):
        with pytest.raises(ValueError):
            trie.starts_with("")


# ---------------------------------------------------------------------------
# Edge / integration cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_large_word_set(self):
        """Insert 1 000 words and verify all are found."""
        t = Trie()
        words = [f"word{i}" for i in range(1000)]
        for w in words:
            t.insert(w)
        for w in words:
            assert t.search(w) is True
        assert t.search("word") is False          # never inserted
        assert t.starts_with("word") is True      # prefix of all

    def test_independent_trie_instances(self):
        t1, t2 = Trie(), Trie()
        t1.insert("hello")
        assert t2.search("hello") is False        # separate instances

    def test_unicode_words(self):
        t = Trie()
        t.insert("日本語")
        assert t.search("日本語") is True
        assert t.starts_with("日本") is True
        assert t.search("日本") is False

    def test_search_vs_starts_with_boundary(self):
        """Clearly distinguishes exact-match vs prefix-match semantics."""
        t = Trie()
        t.insert("test")
        assert t.search("test") is True
        assert t.search("tes") is False
        assert t.starts_with("tes") is True
        assert t.starts_with("test") is True
        assert t.starts_with("testy") is False
