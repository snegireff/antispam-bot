"""
Telegram Anti-Spam Bot з україноцентрічною CAPTCHA
"""
import html
import logging
import asyncio
import os
import re
import time
from datetime import datetime, timedelta
from threading import Thread
from telegram import Update, ChatPermissions
from telegram.ext import (
    Application,
    ChatMemberHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from telegram.error import TelegramError
from aiohttp import web

from config import (
    BOT_TOKEN,
    CAPTCHA_TIMEOUT,
    MAX_ATTEMPTS,
    WELCOME_MESSAGE,
    SUCCESS_MESSAGE,
    FAILURE_MESSAGE,
    TIMEOUT_MESSAGE,
    ALLOWED_CHAT_IDS,
)
from questions import get_random_question, check_answer

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)
# httpx на рівні INFO пише кожен URL запиту, а в ньому токен бота
logging.getLogger("httpx").setLevel(logging.WARNING)

# Зберігаємо інформацію про користувачів, які проходять верифікацію
# Структура: {user_id: {chat_id, question, attempts, message_id, timeout_task}}
pending_verifications = {}

# Чати не зі списку ALLOWED_CHAT_IDS, з яких бот уже вийшов за цей запуск
left_chats = set()


MAX_NAME_LENGTH = 32
# Посилання, @username і все, що Telegram сам перетворить на посилання (spam.site, t.me/x)
LINK_LIKE = re.compile(r"\S*(?:https?://|www\.|t\.me|@|\.[a-z]{2,})\S*", re.IGNORECASE)


def safe_name(name: str | None) -> str:
    """Ім'я для повідомлень бота: без посилань і не довше 32 символів.
    Спам-боти ставлять у ім'я посилання, а бот інакше рекламував би їх у групі."""
    cleaned = LINK_LIKE.sub("…", name or "").strip()
    if len(cleaned) > MAX_NAME_LENGTH:
        cleaned = cleaned[:MAX_NAME_LENGTH - 1] + "…"
    return cleaned or "Користувач"


def is_allowed_chat(chat_id: int) -> bool:
    """Порожній ALLOWED_CHAT_IDS = бот працює в будь-якій групі."""
    return not ALLOWED_CHAT_IDS or chat_id in ALLOWED_CHAT_IDS


async def leave_chat(context: ContextTypes.DEFAULT_TYPE, chat) -> None:
    """Виходимо з групи, якої немає в ALLOWED_CHAT_IDS (один раз на чат за запуск)."""
    if chat.id in left_chats:
        return
    left_chats.add(chat.id)
    try:
        await context.bot.leave_chat(chat.id)
        logger.info(f"Вийшов з чату не зі списку ALLOWED_CHAT_IDS: {chat.title} ({chat.id})")
    except TelegramError as e:
        logger.warning(f"Не вдалося вийти з чату {chat.id}: {e}")


async def bot_added_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Бота додали в групу: якщо її немає в ALLOWED_CHAT_IDS, одразу виходимо."""
    member_update = update.my_chat_member
    if not member_update:
        return
    if member_update.new_chat_member.status in ("member", "administrator") and not is_allowed_chat(member_update.chat.id):
        await leave_chat(context, member_update.chat)


async def save_join_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Зберігаємо message_id системного повідомлення "X joined the group"
    щоб видалити його пізніше при бані.
    """
    if not update.message or not update.message.new_chat_members:
        return

    for member in update.message.new_chat_members:
        if member.is_bot:
            continue
        # Зберігаємо message_id для кожного нового юзера
        if member.id in pending_verifications:
            pending_verifications[member.id]["join_message_id"] = update.message.message_id
            logger.info(f"Збережено join message_id={update.message.message_id} для user_id={member.id}")
        else:
            # chat_member може прийти пізніше — зберігаємо тимчасово
            context.bot_data.setdefault("pending_join_messages", {})[member.id] = update.message.message_id
            logger.info(f"Збережено pending join message_id={update.message.message_id} для user_id={member.id}")


async def _unban_later(context: ContextTypes.DEFAULT_TYPE):
    """
    Job-колбек: розбановує забаненого юзера через 5 хв,
    щоб реальна людина могла повернутись за посиланням.
    Виконується окремою job, тому не блокує жодну корутину.
    """
    data = context.job.data
    chat_id = data["chat_id"]
    user_id = data["user_id"]
    try:
        await context.bot.unban_chat_member(chat_id=chat_id, user_id=user_id, only_if_banned=True)
        logger.info(f"Розбановано user_id={user_id} (через 5 хв)")
    except TelegramError as e:
        logger.error(f"Помилка при розбані user_id={user_id}: {e}")


