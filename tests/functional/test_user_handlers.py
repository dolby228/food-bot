"""Functional tests for the public user handlers in bot/handlers/user.py.

Database calls are mocked with AsyncMock so these tests run without a real
SQLite file. Handler functions are called directly — no Dispatcher is needed.
"""

import json
from unittest.mock import AsyncMock, patch

import bot.handlers.user as user_module
from bot.handlers.user import (
    about,
    back_to_categories,
    back_to_main,
    cmd_start,
    handle_search,
    prompt_search,
    show_category,
    show_menu,
    show_recipe,
)
from tests.helpers import make_callback, make_message

ADMIN_ID = 1111
REGULAR_ID = 9999


# ── /start ────────────────────────────────────────────────────────────────────

async def test_cmd_start_sends_welcome():
    """The /start command must send a message containing 'Welcome'."""
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    msg.answer.assert_called_once()
    assert "Welcome" in msg.answer.call_args.args[0]


async def test_cmd_start_regular_gets_main_menu():
    """Regular users must receive the main menu without admin buttons."""
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    kb = msg.answer.call_args.kwargs["reply_markup"]
    texts = [btn.text for row in kb.keyboard for btn in row]
    assert "➕ Add Category" not in texts


async def test_cmd_start_admin_gets_admin_menu():
    """Admin users must receive the admin menu with extra buttons."""
    msg = make_message(user_id=ADMIN_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    kb = msg.answer.call_args.kwargs["reply_markup"]
    texts = [btn.text for row in kb.keyboard for btn in row]
    assert "➕ Add Category" in texts


# ── Menu ──────────────────────────────────────────────────────────────────────

async def test_show_menu_no_categories():
    """An empty category list must produce a friendly 'no categories' message."""
    msg = make_message()
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=[])):
        await show_menu(msg)
    msg.answer.assert_called_once_with("No categories yet. Ask the admin to add some!")


async def test_show_menu_with_categories():
    """When categories exist the user must see the category picker."""
    msg = make_message()
    cats = [{"id": 1, "name": "Soups"}]
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=cats)):
        await show_menu(msg)
    msg.answer.assert_called_once()
    assert "Choose a category" in msg.answer.call_args.args[0]


# ── Prompts ───────────────────────────────────────────────────────────────────

async def test_prompt_search():
    """The 🔍 Search button must ask the user to type a query."""
    msg = make_message()
    await prompt_search(msg)
    msg.answer.assert_called_once_with("Type a dish name or ingredient to search:")


async def test_about_contains_bot_name():
    """The ℹ️ About reply must mention the bot name."""
    msg = make_message()
    await about(msg)
    msg.answer.assert_called_once()
    assert "Food Menu Bot" in msg.answer.call_args.args[0]


# ── Search ────────────────────────────────────────────────────────────────────

async def test_handle_search_no_results():
    """A query with no matches must produce a 'nothing found' message."""
    msg = make_message(text="pizza")
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=[])):
        await handle_search(msg)
    msg.answer.assert_called_once_with("Nothing found. Try a different keyword.")


async def test_handle_search_with_results():
    """Matching recipes must produce an inline keyboard with one button per result."""
    msg = make_message(text="soup")
    results = [{"id": 1, "name": "Tomato Soup"}, {"id": 2, "name": "Pea Soup"}]
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=results)):
        await handle_search(msg)
    msg.answer.assert_called_once()
    kb = msg.answer.call_args.kwargs["reply_markup"]
    cb_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "recipe:1" in cb_data
    assert "recipe:2" in cb_data


async def test_handle_search_limits_to_10_results():
    """Only the first 10 results must appear as buttons."""
    msg = make_message(text="soup")
    results = [{"id": i, "name": f"Soup {i}"} for i in range(15)]
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=results)):
        await handle_search(msg)
    kb = msg.answer.call_args.kwargs["reply_markup"]
    buttons = [btn for row in kb.inline_keyboard for btn in row]
    assert len(buttons) == 10


# ── Category callback ─────────────────────────────────────────────────────────

async def test_show_category_empty():
    """An empty category must show an alert and not edit the message."""
    cb = make_callback("cat:1")
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=[])):
        await show_category(cb)
    cb.answer.assert_called_once_with("No recipes in this category yet.", show_alert=True)
    cb.message.edit_text.assert_not_called()


