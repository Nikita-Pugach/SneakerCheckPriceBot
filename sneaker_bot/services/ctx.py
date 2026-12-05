"""Typed access to the aiogram fields the library marks as optional.

A handler registered for a message or a callback always receives those fields,
but the shared types also cover updates where they are missing. These helpers
cast once, instead of repeating asserts in every handler.
"""

from typing import cast

from aiogram import Bot
from aiogram.types import CallbackQuery, Message, User


def callback_message(query: CallbackQuery) -> Message:
    """The message a button is attached to."""
    return cast(Message, query.message)


def message_user(message: Message) -> User:
    """The author of a private or group message."""
    return cast(User, message.from_user)


def bot_of(ctx: Message | CallbackQuery) -> Bot:
    """The bot instance behind an update."""
    return cast(Bot, ctx.bot)
