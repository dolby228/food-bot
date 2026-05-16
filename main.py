"""Entry point for the Food Menu Telegram bot.

Initialises the SQLite database, registers routers, and starts long-polling.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

import config
from bot.handlers import admin, user
from bot.models.database import init_db


async def main() -> None:
    """Set up the bot and start polling for updates."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    await init_db()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Admin router must be registered first so its FSM state filters take priority.
    dp.include_router(admin.router)
    dp.include_router(user.router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
