"""
Детальна діагностика бота
"""
import asyncio
from telegram import Bot
from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

async def debug_bot():
    bot = Bot(token=BOT_TOKEN)

    print("🔍 ДЕТАЛЬНА ДІАГНОСТИКА БОТА")
    print("=" * 60)

    # Інформація про бота
    try:
        me = await bot.get_me()
        print(f"✅ Бот: @{me.username} (ID: {me.id})")
    except Exception as e:
        print(f"❌ Помилка: {e}")
        return

    print("\n" + "=" * 60)
    print("📡 Перевірка webhook...")
    print("=" * 60)

    # Перевірка webhook
    try:
        webhook_info = await bot.get_webhook_info()
        if webhook_info.url:
            print(f"⚠️  ЗНАЙДЕНО WEBHOOK: {webhook_info.url}")
            print(f"   Це може заважати polling режиму!")
            print(f"\n💡 Видаляю webhook...")
            await bot.delete_webhook(drop_pending_updates=True)
            print(f"✅ Webhook видалено!")
        else:
            print("✅ Webhook не встановлено (polling режим)")
    except Exception as e:
        print(f"❌ Помилка webhook: {e}")

    print("\n" + "=" * 60)
    print("📋 Останні 20 оновлень (всі типи)...")
    print("=" * 60)

    # Отримання всіх типів оновлень
    try:
        # Спочатку очищаємо queue
        await bot.delete_webhook(drop_pending_updates=False)

        updates = await bot.get_updates(
            limit=20,
            timeout=10,
            allowed_updates=["message", "chat_member", "my_chat_member", "channel_post", "edited_message"]
        )

        if not updates:
            print("⚠️  НЕМАЄ ОНОВЛЕНЬ!")
            print("\n🔍 Можливі причини:")
            print("   1. Privacy Mode все ще ENABLED")
            print("   2. Бот не адмін в групі")
            print("   3. Ніхто не приєднувався після вимкнення Privacy Mode")
            print("\n💡 СПРОБУЙТЕ:")
            print("   - Ще раз перевірте Privacy Mode в @BotFather")
            print("   - Додайте НОВУ людину до групи ПРЯМО ЗАРАЗ")
            print("   - Або вийдіть і зайдіть в групу")
        else:
            print(f"✅ Знайдено {len(updates)} оновлень!\n")

            for i, update in enumerate(updates[-10:], 1):  # Показуємо останні 10
                print(f"\n{'─' * 60}")
                print(f"📨 Оновлення #{i} (ID: {update.update_id})")
                print(f"{'─' * 60}")

                if update.message:
                    msg = update.message
                    print(f"📝 ТИП: Звичайне повідомлення")
                    print(f"   Від: {msg.from_user.first_name} (@{msg.from_user.username})")
                    print(f"   Чат: {msg.chat.title if msg.chat.title else 'Приватний'}")
                    print(f"   Текст: {msg.text[:100] if msg.text else '[Медіа]'}")

                elif update.chat_member:
                    cm = update.chat_member
                    print(f"👥 ТИП: Chat Member Update (ПОТРІБНИЙ!)")
                    print(f"   Користувач: {cm.new_chat_member.user.first_name}")
                    print(f"   Чат: {cm.chat.title}")
                    print(f"   Старий статус: {cm.old_chat_member.status}")
                    print(f"   Новий статус: {cm.new_chat_member.status}")
                    print(f"   ✅ ЦЕ ТЕ ЩО ПОТРІБНО ДЛЯ РОБОТИ БОТА!")

                elif update.my_chat_member:
                    mcm = update.my_chat_member
                    print(f"🤖 ТИП: My Chat Member (бот доданий/видалений)")
                    print(f"   Чат: {mcm.chat.title}")
                    print(f"   Старий статус: {mcm.old_chat_member.status}")
                    print(f"   Новий статус: {mcm.new_chat_member.status}")

                else:
                    print(f"❓ ТИП: Інший тип оновлення")

    except Exception as e:
        print(f"❌ Помилка: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("🎯 ВИСНОВОК")
    print("=" * 60)
    print("Якщо вище НЕ БАЧИТЕ 'Chat Member Update' -")
    print("це означає що бот НЕ ОТРИМУЄ події про нових учасників!")
    print("\n✅ ЩО РОБИТИ:")
    print("1. @BotFather → /mybots → @baantispambot")
    print("2. Bot Settings → Group Privacy → має бути DISABLED")
    print("3. Додати НОВУ людину в групу (не ту що була годину тому)")
    print("4. Запустити цей скрипт знову: python3 debug_bot.py")

if __name__ == "__main__":
    asyncio.run(debug_bot())
