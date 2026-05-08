"""Точка входа: собираем диспетчер, регистрируем хэндлеры и запускаем long-polling.

Особенности:
  — Дефолтный parse_mode=HTML для всех сообщений (тексты в `app/texts.py` рассчитаны на это).
  — Storage и Settings прокидываются в хэндлеры через workflow_data диспетчера —
    в aiogram 3.x они автоматически попадают в параметры хэндлера по имени.
  — Логирование централизовано в `app.utils.logging`.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import Settings, load_settings
from app.handlers import all_routers
from app.middlewares.throttling import ThrottlingMiddleware
from app.services.storage import Storage
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


async def _build_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


async def _build_dispatcher(settings: Settings, storage: Storage) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    # DI через workflow_data: aiogram передаст параметры в хэндлеры по совпадению имён
    dp["settings"] = settings
    dp["storage"] = storage

    # Антифлуд — на оба типа событий
    throttle = ThrottlingMiddleware(rate=settings.throttle_rate)
    dp.message.middleware(throttle)
    dp.callback_query.middleware(throttle)

    for router in all_routers():
        dp.include_router(router)

    return dp


async def main() -> None:
    settings = load_settings()
    setup_logging(settings.log_level)

    storage = Storage(settings.db_path)
    await storage.init()

    bot = await _build_bot(settings)
    dispatcher = await _build_dispatcher(settings, storage)

    logger.info(
        "Бот стартует. username=%s, db=%s, throttle_rate=%.2fs",
        settings.bot_username, settings.db_path, settings.throttle_rate,
    )

    try:
        # drop_pending_updates — чтобы при рестарте не обрабатывать «зависшие» апдейты
        await dispatcher.start_polling(bot, drop_pending_updates=True, allowed_updates=dispatcher.resolve_used_update_types())
    finally:
        await bot.session.close()


def run() -> None:
    """Синхронная обёртка — удобно вызывать из CLI / Docker entrypoint."""
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.getLogger(__name__).info("Остановка по сигналу")


if __name__ == "__main__":
    run()
