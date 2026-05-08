"""Вопросы викторины «Какое у вас тотемное животное?».

Каждый ответ — вектор-импульс по чертам из animals.TRAITS. Веса 1..3.
Алгоритм: суммируем выбранные вектора пользователя и сравниваем по
косинусному сходству с профилями животных (см. services/quiz_engine.py).

Чтобы добавить вопрос — просто добавь новый Question в список QUESTIONS.
Чтобы поменять баланс — поправь веса в `weights`.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    """Один вариант ответа."""

    code: str           # короткий код (A, B, C, D) — используется в callback_data
    text: str
    weights: dict[str, int]  # черта -> сила сигнала (обычно 1..3)


@dataclass(frozen=True)
class Question:
    """Один вопрос викторины."""

    code: str           # стабильный идентификатор (q1, q2, …) — попадает в callback_data
    text: str
    options: tuple[Option, ...]


QUESTIONS: tuple[Question, ...] = (
    Question(
        code="q1",
        text="Идеальные выходные — это…",
        options=(
            Option("A", "Уехать в одиночку с палаткой и не писать никому два дня",
                   {"adventure": 3, "solitude": 2}),
            Option("B", "Шумная компания, барбекю, музыка до утра",
                   {"social": 3, "energy": 2}),
            Option("C", "Кофе, плед, книга у окна — никуда не торопиться",
                   {"calm": 3, "wisdom": 1, "solitude": 1}),
            Option("D", "Внезапная выставка/концерт, эмоции, новые места",
                   {"creativity": 2, "energy": 2, "elegance": 1}),
        ),
    ),
    Question(
        code="q2",
        text="Что вы скорее закажете в незнакомом месте?",
        options=(
            Option("A", "Что-то с эстетичной подачей и акцентом на детали",
                   {"elegance": 2, "creativity": 1}),
            Option("B", "Большую сытную порцию, всё «по-крупному»",
                   {"power": 3}),
            Option("C", "Сезонные овощи, лёгкое, без перегруза",
                   {"calm": 2, "wisdom": 1}),
            Option("D", "Что-то экзотическое, чего ещё не пробовали",
                   {"adventure": 2, "creativity": 2}),
        ),
    ),
    Question(
        code="q3",
        text="Любимое время суток?",
        options=(
            Option("A", "Раннее утро — тишина, всё впереди",
                   {"calm": 2, "wisdom": 1}),
            Option("B", "Полдень — движуха, дела, пик активности",
                   {"energy": 3, "social": 1}),
            Option("C", "Ночь — фонари, своя волна, минимум людей",
                   {"solitude": 2, "creativity": 2}),
            Option("D", "Закат — момент перехода и красоты",
                   {"elegance": 2, "calm": 1}),
        ),
    ),
    Question(
        code="q4",
        text="Как вы чаще всего реагируете на конфликт?",
        options=(
            Option("A", "Прямо и по делу — без долгих разговоров",
                   {"power": 3, "energy": 1}),
            Option("B", "Аккуратно, не лезу первым, держу дистанцию",
                   {"caution": 3, "calm": 1}),
            Option("C", "Свожу к шутке и разряжаю обстановку",
                   {"creativity": 2, "social": 1}),
            Option("D", "Ухожу подумать и возвращаюсь с решением",
                   {"wisdom": 2, "solitude": 1}),
        ),
    ),
    Question(
        code="q5",
        text="Где бы вы хотели жить, если выбирать только по ощущению?",
        options=(
            Option("A", "Тайга, горный лес, минимум людей",
                   {"solitude": 3, "adventure": 1}),
            Option("B", "Степь и открытые пространства — ветер, движение, свобода",
                   {"adventure": 2, "energy": 2}),
            Option("C", "Город — кофейни, события, плотность жизни",
                   {"social": 3, "energy": 1}),
            Option("D", "У большой воды — озеро, побережье, тишина волн",
                   {"calm": 3}),
        ),
    ),
    Question(
        code="q6",
        text="Ваш стиль работы в команде ближе всего к…",
        options=(
            Option("A", "Лидер: тяну за собой, принимаю решения",
                   {"power": 3, "social": 1}),
            Option("B", "Тихий эксперт: делаю глубоко, в тишине",
                   {"wisdom": 3, "solitude": 1}),
            Option("C", "Автор идей: придумываю, перебираю варианты",
                   {"creativity": 3}),
            Option("D", "Соединитель: договариваюсь, удерживаю отношения",
                   {"social": 2, "elegance": 1}),
        ),
    ),
    Question(
        code="q7",
        text="Как бы вы описали свой стиль одежды?",
        options=(
            Option("A", "Лаконично, выверено, с акцентом на качество",
                   {"elegance": 3}),
            Option("B", "Ярко, экспрессивно — выделяюсь и не стесняюсь",
                   {"creativity": 2, "energy": 1}),
            Option("C", "Удобно, без понтов, лишь бы не отвлекало",
                   {"calm": 2}),
            Option("D", "Спортивно — всегда готов к движению",
                   {"energy": 2, "adventure": 1}),
        ),
    ),
    Question(
        code="q8",
        text="Что лучше всего возвращает вам ресурс?",
        options=(
            Option("A", "Спорт, физическая нагрузка, движение",
                   {"energy": 2, "power": 1}),
            Option("B", "Уединение, тишина, никаких уведомлений",
                   {"solitude": 3, "calm": 1}),
            Option("C", "Близкий человек или своя компания",
                   {"social": 2, "calm": 1}),
            Option("D", "Анализ ситуации — разложить и понять",
                   {"wisdom": 3}),
        ),
    ),
    Question(
        code="q9",
        text="Чего из этого вы боитесь больше всего?",
        options=(
            Option("A", "Потерять контроль над важной ситуацией",
                   {"power": 2, "caution": 2}),
            Option("B", "Лишиться своего пространства и тишины",
                   {"solitude": 2, "calm": 1}),
            Option("C", "Остаться без своих людей",
                   {"social": 3}),
            Option("D", "Стать обыкновенным, «как все»",
                   {"creativity": 2, "adventure": 1}),
        ),
    ),
    Question(
        code="q10",
        text="Что для вас важнее всего в жизни одной фразой?",
        options=(
            Option("A", "Свобода и движение",
                   {"adventure": 3}),
            Option("B", "Своя среда и своя стая",
                   {"social": 2, "calm": 1}),
            Option("C", "Глубина и понимание мира",
                   {"wisdom": 3}),
            Option("D", "Внутренняя сила и способность защитить",
                   {"power": 3, "caution": 1}),
        ),
    ),
)


def get_question(code: str) -> Question:
    """Найти вопрос по его коду."""
    for q in QUESTIONS:
        if q.code == code:
            return q
    raise KeyError(f"Unknown question code: {code}")


def total_questions() -> int:
    return len(QUESTIONS)
