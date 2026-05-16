"""Public-facing message and callback handlers for regular users.

Admins also use these handlers for browsing; the admin-specific write
operations live in bot/handlers/admin.py.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from bot.keyboards.menus import (
    categories_keyboard,
    main_menu,
    recipe_detail_keyboard,
    recipes_keyboard,
)
from bot.models.database import get_categories, get_recipe, get_recipes, search_recipes
from config import ADMIN_IDS

router = Router()

_RESERVED_TEXTS = {
    "🍽 Menu", "🔍 Search", "ℹ️ About",
    "➕ Add Category", "➕ Add Recipe",
    "🗑 Delete", "❌ Cancel",
}


def _is_admin(user_id: int) -> bool:
    """Return True if user_id is in the configured admin list."""
    return user_id in ADMIN_IDS


async def _safe_edit(callback: CallbackQuery, text: str, **kwargs) -> None:
    """Edit the message text safely for both text and media messages.

    Photo/video messages store content in caption, not text, so calling
    edit_text() on them raises TelegramBadRequest. We delete the media
    message and send a fresh text message instead.
    """
    if callback.message.caption is not None:
        await callback.message.delete()
        await callback.message.answer(text, **kwargs)
    else:
        await callback.message.edit_text(text, **kwargs)


# ── Commands ──────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Handle /start: greet the user and show the appropriate menu."""
    from bot.keyboards.menus import admin_menu
    kb = admin_menu() if _is_admin(message.from_user.id) else main_menu()
    await message.answer(
        "👋 Welcome to the Food Menu Bot!\n\nBrowse recipes or search by ingredient.",
        reply_markup=kb,
    )


# ── Menu button ───────────────────────────────────────────────────────────────

@router.message(F.text == "🍽 Menu")
async def show_menu(message: Message) -> None:
    """Show the category list when the user presses the 🍽 Menu button."""
    categories = await get_categories()
    if not categories:
        await message.answer("No categories yet. Ask the admin to add some!")
        return
    await message.answer(
        "Choose a category:", reply_markup=categories_keyboard(categories)
    )


# ── Search ────────────────────────────────────────────────────────────────────

@router.message(F.text == "🔍 Search")
async def prompt_search(message: Message) -> None:
    """Prompt the user to type a search query."""
    await message.answer("Type a dish name or ingredient to search:")


@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_(_RESERVED_TEXTS))
async def handle_search(message: Message) -> None:
    """Search recipes by name or ingredient and display up to 10 results."""
    results = await search_recipes(message.text)
    if not results:
        await message.answer("Nothing found. Try a different keyword.")
        return
    lines = [f"• {r['name']}" for r in results[:10]]
    await message.answer("Search results:\n" + "\n".join(lines))


# ── About ─────────────────────────────────────────────────────────────────────

@router.message(F.text == "ℹ️ About")
async def about(message: Message) -> None:
    """Show a short description of the bot."""
    await message.answer(
        "🍴 *Food Menu Bot*\n\n"
        "Browse recipes with photos and videos.\n"
        "Use the menu to explore categories or search by ingredient.",
        parse_mode="Markdown",
    )


# ── Inline callbacks ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("cat:"))
async def show_category(callback: CallbackQuery) -> None:
    """List the recipes inside the selected category."""
    category_id = int(callback.data.split(":")[1])
    recipes = await get_recipes(category_id)
    if not recipes:
        await callback.answer("No recipes in this category yet.", show_alert=True)
        return
    await _safe_edit(
        callback, "Choose a recipe:",
        reply_markup=recipes_keyboard(recipes, category_id),
    )


@router.callback_query(F.data.startswith("recipe:"))
async def show_recipe(callback: CallbackQuery) -> None:
    """Display the full recipe card, sending media if the recipe has it."""
    recipe_id = int(callback.data.split(":")[1])
    recipe = await get_recipe(recipe_id)
    if not recipe:
        await callback.answer("Recipe not found.", show_alert=True)
        return

    text = (
        f"*{recipe['name']}*\n\n"
        f"📝 {recipe['description']}\n\n"
        f"🧂 *Ingredients:*\n{recipe['ingredients']}\n\n"
        f"👨‍🍳 *Steps:*\n{recipe['steps']}"
    )
    kb = recipe_detail_keyboard(
        recipe_id, recipe["category_id"], _is_admin(callback.from_user.id)
    )

    if recipe["media_id"] and recipe["media_type"] == "photo":
        await callback.message.answer_photo(
            recipe["media_id"], caption=text, parse_mode="Markdown", reply_markup=kb
        )
        await callback.message.delete()
    elif recipe["media_id"] and recipe["media_type"] == "video":
        await callback.message.answer_video(
            recipe["media_id"], caption=text, parse_mode="Markdown", reply_markup=kb
        )
        await callback.message.delete()
    else:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)


@router.callback_query(F.data == "back:categories")
async def back_to_categories(callback: CallbackQuery) -> None:
    """Navigate back to the category list."""
    categories = await get_categories()
    await callback.message.edit_text(
        "Choose a category:", reply_markup=categories_keyboard(categories)
    )


@router.callback_query(F.data == "back:main")
async def back_to_main(callback: CallbackQuery) -> None:
    """Delete the inline message to return to the main reply keyboard."""
    await callback.message.delete()
