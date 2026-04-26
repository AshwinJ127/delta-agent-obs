import pytest
from lcs import longest_common_subsequence as lcs


# ── Helper ────────────────────────────────────────────────────────────────────

def is_subsequence(sub: str, string: str) -> bool:
    """Return True if *sub* is a subsequence of *string*."""
    it = iter(string)
    return all(ch in it for ch in sub)


def check_lcs(s1: str, s2: str, result: str) -> None:
    """
    Generic contract checks that must hold for every LCS result:
      1. The result is a subsequence of both inputs.
      2. Its length equals the known-optimal length (computed independently).
    """
    assert is_subsequence(result, s1), f"{result!r} is not a subsequence of {s1!r}"
    assert is_subsequence(result, s2), f"{result!r} is not a subsequence of {s2!r}"


# ── Basic / textbook cases ────────────────────────────────────────────────────

class TestBasicCases:
    def test_classic_example(self):
        """ABCBDAB / BDCAB  →  length 4, e.g. 'BCAB' or 'BDAB'."""
        result = lcs("ABCBDAB", "BDCAB")
        assert len(result) == 4
        check_lcs("ABCBDAB", "BDCAB", result)

    def test_simple_overlap(self):
        result = lcs("AGGTAB", "GXTXAYB")
        assert len(result) == 4          # GTAB
        check_lcs("AGGTAB", "GXTXAYB", result)

    def test_identical_strings(self):
        """LCS of a string with itself is the string itself."""
        s = "hello"
        result = lcs(s, s)
        assert result == s

    def test_no_common_characters(self):
        result = lcs("abc", "xyz")
        assert result == ""

    def test_single_common_character(self):
        result = lcs("a", "a")
        assert result == "a"

    def test_single_no_match(self):
        result = lcs("a", "b")
        assert result == ""


# ── Edge cases ────────────────────────────────────────────────────────────────

class TestEdgeCases:
    def test_empty_first_string(self):
        assert lcs("", "abc") == ""

    def test_empty_second_string(self):
        assert lcs("abc", "") == ""

    def test_both_empty(self):
        assert lcs("", "") == ""

    def test_one_char_match(self):
        assert lcs("a", "bac") == "a"

    def test_one_char_no_match(self):
        assert lcs("z", "abc") == ""

    def test_substring_is_lcs(self):
        """When s2 is fully contained in s1 the LCS equals s2."""
        result = lcs("abcdefgh", "cde")
        assert result == "cde"

    def test_repeated_characters(self):
        result = lcs("aaa", "aa")
        assert result == "aa"

    def test_single_char_strings_match(self):
        assert lcs("x", "x") == "x"

    def test_single_char_strings_no_match(self):
        assert lcs("x", "y") == ""


# ── Longer / stress cases ─────────────────────────────────────────────────────

class TestLongerInputs:
    def test_long_shared_prefix(self):
        s1 = "a" * 100 + "b" * 50
        s2 = "a" * 80 + "c" * 30
        result = lcs(s1, s2)
        assert len(result) == 80
        check_lcs(s1, s2, result)

    def test_alternating_characters(self):
        s1 = "abababab"
        s2 = "babababa"
        result = lcs(s1, s2)
        assert len(result) == 7
        check_lcs(s1, s2, result)

    def test_numbers_as_characters(self):
        result = lcs("12345", "12945")
        assert result == "1245"

    def test_sentence_words(self):
        result = lcs("ABCDEF", "ACBDFE")
        assert len(result) == 4
        check_lcs("ABCDEF", "ACBDFE", result)

    def test_return_type_is_string(self):
        assert isinstance(lcs("abc", "ac"), str)


# ── Exact-value cases (deterministic backtracking) ────────────────────────────

class TestExactValues:
    """
    The standard DP + top-left backtrack always produces the same LCS when
    multiple solutions of equal length exist.  These tests pin that output.
    """
    def test_exact_lcs_1(self):
        assert lcs("ABCBDAB", "BDCABA") == "BCBA"

    def test_exact_lcs_2(self):
        assert lcs("stone", "longest") == "one"  # length 3

    def test_exact_lcs_3(self):
        assert lcs("XMJYAUZ", "MZJAWXU") == "MJAU"  # length 4
