"""Functional tests for admin handlers in bot/handlers/admin.py.

Covers the FSM-based add-category / add-recipe wizards and the full
inline-button delete flow introduced in the latest redesign.
Database functions and ADMIN_IDS are mocked so no real DB is needed.
"""

from unittest.mock import ANY, AsyncMock, MagicMock, patch

import bot.handlers.admin as admin_module
from bot.handlers.admin import (
    del_cancel,
    del_cat_confirm,
    del_cat_list,
    del_cat_yes,
    del_recipe_cats,
    del_recipe_confirm,
    del_recipe_from_detail,
    del_recipe_list,
    del_recipe_yes,
    edit_cancel,
    edit_category_chosen,
    edit_field_chosen,
    edit_media_received,
    edit_recipe_start,
    edit_value_received,
    recipe_category_chosen,
    recipe_description,
    recipe_ingredients,
    recipe_media,
    recipe_name,
    save_category,
    start_add_category,
    start_add_recipe,
    start_delete,
)
from tests.helpers import make_callback, make_fsm, make_message

ADMIN_ID = 1111
REGULAR_ID = 9999


# ── Add Category ──────────────────────────────────────────────────────────────

async def test_start_add_category_sets_state():
    """Admin pressing ➕ Add Category must enter the waiting_name FSM state."""
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_add_category(msg, state)
    state.set_state.assert_called_once()
    msg.answer.assert_called_once_with("Enter category name:", reply_markup=ANY)