async def kick_user(context, chat_id, user_id, join_message_id=None):
    """
    Банить користувача (з revoke_messages), видаляє join message
    та ПЛАНУЄ розбан через 5 хв окремою job — не блокуючи корутину.
    Кожен крок ізольований: таймаут одного API-виклику не зриває бан.
    """
    logger.info(f"Банимо user_id={user_id} в chat_id={chat_id}")

    # Бан з ретраями — найважливіше, має відбутись попри тимчасові таймаути API
    banned = False
    for attempt in range(3):
        try:
            result = await context.bot.ban_chat_member(
                chat_id=chat_id,
                user_id=user_id,
                revoke_messages=True,
            )
            logger.info(f"banChatMember результат: {result}")
            banned = True
            break
        except TelegramError as e:
            logger.error(f"Спроба бану {attempt + 1}/3 не вдалась user_id={user_id}: {e}")
            await asyncio.sleep(1)
    if not banned:
        logger.error(f"БАН НЕ СПРАЦЮВАВ після 3 спроб! user_id={user_id}")

    # Видаляємо системне повідомлення "X joined the group" (ізольовано)
    if join_message_id:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=join_message_id)
            logger.info(f"Видалено join message_id={join_message_id}")
        except TelegramError:
            pass

    # Плануємо розбан окремою job замість інлайн sleep(300) — корутина вільна одразу
    if banned and getattr(context, "job_queue", None):
        context.job_queue.run_once(
            _unban_later,
            300,
            data={"chat_id": chat_id, "user_id": user_id},
            name=f"unban_{user_id}",
        )
    return banned


