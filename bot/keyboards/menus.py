from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menu"), KeyboardButton(text="🔍 Search")],
            [KeyboardButton(text="ℹ️ About")],
        ],
        resize_keyboard=True,
    )


def admin_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menu"), KeyboardButton(text="🔍 Search")],
            [KeyboardButton(text="➕ Add Category"), KeyboardButton(text="➕ Add Recipe")],
            [KeyboardButton(text="🗑 Delete"), KeyboardButton(text="ℹ️ About")],
        ],
        resize_keyboard=True,
    )


def categories_keyboard(categories: list[dict], with_back: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat["name"], callback_data=f"cat:{cat['id']}")
    builder.adjust(2)
    if with_back:
        builder.row(InlineKeyboardButton(text="⬅️ Back", callback_data="back:main"))
    return builder.as_markup()


def recipes_keyboard(recipes: list[dict], category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for r in recipes:
        builder.button(text=r["name"], callback_data=f"recipe:{r['id']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Back", callback_data="back:categories"))
    return builder.as_markup()


def recipe_detail_keyboard(recipe_id: int, category_id: int, is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Back to list", callback_data=f"cat:{category_id}")
    if is_admin:
        builder.button(text="🗑 Delete recipe", callback_data=f"del_recipe:{recipe_id}")
    builder.adjust(1)
    return builder.as_markup()


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Cancel")]],
        resize_keyboard=True,
    )


def delete_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📁 Category", callback_data="del:cat_list")
    builder.button(text="🍽 Recipe", callback_data="del:recipe_cats")
    builder.button(text="❌ Cancel", callback_data="del:cancel")
    builder.adjust(2, 1)
    return builder.as_markup()


def delete_categories_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat["name"], callback_data=f"del:cat_confirm:{cat['id']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="❌ Cancel", callback_data="del:cancel"))
    return builder.as_markup()


def delete_recipe_cats_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat["name"], callback_data=f"del:recipe_list:{cat['id']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="❌ Cancel", callback_data="del:cancel"))
    return builder.as_markup()


def delete_recipes_keyboard(recipes: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for r in recipes:
        builder.button(text=r["name"], callback_data=f"del:recipe_confirm:{r['id']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Back", callback_data="del:recipe_cats"))
    return builder.as_markup()


def confirm_keyboard(yes_data: str, back_data: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Yes, delete", callback_data=yes_data)
    builder.button(text="⬅️ No, go back", callback_data=back_data)
    builder.adjust(1)
    return builder.as_markup()