async def test_show_category_with_recipes():
    """A non-empty category must display the recipe list."""
    cb = make_callback("cat:2")
    recipes = [{"id": 10, "name": "Borsch"}]
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=recipes)):
        await show_category(cb)
    cb.message.edit_text.assert_called_once()
    assert "Choose a recipe" in cb.message.edit_text.call_args.args[0]


async def test_show_category_parses_id_correctly():
    """The category ID must be correctly parsed from the callback data string."""
    cb = make_callback("cat:42")
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=[])) as mock:
        await show_category(cb)
    mock.assert_called_once_with(42)


# ── Recipe callback ───────────────────────────────────────────────────────────

async def test_show_recipe_not_found():
    """A missing recipe must show an alert and not modify the message."""
    cb = make_callback("recipe:999")
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=None)):
        await show_recipe(cb)
    cb.answer.assert_called_once_with("Recipe not found.", show_alert=True)


async def test_show_recipe_text_only():
    """A recipe without media must be displayed by editing the existing message."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": None, "media_id": None, "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.edit_text.assert_called_once()
    text = cb.message.edit_text.call_args.args[0]
    assert "Borsch" in text
    assert "Beets" in text
    assert "Steps" not in text


async def test_show_recipe_with_steps_shown_when_present():
    """When steps are not empty they must appear in the recipe card."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "1. Cook 2. Serve",
        "media_type": None, "media_id": None, "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    text = cb.message.edit_text.call_args.args[0]
    assert "1. Cook 2. Serve" in text


async def test_show_recipe_with_photo():
    """A recipe with a single photo: photo sent without caption, then text+keyboard separately."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "Cook",
        "media_type": "photo", "media_id": "file123", "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.answer_photo.assert_called_once_with("file123")
    cb.message.answer.assert_called_once()
    assert "Borsch" in cb.message.answer.call_args.args[0]
    cb.message.delete.assert_called_once()
    cb.message.edit_text.assert_not_called()


async def test_show_recipe_with_video():
    """A recipe with a video: video sent without caption, then text+keyboard separately."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "Cook",
        "media_type": "video", "media_id": "vid123", "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.answer_video.assert_called_once_with("vid123")
    cb.message.answer.assert_called_once()
    assert "Borsch" in cb.message.answer.call_args.args[0]
    cb.message.delete.assert_called_once()


async def test_show_recipe_with_multiple_photos():
    """A recipe with a JSON photo list: media group sent, then text+keyboard below."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "Cook",
        "media_type": "photo", "media_id": '["f1", "f2", "f3"]', "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.answer_media_group.assert_called_once()
    cb.message.answer.assert_called_once()
    assert "Borsch" in cb.message.answer.call_args.args[0]
    cb.message.delete.assert_called_once()
    cb.message.answer_photo.assert_not_called()


async def test_show_recipe_admin_sees_delete_button():
    """Admins must see the del_recipe:<id> button in the recipe detail keyboard."""
    cb = make_callback("recipe:1", user_id=ADMIN_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "Cook",
        "media_type": None, "media_id": None, "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    kb = cb.message.edit_text.call_args.kwargs["reply_markup"]
    cb_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "del_recipe:1" in cb_data


# ── Back callbacks ────────────────────────────────────────────────────────────

async def test_back_to_categories():
    """back:categories must edit the message to show the category list."""
    cb = make_callback("back:categories")
    cb.message.caption = None  # text message → _safe_edit calls edit_text
    cats = [{"id": 1, "name": "Soups"}]
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=cats)):
        await back_to_categories(cb)
    cb.message.edit_text.assert_called_once()


async def test_back_to_main_deletes_message():
    """back:main must delete the inline message to return to the reply keyboard."""
    cb = make_callback("back:main")
    await back_to_main(cb)
    cb.message.delete.assert_called_once()


# ── _safe_edit caption path ───────────────────────────────────────────────────

async def test_show_category_with_caption_deletes_and_resends():
    """When the current message has a caption (photo/video), show_category must
    delete the media message and send a fresh text message instead of edit_text."""
    cb = make_callback("cat:2")
    cb.message.caption = "some photo caption"
    recipes = [{"id": 10, "name": "Borsch"}]
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=recipes)):
        await show_category(cb)
    cb.message.delete.assert_called_once()
    cb.message.answer.assert_called_once()
    cb.message.edit_text.assert_not_called()


async def test_back_to_categories_with_caption_deletes_and_resends():
    """When the current message has a caption, back:categories must delete and
    resend rather than calling edit_text (which fails on media messages)."""
    cb = make_callback("back:categories")
    cb.message.caption = "photo caption"
    cats = [{"id": 1, "name": "Soups"}]
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=cats)):
        await back_to_categories(cb)
    cb.message.delete.assert_called_once()
    cb.message.answer.assert_called_once()
    cb.message.edit_text.assert_not_called()


# ── Multi-photo chunking ──────────────────────────────────────────────────────

async def test_show_recipe_with_13_photos_sends_two_media_groups():
    """A recipe with 13 photos must send 2 media groups (10 + 3) since Telegram
    caps each answer_media_group call at 10 items."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    file_ids = [f"file_{i}" for i in range(13)]
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": "photo", "media_id": json.dumps(file_ids), "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    assert cb.message.answer_media_group.call_count == 2
    first_chunk = cb.message.answer_media_group.call_args_list[0].args[0]
    second_chunk = cb.message.answer_media_group.call_args_list[1].args[0]
    assert len(first_chunk) == 10
    assert len(second_chunk) == 3


