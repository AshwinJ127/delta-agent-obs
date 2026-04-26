import pytest
from palindrome import is_palindrome


# ---------------------------------------------------------------------------
# Simple words – no spaces or punctuation
# ---------------------------------------------------------------------------
class TestSimpleWords:
    def test_single_character(self):
        assert is_palindrome("a") is True

    def test_two_same_characters(self):
        assert is_palindrome("aa") is True

    def test_two_different_characters(self):
        assert is_palindrome("ab") is False

    def test_classic_odd_length(self):
        assert is_palindrome("racecar") is True

    def test_classic_even_length(self):
        assert is_palindrome("abba") is True

    def test_not_palindrome_word(self):
        assert is_palindrome("hello") is False

    def test_longer_palindrome_word(self):
        assert is_palindrome("kayak") is True

    def test_longer_non_palindrome(self):
        assert is_palindrome("python") is False


# ---------------------------------------------------------------------------
# Case insensitivity
# ---------------------------------------------------------------------------
class TestCaseInsensitivity:
    def test_mixed_case_palindrome(self):
        assert is_palindrome("RaceCar") is True

    def test_all_caps_palindrome(self):
        assert is_palindrome("MADAM") is True

    def test_mixed_case_non_palindrome(self):
        assert is_palindrome("Hello") is False

    def test_alternating_case(self):
        assert is_palindrome("AbBa") is True


# ---------------------------------------------------------------------------
# Spaces
# ---------------------------------------------------------------------------
class TestWithSpaces:
    def test_palindrome_phrase_with_spaces(self):
        # "neveroddoreven" → "neveroddoreven" reversed is the same
        assert is_palindrome("never odd or even") is True

    def test_non_palindrome_phrase_with_spaces(self):
        assert is_palindrome("race a car") is False

    def test_palindrome_with_leading_trailing_spaces(self):
        assert is_palindrome("  racecar  ") is True

    def test_single_word_surrounded_by_spaces(self):
        assert is_palindrome(" madam ") is True


# ---------------------------------------------------------------------------
# Punctuation
# ---------------------------------------------------------------------------
class TestWithPunctuation:
    def test_was_it_a_car(self):
        assert is_palindrome("Was it a car or a cat I saw?") is True

    def test_a_man_a_plan(self):
        assert is_palindrome("A man, a plan, a canal: Panama") is True

    def test_madam_im_adam(self):
        assert is_palindrome("Madam, I'm Adam.") is True

    def test_non_palindrome_with_punctuation(self):
        assert is_palindrome("Hello, World!") is False

    def test_only_punctuation_is_palindrome(self):
        # Stripped to "" → "" == "" → True
        assert is_palindrome("!@#$%") is True

    def test_punctuation_and_spaces_only(self):
        # Stripped to "" → True
        assert is_palindrome("... !!!") is True


# ---------------------------------------------------------------------------
# Numbers and alphanumeric strings
# ---------------------------------------------------------------------------
class TestNumbers:
    def test_numeric_palindrome(self):
        assert is_palindrome("12321") is True

    def test_numeric_non_palindrome(self):
        assert is_palindrome("12345") is False

    def test_alphanumeric_palindrome(self):
        # "a1b2b1a" cleaned → "a1b2b1a", reversed → "a1b2b1a" ✓
        assert is_palindrome("a1b2b1a") is True

    def test_alphanumeric_non_palindrome(self):
        assert is_palindrome("abc123") is False

    def test_number_with_spaces_and_dashes(self):
        # "12321" after stripping spaces and dashes
        assert is_palindrome("1 2-3-2 1") is True


# ---------------------------------------------------------------------------
# Whitespace variants (newlines, tabs)
# ---------------------------------------------------------------------------
class TestWhitespaceVariants:
    def test_newline_stripped_non_palindrome(self):
        # "\nr\na\nc\ne\nr\n" → cleaned = "racer", reversed = "recar" → False
        assert is_palindrome("\nr\na\nc\ne\nr\n") is False

    def test_tab_stripped_palindrome(self):
        # "r\ta\tc\ta\tr" → cleaned = "racar", reversed = "racar" → True
        assert is_palindrome("r\ta\tc\ta\tr") is True

    def test_mixed_whitespace_palindrome(self):
        # " madam\n" → cleaned = "madam" → True
        assert is_palindrome(" madam\n") is True


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------
class TestEdgeCases:
    def test_empty_string(self):
        # An empty string is conventionally considered a palindrome
        assert is_palindrome("") is True

    def test_single_space(self):
        # Stripped to "" → palindrome
        assert is_palindrome(" ") is True

    def test_two_same_letters_different_case(self):
        assert is_palindrome("Aa") is True

    def test_non_ascii_stripped(self):
        # "café" → stripped to "caf" (é is non-ASCII) → not a palindrome
        assert is_palindrome("café") is False

    def test_type_error_on_integer(self):
        with pytest.raises(TypeError):
            is_palindrome(12321)

    def test_type_error_on_none(self):
        with pytest.raises(TypeError):
            is_palindrome(None)

    def test_type_error_on_list(self):
        with pytest.raises(TypeError):
            is_palindrome(["r", "a", "c", "e", "r"])
