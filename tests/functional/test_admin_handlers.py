from unittest.mock import AsyncMock, MagicMock, patch, ANY
import pytest
import bot.handlers.admin as admin_module
from bot.handlers.admin import (
    start_add_category, save_category,
    start_add_recipe, recipe_category_chosen,
    recipe_name, recipe_description, recipe_ingredients, recipe_steps, recipe_media,
    start_delete, delete_recipe_cb,
)
from tests.helpers import make_message, make_callback, make_fsm

ADMIN_ID = 1111
REGULAR_ID = 9999


# ── Add Category ──────────────────────────────────────────────────────────────

async def test_start_add_category_sets_state():
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_add_category(msg, state)
    state.set_state.assert_called_once()
    msg.answer.assert_called_once_with("Enter category name:", reply_markup=ANY)


async def test_start_add_category_non_admin_ignored():
    msg = make_message(user_id=REGULAR_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_add_category(msg, state)
    state.set_state.assert_not_called()
    msg.answer.assert_not_called()


async def test_save_category_success():
    msg = make_message(text="Soups")
    state = make_fsm()
    with patch("bot.handlers.admin.add_category", new=AsyncMock(return_value=1)):
        await save_category(msg, state)
    state.clear.assert_called_once()
    msg.answer.assert_called_once()
    assert "Soups" in msg.answer.call_args.args[0]


async def test_save_category_strips_whitespace():
    msg = make_message(text="  Soups  ")
    state = make_fsm()
    with patch("bot.handlers.admin.add_category", new=AsyncMock(return_value=1)) as mock_add:
        await save_category(msg, state)
    mock_add.assert_called_once_with("Soups")


async def test_save_category_cancel():
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await save_category(msg, state)
    state.clear.assert_called_once()
    msg.answer.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


# ── Add Recipe ────────────────────────────────────────────────────────────────

async def test_start_add_recipe_admin_with_categories():
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await start_add_recipe(msg, state)
    state.set_state.assert_called_once()
    msg.answer.assert_called_once()


async def test_start_add_recipe_admin_no_categories():
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_add_recipe(msg, state)
    msg.answer.assert_called_once_with("Add at least one category first.")
    state.set_state.assert_not_called()


async def test_start_add_recipe_non_admin_ignored():
    msg = make_message(user_id=REGULAR_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_add_recipe(msg, state)
    msg.answer.assert_not_called()


async def test_recipe_category_chosen_saves_id():
    cb = make_callback("cat:5")
    state = make_fsm()
    await recipe_category_chosen(cb, state)
    state.update_data.assert_called_once_with(category_id=5)
    state.set_state.assert_called_once()
    cb.message.answer.assert_called_once()


async def test_recipe_name_saves_and_advances():
    msg = make_message(text="Borsch")
    state = make_fsm()
    await recipe_name(msg, state)
    state.update_data.assert_called_once_with(name="Borsch")
    state.set_state.assert_called_once()


async def test_recipe_name_cancel():
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_name(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


async def test_recipe_description_saves_and_advances():
    msg = make_message(text="Tasty soup")
    state = make_fsm()
    await recipe_description(msg, state)
    state.update_data.assert_called_once_with(description="Tasty soup")
    state.set_state.assert_called_once()


async def test_recipe_description_cancel():
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_description(msg, state)
    state.clear.assert_called_once()


async def test_recipe_ingredients_saves_and_advances():
    msg = make_message(text="Beets\nCabbage")
    state = make_fsm()
    await recipe_ingredients(msg, state)
    state.update_data.assert_called_once_with(ingredients="Beets\nCabbage")
    state.set_state.assert_called_once()


async def test_recipe_steps_saves_and_advances():
    msg = make_message(text="1. Boil\n2. Serve")
    state = make_fsm()
    await recipe_steps(msg, state)
    state.update_data.assert_called_once_with(steps="1. Boil\n2. Serve")
    state.set_state.assert_called_once()


async def test_recipe_media_skip_saves_without_media():
    msg = make_message(text="skip")
    msg.photo = None
    msg.video = None
    data = {"category_id": 1, "name": "Borsch",
            "description": "Classic", "ingredients": "Beets", "steps": "Cook"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=7)) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_called_once()
    assert mock_add.call_args.kwargs["media_type"] is None
    assert mock_add.call_args.kwargs["media_id"] is None
    state.clear.assert_called_once()
    assert "Borsch" in msg.answer.call_args.args[0]


async def test_recipe_media_with_photo():
    photo = [MagicMock(file_id="photo_file_id")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    data = {"category_id": 1, "name": "Borsch",
            "description": "Classic", "ingredients": "Beets", "steps": "Cook"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=8)) as mock_add:
        await recipe_media(msg, state)
    assert mock_add.call_args.kwargs["media_type"] == "photo"
    assert mock_add.call_args.kwargs["media_id"] == "photo_file_id"


async def test_recipe_media_with_video():
    video = MagicMock(file_id="video_file_id")
    msg = make_message(video=video)
    msg.text = None
    msg.photo = None
    data = {"category_id": 1, "name": "Borsch",
            "description": "Classic", "ingredients": "Beets", "steps": "Cook"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=9)) as mock_add:
        await recipe_media(msg, state)
    assert mock_add.call_args.kwargs["media_type"] == "video"
    assert mock_add.call_args.kwargs["media_id"] == "video_file_id"


async def test_recipe_media_invalid_input_does_not_save():
    msg = make_message(text="not valid")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"name": "Borsch"})
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_not_called()
    state.clear.assert_not_called()


async def test_recipe_media_cancel():
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_media(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


# ── Delete ────────────────────────────────────────────────────────────────────

async def test_start_delete_admin_with_categories():
    msg = make_message(user_id=ADMIN_ID)
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await start_delete(msg)
    msg.answer.assert_called_once()


async def test_start_delete_admin_no_categories():
    msg = make_message(user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_delete(msg)
    msg.answer.assert_called_once_with("Nothing to delete.")


async def test_start_delete_non_admin_ignored():
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_delete(msg)
    msg.answer.assert_not_called()


async def test_delete_recipe_cb_admin():
    cb = make_callback("del_recipe:7", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()):
            await delete_recipe_cb(cb)
    cb.answer.assert_called_once_with("Recipe deleted.", show_alert=True)
    cb.message.delete.assert_called_once()


async def test_delete_recipe_cb_non_admin():
    cb = make_callback("del_recipe:7", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()) as mock_del:
            await delete_recipe_cb(cb)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)
    mock_del.assert_not_called()
    cb.message.delete.assert_not_called()


async def test_delete_recipe_cb_parses_id():
    cb = make_callback("del_recipe:42", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()) as mock_del:
            await delete_recipe_cb(cb)
    mock_del.assert_called_once_with(42)
