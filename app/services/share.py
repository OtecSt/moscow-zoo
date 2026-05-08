"""Генерация ссылок на шеринг результата викторины в соцсети.

Все шаринговые ссылки формируем без сторонних зависимостей —
просто по схеме конкретной соцсети. URL бота встраивается в текст,
чтобы из публикации можно было перейти и пройти викторину самому.
"""

from __future__ import annotations

from urllib.parse import quote


def telegram_share_url(text: str, url: str) -> str:
    """Глубокая ссылка на стандартное окно «Поделиться» в Telegram."""
    return f"https://t.me/share/url?url={quote(url, safe='')}&text={quote(text, safe='')}"


def vk_share_url(text: str, url: str) -> str:
    return f"https://vk.com/share.php?url={quote(url, safe='')}&title={quote(text, safe='')}"


def twitter_share_url(text: str, url: str) -> str:
    return f"https://twitter.com/intent/tweet?text={quote(text, safe='')}&url={quote(url, safe='')}"


def bot_deep_link(bot_username: str) -> str:
    """Публичная ссылка на бота. Используется как «возвращайся и пройди сам»."""
    return f"https://t.me/{bot_username}"


def build_share_text(animal_name: str) -> str:
    """Текст, который попадает в публикацию пользователя при шеринге."""
    return (
        f"Прошёл викторину Московского зоопарка — "
        f"моё тотемное животное: {animal_name}. "
        f"Попробуй и ты:"
    )
