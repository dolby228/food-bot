"""Unit tests for all keyboard builder functions in bot/keyboards/menus.py.

Tests verify the type of the returned markup and that the expected
callback_data / button text values are present. No aiogram dispatcher or
database is needed — keyboards are pure synchronous Python.
"""

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup

from bot.keyboards.menus import (
    admin_menu,
    cancel_keyboard,
    categories_keyboard,
    confirm_keyboard,
    delete_categories_keyboard,
    delete_recipe_cats_keyboard,
    delete_recipes_keyboard,
    delete_type_keyboard,
    edit_categories_keyboard,
    edit_recipe_keyboard,
    main_menu,
    recipe_detail_keyboard,
    recipes_keyboard,
    search_results_keyboard,
)


def _inline_buttons(kb: InlineKeyboardMarkup) -> list:
    """Flatten all inline buttons from a keyboard into a single list."""
    return [btn for row in kb.inline_keyboard for btn in row]


def _reply_texts(kb: ReplyKeyboardMarkup) -> list[str]:
    """Collect all button texts from a reply keyboard into a single list."""
    return [btn.text for row in kb.keyboard for btn in row]


# ── Reply keyboards ───────────────────────────────────────────────────────────

def test_main_menu_type():
    """main_menu() must return a ReplyKeyboardMarkup."""
    assert isinstance(main_menu(), ReplyKeyboardMarkup)


def test_main_menu_buttons():
    """main_menu() must include the three standard user buttons."""
    texts = _reply_texts(main_menu())
    assert "🍽 Menu" in texts
    assert "🔍 Search" in texts
    assert "ℹ️ About" in texts


def test_main_menu_no_admin_buttons():
    """main_menu() must not expose admin-only buttons to regular users."""
    texts = _reply_texts(main_menu())
    assert "➕ Add Category" not in texts
    assert "➕ Add Recipe" not in texts


def test_admin_menu_type():
    """admin_menu() must return a ReplyKeyboardMarkup."""
    assert isinstance(admin_menu(), ReplyKeyboardMarkup)


def test_admin_menu_has_extra_buttons():
    """admin_menu() must include the admin-only write-operation buttons."""
    texts = _reply_texts(admin_menu())
    assert "➕ Add Category" in texts
    assert "➕ Add Recipe" in texts
    assert "🗑 Delete" in texts


def test_cancel_keyboard_type():
    """cancel_keyboard() must return a ReplyKeyboardMarkup."""
    assert isinstance(cancel_keyboard(), ReplyKeyboardMarkup)


def test_cancel_keyboard_button():
    """cancel_keyboard() must contain the ❌ Cancel button."""
    assert "❌ Cancel" in _reply_texts(cancel_keyboard())


# ── Browse inline keyboards ───────────────────────────────────────────────────

def test_categories_keyboard_type():
    """categories_keyboard() must return an InlineKeyboardMarkup."""
    assert isinstance(categories_keyboard([{"id": 1, "name": "Soups"}]), InlineKeyboardMarkup)


def test_categories_keyboard_callback_data():
    """Each category must have a cat:<id> button."""
    cats = [{"id": 1, "name": "Soups"}, {"id": 2, "name": "Desserts"}]
    cb_data = [b.callback_data for b in _inline_buttons(categories_keyboard(cats))]
    assert "cat:1" in cb_data
    assert "cat:2" in cb_data


def test_categories_keyboard_no_back_by_default():
    """The back button must not appear when with_back=False (default)."""
    kb = categories_keyboard([{"id": 1, "name": "Soups"}])
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:main" not in cb_data


def test_categories_keyboard_with_back():
    """The back button must appear when with_back=True."""
    kb = categories_keyboard([{"id": 1, "name": "Soups"}], with_back=True)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:main" in cb_data


def test_categories_keyboard_empty():
    """An empty category list must produce a keyboard with no buttons."""
    assert _inline_buttons(categories_keyboard([])) == []


def test_search_results_keyboard_type():
    """search_results_keyboard() must return an InlineKeyboardMarkup."""
    assert isinstance(search_results_keyboard([{"id": 1, "name": "Borsch"}]), InlineKeyboardMarkup)


def test_search_results_keyboard_buttons():
    """Each search result must have a recipe:<id> button."""
    results = [{"id": 3, "name": "Borsch"}, {"id": 7, "name": "Soup"}]
    cb_data = [b.callback_data for b in _inline_buttons(search_results_keyboard(results))]
    assert "recipe:3" in cb_data
    assert "recipe:7" in cb_data


def test_recipes_keyboard_type():
    """recipes_keyboard() must return an InlineKeyboardMarkup."""
    assert isinstance(
        recipes_keyboard([{"id": 10, "name": "Borsch"}], category_id=1),
        InlineKeyboardMarkup,
    )


