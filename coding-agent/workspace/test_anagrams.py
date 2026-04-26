"""
test_anagrams.py
----------------
Comprehensive tests for group_anagrams().
"""

import pytest
from anagrams import group_anagrams


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def canonical(result: list[list[str]]) -> set[frozenset[str]]:
    """Convert a list-of-lists into a set of frozensets for order-agnostic comparison."""
    return {frozenset(group) for group in result}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestGroupAnagrams:

    # --- Basic cases --------------------------------------------------------

    def test_classic_example(self):
        """The canonical LeetCode-style example."""
        words = ["eat", "tea", "tan", "ate", "nat", "bat"]
        result = group_anagrams(words)
        assert canonical(result) == {
            frozenset(["eat", "tea", "ate"]),
            frozenset(["tan", "nat"]),
            frozenset(["bat"]),
        }

    def test_all_anagrams_of_each_other(self):
        """All words belong to a single group."""
        words = ["abc", "bca", "cab", "bac", "acb", "cba"]
        result = group_anagrams(words)
        assert len(result) == 1
        assert set(result[0]) == set(words)

    def test_no_anagrams(self):
        """Every word is its own group."""
        words = ["cat", "dog", "bird", "fish"]
        result = group_anagrams(words)
        assert len(result) == 4
        assert canonical(result) == {
            frozenset(["cat"]),
            frozenset(["dog"]),
            frozenset(["bird"]),
            frozenset(["fish"]),
        }

    # --- Edge cases ---------------------------------------------------------

    def test_empty_list(self):
        """An empty input returns an empty list."""
        assert group_anagrams([]) == []

    def test_single_word(self):
        """A single word forms a single group by itself."""
        assert group_anagrams(["hello"]) == [["hello"]]

    def test_empty_strings(self):
        """Empty strings are all anagrams of each other."""
        words = ["", "", ""]
        result = group_anagrams(words)
        assert len(result) == 1
        assert result[0] == ["", "", ""]

    def test_mixed_empty_and_nonempty(self):
        """Empty strings group together; non-empty words group normally."""
        words = ["", "a", "", "b", "a"]
        result = group_anagrams(words)
        assert canonical(result) == {
            frozenset([""]),        # two empty strings (frozenset deduplicates, so check length)
            frozenset(["a"]),
            frozenset(["b"]),
        }
        # also verify the two empty strings are in the same group
        empty_group = next(g for g in result if "" in g)
        assert empty_group.count("") == 2

    def test_single_character_words(self):
        """Single-character words are anagrams only of themselves."""
        words = ["a", "b", "a", "c", "b"]
        result = group_anagrams(words)
        assert len(result) == 3
        assert canonical(result) == {
            frozenset(["a"]),
            frozenset(["b"]),
            frozenset(["c"]),
        }
        a_group = next(g for g in result if g[0] == "a")
        assert len(a_group) == 2   # two "a"s

    # --- Case sensitivity ---------------------------------------------------

    def test_case_sensitive(self):
        """'Eat' and 'eat' are NOT anagrams (case-sensitive)."""
        words = ["Eat", "eat", "Tea", "tea"]
        result = group_anagrams(words)
        # "Eat" → "Eat", "Tea" → "Tae"  vs  "eat" → "aet", "tea" → "aet"
        assert canonical(result) == {
            frozenset(["Eat"]),
            frozenset(["Tea"]),
            frozenset(["eat", "tea"]),
        }

    # --- Numbers and special characters ------------------------------------

    def test_numeric_strings(self):
        """Strings of digits are handled like any other strings."""
        words = ["123", "321", "231", "456"]
        result = group_anagrams(words)
        assert canonical(result) == {
            frozenset(["123", "321", "231"]),
            frozenset(["456"]),
        }

    def test_special_characters(self):
        """Strings with special characters are grouped correctly."""
        words = ["a!b", "b!a", "!ab", "xyz"]
        result = group_anagrams(words)
        assert canonical(result) == {
            frozenset(["a!b", "b!a", "!ab"]),
            frozenset(["xyz"]),
        }

    # --- Duplicates ---------------------------------------------------------

    def test_duplicate_words(self):
        """Identical words are all placed in the same group."""
        words = ["abc", "abc", "abc"]
        result = group_anagrams(words)
        assert len(result) == 1
        assert result[0] == ["abc", "abc", "abc"]

    # --- Longer words -------------------------------------------------------

    def test_longer_words(self):
        """Anagram detection works for longer words."""
        words = ["listen", "silent", "enlist", "hello", "world", "inlets"]
        result = group_anagrams(words)
        assert canonical(result) == {
            frozenset(["listen", "silent", "enlist", "inlets"]),
            frozenset(["hello"]),
            frozenset(["world"]),
        }

    # --- Return-type checks -------------------------------------------------

    def test_return_type_is_list_of_lists(self):
        """The function always returns a list of lists."""
        result = group_anagrams(["eat", "tea"])
        assert isinstance(result, list)
        for group in result:
            assert isinstance(group, list)

    def test_all_input_words_are_present_in_output(self):
        """No word is lost or duplicated in the output."""
        words = ["eat", "tea", "tan", "ate", "nat", "bat"]
        result = group_anagrams(words)
        output_words = [w for group in result for w in group]
        assert sorted(output_words) == sorted(words)

    def test_insertion_order_preserved_within_group(self):
        """Words appear in each group in their original input order."""
        words = ["eat", "tan", "tea", "nat", "ate", "bat"]
        result = group_anagrams(words)
        eat_group = next(g for g in result if "eat" in g)
        assert eat_group == ["eat", "tea", "ate"]   # original order
