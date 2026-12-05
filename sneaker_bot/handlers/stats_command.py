"""Owner-only /stats: how many people opened the bot and what they searched."""

import logging
import os

from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from sneaker_bot.menu.back_menu import back_menu
from sneaker_bot.services import history
from sneaker_bot.services.ctx import message_user
from sneaker_bot.services.send_messages import record_and_send

router = Router()
logger = logging.getLogger(__name__)

DENIED = "Эта команда только для владельца бота."


def owner_id() -> str:
    return (os.getenv("ADMIN_ID") or "").strip()


def is_owner(user_id: int) -> bool:
    admin = owner_id()
    return bool(admin) and str(user_id) == admin


def build_stats_text(data: dict) -> str:
    users_total = data.get("users_total", 0)
    users_today = data.get("users_today", 0)
    users_week = data.get("users_week", 0)
    starts_total = data.get("starts_total", 0)
    searchers = data.get("users_with_searches", 0)
    searches_total = data.get("searches_total", 0)
    searches_today = data.get("searches_today", 0)
    top = data.get("top_queries") or []

    lines = [
        "<b>Статистика бота</b>",
        "",
        f"Открывали бота: <b>{users_total}</b>",
        f"  сегодня: {users_today}, за неделю: {users_week}",
        f"Запусков /start: {starts_total}",
        "",
        f"Искали цены: <b>{searchers}</b>",
        f"Поисков всего: {searches_total} (сегодня {searches_today})",
    ]

    if top:
        lines.append("")
        lines.append("<b>Частые запросы</b>")
        for query, count in top:
            lines.append(f"  {count}x {query}")

    return "\n".join(lines)


@router.message(Command("stats"))
async def stats_command(message: Message, state: FSMContext) -> None:
    if not is_owner(message_user(message).id):
        await message.answer(DENIED)
        return

    try:
        data = history.stats()
    except Exception as exc:
        logger.exception("stats failed: %s", exc)
        await message.answer("Не удалось собрать статистику.")
        return

    await record_and_send(message, state, text=build_stats_text(data), reply_markup=back_menu)
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