def test_recipes_keyboard_has_recipe_buttons():
    """Each recipe must have a recipe:<id> button."""
    recipes = [{"id": 10, "name": "Borsch"}, {"id": 11, "name": "Soup"}]
    cb_data = [b.callback_data for b in _inline_buttons(recipes_keyboard(recipes, 1))]
    assert "recipe:10" in cb_data
    assert "recipe:11" in cb_data


def test_recipes_keyboard_has_back_button():
    """recipes_keyboard() must always include a back:categories button."""
    kb = recipes_keyboard([{"id": 1, "name": "Borsch"}], category_id=1)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:categories" in cb_data


def test_recipe_detail_keyboard_back_button():
    """recipe_detail_keyboard() must include a cat:<category_id> back button."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "cat:2" in cb_data


def test_recipe_detail_keyboard_no_delete_for_user():
    """Regular users must not see the delete button on the recipe detail."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=False)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del_recipe:5" not in cb_data


def test_recipe_detail_keyboard_delete_for_admin():
    """Admins must see the del_recipe:<id> button on the recipe detail."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=True)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del_recipe:5" in cb_data


def test_recipe_detail_keyboard_edit_for_admin():
    """Admins must see the edit_recipe:<id> button on the recipe detail."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=True)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "edit_recipe:5" in cb_data


def test_recipe_detail_keyboard_no_edit_for_user():
    """Regular users must not see the edit button on the recipe detail."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=False)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "edit_recipe:5" not in cb_data


# ── Delete flow inline keyboards ──────────────────────────────────────────────

def test_delete_type_keyboard_buttons():
    """delete_type_keyboard() must offer category, recipe, and cancel options."""
    kb = delete_type_keyboard()
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del:cat_list" in cb_data
    assert "del:recipe_cats" in cb_data
    assert "del:cancel" in cb_data


def test_delete_categories_keyboard_buttons():
    """delete_categories_keyboard() must have a button for each category."""
    cats = [{"id": 1, "name": "Soups"}, {"id": 2, "name": "Desserts"}]
    cb_data = [b.callback_data for b in _inline_buttons(delete_categories_keyboard(cats))]
    assert "del:cat_confirm:1" in cb_data
    assert "del:cat_confirm:2" in cb_data
    assert "del:cancel" in cb_data


def test_delete_recipe_cats_keyboard_buttons():
    """delete_recipe_cats_keyboard() must show categories with recipe_list callbacks."""
    cats = [{"id": 3, "name": "Soups"}]
    cb_data = [b.callback_data for b in _inline_buttons(delete_recipe_cats_keyboard(cats))]
    assert "del:recipe_list:3" in cb_data


def test_delete_recipes_keyboard_buttons():
    """delete_recipes_keyboard() must have a button per recipe and a back button."""
    recipes = [{"id": 10, "name": "Borsch"}]
    kb = delete_recipes_keyboard(recipes)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del:recipe_confirm:10" in cb_data
    assert "del:recipe_cats" in cb_data


def test_confirm_keyboard_buttons():
    """confirm_keyboard() must have a yes button and a back button."""
    kb = confirm_keyboard("del:cat_yes:1", "del:cat_list")
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "del:cat_yes:1" in cb_data
    assert "del:cat_list" in cb_data


# ── Edit flow inline keyboards ────────────────────────────────────────────────

def test_edit_recipe_keyboard_type():
    """edit_recipe_keyboard() must return an InlineKeyboardMarkup."""
    assert isinstance(edit_recipe_keyboard(1), InlineKeyboardMarkup)


def test_edit_recipe_keyboard_field_buttons():
    """edit_recipe_keyboard() must include buttons for all editable fields."""
    kb = edit_recipe_keyboard(7)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    for field in ("name", "description", "ingredients", "category", "media"):
        assert f"edit_field:7:{field}" in cb_data
    assert "edit_field:7:steps" not in cb_data


def test_edit_recipe_keyboard_cancel_button():
    """edit_recipe_keyboard() must include an edit:cancel button."""
    kb = edit_recipe_keyboard(7)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "edit:cancel" in cb_data


def test_edit_categories_keyboard_type():
    """edit_categories_keyboard() must return an InlineKeyboardMarkup."""
    cats = [{"id": 1, "name": "Soups"}]
    assert isinstance(edit_categories_keyboard(cats, recipe_id=3), InlineKeyboardMarkup)


def test_edit_categories_keyboard_buttons():
    """Each category must have an edit_cat:<recipe_id>:<cat_id> button."""
    cats = [{"id": 1, "name": "Soups"}, {"id": 2, "name": "Desserts"}]
    kb = edit_categories_keyboard(cats, recipe_id=5)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "edit_cat:5:1" in cb_data
    assert "edit_cat:5:2" in cb_data


def test_edit_categories_keyboard_cancel_button():
    """edit_categories_keyboard() must include an edit:cancel button."""
    kb = edit_categories_keyboard([{"id": 1, "name": "Soups"}], recipe_id=3)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "edit:cancel" in cb_data


# ── Empty-list edge cases ─────────────────────────────────────────────────────

def test_search_results_keyboard_empty():
    """search_results_keyboard() with no results must produce a keyboard with no buttons."""
    assert _inline_buttons(search_results_keyboard([])) == []


def test_recipes_keyboard_empty_produces_only_back_button():
    """recipes_keyboard() with no recipes must still include the back:categories button."""
    kb = recipes_keyboard([], category_id=1)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert "back:categories" in cb_data
    assert len(cb_data) == 1


def test_delete_categories_keyboard_empty_produces_only_cancel():
    """delete_categories_keyboard() with an empty list must only have the Cancel button."""
    kb = delete_categories_keyboard([])
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert cb_data == ["del:cancel"]


def test_delete_recipes_keyboard_empty_produces_only_back():
    """delete_recipes_keyboard() with an empty list must only have the back button."""
    kb = delete_recipes_keyboard([])
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert cb_data == ["del:recipe_cats"]


def test_delete_recipe_cats_keyboard_empty_produces_only_cancel():
    """delete_recipe_cats_keyboard() with an empty list must only have Cancel."""
    kb = delete_recipe_cats_keyboard([])
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert cb_data == ["del:cancel"]


def test_edit_categories_keyboard_empty_produces_only_cancel():
    """edit_categories_keyboard() with an empty list must only have Cancel."""
    kb = edit_categories_keyboard([], recipe_id=5)
    cb_data = [b.callback_data for b in _inline_buttons(kb)]
    assert cb_data == ["edit:cancel"]


# ── Button text / label checks ────────────────────────────────────────────────

def test_confirm_keyboard_button_texts():
    """confirm_keyboard() must display 'Yes, delete' and 'No, go back' labels."""
    kb = confirm_keyboard("del:cat_yes:1", "del:cat_list")
    texts = [b.text for b in _inline_buttons(kb)]
    assert any("Yes" in t for t in texts)
    assert any("No" in t or "back" in t.lower() for t in texts)


def test_delete_type_keyboard_button_texts():
    """delete_type_keyboard() must label Category, Recipe, and Cancel options."""
    kb = delete_type_keyboard()
    texts = [b.text for b in _inline_buttons(kb)]
    assert any("Category" in t or "cat" in t.lower() for t in texts)
    assert any("Recipe" in t for t in texts)
    assert any("Cancel" in t for t in texts)


def test_recipe_detail_keyboard_user_has_only_back_button():
    """A non-admin must see exactly one button (⬅️ Back to list) on the recipe detail."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=False)
    buttons = _inline_buttons(kb)
    assert len(buttons) == 1
    assert buttons[0].callback_data == "cat:2"