async def test_start_add_category_non_admin_ignored():
    """Non-admins pressing ➕ Add Category must be silently ignored."""
    msg = make_message(user_id=REGULAR_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_add_category(msg, state)
    state.set_state.assert_not_called()
    msg.answer.assert_not_called()


async def test_save_category_success():
    """A valid name must be saved and a success message sent."""
    msg = make_message(text="Soups")
    state = make_fsm()
    with patch("bot.handlers.admin.add_category", new=AsyncMock(return_value=1)):
        await save_category(msg, state)
    state.clear.assert_called_once()
    msg.answer.assert_called_once()
    assert "Soups" in msg.answer.call_args.args[0]


async def test_save_category_strips_whitespace():
    """The category name must be stripped of surrounding whitespace before saving."""
    msg = make_message(text="  Soups  ")
    state = make_fsm()
    with patch("bot.handlers.admin.add_category", new=AsyncMock(return_value=1)) as mock_add:
        await save_category(msg, state)
    mock_add.assert_called_once_with("Soups")


async def test_save_category_cancel():
    """Sending ❌ Cancel must clear FSM state without saving anything."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await save_category(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


# ── Add Recipe ────────────────────────────────────────────────────────────────

async def test_start_add_recipe_admin_with_categories():
    """Admin with existing categories must enter the waiting_category FSM state."""
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await start_add_recipe(msg, state)
    state.set_state.assert_called_once()
    msg.answer.assert_called_once()


async def test_start_add_recipe_admin_no_categories():
    """Admin must be told to create a category first when none exist."""
    msg = make_message(user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_add_recipe(msg, state)
    msg.answer.assert_called_once_with("Add at least one category first.")
    state.set_state.assert_not_called()


async def test_start_add_recipe_non_admin_ignored():
    """Non-admins pressing ➕ Add Recipe must be silently ignored."""
    msg = make_message(user_id=REGULAR_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await start_add_recipe(msg, state)
    msg.answer.assert_not_called()


async def test_recipe_category_chosen_saves_id():
    """Choosing a category must store category_id and advance to waiting_name."""
    cb = make_callback("cat:5")
    state = make_fsm()
    await recipe_category_chosen(cb, state)
    state.update_data.assert_called_once_with(category_id=5)
    state.set_state.assert_called_once()
    cb.message.answer.assert_called_once()


async def test_recipe_name_saves_and_advances():
    """Entering a recipe name must store it and advance to waiting_description."""
    msg = make_message(text="Borsch")
    state = make_fsm()
    await recipe_name(msg, state)
    state.update_data.assert_called_once_with(name="Borsch")
    state.set_state.assert_called_once()


async def test_recipe_name_cancel():
    """❌ Cancel at the name step must clear FSM state."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_name(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


async def test_recipe_description_saves_and_advances():
    """Entering a description must store it and advance to waiting_ingredients."""
    msg = make_message(text="Tasty soup")
    state = make_fsm()
    await recipe_description(msg, state)
    state.update_data.assert_called_once_with(description="Tasty soup")
    state.set_state.assert_called_once()


async def test_recipe_description_cancel():
    """❌ Cancel at the description step must clear FSM state."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_description(msg, state)
    state.clear.assert_called_once()


async def test_recipe_ingredients_saves_and_advances_to_media():
    """Entering ingredients must store them and advance directly to waiting_media."""
    msg = make_message(text="Beets\nCabbage")
    state = make_fsm()
    await recipe_ingredients(msg, state)
    state.update_data.assert_called_once_with(ingredients="Beets\nCabbage")
    state.set_state.assert_called_once()
    msg.answer.assert_called_once()
    assert "photo" in msg.answer.call_args.args[0].lower() or "video" in msg.answer.call_args.args[0].lower()


async def test_recipe_media_skip_saves_without_media():
    """Typing 'skip' before any photos must save the recipe with no media."""
    msg = make_message(text="skip")
    msg.photo = None
    msg.video = None
    data = {"category_id": 1, "name": "Borsch", "description": "Classic", "ingredients": "Beets"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=7)) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_called_once()
    assert mock_add.call_args.kwargs["media_type"] is None
    assert mock_add.call_args.kwargs["media_id"] is None
    assert mock_add.call_args.kwargs["steps"] == ""
    state.clear.assert_called_once()
    assert "Borsch" in msg.answer.call_args.args[0]


async def test_recipe_media_single_photo_accumulates():
    """Sending a single photo must accumulate it (not save yet) and prompt for more."""
    photo = [MagicMock(file_id="photo_file_id")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    data = {"category_id": 1, "name": "Borsch", "description": "Classic", "ingredients": "Beets"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_not_called()
    state.update_data.assert_called_once_with(photo_ids=["photo_file_id"])
    assert "done" in msg.answer.call_args.args[0].lower()


async def test_recipe_media_done_saves_accumulated_photos():
    """Typing 'done' after photos are collected must save with all file_ids."""
    msg = make_message(text="done")
    msg.photo = None
    msg.video = None
    data = {
        "category_id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "photo_ids": ["f1", "f2", "f3"],
    }
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=5)) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_called_once()
    assert mock_add.call_args.kwargs["media_type"] == "photo"
    import json as _json
    assert _json.loads(mock_add.call_args.kwargs["media_id"]) == ["f1", "f2", "f3"]
    state.clear.assert_called_once()


async def test_recipe_media_done_without_photos_shows_error():
    """Typing 'done' with no photos collected must show an error, not save."""
    msg = make_message(text="done")
    msg.photo = None
    msg.video = None
    data = {"category_id": 1, "name": "Borsch", "description": "Classic", "ingredients": "Beets"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_not_called()
    state.clear.assert_not_called()


async def test_recipe_media_album_buffers_photos():
    """First photo from an album must start buffering and not call add_recipe."""
    photo = [MagicMock(file_id="p1")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    msg.media_group_id = "album_abc"
    data = {"category_id": 1, "name": "Borsch", "description": "Classic", "ingredients": "Beets"}
    state = make_fsm(data=data)
    import bot.handlers.admin as adm
    adm._album_buffer.pop("album_abc", None)
    adm._album_tasks.pop("album_abc", None)

    def _no_task(coro, **kw):
        coro.close()
        return MagicMock()

    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        with patch("asyncio.create_task", side_effect=_no_task):
            await recipe_media(msg, state)
    mock_add.assert_not_called()
    assert "album_abc" in adm._album_buffer
    assert "p1" in adm._album_buffer["album_abc"]
    adm._album_buffer.pop("album_abc", None)
    adm._album_tasks.pop("album_abc", None)


async def test_recipe_media_with_video():
    """Sending a video must save the recipe immediately with media_type='video'."""
    video = MagicMock(file_id="video_file_id")
    msg = make_message(video=video)
    msg.text = None
    msg.photo = None
    data = {"category_id": 1, "name": "Borsch", "description": "Classic", "ingredients": "Beets"}
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock(return_value=9)) as mock_add:
        await recipe_media(msg, state)
    assert mock_add.call_args.kwargs["media_type"] == "video"
    assert mock_add.call_args.kwargs["media_id"] == "video_file_id"
    assert mock_add.call_args.kwargs["steps"] == ""


async def test_recipe_media_invalid_input_does_not_save():
    """An unrecognised message must show a prompt without saving."""
    msg = make_message(text="not valid")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"name": "Borsch"})
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_not_called()
    state.clear.assert_not_called()


async def test_recipe_media_cancel():
    """❌ Cancel at the media step must clear FSM state without saving."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_media(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


# ── Delete flow ───────────────────────────────────────────────────────────────

async def test_start_delete_shows_type_keyboard():
    """Admin pressing 🗑 Delete must be shown the type selector keyboard."""
    msg = make_message(user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_delete(msg)
    msg.answer.assert_called_once_with("What do you want to delete?", reply_markup=ANY)


async def test_start_delete_non_admin_ignored():
    """Non-admins pressing 🗑 Delete must be silently ignored."""
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await start_delete(msg)
    msg.answer.assert_not_called()


async def test_del_cat_list_shows_categories():
    """del:cat_list callback must display the category list for deletion."""
    cb = make_callback("del:cat_list", user_id=ADMIN_ID)
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await del_cat_list(cb)
    cb.message.edit_text.assert_called_once()


async def test_del_cat_list_empty():
    """del:cat_list with no categories must show an alert."""
    cb = make_callback("del:cat_list", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await del_cat_list(cb)
    cb.answer.assert_called_once_with("No categories to delete.", show_alert=True)


async def test_del_cat_list_non_admin():
    """del:cat_list from a non-admin must show a 'Not allowed' alert."""
    cb = make_callback("del:cat_list", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await del_cat_list(cb)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)


async def test_del_cat_confirm_shows_name():
    """del:cat_confirm:<id> must show the category name in the confirmation text."""
    cb = make_callback("del:cat_confirm:1")
    cats = [{"id": 1, "name": "Soups"}]
    with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
        await del_cat_confirm(cb)
    cb.message.edit_text.assert_called_once()
    assert "Soups" in cb.message.edit_text.call_args.args[0]


async def test_del_cat_yes_deletes_and_confirms():
    """del:cat_yes:<id> must call delete_category with the correct ID."""
    cb = make_callback("del:cat_yes:3", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_category", new=AsyncMock()) as mock_del:
            await del_cat_yes(cb)
    mock_del.assert_called_once_with(3)
    cb.message.edit_text.assert_called_once_with("✅ Category deleted.")


async def test_del_cat_yes_non_admin():
    """del:cat_yes from a non-admin must not delete anything."""
    cb = make_callback("del:cat_yes:3", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_category", new=AsyncMock()) as mock_del:
            await del_cat_yes(cb)
    mock_del.assert_not_called()
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)


async def test_del_recipe_cats_shows_categories():
    """del:recipe_cats must list categories for drill-down recipe selection."""
    cb = make_callback("del:recipe_cats", user_id=ADMIN_ID)
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await del_recipe_cats(cb)
    cb.message.edit_text.assert_called_once()


async def test_del_recipe_cats_empty():
    """del:recipe_cats with no categories must show an alert."""
    cb = make_callback("del:recipe_cats", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await del_recipe_cats(cb)
    cb.answer.assert_called_once_with("No categories.", show_alert=True)


async def test_del_recipe_list_shows_recipes():
    """del:recipe_list:<id> must display the recipes inside the category."""
    cb = make_callback("del:recipe_list:1")
    recipes = [{"id": 10, "name": "Borsch"}]
    with patch("bot.handlers.admin.get_recipes", new=AsyncMock(return_value=recipes)):
        await del_recipe_list(cb)
    cb.message.edit_text.assert_called_once()


async def test_del_recipe_list_empty():
    """del:recipe_list for an empty category must show an alert."""
    cb = make_callback("del:recipe_list:1")
    with patch("bot.handlers.admin.get_recipes", new=AsyncMock(return_value=[])):
        await del_recipe_list(cb)
    cb.answer.assert_called_once_with("No recipes in this category.", show_alert=True)


async def test_del_recipe_confirm_shows_name():
    """del:recipe_confirm:<id> must show the recipe name in the confirmation text."""
    cb = make_callback("del:recipe_confirm:5")
    recipe = {"id": 5, "name": "Borsch", "category_id": 1}
    with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=recipe)):
        await del_recipe_confirm(cb)
    cb.message.edit_text.assert_called_once()
    assert "Borsch" in cb.message.edit_text.call_args.args[0]


async def test_del_recipe_yes_deletes():
    """del:recipe_yes:<id> must call delete_recipe with the correct ID."""
    cb = make_callback("del:recipe_yes:5", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()) as mock_del:
            await del_recipe_yes(cb)
    mock_del.assert_called_once_with(5)
    cb.message.edit_text.assert_called_once_with("✅ Recipe deleted.")


async def test_del_recipe_yes_non_admin():
    """del:recipe_yes from a non-admin must not delete anything."""
    cb = make_callback("del:recipe_yes:5", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()) as mock_del:
            await del_recipe_yes(cb)
    mock_del.assert_not_called()


async def test_del_cancel_edits_message():
    """del:cancel must replace the inline keyboard message with 'Cancelled'."""
    cb = make_callback("del:cancel")
    await del_cancel(cb)
    cb.message.edit_text.assert_called_once_with("Cancelled.")


async def test_del_recipe_from_detail_admin_text_message():
    """🗑 Delete on a text recipe card must show a confirmation via edit_text."""
    cb = make_callback("del_recipe:7", user_id=ADMIN_ID)
    cb.message.caption = None
    recipe = {"id": 7, "name": "Borsch", "category_id": 1}
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=recipe)):
            await del_recipe_from_detail(cb)
    cb.message.edit_text.assert_called_once()
    assert "Borsch" in cb.message.edit_text.call_args.args[0]


async def test_del_recipe_from_detail_admin_caption_message():
    """🗑 Delete on a photo/video recipe card must use edit_caption instead."""
    cb = make_callback("del_recipe:7", user_id=ADMIN_ID)
    cb.message.caption = "some caption"
    recipe = {"id": 7, "name": "Borsch", "category_id": 1}
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=recipe)):
            await del_recipe_from_detail(cb)
    cb.message.edit_caption.assert_called_once()
    assert "Borsch" in cb.message.edit_caption.call_args.kwargs["caption"]


