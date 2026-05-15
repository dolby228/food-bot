from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from bot.keyboards.menus import (
    main_menu, admin_menu, categories_keyboard,
    recipes_keyboard, recipe_detail_keyboard, cancel_keyboard,
)


def _inline_buttons(kb: InlineKeyboardMarkup) -> list:
    return [btn for row in kb.inline_keyboard for btn in row]


def _reply_texts(kb: ReplyKeyboardMarkup) -> list[str]:
    return [btn.text for row in kb.keyboard for btn in row]


# ── Reply keyboards ───────────────────────────────────────────────────────────

def test_main_menu_type():
    assert isinstance(main_menu(), ReplyKeyboardMarkup)


def test_main_menu_buttons():
    texts = _reply_texts(main_menu())
    assert "🍽 Menu" in texts
    assert "🔍 Search" in texts
    assert "ℹ️ About" in texts


def test_main_menu_no_admin_buttons():
    texts = _reply_texts(main_menu())
    assert "➕ Add Category" not in texts
    assert "➕ Add Recipe" not in texts


def test_admin_menu_type():
    assert isinstance(admin_menu(), ReplyKeyboardMarkup)


def test_admin_menu_has_extra_buttons():
    texts = _reply_texts(admin_menu())
    assert "➕ Add Category" in texts
    assert "➕ Add Recipe" in texts
    assert "🗑 Delete" in texts


def test_cancel_keyboard_type():
    assert isinstance(cancel_keyboard(), ReplyKeyboardMarkup)


def test_cancel_keyboard_button():
    assert "❌ Cancel" in _reply_texts(cancel_keyboard())


# ── Inline keyboards ──────────────────────────────────────────────────────────

def test_categories_keyboard_type():
    kb = categories_keyboard([{"id": 1, "name": "Soups"}])
    assert isinstance(kb, InlineKeyboardMarkup)


def test_categories_keyboard_callback_data():
    cats = [{"id": 1, "name": "Soups"}, {"id": 2, "name": "Desserts"}]
    cb_data = [b.callback_data for b in _inline_buttons(categories_keyboard(cats))]
    assert "cat:1" in cb_data
    assert "cat:2" in cb_data


def test_categories_keyboard_no_back_by_default():
    kb = categories_keyboard([{"id": 1, "name": "Soups"}])
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:main" not in cb_data


def test_categories_keyboard_with_back():
    kb = categories_keyboard([{"id": 1, "name": "Soups"}], with_back=True)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:main" in cb_data


def test_categories_keyboard_empty():
    kb = categories_keyboard([])
    assert _inline_buttons(kb) == []


def test_recipes_keyboard_type():
    kb = recipes_keyboard([{"id": 10, "name": "Borsch"}], category_id=1)
    assert isinstance(kb, InlineKeyboardMarkup)


def test_recipes_keyboard_has_recipe_buttons():
    recipes = [{"id": 10, "name": "Borsch"}, {"id": 11, "name": "Soup"}]
    cb_data = [b.callback_data for b in _inline_buttons(recipes_keyboard(recipes, 1))]
    assert "recipe:10" in cb_data
    assert "recipe:11" in cb_data


def test_recipes_keyboard_has_back_button():
    kb = recipes_keyboard([{"id": 1, "name": "Borsch"}], category_id=1)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:categories" in cb_data


def test_recipe_detail_keyboard_back_button():
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "cat:2" in cb_data


def test_recipe_detail_keyboard_no_delete_for_user():
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=False)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del_recipe:5" not in cb_data


def test_recipe_detail_keyboard_delete_for_admin():
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=True)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del_recipe:5" in cb_data
