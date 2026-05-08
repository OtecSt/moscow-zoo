"""Тесты движка викторины.

Покрываем:
  — корректность профилей (нет «забытых» черт),
  — суммирование векторов из ответов,
  — косинусное сходство (граничные случаи),
  — детерминированность подбора и осмысленность результата
    (ярко выраженный профиль -> ожидаемое животное).
"""

from __future__ import annotations

import pytest

from app.data.animals import ANIMALS, TRAITS, by_slug
from app.data.questions import Option, get_question
from app.services.quiz_engine import (
    cosine_similarity,
    match_animal,
    vector_from_answers,
)


# ---------------------------------------------------------------------------
# Профили животных
# ---------------------------------------------------------------------------

def test_all_animals_cover_all_traits():
    """Каждое животное должно иметь значение по каждой черте — иначе вектор будет 'дырявым'."""
    for animal in ANIMALS:
        for trait in TRAITS:
            assert trait in animal.profile, f"У {animal.slug} не задана черта {trait}"
            v = animal.profile[trait]
            assert isinstance(v, int), f"У {animal.slug}.{trait} нечисловое значение"
            assert 0 <= v <= 5, f"У {animal.slug}.{trait}={v} вне диапазона 0..5"


def test_slugs_are_unique():
    slugs = [a.slug for a in ANIMALS]
    assert len(slugs) == len(set(slugs)), "Дубликаты slug в каталоге животных"


def test_no_pandas_in_catalog():
    """ТЗ: больших панд не должно быть."""
    for a in ANIMALS:
        assert "panda" not in a.slug.lower()
        assert "панда" not in a.name.lower()


# ---------------------------------------------------------------------------
# Векторная арифметика
# ---------------------------------------------------------------------------

def test_vector_from_answers_sums_correctly():
    opts = [
        Option("X", "stub", {"adventure": 2, "social": 1}),
        Option("Y", "stub", {"adventure": 1, "wisdom": 3}),
    ]
    vec = vector_from_answers(opts)
    assert vec[TRAITS.index("adventure")] == 3.0
    assert vec[TRAITS.index("social")] == 1.0
    assert vec[TRAITS.index("wisdom")] == 3.0
    # Остальные — нули
    others = [v for i, v in enumerate(vec) if TRAITS[i] not in {"adventure", "social", "wisdom"}]
    assert all(v == 0.0 for v in others)


def test_vector_from_answers_rejects_unknown_trait():
    bad = [Option("Z", "stub", {"nonexistent": 1})]
    with pytest.raises(ValueError):
        vector_from_answers(bad)


def test_cosine_similarity_basic():
    assert cosine_similarity([1, 0, 0], [1, 0, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0, 0], [0, 1, 0]) == pytest.approx(0.0)
    assert cosine_similarity([1, 1, 0], [1, 0, 0]) == pytest.approx(1 / 2 ** 0.5)


def test_cosine_similarity_zero_vector_returns_zero():
    assert cosine_similarity([0, 0, 0], [1, 2, 3]) == 0.0
    assert cosine_similarity([1, 2, 3], [0, 0, 0]) == 0.0


def test_cosine_similarity_length_mismatch_raises():
    with pytest.raises(ValueError):
        cosine_similarity([1, 2], [1, 2, 3])


# ---------------------------------------------------------------------------
# Сценарные тесты подбора
# ---------------------------------------------------------------------------

def _option(q_code: str, opt_code: str) -> Option:
    q = get_question(q_code)
    for o in q.options:
        if o.code == opt_code:
            return o
    raise AssertionError(f"Не найдено: {q_code}/{opt_code}")


def test_match_is_deterministic():
    """Один и тот же набор ответов всегда даёт одно и то же животное."""
    answers = [_option(q.code, q.options[0].code) for q in __import__("app.data.questions", fromlist=["QUESTIONS"]).QUESTIONS]
    a1 = match_animal(answers)
    a2 = match_animal(answers)
    assert a1.animal.slug == a2.animal.slug
    assert a1.score == pytest.approx(a2.score)


def test_match_solitary_powerful_profile_picks_predator():
    """Ответы, явно тянущие в power+solitude+caution, должны давать одного из крупных хищников/одиночек."""
    # Подбираем варианты, максимизирующие power, solitude, caution
    answers = [
        _option("q1", "A"),  # adventure+solitude
        _option("q2", "B"),  # power
        _option("q3", "C"),  # solitude+creativity
        _option("q4", "A"),  # power
        _option("q5", "A"),  # solitude+adventure
        _option("q6", "A"),  # power+social
        _option("q7", "A"),  # elegance
        _option("q8", "B"),  # solitude+calm
        _option("q9", "A"),  # power+caution
        _option("q10", "D"),  # power+caution
    ]
    res = match_animal(answers)
    # Ожидаем животное-одиночку с высоким power: тигр / снежный барс / белый медведь
    assert res.animal.slug in {"amur_tiger", "snow_leopard", "polar_bear"}, (
        f"Ожидался крупный хищник-одиночка, получен {res.animal.slug}"
    )


def test_match_social_calm_profile_picks_social_animal():
    """Социальный + спокойный профиль -> капибара / альпака / фламинго."""
    answers = [
        _option("q1", "B"),   # social+energy
        _option("q2", "C"),   # calm+wisdom
        _option("q3", "D"),   # elegance+calm
        _option("q4", "C"),   # creativity+social
        _option("q5", "D"),   # calm
        _option("q6", "D"),   # social+elegance
        _option("q7", "C"),   # calm
        _option("q8", "C"),   # social+calm
        _option("q9", "C"),   # social
        _option("q10", "B"),  # social+calm
    ]
    res = match_animal(answers)
    assert res.animal.slug in {"capybara", "alpaca", "flamingo"}, (
        f"Ожидалось социальное спокойное животное, получен {res.animal.slug}"
    )


def test_match_returns_two_runners_up():
    answers = [_option("q1", "A")]
    res = match_animal(answers)
    assert len(res.runners_up) == 2
    # Победитель не должен дублироваться в runners_up
    assert res.animal.slug not in {a.slug for a in res.runners_up}


def test_score_is_between_zero_and_one():
    answers = [_option("q1", "A"), _option("q2", "B")]
    res = match_animal(answers)
    assert 0.0 <= res.score <= 1.0


def test_by_slug_returns_correct_animal():
    a = by_slug("amur_tiger")
    assert a.name == "Амурский тигр"


def test_by_slug_unknown_raises():
    with pytest.raises(KeyError):
        by_slug("dragon")
