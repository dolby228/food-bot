"""Integration tests for bot/models/database.py.

Each test runs against a real but isolated SQLite file created in a temporary
directory by the db fixture in conftest.py. No mocking of database calls is
used here — the goal is to verify the actual SQL behaviour.
"""

import pytest

from bot.models.database import (
    add_category,
    add_recipe,
    delete_category,
    delete_recipe,
    get_categories,
    get_recipe,
    get_recipes,
    search_recipes,
    update_recipe_field,
    update_recipe_media,
)


# ── Schema ────────────────────────────────────────────────────────────────────

async def test_empty_db_on_start(db):
    """A freshly initialised database must have no categories."""
    assert await get_categories() == []


# ── Categories ────────────────────────────────────────────────────────────────

async def test_add_category_returns_id(db):
    """add_category() must return a positive integer primary key."""
    cat_id = await add_category("Soups")
    assert isinstance(cat_id, int)
    assert cat_id > 0


async def test_add_and_get_category(db):
    """A category added with add_category() must appear in get_categories()."""
    cat_id = await add_category("Soups")
    cats = await get_categories()
    assert len(cats) == 1
    assert cats[0]["name"] == "Soups"
    assert cats[0]["id"] == cat_id


async def test_categories_ordered_alphabetically(db):
    """get_categories() must return categories sorted by name."""
    await add_category("Soups")
    await add_category("Appetizers")
    await add_category("Desserts")
    names = [c["name"] for c in await get_categories()]
    assert names == sorted(names)


async def test_add_duplicate_category_raises(db):
    """Inserting a category with a duplicate name must raise an exception."""
    await add_category("Soups")
    with pytest.raises(Exception):
        await add_category("Soups")


async def test_delete_category(db):
    """Deleting a category must remove it from get_categories()."""
    cat_id = await add_category("Soups")
    await delete_category(cat_id)
    assert await get_categories() == []


async def test_delete_nonexistent_category_is_safe(db):
    """Deleting a non-existent category ID must not raise."""
    await delete_category(9999)


# ── Recipes ───────────────────────────────────────────────────────────────────

async def test_add_recipe_returns_id(db):
    """add_recipe() must return a positive integer primary key."""
    cat_id = await add_category("Soups")
    recipe_id = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    assert isinstance(recipe_id, int)
    assert recipe_id > 0


async def test_add_and_get_recipe(db):
    """A recipe added with add_recipe() must be retrievable via get_recipe()."""
    cat_id = await add_category("Soups")
    recipe_id = await add_recipe(
        cat_id, "Borsch", "Classic Ukrainian", "Beets, cabbage", "1. Cook 2. Serve"
    )
    recipe = await get_recipe(recipe_id)
    assert recipe["name"] == "Borsch"
    assert recipe["category_id"] == cat_id
    assert recipe["description"] == "Classic Ukrainian"
    assert recipe["ingredients"] == "Beets, cabbage"
    assert recipe["steps"] == "1. Cook 2. Serve"
    assert recipe["media_type"] is None
    assert recipe["media_id"] is None


async def test_add_recipe_with_photo(db):
    """A recipe with media_type='photo' must persist its file_id."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(
        cat_id, "Borsch", "Classic", "Beets", "Cook",
        media_type="photo", media_id="file_abc123",
    )
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "photo"
    assert recipe["media_id"] == "file_abc123"


async def test_add_recipe_with_video(db):
    """A recipe with media_type='video' must persist its file_id."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(
        cat_id, "Borsch", "Classic", "Beets", "Cook",
        media_type="video", media_id="vid_xyz",
    )
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "video"
    assert recipe["media_id"] == "vid_xyz"


async def test_get_recipe_not_found(db):
    """get_recipe() must return None for an ID that does not exist."""
    assert await get_recipe(9999) is None


async def test_get_recipes_by_category(db):
    """get_recipes() must return only the recipes belonging to the given category."""
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await add_recipe(cat_id, "Tomato Soup", "Simple", "Tomatoes", "Blend")
    recipes = await get_recipes(cat_id)
    assert len(recipes) == 2
    names = {r["name"] for r in recipes}
    assert names == {"Borsch", "Tomato Soup"}


async def test_get_recipes_empty_category(db):
    """get_recipes() must return an empty list for a category with no recipes."""
    cat_id = await add_category("Soups")
    assert await get_recipes(cat_id) == []


