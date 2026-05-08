"""Простой антифлуд-middleware.

Хранит последний таймстемп каждого пользователя в памяти и игнорирует события,
пришедшие чаще, чем `rate` секунд. Этого хватает для учебного бота;
для production-нагрузки вместо in-memory нужен Redis.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app import texts


class ThrottlingMiddleware(BaseMiddleware):
    """Ограничение частоты запросов на пользователя."""

    def __init__(self, rate: float = 0.5) -> None:
        self.rate = rate
        self._last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_id = self._extract_user_id(event)
        if user_id is None:
            return await handler(event, data)

        now = time.monotonic()
        last = self._last.get(user_id, 0.0)
        if now - last < self.rate:
            # Тихо для callback'ов (alert), коротким сообщением — для текстовых
            if isinstance(event, CallbackQuery):
                await event.answer(texts.THROTTLED, show_alert=False)
            elif isinstance(event, Message):
                # Не отвечаем — иначе сами усиливаем флуд. Просто пропускаем.
                return None
            return None

        self._last[user_id] = now
        return await handler(event, data)

    @staticmethod
    def _extract_user_id(event: TelegramObject) -> int | None:
        if isinstance(event, Message) and event.from_user:
            return event.from_user.id
        if isinstance(event, CallbackQuery) and event.from_user:
            return event.from_user.id
        return None