async def test_del_recipe_from_detail_non_admin():
    """🗑 Delete from a non-admin must show a 'Not allowed' alert."""
    cb = make_callback("del_recipe:7", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await del_recipe_from_detail(cb)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)


# ── Edit Recipe flow ──────────────────────────────────────────────────────────

async def test_edit_recipe_start_shows_field_picker():
    """✏️ Edit on a recipe must display the field picker keyboard."""
    cb = make_callback("edit_recipe:7", user_id=ADMIN_ID)
    recipe = {"id": 7, "name": "Borsch", "category_id": 1}
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=recipe)):
            await edit_recipe_start(cb)
    cb.message.edit_text.assert_called_once()
    assert "Borsch" in cb.message.edit_text.call_args.args[0]


async def test_edit_recipe_start_non_admin():
    """edit_recipe from a non-admin must show a 'Not allowed' alert."""
    cb = make_callback("edit_recipe:7", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_recipe_start(cb)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)


async def test_edit_field_text_sets_waiting_value_state():
    """Choosing a text field must enter EditRecipe.waiting_value FSM state."""
    cb = make_callback("edit_field:7:name", user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_field_chosen(cb, state)
    state.set_state.assert_called_once()
    state.update_data.assert_called_once_with(recipe_id=7, field="name")
    cb.message.answer.assert_called_once()


async def test_edit_field_category_shows_category_picker():
    """Choosing 'category' field must show the category picker keyboard."""
    cb = make_callback("edit_field:7:category", user_id=ADMIN_ID)
    state = make_fsm()
    cats = [{"id": 1, "name": "Soups"}]
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=cats)):
            await edit_field_chosen(cb, state)
    state.set_state.assert_called_once()
    cb.message.edit_text.assert_called_once()
    assert "category" in cb.message.edit_text.call_args.args[0].lower()


