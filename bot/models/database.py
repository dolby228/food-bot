"""Async SQLite helpers for categories and recipes.

All functions open a fresh connection per call via aiosqlite so they are
safe to use from concurrent coroutines without additional locking.
"""

import aiosqlite

from config import DB_PATH


async def init_db() -> None:
    """Create the database tables if they do not exist yet."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
                name        TEXT    NOT NULL,
                description TEXT,
                ingredients TEXT,
                steps       TEXT,
                media_type  TEXT CHECK(media_type IN ('photo', 'video', NULL)),
                media_id    TEXT,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def get_categories() -> list[dict]:
    """Return all categories ordered alphabetically."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM categories ORDER BY name") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def add_category(name: str) -> int:
    """Insert a new category and return its primary key."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO categories (name) VALUES (?)", (name,)
        )
        await db.commit()
        return cur.lastrowid


async def delete_category(category_id: int) -> None:
    """Delete a category by ID. Recipes that belonged to it keep their row
    but their category_id is set to NULL by the ON DELETE SET NULL constraint.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        await db.commit()


async def get_recipes(category_id: int) -> list[dict]:
    """Return all recipes that belong to the given category, ordered by name."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM recipes WHERE category_id = ? ORDER BY name",
            (category_id,),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


async def get_recipe(recipe_id: int) -> dict | None:
    """Return a single recipe by ID, or None if it does not exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def add_recipe(
    category_id: int,
    name: str,
    description: str,
    ingredients: str,
    steps: str,
    media_type: str | None = None,
    media_id: str | None = None,
) -> int:
    """Insert a new recipe and return its primary key.

    media_type must be 'photo', 'video', or None.
    media_id is the Telegram file_id string returned when the file was sent.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """INSERT INTO recipes
               (category_id, name, description, ingredients, steps, media_type, media_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (category_id, name, description, ingredients, steps, media_type, media_id),
        )
        await db.commit()
        return cur.lastrowid


async def delete_recipe(recipe_id: int) -> None:
    """Delete a recipe by ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
        await db.commit()


_EDITABLE_FIELDS = frozenset({"name", "description", "ingredients", "steps", "category_id"})


async def update_recipe_field(recipe_id: int, field: str, value: str) -> None:
    """Update a single text field of a recipe.

    Only fields in _EDITABLE_FIELDS are allowed to prevent SQL injection via
    the column name, which cannot be parameterised with SQLite's ? syntax.
    """
    if field not in _EDITABLE_FIELDS:
        raise ValueError(f"Field '{field}' is not editable")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE recipes SET {field} = ? WHERE id = ?",  # noqa: S608
            (value, recipe_id),
        )
        await db.commit()


async def update_recipe_media(
    recipe_id: int,
    media_type: str | None,
    media_id: str | None,
) -> None:
    """Replace the media attachment of a recipe (or clear it when both are None)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE recipes SET media_type = ?, media_id = ? WHERE id = ?",
            (media_type, media_id, recipe_id),
        )
        await db.commit()


async def search_recipes(query: str) -> list[dict]:
    """Search recipes whose name or ingredients contain the query string.

    The search is case-insensitive for ASCII characters (SQLite LIKE default).
    Results are ordered alphabetically by name.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        pattern = f"%{query}%"
        async with db.execute(
            "SELECT * FROM recipes WHERE name LIKE ? OR ingredients LIKE ? ORDER BY name",
            (pattern, pattern),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]
