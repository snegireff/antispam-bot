"""Бот працює лише в групах з ALLOWED_CHAT_IDS і виходить з решти."""
import asyncio
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("BOT_TOKEN", "test")

import bot  # noqa: E402

OUR_CHAT = -1001111111111
OTHER_CHAT = -1002222222222


def make_context():
    return SimpleNamespace(bot=SimpleNamespace(leave_chat=AsyncMock()))


def my_chat_member_update(chat_id, status):
    chat = SimpleNamespace(id=chat_id, title="група")
    return SimpleNamespace(my_chat_member=SimpleNamespace(chat=chat, new_chat_member=SimpleNamespace(status=status)))


def message_update(chat_id):
    chat = SimpleNamespace(id=chat_id, title="група")
    message = SimpleNamespace(chat=chat, from_user=SimpleNamespace(id=42), text="привіт", delete=AsyncMock())
    return SimpleNamespace(message=message)


def setup(allowed):
    bot.ALLOWED_CHAT_IDS = allowed
    bot.left_chats.clear()
    bot.pending_verifications.clear()


def test_empty_list_allows_any_chat():
    setup([])
    assert bot.is_allowed_chat(OTHER_CHAT)


def test_list_allows_only_listed_chats():
    setup([OUR_CHAT])
    assert bot.is_allowed_chat(OUR_CHAT)
    assert not bot.is_allowed_chat(OTHER_CHAT)


def test_added_to_other_group_leaves_once():
    setup([OUR_CHAT])
    ctx = make_context()
    asyncio.run(bot.bot_added_handler(my_chat_member_update(OTHER_CHAT, "administrator"), ctx))
    asyncio.run(bot.bot_added_handler(my_chat_member_update(OTHER_CHAT, "member"), ctx))
    ctx.bot.leave_chat.assert_awaited_once_with(OTHER_CHAT)


def test_added_to_our_group_stays():
    setup([OUR_CHAT])
    ctx = make_context()
    asyncio.run(bot.bot_added_handler(my_chat_member_update(OUR_CHAT, "administrator"), ctx))
    ctx.bot.leave_chat.assert_not_awaited()


def test_removed_from_other_group_does_not_call_leave():
    setup([OUR_CHAT])
    ctx = make_context()
    asyncio.run(bot.bot_added_handler(my_chat_member_update(OTHER_CHAT, "left"), ctx))
    ctx.bot.leave_chat.assert_not_awaited()


def test_no_list_never_leaves():
    setup([])
    ctx = make_context()
    asyncio.run(bot.bot_added_handler(my_chat_member_update(OTHER_CHAT, "administrator"), ctx))
    ctx.bot.leave_chat.assert_not_awaited()


def test_message_in_other_group_leaves_and_ignores_message():
    setup([OUR_CHAT])
    ctx = make_context()
    update = message_update(OTHER_CHAT)
    asyncio.run(bot.message_handler(update, ctx))
    ctx.bot.leave_chat.assert_awaited_once_with(OTHER_CHAT)
    update.message.delete.assert_not_awaited()


def test_message_in_our_group_does_not_leave():
    setup([OUR_CHAT])
    ctx = make_context()
    asyncio.run(bot.message_handler(message_update(OUR_CHAT), ctx))
    ctx.bot.leave_chat.assert_not_awaited()