async def test_edit_field_category_no_categories_shows_alert():
    """Choosing 'category' with no categories must show an alert."""
    cb = make_callback("edit_field:7:category", user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await edit_field_chosen(cb, state)
    cb.answer.assert_called_once_with("No categories available.", show_alert=True)
    state.set_state.assert_not_called()


async def test_edit_field_media_sets_waiting_media_state():
    """Choosing 'media' field must enter EditRecipe.waiting_media FSM state."""
    cb = make_callback("edit_field:7:media", user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_field_chosen(cb, state)
    state.set_state.assert_called_once()
    state.update_data.assert_called_once_with(recipe_id=7)


async def test_edit_value_received_saves_field():
    """Submitting a new text value must call update_recipe_field and confirm."""
    msg = make_message(text="New Borsch Name")
    state = make_fsm(data={"recipe_id": 7, "field": "name"})
    with patch("bot.handlers.admin.update_recipe_field", new=AsyncMock()) as mock_upd:
        await edit_value_received(msg, state)
    mock_upd.assert_called_once_with(7, "name", "New Borsch Name")
    state.clear.assert_called_once()
    assert "✅" in msg.answer.call_args.args[0]


async def test_edit_value_received_strips_whitespace():
    """The new field value must be stripped of surrounding whitespace."""
    msg = make_message(text="  Trimmed  ")
    state = make_fsm(data={"recipe_id": 7, "field": "name"})
    with patch("bot.handlers.admin.update_recipe_field", new=AsyncMock()) as mock_upd:
        await edit_value_received(msg, state)
    mock_upd.assert_called_once_with(7, "name", "Trimmed")


async def test_edit_value_received_cancel():
    """❌ Cancel at the edit value step must clear FSM state without updating."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    with patch("bot.handlers.admin.update_recipe_field", new=AsyncMock()) as mock_upd:
        await edit_value_received(msg, state)
    mock_upd.assert_not_called()
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


async def test_edit_category_chosen_saves_category():
    """Choosing a category in the edit flow must call update_recipe_field."""
    cb = make_callback("edit_cat:7:3")
    state = make_fsm()
    with patch("bot.handlers.admin.update_recipe_field", new=AsyncMock()) as mock_upd:
        await edit_category_chosen(cb, state)
    mock_upd.assert_called_once_with(7, "category_id", "3")
    state.clear.assert_called_once()
    cb.message.edit_text.assert_called_once()
    assert "✅" in cb.message.edit_text.call_args.args[0]


async def test_edit_media_received_photo_accumulates():
    """Sending a single photo in the edit media step must accumulate, not save yet."""
    photo = [MagicMock(file_id="new_photo_id")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_not_called()
    state.update_data.assert_called_once_with(photo_ids=["new_photo_id"])
    assert "done" in msg.answer.call_args.args[0].lower()


async def test_edit_media_received_done_saves():
    """Typing 'done' after collecting photos must call update_recipe_media."""
    msg = make_message(text="done")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7, "photo_ids": ["p1", "p2"]})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    import json as _json
    assert mock_upd.call_args.args[1] == "photo"
    assert _json.loads(mock_upd.call_args.args[2]) == ["p1", "p2"]
    state.clear.assert_called_once()


async def test_edit_media_received_album_buffers():
    """First photo from an album in the edit media step must be buffered (deferred)."""
    photo = [MagicMock(file_id="ep1")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    msg.media_group_id = "edit_album_xyz"
    state = make_fsm(data={"recipe_id": 7})
    import bot.handlers.admin as adm
    adm._album_buffer.pop("edit_album_xyz", None)

    def _no_task(coro, **kw):
        coro.close()
        return MagicMock()

    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        with patch("asyncio.create_task", side_effect=_no_task):
            await edit_media_received(msg, state)
    mock_upd.assert_not_called()
    assert "ep1" in adm._album_buffer.get("edit_album_xyz", [])
    adm._album_buffer.pop("edit_album_xyz", None)
    adm._album_tasks.pop("edit_album_xyz", None)


async def test_edit_media_received_video():
    """Sending a video in the media edit step must call update_recipe_media."""
    video = MagicMock(file_id="new_video_id")
    msg = make_message(video=video)
    msg.text = None
    msg.photo = None
    state = make_fsm(data={"recipe_id": 7})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_called_once_with(7, "video", "new_video_id")
    state.clear.assert_called_once()


async def test_edit_media_received_skip_clears_media():
    """Typing 'skip' in the media edit step must clear the media attachment."""
    msg = make_message(text="skip")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_called_once_with(7, None, None)
    state.clear.assert_called_once()


async def test_edit_media_received_invalid_does_not_save():
    """An unrecognised message in the media edit step must not call update_recipe_media."""
    msg = make_message(text="not valid")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_not_called()
    state.clear.assert_not_called()


async def test_edit_media_received_cancel():
    """❌ Cancel in the media edit step must clear FSM state without updating."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_not_called()
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


async def test_edit_cancel_clears_state_and_edits_message():
    """edit:cancel must clear FSM state and show 'Cancelled'."""
    cb = make_callback("edit:cancel")
    state = make_fsm()
    await edit_cancel(cb, state)
    state.clear.assert_called_once()
    cb.message.edit_text.assert_called_once_with("Cancelled.")


# ── Missing branch coverage ───────────────────────────────────────────────────

async def test_del_recipe_cats_non_admin():
    """del:recipe_cats from a non-admin must show a 'Not allowed' alert."""
    cb = make_callback("del:recipe_cats", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_categories", new=AsyncMock(return_value=[])):
            await del_recipe_cats(cb)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)
    cb.message.edit_text.assert_not_called()


async def test_del_recipe_confirm_recipe_not_found_uses_id_fallback():
    """del:recipe_confirm when recipe is missing must fall back to '#{id}' label."""
    cb = make_callback("del:recipe_confirm:99")
    with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=None)):
        await del_recipe_confirm(cb)
    text = cb.message.edit_text.call_args.args[0]
    assert "#99" in text