async def new_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробник нових учасників групи
    """
    # Отримуємо інформацію про оновлення
    chat_member_update = update.chat_member

    if not chat_member_update:
        return

    # Перевіряємо чи це новий учасник
    new_status = chat_member_update.new_chat_member.status
    old_status = chat_member_update.old_chat_member.status

    # Новий учасник приєднався
    if old_status in ["left", "kicked"] and new_status in ["member", "restricted"]:
        user = chat_member_update.new_chat_member.user
        chat = chat_member_update.chat

        # Пропускаємо ботів (опціонально)
        if user.is_bot:
            return

        # Якщо вказано конкретні чати - перевіряємо
        if not is_allowed_chat(chat.id):
            await leave_chat(context, chat)
            return

        logger.info(f"Новий користувач {user.first_name} (ID: {user.id}) приєднався до {chat.title}")

        # Обмежуємо права користувача до проходження верифікації
        try:
            await context.bot.restrict_chat_member(
                chat_id=chat.id,
                user_id=user.id,
                permissions=ChatPermissions(
                    can_send_messages=True,
                    can_send_audios=False,
                    can_send_documents=False,
                    can_send_photos=False,
                    can_send_videos=False,
                    can_send_video_notes=False,
                    can_send_voice_notes=False,
                    can_send_polls=False,
                    can_send_other_messages=False,
                    can_add_web_page_previews=False,
                    can_change_info=False,
                    can_invite_users=False,
                    can_pin_messages=False,
                )
            )
        except TelegramError as e:
            logger.error(f"Не вдалося обмежити права користувача: {e}")

        # Отримуємо випадкове питання
        question = get_random_question()

        # Створюємо mention користувача
        # Ім'я екрануємо: «<» в імені ламав HTML, CAPTCHA не надсилалась, і новачок лишався без перевірки
        user_mention = f"<a href='tg://user?id={user.id}'>{html.escape(safe_name(user.first_name))}</a>"

        # Відправляємо повідомлення з CAPTCHA
        welcome_text = WELCOME_MESSAGE.format(
            mention=user_mention,
            question=question["question"],
            timeout=CAPTCHA_TIMEOUT,
            attempts=MAX_ATTEMPTS
        )

        try:
            message = await context.bot.send_message(
                chat_id=chat.id,
                text=welcome_text,
                parse_mode='HTML',
                reply_to_message_id=None
            )

            # Підхоплюємо join message_id якщо він вже збережений
            join_msg_id = context.bot_data.get("pending_join_messages", {}).pop(user.id, None)

            # Зберігаємо інформацію про верифікацію
            pending_verifications[user.id] = {
                "chat_id": chat.id,
                "question": question,
                "attempts": MAX_ATTEMPTS,
                "message_id": message.message_id,
                "user_name": safe_name(user.first_name),
                "start_time": datetime.now(),
                "join_message_id": join_msg_id,
            }

            # Запускаємо таймер
            context.job_queue.run_once(
                verification_timeout,
                CAPTCHA_TIMEOUT,
                data={"user_id": user.id},
                name=f"timeout_{user.id}"
            )

        except TelegramError as e:
            # Без CAPTCHA новачок лишився б у групі з правом писати і без таймера.
            # Тому прибираємо його; через 5 хв kick_user розбанить, і людина зможе зайти знову.
            logger.error(f"Не вдалося відправити CAPTCHA user_id={user.id}, прибираємо з групи: {e}")
            try:
                await kick_user(context, chat.id, user.id)
            except Exception as kick_error:
                logger.error(f"Не вдалося прибрати user_id={user.id} після збою CAPTCHA: {kick_error}")


async def verification_timeout(context: ContextTypes.DEFAULT_TYPE):
    """
    Обробник таймауту верифікації
    """
    user_id = context.job.data["user_id"]

    # Pop одразу: навіть якщо щось нижче впаде, юзер не лишиться в pending
    verification = pending_verifications.pop(user_id, None)
    if verification is None:
        return

    chat_id = verification["chat_id"]
    user_name = verification["user_name"]
    message_id = verification["message_id"]

    # 1. Видаляємо CAPTCHA-промпт (ізольовано — збій не має скасувати бан)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except TelegramError as e:
        logger.error(f"Не вдалося видалити CAPTCHA user_id={user_id}: {e}")

    # 2. Банимо — найважливіший крок, виконується завжди
    try:
        await kick_user(context, chat_id, user_id, verification.get("join_message_id"))
    except Exception as e:
        logger.error(f"Помилка при бані по таймауту user_id={user_id}: {e}")

    # 3. Коротке повідомлення про таймаут (необов'язкове, ізольовано)
    try:
        timeout_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=TIMEOUT_MESSAGE.format(name=user_name)
        )
        await asyncio.sleep(5)
        await context.bot.delete_message(chat_id=chat_id, message_id=timeout_msg.message_id)
    except TelegramError as e:
        logger.error(f"Не вдалося показати/прибрати таймаут-повідомлення user_id={user_id}: {e}")


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробник ВСІХ повідомлень від користувачів на верифікації.
    Видаляє все окрім текстових відповідей на CAPTCHA.
    """
    if not update.message or not update.message.from_user:
        return

    user = update.message.from_user
    chat = update.message.chat

    # Група не зі списку: бота додали раніше, ніж з'явилось обмеження
    if not is_allowed_chat(chat.id):
        await leave_chat(context, chat)
        return

    # Перевіряємо чи користувач на верифікації
    if user.id not in pending_verifications:
        return

    verification = pending_verifications[user.id]

    # Перевіряємо чи це той самий чат
    if verification["chat_id"] != chat.id:
        return

    # Видаляємо повідомлення користувача (будь-яке)
    try:
        await update.message.delete()
    except TelegramError:
        pass

    # Якщо це не текст — просто видаляємо, не рахуємо як спробу
    if not update.message.text:
        return

    user_answer = update.message.text
    question = verification["question"]

    # Перевіряємо відповідь
    if check_answer(user_answer, question):
        # Правильна відповідь!
        await handle_correct_answer(context, user, verification)
    else:
        # Неправильна відповідь
        await handle_wrong_answer(context, user, verification)


async def handle_correct_answer(context: ContextTypes.DEFAULT_TYPE, user, verification):
    """
    Обробка правильної відповіді
    """
    chat_id = verification["chat_id"]
    message_id = verification["message_id"]

    try:
        # Видаляємо повідомлення з CAPTCHA
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)

        # Відправляємо привітання
        success_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=SUCCESS_MESSAGE.format(name=safe_name(user.first_name))
        )

        # Повертаємо права користувачу
        await context.bot.restrict_chat_member(
            chat_id=chat_id,
            user_id=user.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_audios=True,
                can_send_documents=True,
                can_send_photos=True,
                can_send_videos=True,
                can_send_video_notes=True,
                can_send_voice_notes=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_change_info=True,
                can_invite_users=True,
                can_pin_messages=True,
            )
        )

        # Видаляємо привітання через 10 секунд
        await asyncio.sleep(10)
        await context.bot.delete_message(chat_id=chat_id, message_id=success_msg.message_id)

        # Скасовуємо таймер
        current_jobs = context.job_queue.get_jobs_by_name(f"timeout_{user.id}")
        for job in current_jobs:
            job.schedule_removal()

    except TelegramError as e:
        logger.error(f"Помилка при успішній верифікації: {e}")

    # Видаляємо з pending
    pending_verifications.pop(user.id, None)


