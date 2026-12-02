"""Імена в повідомленнях бота, збій CAPTCHA і питання з файлу."""
import asyncio
import json
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("BOT_TOKEN", "test")

import bot  # noqa: E402
import questions  # noqa: E402
from telegram.error import TelegramError  # noqa: E402

CHAT = -1001111111111


@pytest.mark.parametrize("name, expected", [
    ("Оля", "Оля"),
    ("Anna <3", "Anna <3"),
    ("Заробіток t.me/scam_channel", "Заробіток …"),
    ("Пиши @spam_bot", "Пиши …"),
    ("https://scam.example/x", "…"),
    ("casino.com бонус", "… бонус"),
    ("", "Користувач"),
    (None, "Користувач"),
    ("а" * 50, "а" * 31 + "…"),
])
def test_safe_name(name, expected):
    assert bot.safe_name(name) == expected


def join_update(first_name):
    user = SimpleNamespace(id=7, first_name=first_name, is_bot=False)
    chat = SimpleNamespace(id=CHAT, title="група")
    return SimpleNamespace(chat_member=SimpleNamespace(
        chat=chat,
        old_chat_member=SimpleNamespace(status="left"),
        new_chat_member=SimpleNamespace(status="member", user=user),
    ))


def join_context(send_message):
    return SimpleNamespace(
        bot=SimpleNamespace(
            restrict_chat_member=AsyncMock(),
            send_message=send_message,
            ban_chat_member=AsyncMock(return_value=True),
            delete_message=AsyncMock(),
            leave_chat=AsyncMock(),
        ),
        bot_data={},
        job_queue=MagicMock(),
    )


def setup():
    bot.ALLOWED_CHAT_IDS = [CHAT]
    bot.left_chats.clear()
    bot.pending_verifications.clear()


def test_html_in_name_is_escaped_in_captcha():
    setup()
    send = AsyncMock(return_value=SimpleNamespace(message_id=1))
    ctx = join_context(send)
    asyncio.run(bot.new_member_handler(join_update("<b>Anna</b> & co"), ctx))
    text = send.await_args.kwargs["text"]
    assert "&lt;b&gt;Anna&lt;/b&gt; &amp; co" in text
    assert "<b>" not in text
    assert 7 in bot.pending_verifications


def test_captcha_send_failure_removes_newcomer():
    setup()
    send = AsyncMock(side_effect=TelegramError("Can't parse entities"))
    ctx = join_context(send)
    asyncio.run(bot.new_member_handler(join_update("Anna"), ctx))
    ctx.bot.ban_chat_member.assert_awaited_once_with(chat_id=CHAT, user_id=7, revoke_messages=True)
    assert ctx.job_queue.run_once.call_args.kwargs["name"] == "unban_7"
    assert 7 not in bot.pending_verifications


def test_questions_file_overrides_builtin(tmp_path):
    path = tmp_path / "q.json"
    path.write_text(json.dumps([{"question": "Сало чи борщ?", "answers": [" Борщ "]}]), encoding="utf-8")
    loaded = questions.load_questions(str(path))
    assert loaded == [{"question": "Сало чи борщ?", "answers": ["борщ"], "correct_display": " Борщ "}]
    assert questions.check_answer("БОРЩ", loaded[0])


def test_questions_file_rejects_bad_format(tmp_path):
    path = tmp_path / "q.json"
    path.write_text(json.dumps([{"question": "без відповідей"}]), encoding="utf-8")
    with pytest.raises(ValueError):
        questions.load_questions(str(path))


def test_no_questions_file_uses_builtin():
    assert questions.load_questions("") is questions.QUESTIONS
