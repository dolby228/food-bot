from unittest.mock import AsyncMock, MagicMock


def make_message(text=None, user_id=99999, photo=None, video=None):
    msg = MagicMock()
    msg.text = text
    msg.from_user = MagicMock()
    msg.from_user.id = user_id
    msg.photo = photo
    msg.video = video
    msg.answer = AsyncMock()
    msg.delete = AsyncMock()
    msg.edit_text = AsyncMock()
    msg.answer_photo = AsyncMock()
    msg.answer_video = AsyncMock()
    return msg


def make_callback(data, user_id=99999):
    cb = MagicMock()
    cb.data = data
    cb.from_user = MagicMock()
    cb.from_user.id = user_id
    cb.answer = AsyncMock()
    cb.message = MagicMock()
    cb.message.edit_text = AsyncMock()
    cb.message.answer = AsyncMock()
    cb.message.delete = AsyncMock()
    cb.message.answer_photo = AsyncMock()
    cb.message.answer_video = AsyncMock()
    return cb


def make_fsm(data=None):
    ctx = MagicMock()
    ctx.set_state = AsyncMock()
    ctx.get_state = AsyncMock(return_value=None)
    ctx.update_data = AsyncMock()
    ctx.get_data = AsyncMock(return_value=data or {})
    ctx.clear = AsyncMock()
    return ctx
