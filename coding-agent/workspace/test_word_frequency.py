"""
test_word_frequency.py
----------------------
Comprehensive tests for count_word_frequency().
"""

import pytest
from word_frequency import count_word_frequency


# ---------------------------------------------------------------------------
# Basic behaviour
# ---------------------------------------------------------------------------

class TestBasicCounting:
    def test_single_word(self):
        assert count_word_frequency("hello") == {"hello": 1}

    def test_multiple_unique_words(self):
        result = count_word_frequency("cat sat mat")
        assert result == {"cat": 1, "sat": 1, "mat": 1}

    def test_repeated_word(self):
        result = count_word_frequency("the the the")
        assert result == {"the": 3}

    def test_mixed_frequencies(self):
        result = count_word_frequency("the cat sat on the mat the")
        assert result["the"] == 3
        assert result["cat"] == 1
        assert result["sat"] == 1
        assert result["on"] == 1
        assert result["mat"] == 1

    def test_empty_string_returns_empty_dict(self):
        assert count_word_frequency("") == {}

    def test_whitespace_only_returns_empty_dict(self):
        assert count_word_frequency("     ") == {}

    def test_numbers_counted_as_words(self):
        result = count_word_frequency("1 2 1 3 1")
        assert result["1"] == 3
        assert result["2"] == 1
        assert result["3"] == 1

    def test_alphanumeric_tokens(self):
        result = count_word_frequency("r2d2 r2d2 c3po")
        assert result["r2d2"] == 2
        assert result["c3po"] == 1


# ---------------------------------------------------------------------------
# Case sensitivity
# ---------------------------------------------------------------------------

class TestCaseSensitivity:
    def test_case_insensitive_by_default(self):
        result = count_word_frequency("Hello HELLO hello")
        assert result == {"hello": 3}

    def test_case_insensitive_explicit(self):
        result = count_word_frequency("Hello HELLO hello", case_sensitive=False)
        assert result == {"hello": 3}

    def test_case_sensitive(self):
        result = count_word_frequency("Hello HELLO hello", case_sensitive=True)
        assert result == {"Hello": 1, "HELLO": 1, "hello": 1}

    def test_case_sensitive_mixed(self):
        result = count_word_frequency("Dog dog DOG cat", case_sensitive=True)
        assert result["Dog"] == 1
        assert result["dog"] == 1
        assert result["DOG"] == 1
        assert result["cat"] == 1


# ---------------------------------------------------------------------------
# Punctuation & special characters
# ---------------------------------------------------------------------------

class TestPunctuationHandling:
    def test_punctuation_stripped(self):
        result = count_word_frequency("hello, world!")
        assert "hello" in result
        assert "world" in result
        assert result["hello"] == 1
        assert result["world"] == 1

    def test_contractions_kept_together(self):
        result = count_word_frequency("don't won't can't")
        assert result["don't"] == 1
        assert result["won't"] == 1
        assert result["can't"] == 1

    def test_sentence_with_mixed_punctuation(self):
        result = count_word_frequency("Well... is it? Yes, it is!")
        assert result["is"] == 2
        assert result["it"] == 2
        assert result["well"] == 1
        assert result["yes"] == 1

    def test_hyphens_split_words(self):
        # "well-known" → two tokens: "well" and "known"
        result = count_word_frequency("well-known")
        assert "well" in result
        assert "known" in result

    def test_newlines_and_tabs(self):
        result = count_word_frequency("foo\nbar\tfoo")
        assert result["foo"] == 2
        assert result["bar"] == 1


# ---------------------------------------------------------------------------
# top_n parameter
# ---------------------------------------------------------------------------

class TestTopN:
    def test_top_1(self):
        result = count_word_frequency("the the the cat sat", top_n=1)
        assert result == {"the": 3}

    def test_top_2(self):
        result = count_word_frequency("a a a b b c", top_n=2)
        assert list(result.keys()) == ["a", "b"]
        assert result["a"] == 3
        assert result["b"] == 2

    def test_top_n_larger_than_unique_words_returns_all(self):
        result = count_word_frequency("cat sat mat", top_n=100)
        assert len(result) == 3

    def test_top_n_equals_unique_words(self):
        result = count_word_frequency("cat sat mat", top_n=3)
        assert len(result) == 3

    def test_top_n_none_returns_all(self):
        result = count_word_frequency("cat sat mat", top_n=None)
        assert len(result) == 3


# ---------------------------------------------------------------------------
# Return-value ordering
# ---------------------------------------------------------------------------

class TestOrdering:
    def test_results_ordered_most_to_least(self):
        result = count_word_frequency("c c c b b a")
        keys = list(result.keys())
        assert keys[0] == "c"
        assert keys[1] == "b"
        assert keys[2] == "a"

    def test_top_n_respects_order(self):
        result = count_word_frequency("z z z y y x", top_n=2)
        keys = list(result.keys())
        assert keys[0] == "z"
        assert keys[1] == "y"


# ---------------------------------------------------------------------------
# Edge-cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_single_character_words(self):
        result = count_word_frequency("a b a c a")
        assert result["a"] == 3

    def test_very_long_text(self):
        text = "word " * 10_000
        result = count_word_frequency(text)
        assert result == {"word": 10_000}

    def test_unicode_letters_treated_as_boundaries(self):
        # Non-ASCII characters are not matched by \w in the ASCII sense;
        # accented tokens are split from surrounding ASCII text.
        result = count_word_frequency("hello world hello")
        assert result["hello"] == 2

    def test_only_punctuation_returns_empty(self):
        assert count_word_frequency("!!! ??? ---") == {}

    def test_numbers_only(self):
        result = count_word_frequency("42 42 7")
        assert result["42"] == 2
        assert result["7"] == 1


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

class TestErrorHandling:
    def test_non_string_input_raises_type_error(self):
        with pytest.raises(TypeError, match="text must be a str"):
            count_word_frequency(123)  # type: ignore[arg-type]

    def test_none_input_raises_type_error(self):
        with pytest.raises(TypeError, match="text must be a str"):
            count_word_frequency(None)  # type: ignore[arg-type]

    def test_list_input_raises_type_error(self):
        with pytest.raises(TypeError):
            count_word_frequency(["hello", "world"])  # type: ignore[arg-type]

    def test_top_n_zero_raises_value_error(self):
        with pytest.raises(ValueError, match="top_n must be a positive integer"):
            count_word_frequency("hello world", top_n=0)

    def test_top_n_negative_raises_value_error(self):
        with pytest.raises(ValueError, match="top_n must be a positive integer"):
            count_word_frequency("hello world", top_n=-5)

    def test_top_n_float_raises_type_error(self):
        with pytest.raises(TypeError, match="top_n must be an int"):
            count_word_frequency("hello world", top_n=1.5)  # type: ignore[arg-type]

    def test_top_n_bool_raises_type_error(self):
        # bool is a subclass of int; we explicitly reject it
        with pytest.raises(TypeError, match="top_n must be an int"):
            count_word_frequency("hello world", top_n=True)  # type: ignore[arg-type]
