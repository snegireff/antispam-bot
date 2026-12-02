"""
Україноцентрічні питання для CAPTCHA верифікації
Ukrainian-centric questions for CAPTCHA verification
"""
import json
import os
import secrets

QUESTIONS = [
    {
        "question": "🇺🇦 Слава Україні!\n🇬🇧 Glory to Ukraine!",
        "answers": ["героям слава", "героям слава!", "слава героям", "слава героям!", "glory to the heroes", "glory to heroes", "heroyam slava"],
        "correct_display": "Героям слава! / Glory to the Heroes!"
    },
    {
        "question": "🇺🇦 Столиця України:\n🇬🇧 Capital of Ukraine:",
        "answers": ["київ", "київ!", "kyiv", "kyiv!"],
        "correct_display": "Київ / Kyiv"
    },
    {
        "question": "🇺🇦 Крим – це...\n🇬🇧 Crimea is...",
        "answers": ["україна", "україна!", "ukraine", "ukraine!"],
        "correct_display": "Україна / Ukraine"
    },
    {
        "question": "🇺🇦 Хто написав 'Заповіт'?\n🇬🇧 Who wrote 'Testament'?",
        "answers": [
            "тарас шевченко",
            "шевченко",
            "т.шевченко",
            "т. шевченко",
            "тарас григорович шевченко",
            "тг шевченко",
            "т.г. шевченко",
            "т. г. шевченко",
            "taras shevchenko",
            "shevchenko"
        ],
        "correct_display": "Тарас Шевченко / Taras Shevchenko"
    },
    {
        "question": "🇺🇦 Кобзар України:\n🇬🇧 The Kobzar of Ukraine:",
        "answers": [
            "тарас шевченко",
            "шевченко",
            "т.шевченко",
            "т. шевченко",
            "тарас григорович шевченко",
            "тг шевченко",
            "т.г. шевченко",
            "т. г. шевченко",
            "taras shevchenko",
            "shevchenko"
        ],
        "correct_display": "Тарас Шевченко / Taras Shevchenko"
    },
    {
        "question": "🇺🇦 Яка річка протікає через Київ?\n🇬🇧 Which river flows through Kyiv?",
        "answers": ["дніпро", "дніпро!", "dnipro", "dnipro!", "dnieper"],
        "correct_display": "Дніпро / Dnipro"
    },
    {
        "question": "🇺🇦 Найвища гора України:\n🇬🇧 The highest mountain of Ukraine:",
        "answers": ["говерла", "говерла!", "hoverla", "hoverla!", "гора говерла", "mount hoverla"],
        "correct_display": "Говерла / Hoverla"
    },
    {
        "question": "🇺🇦 Офіційна мова України:\n🇬🇧 Official language of Ukraine:",
        "answers": ["українська", "українська!", "ukrainian", "ukrainian!", "українська мова", "ukrainian language"],
        "correct_display": "Українська / Ukrainian"
    },
    {
        "question": "🇺🇦 Рік відновлення незалежності України:\n🇬🇧 Year of restoration of Ukraine's independence:",
        "answers": ["1991", "1991 рік", "рік 1991", "дев'яносто перший", "91", "year 1991"],
        "correct_display": "1991"
    },
    {
        "question": "🇺🇦 Коли розпочалось повномасштабне вторгнення росії в Україну?\n🇬🇧 When did the full-scale invasion of Ukraine by russia begin?",
        "answers": [
            "24 лютого 2022",
            "24 лютого",
            "24.02.2022",
            "24.02.22",
            "24/02/2022",
            "24 february 2022",
            "february 24 2022",
            "лютий 2022",
            "лютого 2022",
            "2022",
            "двадцять четверте лютого",
            "february 2022"
        ],
        "correct_display": "24 лютого 2022 / February 24, 2022"
    },
    {
        "question": "🇺🇦 путін?\n🇬🇧 putin?",
        "answers": ["хуйло", "хуйло!", "huilo", "huylo", "dickhead"],
        "correct_display": "хуйло! / huilo!"
    }
]


def load_questions(path: str | None = None) -> list:
    """
    Питання з JSON-файлу QUESTIONS_FILE, якщо він заданий, інакше вбудовані.
    У публічному репозиторії відповіді бачать усі, зокрема автори спам-ботів,
    тому для своєї групи краще тримати питання в окремому файлі поза репозиторієм.
    Формат: [{"question": "...", "answers": ["...", "..."], "correct_display": "..."}]
    """
    path = path if path is not None else os.getenv("QUESTIONS_FILE", "")
    if not path:
        return QUESTIONS
    with open(path, encoding="utf-8") as f:
        loaded = json.load(f)
    if not isinstance(loaded, list) or not loaded:
        raise ValueError(f"{path}: очікується непорожній список питань")
    questions = []
    for i, item in enumerate(loaded):
        if not isinstance(item, dict) or not item.get("question") or not item.get("answers"):
            raise ValueError(f"{path}: питання #{i} без question або answers")
        questions.append({
            "question": str(item["question"]),
            "answers": [str(a).lower().strip() for a in item["answers"]],
            "correct_display": str(item.get("correct_display", item["answers"][0])),
        })
    return questions


ACTIVE_QUESTIONS = load_questions()


def get_random_question():
    """Отримати випадкове питання / Get a random question"""
    return secrets.choice(ACTIVE_QUESTIONS)


def check_answer(user_answer: str, question: dict) -> bool:
    """
    Перевірити відповідь користувача / Check user's answer

    Args:
        user_answer: відповідь користувача / user's answer
        question: об'єкт питання з правильними відповідями / question object with correct answers

    Returns:
        True якщо відповідь правильна, False якщо ні / True if answer is correct, False otherwise
    """
    # Приводимо до нижнього регістру та прибираємо зайві пробіли
    # Convert to lowercase and remove extra spaces
    normalized_answer = user_answer.lower().strip()

    # Перевіряємо чи відповідь є в списку правильних відповідей
    # Check if answer is in the list of correct answers
    return normalized_answer in question["answers"]
