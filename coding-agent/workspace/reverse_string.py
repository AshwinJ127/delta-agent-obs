"""
reverse_string.py
-----------------
A Unicode-aware string reversal function.

Key challenge: Some Unicode characters are made up of multiple code points
that must stay together:
  - Grapheme clusters  e.g. é (e + combining accent), family emoji 👨‍👩‍👧‍👦
  - Surrogate pairs    (already handled transparently by Python 3 str)
  - Zero-width joiners (ZWJ sequences) e.g. 👨‍💻
  - Regional indicator pairs (flag emoji) e.g. 🇺🇸

The `unicodedata` / `regex` approach: the third-party `regex` module exposes
`\X`, the Unicode "extended grapheme cluster" escape, which is the gold-standard
way to split a string into user-perceived characters.  We fall back to the
built-in `unicodedata` + manual combining-character logic when `regex` is not
installed so the module works with zero dependencies.
"""

import unicodedata

try:
    import regex as _regex
    _HAS_REGEX = True
except ImportError:  # pragma: no cover
    _HAS_REGEX = False


def _grapheme_clusters_builtin(text: str) -> list[str]:
    """
    Split *text* into grapheme clusters using only the stdlib.

    Strategy: walk code points left-to-right; a code point that has Unicode
    category 'M' (Mark / combining character) or is a Zero-Width Joiner (U+200D)
    or a Variation Selector is appended to the current cluster rather than
    starting a new one.  Regional Indicator pairs (flags) are also kept together.
    """
    if not text:
        return []

    REGIONAL_INDICATOR_START = 0x1F1E6
    REGIONAL_INDICATOR_END   = 0x1F1FF
    ZWJ                      = "\u200D"
    VS_START, VS_END         = 0xFE00, 0xFE0F   # variation selectors
    VS16                     = "\uFE0F"
    COMBINING_ENCLOSING_KEYCAP = "\u20E3"

    clusters: list[str] = []
    current = ""

    i = 0
    chars = list(text)  # Python str iterates by code point already
    while i < len(chars):
        ch = chars[i]
        cp = ord(ch)

        if not current:
            current = ch
            i += 1
            continue

        cat = unicodedata.category(ch)
        prev_cp = ord(current[-1])

        # Rule 1: combining marks attach to the preceding cluster
        if cat.startswith("M"):
            current += ch
            i += 1
            continue

        # Rule 2: ZWJ keeps the sequence together (emoji ZWJ sequences)
        if ch == ZWJ or (current and current[-1] == ZWJ):
            current += ch
            i += 1
            continue

        # Rule 3: variation selectors attach to the preceding cluster
        if VS_START <= cp <= VS_END:
            current += ch
            i += 1
            continue

        # Rule 4: U+20E3 COMBINING ENCLOSING KEYCAP attaches
        if ch == COMBINING_ENCLOSING_KEYCAP:
            current += ch
            i += 1
            continue

        # Rule 5: Regional Indicator pairs form flag emoji
        if (REGIONAL_INDICATOR_START <= prev_cp <= REGIONAL_INDICATOR_END and
                REGIONAL_INDICATOR_START <= cp   <= REGIONAL_INDICATOR_END and
                len(current) == 1):          # only pair the *first* two RIs
            current += ch
            i += 1
            continue

        # Otherwise: start a new cluster
        clusters.append(current)
        current = ch
        i += 1

    if current:
        clusters.append(current)

    return clusters


def grapheme_clusters(text: str) -> list[str]:
    """Return a list of user-perceived characters (grapheme clusters)."""
    if _HAS_REGEX:
        return _regex.findall(r"\X", text)
    return _grapheme_clusters_builtin(text)


def reverse_string(text: str) -> str:
    """
    Reverse *text* while keeping Unicode grapheme clusters intact.

    Parameters
    ----------
    text : str
        The input string (may contain any Unicode, including emoji,
        accented characters, flags, ZWJ sequences, etc.).

    Returns
    -------
    str
        The grapheme-cluster-reversed string.

    Raises
    ------
    TypeError
        If *text* is not a ``str``.

    Examples
    --------
    >>> reverse_string("hello")
    'olleh'
    >>> reverse_string("café")
    'éfac'
    >>> reverse_string("🇺🇸🇬🇧")
    '🇬🇧🇺🇸'
    """
    if not isinstance(text, str):
        raise TypeError(f"expected str, got {type(text).__name__!r}")

    clusters = grapheme_clusters(text)
    return "".join(reversed(clusters))