async def test_get_recipes_only_from_given_category(db):
    """Recipes from other categories must not appear in get_recipes()."""
    cat1 = await add_category("Soups")
    cat2 = await add_category("Desserts")
    await add_recipe(cat1, "Borsch", "", "", "")
    await add_recipe(cat2, "Cake", "", "", "")
    assert len(await get_recipes(cat1)) == 1
    assert len(await get_recipes(cat2)) == 1


async def test_delete_recipe(db):
    """Deleting a recipe must make get_recipe() return None for that ID."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await delete_recipe(rid)
    assert await get_recipe(rid) is None


async def test_delete_recipe_does_not_affect_others(db):
    """Deleting one recipe must not remove sibling recipes."""
    cat_id = await add_category("Soups")
    rid1 = await add_recipe(cat_id, "Borsch", "", "", "")
    rid2 = await add_recipe(cat_id, "Soup", "", "", "")
    await delete_recipe(rid1)
    assert await get_recipe(rid2) is not None


# ── Search ────────────────────────────────────────────────────────────────────

async def test_search_by_name(db):
    """search_recipes() must match recipes whose name contains the query."""
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await add_recipe(cat_id, "Tomato Soup", "Simple", "Tomatoes", "Blend")
    results = await search_recipes("bors")
    assert len(results) == 1
    assert results[0]["name"] == "Borsch"


async def test_search_by_ingredient(db):
    """search_recipes() must match recipes whose ingredients contain the query."""
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets, cabbage", "Cook")
    await add_recipe(cat_id, "Coleslaw", "Cold", "Cabbage, mayo", "Mix")
    results = await search_recipes("cabbage")
    assert len(results) == 2


async def test_search_no_results(db):
    """search_recipes() must return an empty list when nothing matches."""
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    assert await search_recipes("pizza") == []


async def test_search_empty_db(db):
    """search_recipes() must return an empty list on an empty database."""
    assert await search_recipes("anything") == []


async def test_search_returns_all_matching(db):
    """search_recipes() must return every recipe that matches the query."""
    cat_id = await add_category("Soups")
    for i in range(5):
        await add_recipe(cat_id, f"Soup {i}", "", "water", "Boil")
    results = await search_recipes("water")
    assert len(results) == 5


# ── Update recipe ─────────────────────────────────────────────────────────────

async def test_update_recipe_field_name(db):
    """update_recipe_field() must persist a new name for the recipe."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Old Name", "Desc", "Ing", "Steps")
    await update_recipe_field(rid, "name", "New Name")
    assert (await get_recipe(rid))["name"] == "New Name"


async def test_update_recipe_field_description(db):
    """update_recipe_field() must persist a new description."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Old", "Beets", "Cook")
    await update_recipe_field(rid, "description", "New description")
    assert (await get_recipe(rid))["description"] == "New description"


async def test_update_recipe_field_ingredients(db):
    """update_recipe_field() must persist new ingredients."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Old ing", "Cook")
    await update_recipe_field(rid, "ingredients", "New ing")
    assert (await get_recipe(rid))["ingredients"] == "New ing"


async def test_update_recipe_field_steps(db):
    """update_recipe_field() must persist new steps."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Old steps")
    await update_recipe_field(rid, "steps", "New steps")
    assert (await get_recipe(rid))["steps"] == "New steps"


async def test_update_recipe_field_category(db):
    """update_recipe_field() with category_id must move the recipe to a new category."""
    cat1 = await add_category("Soups")
    cat2 = await add_category("Desserts")
    rid = await add_recipe(cat1, "Borsch", "Classic", "Beets", "Cook")
    await update_recipe_field(rid, "category_id", str(cat2))
    assert (await get_recipe(rid))["category_id"] == cat2


async def test_update_recipe_field_invalid_raises(db):
    """update_recipe_field() must raise ValueError for an unknown field name."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "", "", "")
    with pytest.raises(ValueError):
        await update_recipe_field(rid, "created_at", "bad")


async def test_update_recipe_media_photo(db):
    """update_recipe_media() must replace media with a new photo."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "", "", "")
    await update_recipe_media(rid, "photo", "file_new")
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "photo"
    assert recipe["media_id"] == "file_new"


async def test_update_recipe_media_video(db):
    """update_recipe_media() must replace media with a new video."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "", "", "")
    await update_recipe_media(rid, "video", "vid_new")
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "video"
    assert recipe["media_id"] == "vid_new"


async def test_update_recipe_media_clear(db):
    """update_recipe_media() with None values must remove the media attachment."""
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "", "", "", media_type="photo", media_id="f1")
    await update_recipe_media(rid, None, None)
    recipe = await get_recipe(rid)
    assert recipe["media_type"] is None
    assert recipe["media_id"] is None
