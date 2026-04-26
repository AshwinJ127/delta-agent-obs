"""
test_reverse_string.py
----------------------
Comprehensive tests for reverse_string() and its helpers.
"""

import pytest
from reverse_string import reverse_string, grapheme_clusters


# ---------------------------------------------------------------------------
# Helper / sanity
# ---------------------------------------------------------------------------

class TestGraphemeClusters:
    def test_empty(self):
        assert grapheme_clusters("") == []

    def test_ascii(self):
        assert grapheme_clusters("abc") == ["a", "b", "c"]

    def test_combining_accent(self):
        # "e" + combining acute accent → one cluster
        s = "e\u0301"          # é as two code points
        clusters = grapheme_clusters(s)
        assert clusters == ["e\u0301"], clusters

    def test_precomposed_accent(self):
        # precomposed é is already a single code point → one cluster
        assert grapheme_clusters("é") == ["é"]

    def test_flag_emoji(self):
        # 🇺🇸 = Regional Indicator U + Regional Indicator S (two code points)
        assert grapheme_clusters("🇺🇸") == ["🇺🇸"]

    def test_two_flags(self):
        assert grapheme_clusters("🇺🇸🇬🇧") == ["🇺🇸", "🇬🇧"]

    def test_zwj_family_emoji(self):
        # 👨‍👩‍👧 family: man ZWJ woman ZWJ girl
        family = "👨\u200d👩\u200d👧"
        clusters = grapheme_clusters(family)
        assert clusters == [family], clusters

    def test_keycap(self):
        # "1" + VS16 + combining enclosing keycap = 1️⃣
        keycap = "1\uFE0F\u20E3"
        clusters = grapheme_clusters(keycap)
        assert clusters == [keycap], clusters


# ---------------------------------------------------------------------------
# Basic / ASCII
# ---------------------------------------------------------------------------

class TestBasicAscii:
    def test_simple_word(self):
        assert reverse_string("hello") == "olleh"

    def test_single_char(self):
        assert reverse_string("a") == "a"

    def test_empty_string(self):
        assert reverse_string("") == ""

    def test_palindrome(self):
        assert reverse_string("racecar") == "racecar"

    def test_spaces(self):
        assert reverse_string("hello world") == "dlrow olleh"

    def test_numbers(self):
        assert reverse_string("12345") == "54321"

    def test_punctuation(self):
        assert reverse_string("a,b.c!") == "!c.b,a"

    def test_mixed_case(self):
        assert reverse_string("Hello World") == "dlroW olleH"


# ---------------------------------------------------------------------------
# Unicode – precomposed characters
# ---------------------------------------------------------------------------

class TestUnicodePrecomposed:
    def test_accented_latin(self):
        assert reverse_string("café") == "éfac"

    def test_all_precomposed(self):
        assert reverse_string("ñoño") == "oñoñ"

    def test_cyrillic(self):
        assert reverse_string("привет") == "тевирп"

    def test_arabic(self):
        # Arabic text – reversed at grapheme level (logical, not visual order)
        assert reverse_string("مرحبا") == "ابحرم"

    def test_chinese(self):
        assert reverse_string("你好世界") == "界世好你"

    def test_japanese(self):
        assert reverse_string("こんにちは") == "はちにんこ"

    def test_korean(self):
        assert reverse_string("안녕하세요") == "요세하녕안"

    def test_mixed_ascii_unicode(self):
        assert reverse_string("héllo") == "olléh"


# ---------------------------------------------------------------------------
# Unicode – combining characters (decomposed)
# ---------------------------------------------------------------------------

class TestCombiningCharacters:
    def test_single_combining(self):
        # "e" + combining acute → reversed back to the same (1-cluster string)
        s = "e\u0301"
        assert reverse_string(s) == s

    def test_combining_in_word(self):
        # "cafe\u0301" → grapheme clusters: c, a, f, e+◌́  → reversed: e+◌́, f, a, c
        s = "cafe\u0301"
        assert reverse_string(s) == "e\u0301fac"

    def test_multiple_combining(self):
        # "a" with two combining marks stays together
        s = "a\u0301\u0308"   # a + acute + diaeresis
        assert reverse_string(s) == s  # single cluster, unchanged

    def test_mixed_composed_decomposed(self):
        # "e\u0301" (decomposed) + "é" (precomposed)
        s = "e\u0301é"
        result = reverse_string(s)
        assert result == "ée\u0301"


# ---------------------------------------------------------------------------
# Emoji
# ---------------------------------------------------------------------------

class TestEmoji:
    def test_single_emoji(self):
        assert reverse_string("😀") == "😀"

    def test_multiple_emoji(self):
        assert reverse_string("😀😂🤣") == "🤣😂😀"

    def test_emoji_in_text(self):
        assert reverse_string("hi😀bye") == "eyb😀ih"

    def test_flag_us(self):
        # 🇺🇸 is two code points; reversing a single flag → same
        assert reverse_string("🇺🇸") == "🇺🇸"

    def test_two_flags_reversed(self):
        assert reverse_string("🇺🇸🇬🇧") == "🇬🇧🇺🇸"

    def test_three_flags_reversed(self):
        assert reverse_string("🇺🇸🇬🇧🇯🇵") == "🇯🇵🇬🇧🇺🇸"

    def test_zwj_family_unchanged(self):
        # A ZWJ family sequence is one grapheme cluster → reversing it gives itself
        family = "👨\u200d👩\u200d👧"
        assert reverse_string(family) == family

    def test_zwj_sequence_order(self):
        # Two distinct ZWJ emoji reversed
        man_cook  = "👨\u200d🍳"
        woman_art = "👩\u200d🎨"
        assert reverse_string(man_cook + woman_art) == woman_art + man_cook

    def test_keycap_unchanged(self):
        keycap = "1\uFE0F\u20E3"   # 1️⃣
        assert reverse_string(keycap) == keycap

    def test_skin_tone_modifier(self):
        # 👍🏽 = thumbs up + medium skin tone modifier (two code points, one cluster)
        thumbs = "👍\U0001F3FD"
        assert reverse_string(thumbs) == thumbs

    def test_skin_tone_pair_reversed(self):
        thumbs_up   = "👍\U0001F3FD"   # medium
        thumbs_down = "👎\U0001F3FB"   # light
        assert reverse_string(thumbs_up + thumbs_down) == thumbs_down + thumbs_up


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_newlines_and_tabs(self):
        assert reverse_string("a\nb\tc") == "c\tb\na"

    def test_only_spaces(self):
        assert reverse_string("   ") == "   "

    def test_null_character(self):
        assert reverse_string("a\x00b") == "b\x00a"

    def test_long_string(self):
        s = "abcdefghij" * 1000
        assert reverse_string(s) == ("jihgfedcba" * 1000)

    def test_double_reverse_is_identity(self):
        samples = [
            "hello world",
            "café",
            "🇺🇸🇬🇧🇯🇵",
            "👨\u200d👩\u200d👧 family",
            "e\u0301 decomposed",
        ]
        for s in samples:
            assert reverse_string(reverse_string(s)) == s, f"failed for {s!r}"

    def test_type_error_on_non_string(self):
        with pytest.raises(TypeError):
            reverse_string(123)

    def test_type_error_on_bytes(self):
        with pytest.raises(TypeError):
            reverse_string(b"hello")

    def test_type_error_on_none(self):
        with pytest.raises(TypeError):
            reverse_string(None)
