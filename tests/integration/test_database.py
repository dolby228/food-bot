import pytest
from bot.models.database import (
    get_categories, add_category, delete_category,
    get_recipes, get_recipe, add_recipe, delete_recipe, search_recipes,
)


async def test_empty_db_on_start(db):
    assert await get_categories() == []


# ── Categories ────────────────────────────────────────────────────────────────

async def test_add_category_returns_id(db):
    cat_id = await add_category("Soups")
    assert isinstance(cat_id, int)
    assert cat_id > 0


async def test_add_and_get_category(db):
    cat_id = await add_category("Soups")
    cats = await get_categories()
    assert len(cats) == 1
    assert cats[0]["name"] == "Soups"
    assert cats[0]["id"] == cat_id


async def test_categories_ordered_alphabetically(db):
    await add_category("Soups")
    await add_category("Appetizers")
    await add_category("Desserts")
    names = [c["name"] for c in await get_categories()]
    assert names == sorted(names)


async def test_add_duplicate_category_raises(db):
    await add_category("Soups")
    with pytest.raises(Exception):
        await add_category("Soups")


async def test_delete_category(db):
    cat_id = await add_category("Soups")
    await delete_category(cat_id)
    assert await get_categories() == []


async def test_delete_nonexistent_category_is_safe(db):
    await delete_category(9999)


# ── Recipes ───────────────────────────────────────────────────────────────────

async def test_add_recipe_returns_id(db):
    cat_id = await add_category("Soups")
    recipe_id = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    assert isinstance(recipe_id, int)
    assert recipe_id > 0


async def test_add_and_get_recipe(db):
    cat_id = await add_category("Soups")
    recipe_id = await add_recipe(cat_id, "Borsch", "Classic Ukrainian", "Beets, cabbage", "1. Cook 2. Serve")
    recipe = await get_recipe(recipe_id)
    assert recipe["name"] == "Borsch"
    assert recipe["category_id"] == cat_id
    assert recipe["description"] == "Classic Ukrainian"
    assert recipe["ingredients"] == "Beets, cabbage"
    assert recipe["steps"] == "1. Cook 2. Serve"
    assert recipe["media_type"] is None
    assert recipe["media_id"] is None


async def test_add_recipe_with_photo(db):
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook",
                           media_type="photo", media_id="file_abc123")
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "photo"
    assert recipe["media_id"] == "file_abc123"


async def test_add_recipe_with_video(db):
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook",
                           media_type="video", media_id="vid_xyz")
    recipe = await get_recipe(rid)
    assert recipe["media_type"] == "video"
    assert recipe["media_id"] == "vid_xyz"


async def test_get_recipe_not_found(db):
    assert await get_recipe(9999) is None


async def test_get_recipes_by_category(db):
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await add_recipe(cat_id, "Tomato Soup", "Simple", "Tomatoes", "Blend")
    recipes = await get_recipes(cat_id)
    assert len(recipes) == 2
    names = {r["name"] for r in recipes}
    assert names == {"Borsch", "Tomato Soup"}


async def test_get_recipes_empty_category(db):
    cat_id = await add_category("Soups")
    assert await get_recipes(cat_id) == []


async def test_get_recipes_only_from_given_category(db):
    cat1 = await add_category("Soups")
    cat2 = await add_category("Desserts")
    await add_recipe(cat1, "Borsch", "", "", "")
    await add_recipe(cat2, "Cake", "", "", "")
    assert len(await get_recipes(cat1)) == 1
    assert len(await get_recipes(cat2)) == 1


async def test_delete_recipe(db):
    cat_id = await add_category("Soups")
    rid = await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await delete_recipe(rid)
    assert await get_recipe(rid) is None


async def test_delete_recipe_does_not_affect_others(db):
    cat_id = await add_category("Soups")
    rid1 = await add_recipe(cat_id, "Borsch", "", "", "")
    rid2 = await add_recipe(cat_id, "Soup", "", "", "")
    await delete_recipe(rid1)
    assert await get_recipe(rid2) is not None


# ── Search ────────────────────────────────────────────────────────────────────

async def test_search_by_name(db):
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    await add_recipe(cat_id, "Tomato Soup", "Simple", "Tomatoes", "Blend")
    results = await search_recipes("bors")
    assert len(results) == 1
    assert results[0]["name"] == "Borsch"


async def test_search_by_ingredient(db):
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets, cabbage", "Cook")
    await add_recipe(cat_id, "Coleslaw", "Cold", "Cabbage, mayo", "Mix")
    results = await search_recipes("cabbage")
    assert len(results) == 2


async def test_search_no_results(db):
    cat_id = await add_category("Soups")
    await add_recipe(cat_id, "Borsch", "Classic", "Beets", "Cook")
    assert await search_recipes("pizza") == []


async def test_search_empty_db(db):
    assert await search_recipes("anything") == []


async def test_search_returns_at_most_matching(db):
    cat_id = await add_category("Soups")
    for i in range(5):
        await add_recipe(cat_id, f"Soup {i}", "", "water", "Boil")
    results = await search_recipes("water")
    assert len(results) == 5
