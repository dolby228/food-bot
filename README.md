# Food Menu Bot

A Telegram bot for managing and sharing food recipes with photos and videos.

## Features

- Browse recipes organized by categories
- Each recipe includes description, ingredients, step-by-step instructions
- Attach a **photo** or **video** to any recipe
- Full-text search by dish name or ingredient
- Admin panel for adding/deleting categories and recipes
- FSM-based multi-step recipe creation flow

## Project Structure

```
food-bot/
├── bot/
│   ├── handlers/
│   │   ├── user.py       # public commands and browsing
│   │   └── admin.py      # admin-only CRUD (FSM flows)
│   ├── keyboards/
│   │   └── menus.py      # reply & inline keyboards
│   └── models/
│       └── database.py   # async SQLite helpers (aiosqlite)
├── data/
│   ├── food_bot.db       # SQLite database (auto-created)
│   └── media/            # reserved for local media if needed
├── config.py             # loads .env
├── main.py               # entry point
├── requirements.txt
└── .env_example
```

## Setup

### 1. Clone & install dependencies

```bash
git clone <repo>
cd food-bot
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create a bot

Open [@BotFather](https://t.me/BotFather) in Telegram, run `/newbot`, and copy the token.

### 3. Configure environment

```bash
cp .env_example .env
```

Edit `.env`:

```env
BOT_TOKEN=123456:ABC-your-token-here
ADMIN_IDS=123456789          # your Telegram user ID (comma-separated for multiple admins)
```

To find your Telegram user ID, message [@userinfobot](https://t.me/userinfobot).

### 4. Run

```bash
python main.py
```

## Usage

### Regular users

| Action | How |
|--------|-----|
| Browse recipes | Press **🍽 Menu** → pick a category → pick a recipe |
| Search | Press **🔍 Search** → type dish name or ingredient |

### Admin

Admins (user IDs listed in `ADMIN_IDS`) see extra buttons:

| Button | Action |
|--------|--------|
| ➕ Add Category | Create a new category |
| ➕ Add Recipe | Multi-step wizard: category → name → description → ingredients → steps → photo/video |
| 🗑 Delete | Delete a category or recipe by ID |

When viewing a recipe, admins also see a **🗑 Delete recipe** inline button.

## Tech Stack

| | |
|-|-|
| Language | Python 3.11 |
| Bot framework | [aiogram 3](https://docs.aiogram.dev/) |
| Database | SQLite via [aiosqlite](https://aiosqlite.omnilib.dev/) |
| Config | python-dotenv |

## Database Schema

```sql
categories (id, name)

recipes (
  id, category_id,
  name, description, ingredients, steps,
  media_type,   -- 'photo' | 'video' | NULL
  media_id,     -- Telegram file_id
  created_at
)
```

> Telegram caches uploaded files by `file_id`, so photos and videos are stored as IDs — no local file storage needed.
