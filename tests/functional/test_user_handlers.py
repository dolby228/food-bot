from unittest.mock import AsyncMock, patch
import bot.handlers.user as user_module
from bot.handlers.user import (
    cmd_start, show_menu, prompt_search, about,
    handle_search, show_category, show_recipe,
    back_to_categories, back_to_main,
)
from tests.helpers import make_message, make_callback

ADMIN_ID = 1111
REGULAR_ID = 9999


# ── /start ────────────────────────────────────────────────────────────────────

async def test_cmd_start_sends_welcome():
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    msg.answer.assert_called_once()
    assert "Welcome" in msg.answer.call_args.args[0]


async def test_cmd_start_regular_gets_main_menu():
    msg = make_message(user_id=REGULAR_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    kb = msg.answer.call_args.kwargs["reply_markup"]
    texts = [btn.text for row in kb.keyboard for btn in row]
    assert "➕ Add Category" not in texts


async def test_cmd_start_admin_gets_admin_menu():
    msg = make_message(user_id=ADMIN_ID)
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        await cmd_start(msg)
    kb = msg.answer.call_args.kwargs["reply_markup"]
    texts = [btn.text for row in kb.keyboard for btn in row]
    assert "➕ Add Category" in texts


# ── Menu ──────────────────────────────────────────────────────────────────────

async def test_show_menu_no_categories():
    msg = make_message()
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=[])):
        await show_menu(msg)
    msg.answer.assert_called_once_with("No categories yet. Ask the admin to add some!")


async def test_show_menu_with_categories():
    msg = make_message()
    cats = [{"id": 1, "name": "Soups"}]
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=cats)):
        await show_menu(msg)
    msg.answer.assert_called_once()
    assert "Choose a category" in msg.answer.call_args.args[0]


# ── Prompts ───────────────────────────────────────────────────────────────────

async def test_prompt_search():
    msg = make_message()
    await prompt_search(msg)
    msg.answer.assert_called_once_with("Type a dish name or ingredient to search:")


async def test_about_contains_bot_name():
    msg = make_message()
    await about(msg)
    msg.answer.assert_called_once()
    assert "Food Menu Bot" in msg.answer.call_args.args[0]


# ── Search ────────────────────────────────────────────────────────────────────

async def test_handle_search_no_results():
    msg = make_message(text="pizza")
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=[])):
        await handle_search(msg)
    msg.answer.assert_called_once_with("Nothing found. Try a different keyword.")


async def test_handle_search_with_results():
    msg = make_message(text="soup")
    results = [{"name": "Tomato Soup"}, {"name": "Pea Soup"}]
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=results)):
        await handle_search(msg)
    msg.answer.assert_called_once()
    text = msg.answer.call_args.args[0]
    assert "Tomato Soup" in text
    assert "Pea Soup" in text


async def test_handle_search_limits_to_10_results():
    msg = make_message(text="soup")
    results = [{"name": f"Soup {i}"} for i in range(15)]
    with patch("bot.handlers.user.search_recipes", new=AsyncMock(return_value=results)):
        await handle_search(msg)
    text = msg.answer.call_args.args[0]
    assert "Soup 9" in text
    assert "Soup 10" not in text


# ── Category callback ─────────────────────────────────────────────────────────

async def test_show_category_empty():
    cb = make_callback("cat:1")
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=[])):
        await show_category(cb)
    cb.answer.assert_called_once_with("No recipes in this category yet.", show_alert=True)
    cb.message.edit_text.assert_not_called()


async def test_show_category_with_recipes():
    cb = make_callback("cat:2")
    recipes = [{"id": 10, "name": "Borsch"}]
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=recipes)):
        await show_category(cb)
    cb.message.edit_text.assert_called_once()
    assert "Choose a recipe" in cb.message.edit_text.call_args.args[0]


async def test_show_category_parses_id_correctly():
    cb = make_callback("cat:42")
    with patch("bot.handlers.user.get_recipes", new=AsyncMock(return_value=[])) as mock:
        await show_category(cb)
    mock.assert_called_once_with(42)


# ── Recipe callback ───────────────────────────────────────────────────────────

async def test_show_recipe_not_found():
    cb = make_callback("recipe:999")
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=None)):
        await show_recipe(cb)
    cb.answer.assert_called_once_with("Recipe not found.", show_alert=True)


async def test_show_recipe_text_only():
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {"id": 1, "name": "Borsch", "description": "Classic",
               "ingredients": "Beets", "steps": "Cook it",
               "media_type": None, "media_id": None, "category_id": 2}
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.edit_text.assert_called_once()
    text = cb.message.edit_text.call_args.args[0]
    assert "Borsch" in text
    assert "Beets" in text
    assert "Cook it" in text


async def test_show_recipe_with_photo():
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {"id": 1, "name": "Borsch", "description": "Classic",
               "ingredients": "Beets", "steps": "Cook",
               "media_type": "photo", "media_id": "file123", "category_id": 2}
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.answer_photo.assert_called_once()
    cb.message.delete.assert_called_once()
    cb.message.edit_text.assert_not_called()


async def test_show_recipe_with_video():
    cb = make_callback("recipe:1", user_id=REGULAR_ID)
    recipe = {"id": 1, "name": "Borsch", "description": "Classic",
               "ingredients": "Beets", "steps": "Cook",
               "media_type": "video", "media_id": "vid123", "category_id": 2}
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    cb.message.answer_video.assert_called_once()
    cb.message.delete.assert_called_once()


async def test_show_recipe_admin_sees_delete_button():
    cb = make_callback("recipe:1", user_id=ADMIN_ID)
    recipe = {"id": 1, "name": "Borsch", "description": "Classic",
               "ingredients": "Beets", "steps": "Cook",
               "media_type": None, "media_id": None, "category_id": 2}
    with patch("bot.handlers.user.get_recipe", new=AsyncMock(return_value=recipe)):
        with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
            await show_recipe(cb)
    kb = cb.message.edit_text.call_args.kwargs["reply_markup"]
    cb_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "del_recipe:1" in cb_data


# ── Back callbacks ────────────────────────────────────────────────────────────

async def test_back_to_categories():
    cb = make_callback("back:categories")
    with patch("bot.handlers.user.get_categories", new=AsyncMock(return_value=[{"id": 1, "name": "Soups"}])):
        await back_to_categories(cb)
    cb.message.edit_text.assert_called_once()


async def test_back_to_main_deletes_message():
    cb = make_callback("back:main")
    await back_to_main(cb)
    cb.message.delete.assert_called_once()
