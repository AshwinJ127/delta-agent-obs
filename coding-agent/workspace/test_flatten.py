import pytest
from flatten import flatten


# ---------------------------------------------------------------------------
# Basic cases
# ---------------------------------------------------------------------------

def test_empty_list():
    assert flatten([]) == []

def test_single_element():
    assert flatten([42]) == [42]

def test_already_flat():
    assert flatten([1, 2, 3, 4, 5]) == [1, 2, 3, 4, 5]


# ---------------------------------------------------------------------------
# Nested lists
# ---------------------------------------------------------------------------

def test_one_level_deep():
    assert flatten([1, [2, 3], 4]) == [1, 2, 3, 4]

def test_two_levels_deep():
    assert flatten([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]

def test_arbitrary_depth():
    assert flatten([[[[[1]]]], [[[2]]], [3]]) == [1, 2, 3]

def test_deeply_nested_single_item():
    deep = [1]
    for _ in range(100):          # wrap 100 levels deep
        deep = [deep]
    assert flatten(deep) == [1]

def test_ragged_structure():
    assert flatten([1, [2, [3, [4, [5]]]], 6, [7]]) == [1, 2, 3, 4, 5, 6, 7]


# ---------------------------------------------------------------------------
# Mixed types
# ---------------------------------------------------------------------------

def test_mixed_types():
    assert flatten([1, "hello", [2.5, [True, None]]]) == [1, "hello", 2.5, True, None]

def test_strings_are_atomic():
    """Strings must NOT be split into individual characters."""
    assert flatten(["abc", ["def", "ghi"]]) == ["abc", "def", "ghi"]

def test_bytes_are_atomic():
    """bytes objects must NOT be iterated over."""
    assert flatten([b"data", [b"more"]]) == [b"data", b"more"]

def test_integers_and_floats():
    assert flatten([1, [2.0, [3, 4.5]]]) == [1, 2.0, 3, 4.5]

def test_boolean_values():
    assert flatten([True, [False, [True]]]) == [True, False, True]

def test_none_values():
    assert flatten([None, [None, [None]]]) == [None, None, None]


# ---------------------------------------------------------------------------
# Other iterables
# ---------------------------------------------------------------------------

def test_nested_tuples():
    """Tuples should be flattened just like lists."""
    assert flatten((1, (2, (3,)))) == [1, 2, 3]

def test_mixed_list_and_tuple():
    assert flatten([1, (2, [3, (4,)])]) == [1, 2, 3, 4]

def test_generator_input():
    """A generator as the top-level input should be handled."""
    gen = (x for x in [1, [2, [3]]])
    assert flatten(gen) == [1, 2, 3]

def test_set_input():
    """Sets are iterable; result order may vary so just check membership."""
    result = flatten({1, 2, 3})
    assert sorted(result) == [1, 2, 3]


# ---------------------------------------------------------------------------
# Edge / boundary cases
# ---------------------------------------------------------------------------

def test_nested_empty_lists():
    assert flatten([[], [[]], [[[]]]]) == []

def test_mix_of_empty_and_values():
    assert flatten([1, [], [2, [], [3]]]) == [1, 2, 3]

def test_scalar_string_at_top_level():
    """A bare string (not in a list) should be returned as-is."""
    assert flatten("hello") == ["hello"]

def test_scalar_int_at_top_level():
    """A bare integer should be wrapped in a list."""
    assert flatten(7) == [7]

def test_large_flat_list():
    big = list(range(10_000))
    assert flatten(big) == big

def test_large_nested_list():
    nested = list(range(1_000))
    for _ in range(10):               # wrap 10 extra levels
        nested = [nested]
    assert flatten(nested) == list(range(1_000))
