"""
word_frequency.py
-----------------
Utility for counting word frequency in a string.
"""

import re
from collections import Counter
from typing import Optional


def count_word_frequency(
    text: str,
    case_sensitive: bool = False,
    top_n: Optional[int] = None,
) -> dict[str, int]:
    """
    Count the frequency of each word in a string.

    Parameters
    ----------
    text : str
        The input text to analyse.
    case_sensitive : bool, optional
        When False (default) 'Hello' and 'hello' are counted as the same word.
    top_n : int, optional
        When provided, return only the *top_n* most-frequent words.
        If top_n is greater than the number of unique words all words are
        returned.

    Returns
    -------
    dict[str, int]
        Mapping of word → frequency, ordered from most to least frequent.

    Raises
    ------
    TypeError
        If *text* is not a string or *top_n* is not an integer (when given).
    ValueError
        If *top_n* is not a positive integer.

    Examples
    --------
    >>> count_word_frequency("the cat sat on the mat")
    {'the': 2, 'cat': 1, 'sat': 1, 'on': 1, 'mat': 1}

    >>> count_word_frequency("Hello hello HELLO", case_sensitive=False)
    {'hello': 3}

    >>> count_word_frequency("Hello hello HELLO", case_sensitive=True)
    {'Hello': 1, 'hello': 1, 'HELLO': 1}
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__!r}")
    if top_n is not None:
        if not isinstance(top_n, int) or isinstance(top_n, bool):
            raise TypeError(f"top_n must be an int, got {type(top_n).__name__!r}")
        if top_n < 1:
            raise ValueError(f"top_n must be a positive integer, got {top_n}")

    # Extract words: sequences of alphanumeric chars / apostrophes (contractions)
    words = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)*", text)

    if not case_sensitive:
        words = [w.lower() for w in words]

    counts = Counter(words)

    if top_n is not None:
        results = dict(counts.most_common(top_n))
    else:
        results = dict(counts.most_common())   # sorted most → least frequent

    return results
