"""
Конфігурація бота / Bot Configuration
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token (отримайте від @BotFather)
BOT_TOKEN = os.getenv("BOT_TOKEN")

# ID групи/чату, який треба захищати (опціонально, можна вказати кілька)
ALLOWED_CHAT_IDS = os.getenv("ALLOWED_CHAT_IDS", "").split(",")
ALLOWED_CHAT_IDS = [int(chat_id.strip()) for chat_id in ALLOWED_CHAT_IDS if chat_id.strip()]

# Час на відповідь (в секундах)
CAPTCHA_TIMEOUT = int(os.getenv("CAPTCHA_TIMEOUT", "120"))  # 2 хвилини за замовчуванням

# Кількість спроб
MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "3"))

# Повідомлення привітання / Welcome message
WELCOME_MESSAGE = """
{mention}, вітаємо в нашій групі! 🇺🇦
{mention}, welcome to our group! 🇺🇦

Для підтвердження, що ви не бот, будь ласка, дайте відповідь на питання:
To verify you're not a bot, please answer the question:

{question}

У вас є {timeout} секунд та {attempts} спроб(и).
You have {timeout} seconds and {attempts} attempt(s).
"""

# Повідомлення про успіх / Success message
SUCCESS_MESSAGE = """
✅ Вітаємо, {name}! Ви успішно пройшли верифікацію.
✅ Congratulations, {name}! You have successfully passed verification.

Ласкаво просимо до нашої спільноти! 🇺🇦
Welcome to our community! 🇺🇦
"""

# Повідомлення про невдачу / Failure message
FAILURE_MESSAGE = """
❌ На жаль, відповідь неправильна. {name} був видалений з групи.
❌ Unfortunately, the answer is incorrect. {name} has been removed from the group.
"""

# Повідомлення про таймаут / Timeout message
TIMEOUT_MESSAGE = """
⏱ Час вичерпано! {name} не пройшов верифікацію та був видалений з групи.
⏱ Time is up! {name} did not pass verification and has been removed from the group.
"""
