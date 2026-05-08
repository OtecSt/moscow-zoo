"""Связь с сотрудником зоопарка.

Сценарий:
  1. Пользователь нажимает «Связаться с сотрудником» в карточке результата
     или в блоке про опеку.
  2. Бот просит написать одним сообщением, что интересует.
  3. Сообщение сохраняется в БД и пересылается в чат сотрудника
     (если задан STAFF_CONTACT_CHAT_ID), вместе с результатом викторины
     и контактами пользователя — чтобы сотрудник мог ответить предметно.
"""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Settings
from app.data.animals import by_slug
from app.keyboards import inline as kb
from app.services.storage import Storage

router = Router(name="contact")
logger = logging.getLogger(__name__)


class ContactStates(StatesGroup):
    waiting_message = State()


MIN_MESSAGE_LENGTH = 10


@router.callback_query(F.data == kb.CB_CONTACT)
async def cb_open_contact(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ContactStates.waiting_message)
    if call.message:
        await call.message.answer(texts.CONTACT_PROMPT)
    await call.answer()


@router.message(ContactStates.waiting_message, F.text)
async def msg_contact(
    message: Message,
    state: FSMContext,
    storage: Storage,
    settings: Settings,
    bot: Bot,
) -> None:
    if not message.from_user or not message.text:
        return
    text = message.text.strip()
    if len(text) < MIN_MESSAGE_LENGTH:
        await message.answer(texts.CONTACT_INVALID)
        return

    data = await state.get_data()
    animal_slug = data.get("animal_slug")

    # 1. Записываем заявку в БД
    try:
        await storage.save_contact_request(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
            user_message=text,
            animal_slug=animal_slug,
        )
    except Exception:
        logger.exception("Не удалось сохранить заявку на связь")

    # 2. Пересылаем сотруднику, если адресат настроен
    if settings.staff_contact_chat_id:
        animal_label = "—"
        if animal_slug:
            try:
                animal_label = by_slug(animal_slug).name
            except KeyError:
                pass

        username = message.from_user.username or "—"
        full_name = message.from_user.full_name or "—"
        forward = (
            "<b>Новая заявка из бота-викторины</b>\n\n"
            f"От: {full_name} (@{username}, id {message.from_user.id})\n"
            f"Тотемное животное по викторине: {animal_label}\n\n"
            f"Сообщение:\n{text}"
        )
        try:
            await bot.send_message(settings.staff_contact_chat_id, forward)
        except Exception:
            logger.exception("Не удалось отправить заявку сотруднику в чат %s", settings.staff_contact_chat_id)

    await state.clear()
    await message.answer(
        texts.contact_published(settings.staff_contact_email, settings.staff_contact_phone),
        reply_markup=kb.main_menu(),
    )
