# Використовуємо офіційний Python runtime
FROM python:3.11-slim

# Встановлюємо робочу директорію
WORKDIR /app

# Копіюємо файли залежностей
COPY requirements.txt .

# Встановлюємо залежності
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо всі файли проєкту
COPY . .

# Бот не потребує root: запускаємо від звичайного користувача
RUN useradd --system --no-create-home bot
USER bot

# Команда запуску бота
CMD ["python", "bot.py"]
