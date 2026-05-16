"""Admin-only handlers for creating and deleting categories and recipes.

All handlers check _is_admin() before performing any write operation.
FSM (Finite State Machine) is used for the multi-step add-recipe wizard.
The delete flow uses only inline callbacks — no FSM state is required.
"""

import asyncio
import json

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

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
)
from bot.models.database import (
    add_category,
    add_recipe,
    delete_category,
    delete_recipe,
    get_categories,
    get_recipe,
    get_recipes,
    update_recipe_field,
    update_recipe_media,
)
from config import ADMIN_IDS

router = Router()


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

# Album accumulator: media_group_id -> list of file_ids collected so far.
# Each photo in a Telegram album arrives as a separate Message update sharing
# the same media_group_id.  We collect them all over a short window then save.
_album_buffer: dict[str, list[str]] = {}
_album_tasks: dict[str, asyncio.Task] = {}


def _is_admin(user_id: int) -> bool:
    """Return True if the user is listed in ADMIN_IDS."""
    return user_id in ADMIN_IDS


# ── FSM state groups ──────────────────────────────────────────────────────────

class AddCategory(StatesGroup):
    """States for the single-step add-category flow."""

    waiting_name = State()


class AddRecipe(StatesGroup):
    """States for the multi-step add-recipe wizard."""

    waiting_category = State()
    waiting_name = State()
    waiting_description = State()
    waiting_ingredients = State()
    waiting_steps = State()
    waiting_media = State()


class EditRecipe(StatesGroup):
    """States for the single-field edit flow."""

    waiting_value = State()    # text fields: name, description, ingredients, steps
    waiting_category = State() # category reassignment
    waiting_media = State()    # photo / video / skip


# ── Add Category ──────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Add Category")
async def start_add_category(message: Message, state: FSMContext) -> None:
    """Begin the add-category flow by asking for a category name."""
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AddCategory.waiting_name)
    await message.answer("Enter category name:", reply_markup=cancel_keyboard())


@router.message(AddCategory.waiting_name)
async def save_category(message: Message, state: FSMContext) -> None:
    """Save the new category name or cancel the flow."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await add_category(message.text.strip())
    await state.clear()
    await message.answer(
        f"✅ Category «{message.text.strip()}» added!", reply_markup=admin_menu()
    )


# ── Add Recipe ────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Add Recipe")
async def start_add_recipe(message: Message, state: FSMContext) -> None:
    """Begin the add-recipe wizard by asking the admin to choose a category."""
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
    """Store the chosen category and advance to the name step."""
    category_id = int(callback.data.split(":")[1])
    await state.update_data(category_id=category_id)
    await state.set_state(AddRecipe.waiting_name)
    await callback.message.answer("Enter recipe name:", reply_markup=cancel_keyboard())


@router.message(AddRecipe.waiting_name)
async def recipe_name(message: Message, state: FSMContext) -> None:
    """Store the recipe name and advance to the description step."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await state.update_data(name=message.text.strip())
    await state.set_state(AddRecipe.waiting_description)
    await message.answer("Enter a short description:")