async def test_recipe_name_strips_whitespace():
    """Recipe name must be stripped before being saved to FSM state."""
    msg = make_message(text="  Borsch  ")
    state = make_fsm()
    await recipe_name(msg, state)
    state.update_data.assert_called_once_with(name="Borsch")


async def test_recipe_description_strips_whitespace():
    """Recipe description must be stripped before being saved to FSM state."""
    msg = make_message(text="  Classic soup  ")
    state = make_fsm()
    await recipe_description(msg, state)
    state.update_data.assert_called_once_with(description="Classic soup")


async def test_recipe_ingredients_strips_whitespace():
    """Ingredients must be stripped before being saved to FSM state."""
    msg = make_message(text="  Beets\nCabbage  ")
    state = make_fsm()
    await recipe_ingredients(msg, state)
    state.update_data.assert_called_once_with(ingredients="Beets\nCabbage")


async def test_recipe_ingredients_cancel():
    """❌ Cancel at the ingredients step must clear FSM state."""
    msg = make_message(text="❌ Cancel")
    state = make_fsm()
    await recipe_ingredients(msg, state)
    state.clear.assert_called_once()
    assert "Cancelled" in msg.answer.call_args.args[0]


async def test_recipe_media_skip_after_photos_collected_reprompts():
    """Typing 'skip' after photos have already been accumulated must not save
    (skip is only valid before any photos are collected) and must re-prompt."""
    msg = make_message(text="skip")
    msg.photo = None
    msg.video = None
    data = {
        "category_id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "photo_ids": ["f1", "f2"],
    }
    state = make_fsm(data=data)
    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()) as mock_add:
        await recipe_media(msg, state)
    mock_add.assert_not_called()
    state.clear.assert_not_called()
    assert "2" in msg.answer.call_args.args[0]


