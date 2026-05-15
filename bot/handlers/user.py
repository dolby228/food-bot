from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from bot.keyboards.menus import main_menu, categories_keyboard, recipes_keyboard, recipe_detail_keyboard
from bot.models.database import get_categories, get_recipes, get_recipe, search_recipes
from config import ADMIN_IDS

router = Router()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    from bot.keyboards.menus import admin_menu
    kb = admin_menu() if _is_admin(message.from_user.id) else main_menu()
    await message.answer(
        "👋 Welcome to the Food Menu Bot!\n\nBrowse recipes or search by ingredient.",
        reply_markup=kb,
    )


@router.message(F.text == "🍽 Menu")
async def show_menu(message: Message) -> None:
    categories = await get_categories()
    if not categories:
        await message.answer("No categories yet. Ask the admin to add some!")
        return
    await message.answer("Choose a category:", reply_markup=categories_keyboard(categories))


@router.message(F.text == "🔍 Search")
async def prompt_search(message: Message) -> None:
    await message.answer("Type a dish name or ingredient to search:")


@router.message(F.text == "ℹ️ About")
async def about(message: Message) -> None:
    await message.answer(
        "🍴 *Food Menu Bot*\n\n"
        "Browse recipes with photos and videos.\n"
        "Use the menu to explore categories or search by ingredient.",
        parse_mode="Markdown",
    )


@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_({"🍽 Menu", "🔍 Search", "ℹ️ About",
                                                                   "➕ Add Category", "➕ Add Recipe",
                                                                   "🗑 Delete", "❌ Cancel"}))
async def handle_search(message: Message) -> None:
    results = await search_recipes(message.text)
    if not results:
        await message.answer("Nothing found. Try a different keyword.")
        return
    lines = [f"• {r['name']}" for r in results[:10]]
    await message.answer("Search results:\n" + "\n".join(lines))


@router.callback_query(F.data.startswith("cat:"))
async def show_category(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split(":")[1])
    recipes = await get_recipes(category_id)
    if not recipes:
        await callback.answer("No recipes in this category yet.", show_alert=True)
        return
    await callback.message.edit_text(
        "Choose a recipe:",
        reply_markup=recipes_keyboard(recipes, category_id),
    )


@router.callback_query(F.data.startswith("recipe:"))
async def show_recipe(callback: CallbackQuery) -> None:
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
        await callback.message.answer_photo(recipe["media_id"], caption=text, parse_mode="Markdown", reply_markup=kb)
        await callback.message.delete()
    elif recipe["media_id"] and recipe["media_type"] == "video":
        await callback.message.answer_video(recipe["media_id"], caption=text, parse_mode="Markdown", reply_markup=kb)
        await callback.message.delete()
    else:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)


@router.callback_query(F.data == "back:categories")
async def back_to_categories(callback: CallbackQuery) -> None:
    categories = await get_categories()
    await callback.message.edit_text(
        "Choose a category:", reply_markup=categories_keyboard(categories)
    )


@router.callback_query(F.data == "back:main")
async def back_to_main(callback: CallbackQuery) -> None:
    await callback.message.delete()
