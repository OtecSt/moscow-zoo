"""Тесты SQLite-хранилища."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services.storage import Storage


@pytest.fixture
async def storage(tmp_path: Path) -> Storage:
    s = Storage(tmp_path / "test.sqlite3")
    await s.init()
    return s


async def test_init_creates_db(storage: Storage):
    assert storage.path.exists(), "Файл БД должен быть создан после init"
    # Повторный init не должен ломаться
    await storage.init()


async def test_save_quiz_completion_increments_counter(storage: Storage):
    assert await storage.count_quizzes() == 0
    await storage.save_quiz_completion(
        telegram_id=1, username="alex", animal_slug="amur_tiger", score=0.83,
    )
    await storage.save_quiz_completion(
        telegram_id=2, username=None, animal_slug="capybara", score=0.71,
    )
    assert await storage.count_quizzes() == 2


async def test_save_feedback_and_avg(storage: Storage):
    assert await storage.avg_rating() is None
    await storage.save_feedback(telegram_id=1, username="alex", rating=5, comment="ок")
    await storage.save_feedback(telegram_id=2, username=None, rating=3, comment=None)
    avg = await storage.avg_rating()
    assert avg == pytest.approx(4.0)


async def test_save_contact_request_returns_id(storage: Storage):
    rid = await storage.save_contact_request(
        telegram_id=10,
        username="user",
        full_name="User Userov",
        user_message="Хочу взять под опеку капибару",
        animal_slug="capybara",
    )
    assert isinstance(rid, int) and rid > 0
