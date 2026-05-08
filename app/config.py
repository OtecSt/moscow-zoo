"""Конфигурация приложения через переменные окружения.

Используем pydantic-settings — это даёт валидацию типов и понятные ошибки
при отсутствии обязательных переменных. См. .env.example.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Все настройки бота. Имена переменных окружения совпадают с именами полей в верхнем регистре."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    bot_token: str = Field(..., description="Токен Telegram-бота от BotFather")
    bot_username: str = Field(
        default="moscowzoo_totem_bot",
        description="Username бота без @ — для генерации шаринговых ссылок",
    )

    staff_contact_chat_id: int | None = Field(
        default=None,
        description="Telegram-ID сотрудника зоопарка для пересылки заявок",
    )
    staff_contact_email: str = Field(default="guardian@moscowzoo.ru")
    staff_contact_phone: str = Field(default="+7 (499) 252-29-51")

    db_path: Path = Field(default=PROJECT_ROOT / "bot.sqlite3")

    log_level: str = Field(default="INFO")
    throttle_rate: float = Field(default=0.5, description="Минимальный интервал между сообщениями, сек")

    @property
    def public_bot_url(self) -> str:
        return f"https://t.me/{self.bot_username}"


def load_settings() -> Settings:
    """Поднять настройки. Делаем функцией, чтобы можно было перегружать в тестах."""
    return Settings()  # type: ignore[call-arg]
