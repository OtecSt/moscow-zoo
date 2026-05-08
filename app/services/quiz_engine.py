"""Алгоритм подбора животного по ответам пользователя.

Подход — взвешенный профиль и косинусное сходство:

  1. Каждый ответ — вектор импульса по 10 чертам.
  2. Накапливаем сумму импульсов по выбранным ответам.
  3. Сравниваем итоговый вектор пользователя с профилем каждого животного
     по косинусному сходству (cos_sim = a·b / (|a|·|b|)).
  4. Возвращаем животное с максимальным сходством.

Преимущество над простой суммой баллов:
  — не зависит от масштаба (число вопросов / разные суммы весов);
  — учитывает «форму» ответа, а не только величину;
  — устойчив к добавлению новых вопросов без перебалансировки.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from app.data.animals import ANIMALS, TRAITS, Animal
from app.data.questions import Option


@dataclass(frozen=True)
class Match:
    """Результат сопоставления."""

    animal: Animal
    score: float                    # косинусное сходство, 0..1
    runners_up: tuple[Animal, ...]  # 2 ближайших альтернативы


def vector_from_answers(answers: Iterable[Option]) -> list[float]:
    """Сложить векторы импульсов всех выбранных вариантов."""
    acc = [0.0] * len(TRAITS)
    for opt in answers:
        for trait, value in opt.weights.items():
            try:
                idx = TRAITS.index(trait)
            except ValueError as exc:
                raise ValueError(
                    f"Option {opt.code!r} ссылается на неизвестную черту {trait!r}"
                ) from exc
            acc[idx] += float(value)
    return acc


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Косинусное сходство двух векторов одинаковой длины. Возвращает 0.0 при нулевом векторе."""
    if len(a) != len(b):
        raise ValueError("Векторы разной длины")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def match_animal(answers: Iterable[Option]) -> Match:
    """Подобрать наиболее подходящее животное под ответы пользователя.

    Если ни один ответ не дал импульсов (теоретически невозможно при текущих данных,
    но защищаемся от пустого ввода) — возвращаем животное по умолчанию (первое в каталоге).
    """
    user_vec = vector_from_answers(answers)
    if all(v == 0.0 for v in user_vec):
        return Match(animal=ANIMALS[0], score=0.0, runners_up=tuple(ANIMALS[1:3]))

    scored: list[tuple[float, Animal]] = []
    for animal in ANIMALS:
        s = cosine_similarity(user_vec, animal.trait_vector())
        scored.append((s, animal))
    scored.sort(key=lambda x: x[0], reverse=True)

    top_score, top = scored[0]
    runners = tuple(a for _, a in scored[1:3])
    return Match(animal=top, score=top_score, runners_up=runners)