@router.message(AddRecipe.waiting_description)
async def recipe_description(message: Message, state: FSMContext) -> None:
    """Store the description and advance to the ingredients step."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    await state.update_data(description=message.text.strip())
    await state.set_state(AddRecipe.waiting_ingredients)
    await message.answer("Enter ingredients (one per line):")


@router.message(AddRecipe.waiting_ingredients)
async def recipe_ingredients(message: Message, state: FSMContext) -> None:
    """Store ingredients and advance to the steps step."""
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
    """Accept steps text, a photo/video (saves recipe immediately), or 'skip'.

    Sending a photo or video here finalises the recipe without a separate
    media step, which is the common case for short visual recipes.
    """
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        gid = message.media_group_id
        if gid:
            if gid in _album_buffer:
                _album_buffer[gid].append(file_id)
                return
            data = await state.get_data()
            _album_buffer[gid] = [file_id]

            async def _flush_steps(g=gid, d=data, msg=message, st=state):
                await asyncio.sleep(0.5)
                ids = _album_buffer.pop(g, [])
                _album_tasks.pop(g, None)
                if not ids:
                    return
                mid = json.dumps(ids) if len(ids) > 1 else ids[0]
                rid = await add_recipe(
                    category_id=d["category_id"], name=d["name"],
                    description=d["description"], ingredients=d["ingredients"],
                    steps="", media_type="photo", media_id=mid,
                )
                await st.clear()
                await msg.answer(f"✅ Recipe «{d['name']}» saved (id={rid})!", reply_markup=admin_menu())

            _album_tasks[gid] = asyncio.create_task(_flush_steps())
            return
        # Single photo (no album)
        data = await state.get_data()
        recipe_id = await add_recipe(
            category_id=data["category_id"], name=data["name"],
            description=data["description"], ingredients=data["ingredients"],
            steps="", media_type="photo", media_id=file_id,
        )
        await state.clear()
        await message.answer(f"✅ Recipe «{data['name']}» saved (id={recipe_id})!", reply_markup=admin_menu())
        return

    if message.video:
        data = await state.get_data()
        recipe_id = await add_recipe(
            category_id=data["category_id"],
            name=data["name"],
            description=data["description"],
            ingredients=data["ingredients"],
            steps="",
            media_type="video",
            media_id=message.video.file_id,
        )
        await state.clear()
        await message.answer(
            f"✅ Recipe «{data['name']}» saved (id={recipe_id})!",
            reply_markup=admin_menu(),
        )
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
    """Accept a photo, video, or 'skip', then persist the completed recipe."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        gid = message.media_group_id
        if gid:
            if gid in _album_buffer:
                _album_buffer[gid].append(file_id)
                return
            data = await state.get_data()
            _album_buffer[gid] = [file_id]

            async def _flush_media(g=gid, d=data, msg=message, st=state):
                await asyncio.sleep(0.5)
                ids = _album_buffer.pop(g, [])
                _album_tasks.pop(g, None)
                if not ids:
                    return
                mid = json.dumps(ids) if len(ids) > 1 else ids[0]
                rid = await add_recipe(
                    category_id=d["category_id"], name=d["name"],
                    description=d["description"], ingredients=d["ingredients"],
                    steps=d["steps"], media_type="photo", media_id=mid,
                )
                await st.clear()
                await msg.answer(f"✅ Recipe «{d['name']}» saved (id={rid})!", reply_markup=admin_menu())

            _album_tasks[gid] = asyncio.create_task(_flush_media())
            return
        # Single photo (no album)
        data = await state.get_data()
        recipe_id = await add_recipe(
            category_id=data["category_id"], name=data["name"],
            description=data["description"], ingredients=data["ingredients"],
            steps=data["steps"], media_type="photo", media_id=file_id,
        )
        await state.clear()
        await message.answer(f"✅ Recipe «{data['name']}» saved (id={recipe_id})!", reply_markup=admin_menu())
        return

    data = await state.get_data()
    media_type = None
    media_id = None

    if message.video:
        media_type = "video"
        media_id = message.video.file_id
    elif message.text and message.text.lower() == "skip":
        pass
    else:
        await message.answer(
            "Please send a photo, a video, or type *skip*.", parse_mode="Markdown"
        )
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
    await message.answer(
        f"✅ Recipe «{data['name']}» saved (id={recipe_id})!",
        reply_markup=admin_menu(),
    )


# ── Delete flow ───────────────────────────────────────────────────────────────

@router.message(F.text == "🗑 Delete")
async def start_delete(message: Message) -> None:
    """Show the delete type selector (Category / Recipe)."""
    if not _is_admin(message.from_user.id):
        return
    await message.answer(
        "What do you want to delete?", reply_markup=delete_type_keyboard()
    )