async def test_show_recipe_with_exactly_10_photos_sends_one_media_group():
    """Exactly 10 photos must be sent as a single media group (no chunking needed)."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    file_ids = [f"f{i}" for i in range(10)]
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": "photo", "media_id": json.dumps(file_ids), "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    assert cb.message.answer_media_group.call_count == 1
    assert len(cb.message.answer_media_group.call_args.args[0]) == 10


async def test_show_recipe_multi_photo_no_captions_on_photos():
    """In a multi-photo recipe all InputMediaPhoto items must have no caption;
    the recipe text is sent separately as a plain message after the photos."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    file_ids = ["fa", "fb", "fc"]
    recipe = {
        "id": 1, "name": "Pasta", "description": "Good",
        "ingredients": "Flour", "steps": "",
        "media_type": "photo", "media_id": json.dumps(file_ids), "category_id": 3,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    items = cb.message.answer_media_group.call_args.args[0]
    assert all(item.caption is None for item in items)


async def test_show_recipe_multi_photo_text_and_keyboard_sent_after_photos():
    """After all media groups the recipe text and keyboard must be sent together
    in a single answer() call so the text appears below all photos."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    file_ids = ["f1", "f2"]
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": "photo", "media_id": json.dumps(file_ids), "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    assert cb.message.answer.call_count == 1
    call = cb.message.answer.call_args
    assert "Borsch" in call.args[0]
    assert call.kwargs.get("reply_markup") is not None


# ── Admin sees edit button ────────────────────────────────────────────────────

async def test_show_recipe_admin_sees_edit_button():
    """Admins must see the edit_recipe:<id> button in the recipe detail keyboard."""
    cb = make_callback("recipe:1", user_id=ADMIN_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": None, "media_id": None, "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    kb = cb.message.edit_text.call_args.kwargs["reply_markup"]
    cb_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "edit_recipe:1" in cb_data


async def test_show_recipe_user_has_no_edit_button():
    """Regular users must not see the edit_recipe:<id> button."""
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {
        "id": 1, "name": "Borsch", "description": "Classic",
        "ingredients": "Beets", "steps": "",
        "media_type": None, "media_id": None, "category_id": 2,
    }
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    kb = cb.message.edit_text.call_args.kwargs["reply_markup"]
    cb_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "edit_recipe:1" not in cb_data


# ── Search limits ─────────────────────────────────────────────────────────────

async def test_handle_search_shows_recipe_name_as_button_text():
    """Each search result button must display the recipe name as its text."""
    msg = make_message(text="borsch")
    results = [{"id": 5, "name": "Classic Borsch"}]
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=results)):
        await handle_search(msg)
    buttons = [btn for row in msg.answer.call_args.kwargs["reply_markup"].inline_keyboard for btn in row]
    assert buttons[0].text == "Classic Borsch"
