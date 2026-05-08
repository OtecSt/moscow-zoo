"""Сбор отзывов: оценка 1–5 + (по желанию) комментарий."""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app import texts
from app.keyboards import inline as kb
from app.services.storage import Storage

router = Router(name="feedback")
logger = logging.getLogger(__name__)


class FeedbackStates(StatesGroup):
    waiting_rating = State()
    waiting_comment = State()


@router.callback_query(F.data == kb.CB_FEEDBACK)
async def cb_open_feedback(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(FeedbackStates.waiting_rating)
    if call.message:
        await call.message.answer(texts.FEEDBACK_PROMPT, reply_markup=kb.feedback_rating_keyboard())
    await call.answer()


@router.callback_query(FeedbackStates.waiting_rating, F.data.startswith(kb.CB_FEEDBACK_RATE_PREFIX))
async def cb_rate(call: CallbackQuery, state: FSMContext) -> None:
    if not call.data:
        await call.answer()
        return

    raw = call.data.removeprefix(kb.CB_FEEDBACK_RATE_PREFIX)
    try:
        rating = int(raw)
    except ValueError:
        await call.answer("Некорректная оценка", show_alert=True)
        return
    if not 1 <= rating <= 5:
        await call.answer("Оценка должна быть от 1 до 5", show_alert=True)
        return

    await state.update_data(rating=rating)
    await state.set_state(FeedbackStates.waiting_comment)
    if call.message:
        await call.message.answer(
            texts.FEEDBACK_COMMENT_PROMPT,
            reply_markup=kb.feedback_skip_keyboard(),
        )
    await call.answer()


@router.callback_query(FeedbackStates.waiting_comment, F.data == kb.CB_FEEDBACK_SKIP)
async def cb_skip_comment(call: CallbackQuery, state: FSMContext, storage: Storage) -> None:
    await _store(call, state, storage, comment=None)
    await call.answer()


@router.message(FeedbackStates.waiting_comment, F.text)
async def msg_comment(message: Message, state: FSMContext, storage: Storage) -> None:
    await _store(message, state, storage, comment=message.text or "")


async def _store(
    source: Message | CallbackQuery,
    state: FSMContext,
    storage: Storage,
    comment: str | None,
) -> None:
    user = source.from_user
    if user is None:
        return

    data = await state.get_data()
    rating = int(data.get("rating", 0))
    if rating < 1:
        # Без оценки записывать смысла нет
        await state.clear()
        target = source.message if isinstance(source, CallbackQuery) else source
        if target:
            await target.answer("Сначала поставьте оценку.", reply_markup=kb.feedback_rating_keyboard())
        return

    try:
        await storage.save_feedback(
            telegram_id=user.id,
            username=user.username,
            rating=rating,
            comment=(comment.strip() if comment else None),
        )
    except Exception:
        logger.exception("Не удалось сохранить отзыв")

    await state.clear()
    target = source.message if isinstance(source, CallbackQuery) else source
    if target:
        await target.answer(texts.FEEDBACK_THANKS, reply_markup=kb.main_menu())
