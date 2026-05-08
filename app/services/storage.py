"""Асинхронное SQLite-хранилище.

Хранит:
  — completed_quizzes: пройденные викторины (telegram_id, slug, score, ts)
  — feedback:          оценки и текстовые отзывы
  — contact_requests:  заявки пользователя на связь с сотрудником зоопарка

Используется только эта обёртка — внешний код не работает с aiosqlite напрямую,
поэтому при желании можно поменять backend (например, на PostgreSQL) без правки хэндлеров.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

import aiosqlite

logger = logging.getLogger(__name__)


SCHEMA = """
CREATE TABLE IF NOT EXISTS completed_quizzes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id  INTEGER NOT NULL,
    username     TEXT,
    animal_slug  TEXT NOT NULL,
    score        REAL NOT NULL,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_quizzes_user ON completed_quizzes(telegram_id);

CREATE TABLE IF NOT EXISTS feedback (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id  INTEGER NOT NULL,
    username     TEXT,
    rating       INTEGER NOT NULL,
    comment      TEXT,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contact_requests (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id  INTEGER NOT NULL,
    username     TEXT,
    full_name    TEXT,
    user_message TEXT,
    animal_slug  TEXT,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


@dataclass
class Storage:
    """Тонкая обёртка над SQLite. Создаётся один раз и переиспользуется в хэндлерах."""

    path: Path

    async def init(self) -> None:
        """Создать таблицы, если их ещё нет."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        async with self._connect() as db:
            await db.executescript(SCHEMA)
            await db.commit()
        logger.info("SQLite инициализирован: %s", self.path)

    @asynccontextmanager
    async def _connect(self):
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            yield db

    # ---- запись ----------------------------------------------------------

    async def save_quiz_completion(
        self,
        telegram_id: int,
        username: str | None,
        animal_slug: str,
        score: float,
    ) -> int:
        async with self._connect() as db:
            cursor = await db.execute(
                "INSERT INTO completed_quizzes (telegram_id, username, animal_slug, score) "
                "VALUES (?, ?, ?, ?)",
                (telegram_id, username, animal_slug, score),
            )
            await db.commit()
            return cursor.lastrowid or 0

    async def save_feedback(
        self,
        telegram_id: int,
        username: str | None,
        rating: int,
        comment: str | None,
    ) -> int:
        async with self._connect() as db:
            cursor = await db.execute(
                "INSERT INTO feedback (telegram_id, username, rating, comment) "
                "VALUES (?, ?, ?, ?)",
                (telegram_id, username, rating, comment),
            )
            await db.commit()
            return cursor.lastrowid or 0

    async def save_contact_request(
        self,
        telegram_id: int,
        username: str | None,
        full_name: str | None,
        user_message: str | None,
        animal_slug: str | None,
    ) -> int:
        async with self._connect() as db:
            cursor = await db.execute(
                "INSERT INTO contact_requests "
                "(telegram_id, username, full_name, user_message, animal_slug) "
                "VALUES (?, ?, ?, ?, ?)",
                (telegram_id, username, full_name, user_message, animal_slug),
            )
            await db.commit()
            return cursor.lastrowid or 0

    # ---- чтение (для отладки/мониторинга) -------------------------------

    async def count_quizzes(self) -> int:
        async with self._connect() as db:
            cur = await db.execute("SELECT COUNT(*) AS c FROM completed_quizzes")
            row = await cur.fetchone()
            return int(row["c"]) if row else 0

    async def avg_rating(self) -> float | None:
        async with self._connect() as db:
            cur = await db.execute("SELECT AVG(rating) AS r FROM feedback")
            row = await cur.fetchone()
            return float(row["r"]) if row and row["r"] is not None else None
