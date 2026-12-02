"""
Тестовий скрипт для діагностики бота
"""
import asyncio
from telegram import Bot
from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

async def test_bot():
    bot = Bot(token=BOT_TOKEN)

    print("🔍 Тестування бота...")
    print("=" * 50)

    # Перевірка 1: Чи токен правильний
    try:
        me = await bot.get_me()
        print(f"✅ Бот працює!")
        print(f"   Ім'я: @{me.username}")
        print(f"   ID: {me.id}")
        print(f"   Ім'я: {me.first_name}")
    except Exception as e:
        print(f"❌ Помилка з'єднання: {e}")
        return

    print("\n" + "=" * 50)
    print("📋 Отримання оновлень (останні 10)...")
    print("=" * 50)

    # Перевірка 2: Які оновлення отримує бот
    try:
        updates = await bot.get_updates(limit=10, allowed_updates=["message", "chat_member", "my_chat_member"])

        if not updates:
            print("⚠️  Оновлень немає!")
            print("   Це може означати:")
            print("   1. Бот не доданий до жодної групи")
            print("   2. Немає активності в групах")
            print("   3. Privacy mode ENABLED в @BotFather")
        else:
            print(f"✅ Знайдено {len(updates)} оновлень:\n")
            for i, update in enumerate(updates, 1):
                print(f"--- Оновлення {i} ---")
                print(f"Update ID: {update.update_id}")

                if update.message:
                    print(f"Тип: Повідомлення")
                    print(f"Від: {update.message.from_user.first_name}")
                    print(f"Текст: {update.message.text}")

                if update.chat_member:
                    print(f"Тип: Chat Member Update")
                    print(f"Користувач: {update.chat_member.new_chat_member.user.first_name}")
                    print(f"Старий статус: {update.chat_member.old_chat_member.status}")
                    print(f"Новий статус: {update.chat_member.new_chat_member.status}")
                    print(f"Чат: {update.chat_member.chat.title}")

                if update.my_chat_member:
                    print(f"Тип: My Chat Member Update (бот доданий/видалений)")
                    print(f"Чат: {update.my_chat_member.chat.title}")

                print()

    except Exception as e:
        print(f"❌ Помилка отримання оновлень: {e}")

    print("=" * 50)
    print("💡 Рекомендації:")
    print("=" * 50)
    print("1. Переконайтесь що Privacy Mode = DISABLED в @BotFather")
    print("2. Додайте бота до групи як АДМІНІСТРАТОРА")
    print("3. Дайте боту права: Delete messages, Ban users, Invite users")
    print("4. Спробуйте додати тестового користувача")

if __name__ == "__main__":
    asyncio.run(test_bot())