@router.callback_query(F.data == "del:cat_list")
async def del_cat_list(callback: CallbackQuery) -> None:
    """List all categories so the admin can pick one to delete."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    categories = await get_categories()
    if not categories:
        await callback.answer("No categories to delete.", show_alert=True)
        return
    await callback.message.edit_text(
        "Choose a category to delete:",
        reply_markup=delete_categories_keyboard(categories),
    )


@router.callback_query(F.data.startswith("del:cat_confirm:"))
async def del_cat_confirm(callback: CallbackQuery) -> None:
    """Show a Yes / Go back confirmation before deleting the chosen category."""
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
    """Delete the confirmed category and show a success message."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    cat_id = int(callback.data.split(":")[2])
    await delete_category(cat_id)
    await callback.message.edit_text("✅ Category deleted.")


@router.callback_query(F.data == "del:recipe_cats")
async def del_recipe_cats(callback: CallbackQuery) -> None:
    """List categories so the admin can drill into one to pick a recipe."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    categories = await get_categories()
    if not categories:
        await callback.answer("No categories.", show_alert=True)
        return
    await callback.message.edit_text(
        "Choose a category:",
        reply_markup=delete_recipe_cats_keyboard(categories),
    )


@router.callback_query(F.data.startswith("del:recipe_list:"))
async def del_recipe_list(callback: CallbackQuery) -> None:
    """List recipes inside the chosen category for deletion."""
    cat_id = int(callback.data.split(":")[2])
    recipes = await get_recipes(cat_id)
    if not recipes:
        await callback.answer("No recipes in this category.", show_alert=True)
        return
    await callback.message.edit_text(
        "Choose a recipe to delete:",
        reply_markup=delete_recipes_keyboard(recipes),
    )


@router.callback_query(F.data.startswith("del:recipe_confirm:"))
async def del_recipe_confirm(callback: CallbackQuery) -> None:
    """Show a Yes / Go back confirmation before deleting the chosen recipe."""
    recipe_id = int(callback.data.split(":")[2])
    recipe = await get_recipe(recipe_id)
    name = recipe["name"] if recipe else f"#{recipe_id}"
    await callback.message.edit_text(
        f"Delete recipe «{name}»?",
        reply_markup=confirm_keyboard(f"del:recipe_yes:{recipe_id}", "del:recipe_cats"),
    )


@router.callback_query(F.data.startswith("del:recipe_yes:"))
async def del_recipe_yes(callback: CallbackQuery) -> None:
    """Delete the confirmed recipe and show a success message."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    recipe_id = int(callback.data.split(":")[2])
    await delete_recipe(recipe_id)
    await _safe_edit(callback, "✅ Recipe deleted.")


@router.callback_query(F.data == "del:cancel")
async def del_cancel(callback: CallbackQuery) -> None:
    """Cancel the delete flow and dismiss the inline keyboard."""
    await _safe_edit(callback, "Cancelled.")


# ── Edit Recipe flow ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("edit_recipe:"))
async def edit_recipe_start(callback: CallbackQuery) -> None:
    """Show the field-picker menu when the admin taps ✏️ Edit recipe."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    recipe_id = int(callback.data.split(":")[1])
    recipe = await get_recipe(recipe_id)
    name = recipe["name"] if recipe else f"#{recipe_id}"
    await _safe_edit(
        callback,
        f"Editing «{name}». Choose a field to update:",
        reply_markup=edit_recipe_keyboard(recipe_id),
    )


@router.callback_query(F.data.startswith("edit_field:"))
async def edit_field_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    """Store the target field and recipe_id, then ask for the new value."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    _, recipe_id_str, field = callback.data.split(":")
    recipe_id = int(recipe_id_str)

    if field == "category":
        categories = await get_categories()
        if not categories:
            await callback.answer("No categories available.", show_alert=True)
            return
        await state.set_state(EditRecipe.waiting_category)
        await state.update_data(recipe_id=recipe_id)
        await _safe_edit(
            callback,
            "Choose a new category:",
            reply_markup=edit_categories_keyboard(categories, recipe_id),
        )
        return

    if field == "media":
        await state.set_state(EditRecipe.waiting_media)
        await state.update_data(recipe_id=recipe_id)
        await _safe_edit(callback, "Send a new photo or video, or type *skip* to remove media.")
        return

    prompts = {
        "name": "Enter a new name:",
        "description": "Enter a new description:",
        "ingredients": "Enter new ingredients (one per line):",
        "steps": "Enter new cooking steps:",
    }
    await state.set_state(EditRecipe.waiting_value)
    await state.update_data(recipe_id=recipe_id, field=field)
    await callback.message.answer(prompts[field], reply_markup=cancel_keyboard())