def test_recipe_detail_keyboard_admin_has_three_buttons():
    """An admin must see three buttons: Back, Edit, and Delete."""
    kb = recipe_detail_keyboard(recipe_id=5, category_id=2, is_admin=True)
    assert len(_inline_buttons(kb)) == 3


def test_categories_keyboard_adjust_two_columns():
    """categories_keyboard() with an even number of items must produce rows of 2."""
    cats = [{"id": i, "name": f"Cat {i}"} for i in range(4)]
    kb = categories_keyboard(cats)
    row_lengths = [len(row) for row in kb.inline_keyboard]
    assert all(n <= 2 for n in row_lengths)


def test_edit_recipe_keyboard_five_field_buttons_plus_cancel():
    """edit_recipe_keyboard() must have exactly 5 field buttons + 1 cancel = 6 total."""
    kb = edit_recipe_keyboard(1)
    buttons = _inline_buttons(kb)
    assert len(buttons) == 6


def test_recipes_keyboard_button_texts_match_recipe_names():
    """Each recipe button text must match the recipe's name."""
    recipes = [{"id": 1, "name": "Borsch"}, {"id": 2, "name": "Pasta"}]
    kb = recipes_keyboard(recipes, category_id=1)
    texts = [b.text for b in _inline_buttons(kb) if b.callback_data != "back:categories"]
    assert "Borsch" in texts
    assert "Pasta" in texts


def test_delete_categories_keyboard_button_texts_match_names():
    """Each category button in delete_categories_keyboard() must show the category name."""
    cats = [{"id": 1, "name": "Soups"}, {"id": 2, "name": "Desserts"}]
    kb = delete_categories_keyboard(cats)
    texts = [b.text for b in _inline_buttons(kb) if "cancel" not in b.callback_data]
    assert "Soups" in texts
    assert "Desserts" in texts