async def test_recipe_media_album_second_photo_appends_to_buffer():
    """Subsequent photos in the same album must be appended to the buffer
    (not start a new flush task)."""
    photo = [MagicMock(file_id="p2")]
    msg = make_message(photo=photo)
    msg.text = None
    msg.video = None
    msg.media_group_id = "group_xyz"
    state = make_fsm(data={"category_id": 1, "name": "Borsch", "description": "d", "ingredients": "i"})
    import bot.handlers.admin as adm
    adm._album_buffer["group_xyz"] = ["p1"]

    def _no_task(coro, **kw):
        coro.close()
        return MagicMock()

    with patch("bot.handlers.admin.add_recipe", new=AsyncMock()):
        with patch("asyncio.create_task", side_effect=_no_task):
            await recipe_media(msg, state)
    assert adm._album_buffer.get("group_xyz") == ["p1", "p2"]
    adm._album_buffer.pop("group_xyz", None)


async def test_edit_recipe_start_recipe_not_found_uses_id_fallback():
    """edit_recipe when recipe is missing must fall back to '#{id}' as the name."""
    cb = make_callback("edit_recipe:99", user_id=ADMIN_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.get_recipe", new=AsyncMock(return_value=None)):
            await edit_recipe_start(cb)
    cb.message.edit_text.assert_called_once()
    assert "#99" in cb.message.edit_text.call_args.args[0]


async def test_edit_field_chosen_non_admin_shows_alert():
    """edit_field callback from a non-admin must show a 'Not allowed' alert."""
    cb = make_callback("edit_field:7:name", user_id=REGULAR_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_field_chosen(cb, state)
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)
    state.set_state.assert_not_called()


async def test_edit_field_description_sets_correct_prompt():
    """Choosing 'description' field must prompt with the description text."""
    cb = make_callback("edit_field:7:description", user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_field_chosen(cb, state)
    state.update_data.assert_called_once_with(recipe_id=7, field="description")
    assert "description" in cb.message.answer.call_args.args[0].lower()


async def test_edit_field_ingredients_sets_correct_prompt():
    """Choosing 'ingredients' field must prompt with the ingredients text."""
    cb = make_callback("edit_field:7:ingredients", user_id=ADMIN_ID)
    state = make_fsm()
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        await edit_field_chosen(cb, state)
    state.update_data.assert_called_once_with(recipe_id=7, field="ingredients")
    assert "ingredient" in cb.message.answer.call_args.args[0].lower()


async def test_edit_media_received_skip_clears_even_with_collected_photos():
    """'skip' in the edit media flow must always clear media regardless of
    whether photos have been collected, because the admin explicitly asked to remove."""
    msg = make_message(text="skip")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7, "photo_ids": ["p1"]})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_called_once_with(7, None, None)
    state.clear.assert_called_once()


