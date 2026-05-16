"""Public-facing message and callback handlers for regular users.

Admins also use these handlers for browsing; the admin-specific write
operations live in bot/handlers/admin.py.
"""

import json

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InputMediaPhoto, Message

from bot.keyboards.menus import (
    categories_keyboard,
    main_menu,
    recipe_detail_keyboard,
    recipes_keyboard,
    search_results_keyboard,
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


def _parse_media_ids(media_id: str) -> list[str]:
    """Parse a stored media_id into a list of file_id strings.

    A JSON array (written by the album accumulator) is decoded to a list.
    A plain file_id string is wrapped in a single-element list for uniform handling.
    """
    try:
        parsed = json.loads(media_id)
        if isinstance(parsed, list) and parsed:
            return parsed
    except (ValueError, TypeError):
        pass
    return [media_id]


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
    """Search recipes by name or ingredient; show tappable results (up to 10)."""
    results = await search_recipes(message.text)
    if not results:
        await message.answer("Nothing found. Try a different keyword.")
        return
    await message.answer(
        f"Found {len(results[:10])} result(s):",
        reply_markup=search_results_keyboard(results[:10]),
    )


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

    steps_section = f"\n\n👨‍🍳 *Steps:*\n{recipe['steps']}" if recipe.get("steps") else ""
    text = (
        f"*{recipe['name']}*\n\n"
        f"📝 {recipe['description']}\n\n"
        f"🧂 *Ingredients:*\n{recipe['ingredients']}"
        f"{steps_section}"
    )
    kb = recipe_detail_keyboard(
        recipe_id, recipe["category_id"], _is_admin(callback.from_user.id)
    )

    if recipe["media_id"] and recipe["media_type"] == "photo":
        file_ids = _parse_media_ids(recipe["media_id"])
        if len(file_ids) == 1:
            await callback.message.answer_photo(
                file_ids[0], caption=text, parse_mode="Markdown", reply_markup=kb
            )
        else:
            # Telegram caps media groups at 10 items — send in chunks.
            chunks = [file_ids[i:i + 10] for i in range(0, len(file_ids), 10)]
            for chunk_idx, chunk in enumerate(chunks):
                items = [
                    InputMediaPhoto(
                        media=fid,
                        caption=text if (chunk_idx == 0 and photo_idx == 0) else None,
                        parse_mode="Markdown" if (chunk_idx == 0 and photo_idx == 0) else None,
                    )
                    for photo_idx, fid in enumerate(chunk)
                ]
                await callback.message.answer_media_group(items)
            await callback.message.answer("📋 Actions:", reply_markup=kb)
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
    await _safe_edit(
        callback, "Choose a category:", reply_markup=categories_keyboard(categories)
    )


@router.callback_query(F.data == "back:main")
async def back_to_main(callback: CallbackQuery) -> None:
    """Delete the inline message to return to the main reply keyboard."""
    await callback.message.delete()
