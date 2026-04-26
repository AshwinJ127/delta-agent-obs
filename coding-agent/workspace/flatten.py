from typing import Any, Iterator


def flatten(nested: Any) -> list:
    """
    Flatten a nested list (or any nested iterable, excluding strings/bytes)
    to arbitrary depth.

    Args:
        nested: A (possibly nested) list or iterable to flatten.

    Returns:
        A single flat list containing all scalar values from the input.

    Examples:
        >>> flatten([1, [2, [3, [4]], 5]])
        [1, 2, 3, 4, 5]
        >>> flatten([1, "hello", [2, [3]]])
        [1, 'hello', 2, 3]
    """
    return list(_flatten_iter(nested))


def _flatten_iter(nested: Any) -> Iterator:
    """Recursively yield all non-iterable items from *nested*."""
    # Treat strings and bytes as atomic values (not iterable containers)
    if isinstance(nested, (str, bytes)):
        yield nested
    else:
        try:
            for item in nested:
                yield from _flatten_iter(item)
        except TypeError:
            # Not iterable → it's a scalar value
            yield nested
