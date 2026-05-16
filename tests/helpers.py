"""Shared factory functions for building mock aiogram objects in tests.

These are plain functions (not pytest fixtures) so they can be imported and
called directly inside any test or fixture without going through pytest's
dependency injection machinery.
"""

from unittest.mock import AsyncMock, MagicMock


def make_message(
    text: str | None = None,
    user_id: int = 99999,
    photo=None,
    video=None,
) -> MagicMock:
    """Return a MagicMock that mimics an aiogram Message object.

    All async methods (answer, delete, …) are pre-configured as AsyncMocks
    so they can be awaited and inspected with assert_called_once etc.
    """
    msg = MagicMock()
    msg.text = text
    msg.from_user = MagicMock()
    msg.from_user.id = user_id
    msg.photo = photo
    msg.video = video
    msg.media_group_id = None
    msg.answer = AsyncMock()
    msg.delete = AsyncMock()
    msg.edit_text = AsyncMock()
    msg.answer_photo = AsyncMock()
    msg.answer_video = AsyncMock()
    msg.answer_media_group = AsyncMock()
    return msg


def make_callback(data: str, user_id: int = 99999) -> MagicMock:
    """Return a MagicMock that mimics an aiogram CallbackQuery object.

    The nested .message attribute is itself a MagicMock with all relevant
    async methods pre-configured.
    """
    cb = MagicMock()
    cb.data = data
    cb.from_user = MagicMock()
    cb.from_user.id = user_id
    cb.answer = AsyncMock()
    cb.message = MagicMock()
    cb.message.caption = None
    cb.message.edit_text = AsyncMock()
    cb.message.edit_caption = AsyncMock()
    cb.message.answer = AsyncMock()
    cb.message.delete = AsyncMock()
    cb.message.answer_photo = AsyncMock()
    cb.message.answer_video = AsyncMock()
    cb.message.answer_media_group = AsyncMock()
    return cb


def make_fsm(data: dict | None = None) -> MagicMock:
    """Return a MagicMock that mimics an aiogram FSMContext object.

    get_data() returns the provided data dict (defaults to empty dict).
    All state-mutation methods are AsyncMocks.
    """
    ctx = MagicMock()
    ctx.set_state = AsyncMock()
    ctx.get_state = AsyncMock(return_value=None)
    ctx.update_data = AsyncMock()
    ctx.get_data = AsyncMock(return_value=data or {})
    ctx.clear = AsyncMock()
    return ctx
