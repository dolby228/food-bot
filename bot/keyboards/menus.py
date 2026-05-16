"""Keyboard builders for the Food Menu bot.

All public functions return fully constructed keyboard markup objects ready
to be passed as reply_markup in aiogram message/callback calls.
"""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


# ── Reply keyboards ───────────────────────────────────────────────────────────

def main_menu() -> ReplyKeyboardMarkup:
    """Return the main reply keyboard shown to regular users."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menu"), KeyboardButton(text="🔍 Search")],
            [KeyboardButton(text="ℹ️ About")],
        ],
        resize_keyboard=True,
    )


def admin_menu() -> ReplyKeyboardMarkup:
    """Return the extended reply keyboard shown to admin users."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menu"), KeyboardButton(text="🔍 Search")],
            [KeyboardButton(text="➕ Add Category"), KeyboardButton(text="➕ Add Recipe")],
            [KeyboardButton(text="🗑 Delete"), KeyboardButton(text="ℹ️ About")],
        ],
        resize_keyboard=True,
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Return a single-button reply keyboard used to cancel FSM flows."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Cancel")]],
        resize_keyboard=True,
    )


# ── Browse inline keyboards ───────────────────────────────────────────────────

def categories_keyboard(
    categories: list[dict],
    with_back: bool = False,
) -> InlineKeyboardMarkup:
    """Build an inline keyboard listing all categories.

    Each button triggers the cat:<id> callback. An optional ⬅️ Back button
    is added as the last row when with_back is True.
    """
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat["name"], callback_data=f"cat:{cat['id']}")
    builder.adjust(2)
    if with_back:
        builder.row(
            InlineKeyboardButton(text="⬅️ Back", callback_data="back:main")
        )
    return builder.as_markup()


def search_results_keyboard(results: list[dict]) -> InlineKeyboardMarkup:
    """Build an inline keyboard listing search results.

    Each button triggers the recipe:<id> callback so the user can open the
    recipe directly from the search results list.
    """
    builder = InlineKeyboardBuilder()
    for r in results:
        builder.button(text=r["name"], callback_data=f"recipe:{r['id']}")
    builder.adjust(1)
    return builder.as_markup()


def recipes_keyboard(recipes: list[dict], category_id: int) -> InlineKeyboardMarkup:
    """Build an inline keyboard listing recipes inside a category.

    Each button triggers the recipe:<id> callback. A ⬅️ Back button
    returns the user to the category list.
    """
    builder = InlineKeyboardBuilder()
    for r in recipes:
        builder.button(text=r["name"], callback_data=f"recipe:{r['id']}")
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="back:categories")
    )
    return builder.as_markup()


def recipe_detail_keyboard(
    recipe_id: int,
    category_id: int,
    is_admin: bool = False,
) -> InlineKeyboardMarkup:
    """Build the inline keyboard shown below a recipe detail message.

    Always includes a ⬅️ Back button. Admins additionally see ✏️ Edit and
    🗑 Delete buttons.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Back to list", callback_data=f"cat:{category_id}")
    if is_admin:
        builder.button(
            text="✏️ Edit recipe", callback_data=f"edit_recipe:{recipe_id}"
        )
        builder.button(
            text="🗑 Delete recipe", callback_data=f"del_recipe:{recipe_id}"
        )
    builder.adjust(1)
    return builder.as_markup()


# ── Delete flow inline keyboards ──────────────────────────────────────────────

def delete_type_keyboard() -> InlineKeyboardMarkup:
    """Ask the admin whether they want to delete a category or a recipe."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📁 Category", callback_data="del:cat_list")
    builder.button(text="🍽 Recipe", callback_data="del:recipe_cats")
    builder.button(text="❌ Cancel", callback_data="del:cancel")
    builder.adjust(2, 1)
    return builder.as_markup()


def delete_categories_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    """List categories for the admin to choose one for deletion."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat["name"], callback_data=f"del:cat_confirm:{cat['id']}"
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="❌ Cancel", callback_data="del:cancel")
    )
    return builder.as_markup()


def delete_recipe_cats_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    """List categories so the admin can drill down to their recipes for deletion."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat["name"], callback_data=f"del:recipe_list:{cat['id']}"
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="❌ Cancel", callback_data="del:cancel")
    )
    return builder.as_markup()


def delete_recipes_keyboard(recipes: list[dict]) -> InlineKeyboardMarkup:
    """List recipes inside a category for the admin to pick one for deletion."""
    builder = InlineKeyboardBuilder()
    for r in recipes:
        builder.button(
            text=r["name"], callback_data=f"del:recipe_confirm:{r['id']}"
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="del:recipe_cats")
    )
    return builder.as_markup()


def confirm_keyboard(yes_data: str, back_data: str) -> InlineKeyboardMarkup:
    """Return a Yes / Go back confirmation keyboard.

    yes_data  – callback_data fired when the admin confirms deletion.
    back_data – callback_data fired when the admin cancels and goes back.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Yes, delete", callback_data=yes_data)
    builder.button(text="⬅️ No, go back", callback_data=back_data)
    builder.adjust(1)
    return builder.as_markup()


# ── Edit flow inline keyboards ────────────────────────────────────────────────

def edit_recipe_keyboard(recipe_id: int) -> InlineKeyboardMarkup:
    """Show all editable fields so the admin can pick which one to change."""
    builder = InlineKeyboardBuilder()
    fields = [
        ("📛 Name", "name"),
        ("📝 Description", "description"),
        ("🧂 Ingredients", "ingredients"),
        ("📁 Category", "category"),
        ("🖼 Media", "media"),
    ]
    for label, field in fields:
        builder.button(
            text=label, callback_data=f"edit_field:{recipe_id}:{field}"
        )
    builder.adjust(2)
    builder.row(
        InlineKeyboardButton(text="❌ Cancel", callback_data="edit:cancel")
    )
    return builder.as_markup()


def edit_categories_keyboard(
    categories: list[dict], recipe_id: int
) -> InlineKeyboardMarkup:
    """List categories so the admin can reassign a recipe to a different one."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat["name"],
            callback_data=f"edit_cat:{recipe_id}:{cat['id']}",
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="❌ Cancel", callback_data="edit:cancel")
    )
    return builder.as_markup()