async def handle_wrong_answer(context: ContextTypes.DEFAULT_TYPE, user, verification):
    """
    Обробка неправильної відповіді
    """
    chat_id = verification["chat_id"]
    message_id = verification["message_id"]

    verification["attempts"] -= 1

    if verification["attempts"] > 0:
        # Ще є спроби
        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=f"❌ Неправильна відповідь! Залишилось спроб: {verification['attempts']}\n"
                     f"❌ Wrong answer! Attempts remaining: {verification['attempts']}\n\n"
                     f"{verification['question']['question']}"
            )
        except TelegramError as e:
            logger.error(f"Не вдалося оновити повідомлення: {e}")
    else:
        # Спроби закінчились
        try:
            # Видаляємо повідомлення з CAPTCHA
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)

            # Відправляємо повідомлення про невдачу
            failure_msg = await context.bot.send_message(
                chat_id=chat_id,
                text=FAILURE_MESSAGE.format(name=safe_name(user.first_name))
            )

            # Банимо та верифікуємо
            await kick_user(context, chat_id, user.id, verification.get("join_message_id"))

            # Видаляємо повідомлення про невдачу через 5 секунд
            await asyncio.sleep(5)
            await context.bot.delete_message(chat_id=chat_id, message_id=failure_msg.message_id)

            # Скасовуємо таймер
            current_jobs = context.job_queue.get_jobs_by_name(f"timeout_{user.id}")
            for job in current_jobs:
                job.schedule_removal()

        except TelegramError as e:
            logger.error(f"Помилка при кіку користувача: {e}")

        # Видаляємо з pending
        pending_verifications.pop(user.id, None)


async def health_check(request):
    """Health check endpoint для Cloud Run"""
    return web.Response(text="OK", status=200)


async def start_health_server():
    """Запуск HTTP сервера для health checks"""
    app = web.Application()
    app.router.add_get('/', health_check)
    app.router.add_get('/health', health_check)

    port = int(os.environ.get('PORT', 8080))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    logger.info(f"Health check сервер запущено на порту {port}")


async def main_async():
    """
    Асинхронна головна функція
    """
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не знайдено! Створіть файл .env та додайте токен.")
        return

    # Запускаємо health check сервер для Cloud Run
    await start_health_server()

    # Створюємо додаток
    application = Application.builder().token(BOT_TOKEN).build()

    # Додаємо обробники
    # 1. Зберігаємо message_id "X joined the group" для видалення при бані
    application.add_handler(MessageHandler(
        filters.StatusUpdate.NEW_CHAT_MEMBERS & filters.ChatType.GROUPS,
        save_join_message
    ))
    # 2. Обробка chat_member подій (новий юзер)
    application.add_handler(ChatMemberHandler(new_member_handler, ChatMemberHandler.CHAT_MEMBER))
    # 2a. Бота додали в чужу групу: виходимо, якщо задано ALLOWED_CHAT_IDS
    application.add_handler(ChatMemberHandler(bot_added_handler, ChatMemberHandler.MY_CHAT_MEMBER))
    # 3. Обробка ВСІХ повідомлень від непідтверджених юзерів (видаляє спам, перевіряє CAPTCHA)
    application.add_handler(MessageHandler(filters.ChatType.GROUPS & ~filters.StatusUpdate.ALL, message_handler))

    # Запускаємо бота
    logger.info("Бот запущено! 🇺🇦")

    # Використовуємо async version для сумісності з health server
    async with application:
        await application.initialize()
        await application.start()
        await application.updater.start_polling(allowed_updates=["chat_member", "my_chat_member", "message"])

        # Тримаємо бота живим
        try:
            while True:
                await asyncio.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            logger.info("Зупинка бота...")
        finally:
            await application.updater.stop()
            await application.stop()
            await application.shutdown()


def main():
    """
    Головна функція запуску бота
    """
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