@router.message(EditRecipe.waiting_value)
async def edit_value_received(message: Message, state: FSMContext) -> None:
    """Save the new text value for the chosen field."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return
    data = await state.get_data()
    await update_recipe_field(data["recipe_id"], data["field"], message.text.strip())
    await state.clear()
    await message.answer("✅ Recipe updated!", reply_markup=admin_menu())


@router.callback_query(StateFilter(EditRecipe.waiting_category), F.data.startswith("edit_cat:"))
async def edit_category_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    """Reassign the recipe to the chosen category."""
    _, recipe_id_str, cat_id_str = callback.data.split(":")
    await update_recipe_field(int(recipe_id_str), "category_id", cat_id_str)
    await state.clear()
    await _safe_edit(callback, "✅ Category updated!")


@router.message(EditRecipe.waiting_media)
async def edit_media_received(message: Message, state: FSMContext) -> None:
    """Replace the recipe media with a new photo, video, or clear it on 'skip'."""
    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Cancelled.", reply_markup=admin_menu())
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        gid = message.media_group_id
        if gid:
            if gid in _album_buffer:
                _album_buffer[gid].append(file_id)
                return
            data = await state.get_data()
            recipe_id = data["recipe_id"]
            _album_buffer[gid] = [file_id]

            async def _flush_edit_media(g=gid, rid=recipe_id, msg=message, st=state):
                await asyncio.sleep(0.5)
                ids = _album_buffer.pop(g, [])
                _album_tasks.pop(g, None)
                if not ids:
                    return
                mid = json.dumps(ids) if len(ids) > 1 else ids[0]
                await update_recipe_media(rid, "photo", mid)
                await st.clear()
                await msg.answer("✅ Media updated!", reply_markup=admin_menu())

            _album_tasks[gid] = asyncio.create_task(_flush_edit_media())
            return
        # Single photo (no album)
        data = await state.get_data()
        await update_recipe_media(data["recipe_id"], "photo", file_id)
        await state.clear()
        await message.answer("✅ Media updated!", reply_markup=admin_menu())
        return

    data = await state.get_data()
    if message.video:
        await update_recipe_media(data["recipe_id"], "video", message.video.file_id)
    elif message.text and message.text.lower() == "skip":
        await update_recipe_media(data["recipe_id"], None, None)
    else:
        await message.answer("Please send a photo, a video, or type *skip*.", parse_mode="Markdown")
        return

    await state.clear()
    await message.answer("✅ Media updated!", reply_markup=admin_menu())


@router.callback_query(F.data == "edit:cancel")
async def edit_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel the edit flow and clear any FSM state."""
    await state.clear()
    await _safe_edit(callback, "Cancelled.")


@router.callback_query(F.data.startswith("del_recipe:"))
async def del_recipe_from_detail(callback: CallbackQuery) -> None:
    """Show delete confirmation triggered from the 🗑 button on a recipe card.

    Handles both plain-text messages and photo/video captions so the
    confirmation text replaces whichever format the recipe card used.
    """
    if not _is_admin(callback.from_user.id):
        await callback.answer("Not allowed.", show_alert=True)
        return
    recipe_id = int(callback.data.split(":")[1])
    recipe = await get_recipe(recipe_id)
    name = recipe["name"] if recipe else f"#{recipe_id}"
    kb = confirm_keyboard(f"del:recipe_yes:{recipe_id}", "del:cancel")
    if callback.message.caption:
        await callback.message.edit_caption(
            caption=f"Delete recipe «{name}»?",
            reply_markup=kb,
        )
    else:
        await callback.message.edit_text(
            f"Delete recipe «{name}»?",
            reply_markup=kb,
        )
