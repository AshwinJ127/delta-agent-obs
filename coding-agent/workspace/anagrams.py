"""
anagrams.py
-----------
A function that groups anagrams together from a list of strings.

Approach:
  - For each word, sort its characters to produce a canonical key.
  - Words that are anagrams of each other will share the same sorted key.
  - Collect words into groups using a dictionary keyed by that sorted string.
"""

from collections import defaultdict


def group_anagrams(words: list[str]) -> list[list[str]]:
    """
    Group anagrams together from a list of strings.

    Two words are anagrams if they contain the same characters
    in the same frequencies, regardless of order (case-sensitive).

    Parameters
    ----------
    words : list[str]
        The input list of strings to group.

    Returns
    -------
    list[list[str]]
        A list of groups, where each group is a list of anagrams.
        The order of groups and words within each group mirrors
        their first appearance in the input.

    Examples
    --------
    >>> group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]
    """
    groups: dict[str, list[str]] = defaultdict(list)

    for word in words:
        key = "".join(sorted(word))   # e.g. "eat" → "aet"
        groups[key].append(word)

    return list(groups.values())
