"""Inline-клавиатуры. Все колбэк-данные имеют общий префикс — их разбирают хэндлеры."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.data.animals import Animal
from app.data.questions import Question
from app.services.share import (
    bot_deep_link,
    build_share_text,
    telegram_share_url,
    twitter_share_url,
    vk_share_url,
)

# ---- callback_data ----------------------------------------------------------
# Формат: <namespace>:<payload>
# Сделано «руками» (без CallbackData factory) — намеренно: проще читать в ревью.

CB_QUIZ_START = "quiz:start"
CB_QUIZ_CANCEL = "quiz:cancel"
CB_QUIZ_BACK = "quiz:back"

CB_RESTART = "result:restart"
CB_GUARDIAN = "result:guardian"
CB_CONTACT = "result:contact"
CB_FEEDBACK = "result:feedback"
CB_SHARE = "result:share"
CB_HELP = "menu:help"

CB_FEEDBACK_RATE_PREFIX = "fb:rate:"     # fb:rate:<1..5>
CB_FEEDBACK_SKIP = "fb:skip"

# ---- стартовое меню ---------------------------------------------------------


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Начать викторину", callback_data=CB_QUIZ_START)],
            [InlineKeyboardButton(text="О программе опеки", callback_data=CB_GUARDIAN)],
            [InlineKeyboardButton(text="Помощь", callback_data=CB_HELP)],
        ]
    )


# ---- клавиатура вопроса -----------------------------------------------------


def question_keyboard(q: Question, *, with_back: bool) -> InlineKeyboardMarkup:
    """Кнопки вариантов ответа + навигация."""
    rows: list[list[InlineKeyboardButton]] = []
    for opt in q.options:
        rows.append(
            [InlineKeyboardButton(
                text=opt.text,
                callback_data=f"ans:{q.code}:{opt.code}",
            )]
        )
    nav: list[InlineKeyboardButton] = []
    if with_back:
        nav.append(InlineKeyboardButton(text="Назад", callback_data=CB_QUIZ_BACK))
    nav.append(InlineKeyboardButton(text="Прервать", callback_data=CB_QUIZ_CANCEL))
    rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---- клавиатура итогового сообщения -----------------------------------------


def result_keyboard(animal: Animal, bot_username: str) -> InlineKeyboardMarkup:
    """Кнопки в карточке результата.

    Шаринг сделан как URL-кнопки на t.me/share/url, vk.com/share, twitter.com/intent —
    они открывают встроенный диалог соцсети с предзаполненным текстом и ссылкой на бота.
    """
    deep = bot_deep_link(bot_username)
    text = build_share_text(animal.name)

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Узнать о программе опеки", callback_data=CB_GUARDIAN)],
            [InlineKeyboardButton(text="Связаться с сотрудником зоопарка", callback_data=CB_CONTACT)],
            [
                InlineKeyboardButton(text="Поделиться в Telegram", url=telegram_share_url(text, deep)),
                InlineKeyboardButton(text="ВКонтакте", url=vk_share_url(text, deep)),
            ],
            [InlineKeyboardButton(text="X / Twitter", url=twitter_share_url(text, deep))],
            [
                InlineKeyboardButton(text="Попробовать ещё раз", callback_data=CB_RESTART),
                InlineKeyboardButton(text="Оставить отзыв", callback_data=CB_FEEDBACK),
            ],
        ]
    )


# ---- клавиатуры программы опеки ---------------------------------------------


def guardianship_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="Открыть страницу программы",
                url="https://moscowzoo.ru/my-zoo/become-a-guardian/",
            )],
            [InlineKeyboardButton(text="Связаться с сотрудником", callback_data=CB_CONTACT)],
            [InlineKeyboardButton(text="Попробовать викторину ещё раз", callback_data=CB_RESTART)],
        ]
    )


# ---- клавиатура отзыва ------------------------------------------------------


def feedback_rating_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=str(i), callback_data=f"{CB_FEEDBACK_RATE_PREFIX}{i}")
                for i in range(1, 6)
            ],
            [InlineKeyboardButton(text="Отмена", callback_data=CB_RESTART)],
        ]
    )


def feedback_skip_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Пропустить", callback_data=CB_FEEDBACK_SKIP)]
        ]
    )
