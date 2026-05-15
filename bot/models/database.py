import aiosqlite
from config import DB_PATH


async def init_db() -> None:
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
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM categories ORDER BY name") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def add_category(name: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        await db.commit()
        return cur.lastrowid


async def delete_category(category_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        await db.commit()


async def get_recipes(category_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM recipes WHERE category_id = ? ORDER BY name",
            (category_id,),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


async def get_recipe(recipe_id: int) -> dict | None:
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
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
        await db.commit()


async def search_recipes(query: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        pattern = f"%{query}%"
        async with db.execute(
            "SELECT * FROM recipes WHERE name LIKE ? OR ingredients LIKE ? ORDER BY name",
            (pattern, pattern),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]
