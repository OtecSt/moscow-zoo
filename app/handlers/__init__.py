"""Все роутеры aiogram, регистрируемые в Dispatcher."""

from aiogram import Router

from app.handlers import contact, feedback, quiz, result, start


def all_routers() -> list[Router]:
    """Порядок важен: специфичные хэндлеры — раньше fallback'ов."""
    return [
        start.router,
        quiz.router,
        result.router,
        feedback.router,
        contact.router,
    ]
