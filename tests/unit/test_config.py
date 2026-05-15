"""Unit tests for the ADMIN_IDS parsing logic from config.py."""


def _parse(s: str) -> list[int]:
    return [int(x) for x in s.split(",") if x.strip().isdigit()]


def test_single_id():
    assert _parse("123456789") == [123456789]


def test_multiple_ids():
    assert _parse("111,222,333") == [111, 222, 333]


def test_empty_string():
    assert _parse("") == []


def test_invalid_value_ignored():
    assert _parse("123,abc,456") == [123, 456]


def test_whitespace_around_digits():
    assert _parse("123, 456") == [123, 456]


def test_all_invalid():
    assert _parse("abc,def") == []


def test_single_zero():
    assert _parse("0") == [0]