async def test_edit_media_received_done_without_photos_shows_error():
    """Typing 'done' in the edit media flow with no accumulated photos must
    show an error instead of saving."""
    msg = make_message(text="done")
    msg.photo = None
    msg.video = None
    state = make_fsm(data={"recipe_id": 7})
    with patch("bot.handlers.admin.update_recipe_media", new=AsyncMock()) as mock_upd:
        await edit_media_received(msg, state)
    mock_upd.assert_not_called()
    state.clear.assert_not_called()
    assert "photo" in msg.answer.call_args.args[0].lower()


async def test_recipe_category_chosen_parses_large_id():
    """Category IDs larger than single digits must be parsed correctly."""
    cb = make_callback("cat:100")
    state = make_fsm()
    await recipe_category_chosen(cb, state)
    state.update_data.assert_called_once_with(category_id=100)


async def test_del_recipe_yes_shows_not_allowed_to_non_admin():
    """del:recipe_yes from a non-admin must show 'Not allowed' and not delete."""
    cb = make_callback("del:recipe_yes:5", user_id=REGULAR_ID)
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        with patch("bot.handlers.admin.delete_recipe", new=AsyncMock()) as mock_del:
            await del_recipe_yes(cb)
    mock_del.assert_not_called()
    cb.answer.assert_called_once_with("Not allowed.", show_alert=True)
