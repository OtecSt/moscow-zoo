"""Прохождение викторины: FSM, кнопки ответов, навигация назад/прервать."""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from app import texts
from app.config import Settings
from app.data.questions import QUESTIONS, get_question, total_questions
from app.keyboards import inline as kb
from app.services.storage import Storage

router = Router(name="quiz")
logger = logging.getLogger(__name__)


class QuizStates(StatesGroup):
    in_progress = State()


# ---------------------------------------------------------------------------
# Запуск викторины
# ---------------------------------------------------------------------------


async def start_quiz_flow(target: Message | CallbackQuery, state: FSMContext) -> None:
    """Унифицированный запуск викторины — из команды или из callback."""
    await state.clear()
    await state.set_state(QuizStates.in_progress)
    await state.update_data(idx=0, answers={})  # answers: {question_code: option_code}

    msg = target if isinstance(target, Message) else target.message
    if msg is None:
        return
    await msg.answer(texts.QUIZ_INTRO)
    await _send_question(msg, idx=0)


@router.callback_query(F.data == kb.CB_QUIZ_START)
async def cb_start_quiz(call: CallbackQuery, state: FSMContext) -> None:
    await start_quiz_flow(call, state)
    await call.answer()


# ---------------------------------------------------------------------------
# Отправка вопроса
# ---------------------------------------------------------------------------


async def _send_question(target: Message, idx: int) -> None:
    q = QUESTIONS[idx]
    caption = texts.question_caption(num=idx + 1, total=total_questions(), text=q.text)
    keyboard = kb.question_keyboard(q, with_back=idx > 0)
    await target.answer(caption, reply_markup=keyboard)


# ---------------------------------------------------------------------------
# Обработка ответа: callback_data = "ans:<qcode>:<optcode>"
# ---------------------------------------------------------------------------


@router.callback_query(QuizStates.in_progress, F.data.startswith("ans:"))
async def cb_answer(
    call: CallbackQuery,
    state: FSMContext,
    storage: Storage,
    settings: Settings,
) -> None:
    if not call.data or not call.message:
        await call.answer()
        return

    try:
        _, q_code, opt_code = call.data.split(":", 2)
    except ValueError:
        logger.warning("Битый callback_data: %s", call.data)
        await call.answer()
        return

    # Валидируем, что такие вопрос и вариант существуют
    try:
        q = get_question(q_code)
    except KeyError:
        await call.answer("Вопрос не найден, начните заново /start", show_alert=True)
        return
    if not any(o.code == opt_code for o in q.options):
        await call.answer("Вариант не найден", show_alert=True)
        return

    data = await state.get_data()
    answers: dict[str, str] = dict(data.get("answers", {}))
    answers[q_code] = opt_code

    # Переходим к следующему вопросу или к результату
    current_idx = int(data.get("idx", 0))
    next_idx = current_idx + 1

    await state.update_data(idx=next_idx, answers=answers)

    if next_idx >= total_questions():
        # Викторина завершена — отрисовываем результат
        from app.handlers.result import finalize_and_show_result
        await finalize_and_show_result(call, state, storage, settings)
    else:
        await _send_question(call.message, idx=next_idx)
        await call.answer()


# ---------------------------------------------------------------------------
# Назад / прервать
# ---------------------------------------------------------------------------


@router.callback_query(QuizStates.in_progress, F.data == kb.CB_QUIZ_BACK)
async def cb_back(call: CallbackQuery, state: FSMContext) -> None:
    if not call.message:
        await call.answer()
        return

    data = await state.get_data()
    idx = int(data.get("idx", 0))
    if idx == 0:
        await call.answer("Это первый вопрос")
        return

    new_idx = idx - 1
    answers: dict[str, str] = dict(data.get("answers", {}))
    # Удаляем ранее данный ответ на тот вопрос, к которому возвращаемся
    answers.pop(QUESTIONS[new_idx].code, None)
    await state.update_data(idx=new_idx, answers=answers)
    await _send_question(call.message, idx=new_idx)
    await call.answer()


@router.callback_query(QuizStates.in_progress, F.data == kb.CB_QUIZ_CANCEL)
async def cb_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if call.message:
        await call.message.answer(texts.QUIZ_CANCELLED, reply_markup=kb.main_menu())
    await call.answer()
