"""Unit tests for the _parse_media_ids helper in bot/handlers/user.py.

_parse_media_ids converts a stored media_id string (either a plain Telegram
file_id or a JSON array of file_ids written by the album accumulator) into a
list of file_id strings. These tests cover every branch of the helper.
"""

from bot.handlers.user import _parse_media_ids


def test_plain_file_id_returns_single_element_list():
    """A plain Telegram file_id string must be wrapped in a one-element list."""
    assert _parse_media_ids("AgACAgIAAxkB") == ["AgACAgIAAxkB"]


def test_json_list_of_ids_returned_as_list():
    """A JSON-encoded list of file_ids must be decoded to a Python list."""
    assert _parse_media_ids('["f1", "f2", "f3"]') == ["f1", "f2", "f3"]


def test_json_list_single_element_returned_as_list():
    """A JSON list with one element must still return a list (not unwrapped)."""
    assert _parse_media_ids('["only_one"]') == ["only_one"]


def test_empty_json_array_falls_back_to_plain_string():
    """An empty JSON array [] is falsy so the function falls back to wrapping the raw string."""
    assert _parse_media_ids("[]") == ["[]"]


def test_invalid_json_falls_back_to_plain_string():
    """Non-JSON text must be returned as a single-element list without raising."""
    assert _parse_media_ids("not-json-at-all") == ["not-json-at-all"]


def test_json_string_scalar_falls_back_to_plain():
    """A JSON string scalar (not a list) must be treated as a plain file_id."""
    assert _parse_media_ids('"just a string"') == ['"just a string"']


def test_json_number_falls_back_to_plain():
    """A JSON number must be treated as a plain file_id string."""
    assert _parse_media_ids("42") == ["42"]


def test_json_object_falls_back_to_plain():
    """A JSON object must be treated as a plain file_id string."""
    assert _parse_media_ids('{"id": "f1"}') == ['{"id": "f1"}']


def test_large_photo_list_preserved():
    """A list of 13 file_ids must be returned intact for chunking downstream."""
    ids = [f"file_{i}" for i in range(13)]
    import json
    assert _parse_media_ids(json.dumps(ids)) == ids
