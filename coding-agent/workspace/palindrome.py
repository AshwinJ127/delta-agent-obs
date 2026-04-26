import re


def is_palindrome(s: str) -> bool:
    """
    Check if a string is a palindrome, ignoring spaces, punctuation, and case.

    A palindrome reads the same forwards and backwards after stripping out
    everything except alphanumeric characters and normalising to lowercase.

    Args:
        s: The input string to check.

    Returns:
        True if the cleaned string is a palindrome, False otherwise.
    """
    if not isinstance(s, str):
        raise TypeError(f"Expected a string, got {type(s).__name__}")

    cleaned = re.sub(r"[^a-zA-Z0-9]", "", s).lower()
    return cleaned == cleaned[::-1]
