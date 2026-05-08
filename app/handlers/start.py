"""Старт, главное меню, помощь, fallback на неизвестные команды."""

from __future__ import annotations

import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from app import texts
from app.config import PROJECT_ROOT
from app.keyboards import inline as kb

router = Router(name="start")
logger = logging.getLogger(__name__)


LOGO_PATH = PROJECT_ROOT / "assets" / "logo" / "moscow-zoo-logo-horizontal.jpg"


async def _send_welcome(message: Message) -> None:
    """Прислать приветствие с логотипом зоопарка и главным меню."""
    if LOGO_PATH.exists():
        await message.answer_photo(
            FSInputFile(LOGO_PATH),
            caption=texts.WELCOME,
            reply_markup=kb.main_menu(),
        )
    else:
        # Если логотип не подложен — не падаем, просто шлём текст
        logger.warning("Логотип не найден по пути %s", LOGO_PATH)
        await message.answer(texts.WELCOME, reply_markup=kb.main_menu())


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """/start — сбрасываем состояние и показываем главное меню."""
    await state.clear()
    await _send_welcome(message)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP)


@router.callback_query(F.data == kb.CB_HELP)
async def cb_help(call: CallbackQuery) -> None:
    if call.message:
        await call.message.answer(texts.HELP)
    await call.answer()


@router.message(Command("quiz"))
async def cmd_quiz(message: Message, state: FSMContext) -> None:
    """Запуск викторины через команду — переадресуем в quiz.start."""
    from app.handlers.quiz import start_quiz_flow
    await start_quiz_flow(message, state)


# Fallback на неизвестные команды должен идти ПОСЛЕДНИМ — иначе перехватит всё.
# Регистрируем его в самом конце, через явный фильтр.
@router.message(F.text.startswith("/"))
async def unknown_command(message: Message) -> None:
    await message.answer(texts.UNKNOWN_COMMAND)
