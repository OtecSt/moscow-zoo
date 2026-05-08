"""Расчёт и отображение результата викторины + блок программы опеки."""

from __future__ import annotations

import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile

from app import texts
from app.config import PROJECT_ROOT, Settings
from app.data.animals import Animal
from app.data.questions import get_question
from app.keyboards import inline as kb
from app.services.quiz_engine import match_animal
from app.services.storage import Storage

router = Router(name="result")
logger = logging.getLogger(__name__)

ANIMALS_DIR = PROJECT_ROOT / "assets" / "animals"
LOGO_FALLBACK = PROJECT_ROOT / "assets" / "logo" / "moscow-zoo-logo-circle.jpg"


def _photo_for(animal: Animal) -> Path:
    """Локальный файл фото животного, если есть — иначе логотип зоопарка как fallback.

    В репозитории директория assets/animals/ намеренно пустая (см. README): пользователь
    должен положить туда реальные фото — это требование заказчика к натуральности картинок.
    Бот при этом сразу работоспособен — отправляет логотип зоопарка с подписью.
    """
    candidate = ANIMALS_DIR / f"{animal.slug}.jpg"
    if candidate.exists():
        return candidate
    candidate_png = ANIMALS_DIR / f"{animal.slug}.png"
    if candidate_png.exists():
        return candidate_png
    return LOGO_FALLBACK


async def finalize_and_show_result(
    call: CallbackQuery,
    state: FSMContext,
    storage: Storage,
    settings: Settings,
) -> None:
    """Собрать ответы, посчитать результат, показать карточку, сохранить в БД."""
    if not call.message or not call.from_user:
        await call.answer()
        return

    data = await state.get_data()
    answers: dict[str, str] = dict(data.get("answers", {}))
    if not answers:
        await call.message.answer("Ответов не нашлось — давайте начнём заново.")
        await state.clear()
        return

    # Собираем выбранные Option из ответов
    selected_options = []
    for q_code, opt_code in answers.items():
        try:
            q = get_question(q_code)
        except KeyError:
            continue
        opt = next((o for o in q.options if o.code == opt_code), None)
        if opt:
            selected_options.append(opt)

    match = match_animal(selected_options)

    # Сохраняем результат в FSM (для последующих заявок «связаться») и в БД
    await state.update_data(animal_slug=match.animal.slug)
    try:
        await storage.save_quiz_completion(
            telegram_id=call.from_user.id,
            username=call.from_user.username,
            animal_slug=match.animal.slug,
            score=match.score,
        )
    except Exception:
        logger.exception("Не удалось сохранить результат викторины в БД")

    photo = _photo_for(match.animal)
    caption = texts.result_caption(match.animal, match.score)

    await call.message.answer_photo(
        FSInputFile(photo),
        caption=caption,
        reply_markup=kb.result_keyboard(match.animal, settings.bot_username),
    )
    # Подсказку про шеринг и опеку шлём отдельным сообщением — в карточке кнопки уже есть,
    # а текст-блок усиливает CTA.
    await call.message.answer(texts.SOCIAL_SHARE_HEADER)
    await call.answer()


# Кастомный обвязочный обработчик из quiz.py вызывает finalize_and_show_result через relay.
# Делаем relay-функцию, потому что quiz.py не знает про DI-объекты storage/settings.
# В main.py мы пробрасываем storage и settings в workflow_data dispatcher'а.

@router.callback_query(F.data == kb.CB_RESTART)
async def cb_restart(call: CallbackQuery, state: FSMContext) -> None:
    """Перезапустить викторину."""
    from app.handlers.quiz import start_quiz_flow
    await start_quiz_flow(call, state)
    await call.answer()


@router.callback_query(F.data == kb.CB_GUARDIAN)
async def cb_guardian(call: CallbackQuery) -> None:
    """Показать информацию о программе опеки."""
    if call.message:
        await call.message.answer(
            texts.GUARDIANSHIP_INFO,
            reply_markup=kb.guardianship_keyboard(),
            disable_web_page_preview=False,
        )
    await call.answer()
