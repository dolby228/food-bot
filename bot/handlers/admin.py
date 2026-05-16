from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from bot.keyboards.menus import (
    admin_menu, cancel_keyboard, categories_keyboard,
    delete_type_keyboard, delete_categories_keyboard,
    delete_recipe_cats_keyboard, delete_recipes_keyboard, confirm_keyboard,
)
from bot.models.database import (
    add_category, add_recipe, delete_recipe, delete_category,
    get_categories, get_recipes, get_recipe,
)
from config import ADMIN_IDS

router = Router()

_seen_media_groups: set[str] = set()


def _is_duplicate_album(message: Message) -> bool:
    if not message.media_group_id:
        return False
    if message.media_group_id in _seen_media_groups:
        return True
    _seen_media_groups.add(message.media_group_id)
    return False


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


class AddCategory(StatesGroup):
    waiting_name = State()


class AddRecipe(StatesGroup):
    waiting_category = State()
    waiting_name = State()
    waiting_description = State()
    waiting_ingredients = State()
    waiting_steps = State()
    waiting_media = State()


# ── Add Category ──────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Add Category")
async def start_add_category(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AddCategory.waiting_name)
    await message.answer("Enter category name:", reply_markup=cancel_keyboard())


@router.message(AddCategory.waiting_name)
async def save_category(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await add_category(message.text.strip())
    await state.clear()
    await message.answer(f"✅ Category «{message.text.strip()}» added!", reply_markup=admin_menu())


# ── Add Recipe ────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Add Recipe")
async def start_add_recipe(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        return
    categories = await get_categories()
    if not categories:
        await message.answer("Add at least one category first.")
        return
    await state.set_state(AddRecipe.waiting_category)
    await state.update_data(categories=categories)
    await message.answer(
        "Choose a category for the recipe:",
        reply_markup=categories_keyboard(categories),
    )


@router.callback_query(StateFilter(AddRecipe.waiting_category), F.data.startswith("cat:"))
async def recipe_category_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    category_id = int(callback.data.split(":")[1])
    await state.update_data(category_id=category_id)
    await state.set_state(AddRecipe.waiting_name)
    await callback.message.answer("Enter recipe name:", reply_markup=cancel_keyboard())


@router.message(AddRecipe.waiting_name)
async def recipe_name(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await state.update_data(name=message.text.strip())
    await state.set_state(AddRecipe.waiting_description)
    await message.answer("Enter a short description:")


@router.message(AddRecipe.waiting_description)
async def recipe_description(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await state.update_data(description=message.text.strip())
    await state.set_state(AddRecipe.waiting_ingredients)
    await message.answer("Enter ingredients (one per line):")


@router.message(AddRecipe.waiting_ingredients)
async def recipe_ingredients(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await state.update_data(ingredients=message.text.strip())
    await state.set_state(AddRecipe.waiting_steps)
    await message.answer(
        "Enter cooking steps, or send a photo/video, or type *skip*.",
        parse_mode="Markdown",
    )


@router.message(AddRecipe.waiting_steps)
async def recipe_steps(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return

    if message.photo:
        if _is_duplicate_album(message):
            return
        data = await state.get_data()
        recipe_id = await add_recipe(
            category_id=data["category_id"], name=data["name"],
            description=data["description"], ingredients=data["ingredients"],
            steps="", media_type="photo", media_id=message.photo[-1].file_id,
        )
        await state.clear()
        await message.answer(f"✅ Recipe «{data['name']}» saved (id={recipe_id})!", reply_markup=admin_menu())
        return

    if message.video:
        if _is_duplicate_album(message):
            return
        data = await state.get_data()
        recipe_id = await add_recipe(
            category_id=data["category_id"], name=data["name"],
            description=data["description"], ingredients=data["ingredients"],
            steps="", media_type="video", media_id=message.video.file_id,
        )
        await state.clear()
        await message.answer(f"✅ Recipe «{data['name']}» saved (id={recipe_id})!", reply_markup=admin_menu())
        return

    if message.text and message.text.lower() == "skip":
        await state.update_data(steps="")
    else:
        await state.update_data(steps=message.text.strip())

    await state.set_state(AddRecipe.waiting_media)
    await message.answer(
        "Send a photo or video for this recipe, or type *skip* to save without media.",
        parse_mode="Markdown",
    )


@router.message(AddRecipe.waiting_media)
async def recipe_media(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return

    data = await state.get_data()
    media_type = None
    media_id = None

    if message.photo:
        if _is_duplicate_album(message):
            return
        media_type = "photo"
        media_id = message.photo[-1].file_id
    elif message.video:
        if _is_duplicate_album(message):
            return
        media_type = "video"
        media_id = message.video.file_id
    elif message.text and message.text.lower() == "skip":
        pass
    else:
        await message.answer("Please send a photo, a video, or type *skip*.", parse_mode="Markdown")
        return

    recipe_id = await add_recipe(
        category_id=data["category_id"],
        name=data["name"],
        description=data["description"],
        ingredients=data["ingredients"],
        steps=data["steps"],
        media_type=media_type,
        media_id=media_id,
    )
    await state.clear()
    await message.answer(f"✅ Recipe «{data['name']}» saved (id={recipe_id})!", reply_markup=admin_menu())


# ── Delete ────────────────────────────────────────────────────────────────────

@router.message(F.text == "🗑 Delete")
async def start_delete(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        return
    await message.answer("What do you want to delete?", reply_markup=delete_type_keyboard())


@router.callback_query(F.data == "del:cat_list")
async def del_cat_list(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    categories = await get_categories()
    if not categories:
        await callback.answer("No categories to delete.", show_alert=True)
        return
    await callback.message.edit_text("Choose a category to delete:", reply_markup=delete_categories_keyboard(categories))


@router.callback_query(F.data.startswith("del:cat_confirm:"))
async def del_cat_confirm(callback: CallbackQuery) -> None:
    cat_id = int(callback.data.split(":")[2])
    categories = await get_categories()
    cat = next((c for c in categories if c["id"] == cat_id), None)
    name = cat["name"] if cat else f"#{cat_id}"
    await callback.message.edit_text(
        f"Delete category «{name}»?\nAll its recipes will lose their category.",
        reply_markup=confirm_keyboard(f"del:cat_yes:{cat_id}", "del:cat_list"),
    )


@router.callback_query(F.data.startswith("del:cat_yes:"))
async def del_cat_yes(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    cat_id = int(callback.data.split(":")[2])
    await delete_category(cat_id)
    await callback.message.edit_text("✅ Category deleted.")


@router.callback_query(F.data == "del:recipe_cats")
async def del_recipe_cats(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    categories = await get_categories()
    if not categories:
        await callback.answer("No categories.", show_alert=True)
        return
    await callback.message.edit_text("Choose a category:", reply_markup=delete_recipe_cats_keyboard(categories))


@router.callback_query(F.data.startswith("del:recipe_list:"))
async def del_recipe_list(callback: CallbackQuery) -> None:
    cat_id = int(callback.data.split(":")[2])
    recipes = await get_recipes(cat_id)
    if not recipes:
        await callback.answer("No recipes in this category.", show_alert=True)
        return
    await callback.message.edit_text("Choose a recipe to delete:", reply_markup=delete_recipes_keyboard(recipes))


@router.callback_query(F.data.startswith("del:recipe_confirm:"))
async def del_recipe_confirm(callback: CallbackQuery) -> None:
    recipe_id = int(callback.data.split(":")[2])
    recipe = await get_recipe(recipe_id)
    name = recipe["name"] if recipe else f"#{recipe_id}"
    await callback.message.edit_text(
        f"Delete recipe «{name}»?",
        reply_markup=confirm_keyboard(f"del:recipe_yes:{recipe_id}", "del:recipe_cats"),
    )


@router.callback_query(F.data.startswith("del:recipe_yes:"))
async def del_recipe_yes(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    recipe_id = int(callback.data.split(":")[2])
    await delete_recipe(recipe_id)
    await callback.message.edit_text("✅ Recipe deleted.")


@router.callback_query(F.data == "del:cancel")
async def del_cancel(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Cancelled.")


# inline delete button on recipe detail view
@router.callback_query(F.data.startswith("del_recipe:"))
async def del_recipe_from_detail(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    recipe_id = int(callback.data.split(":")[1])
    recipe = await get_recipe(recipe_id)
    name = recipe["name"] if recipe else f"#{recipe_id}"
    await callback.message.edit_caption(
        caption=f"Delete recipe «{name}»?",
        reply_markup=confirm_keyboard(f"del:recipe_yes:{recipe_id}", "del:cancel"),
    ) if callback.message.caption else await callback.message.edit_text(
        f"Delete recipe «{name}»?",
        reply_markup=confirm_keyboard(f"del:recipe_yes:{recipe_id}", "del:cancel"),
    )
