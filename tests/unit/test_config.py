"""Unit tests for the ADMIN_IDS parsing logic in config.py.

Rather than reloading the module (which interacts with the filesystem via
python-dotenv), we test the parsing expression in isolation by replicating
the same list-comprehension logic used in config.py.
"""


def _parse(s: str) -> list[int]:
    """Replicate the ADMIN_IDS parsing logic from config.py."""
    return [int(x) for x in s.split(",") if x.strip().isdigit()]


def test_single_id():
    """A single numeric string should produce a one-element list."""
    assert _parse("123456789") == [123456789]


def test_multiple_ids():
    """Comma-separated numeric strings should produce a matching list."""
    assert _parse("111,222,333") == [111, 222, 333]


def test_empty_string():
    """An empty string should produce an empty list without raising."""
    assert _parse("") == []


def test_invalid_value_ignored():
    """Non-numeric tokens should be silently ignored."""
    assert _parse("123,abc,456") == [123, 456]


def test_whitespace_around_digits():
    """Digits with surrounding whitespace should be accepted."""
    assert _parse("123, 456") == [123, 456]


def test_all_invalid():
    """A string with no numeric tokens should produce an empty list."""
    assert _parse("abc,def") == []


def test_single_zero():
    """Zero is a valid (though unusual) admin ID."""
    assert _parse("0") == [0]
