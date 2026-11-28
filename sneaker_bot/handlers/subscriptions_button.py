"""Price watches: subscribe from the results screen, manage the list."""

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from sneaker_bot.menu.back_menu import back_menu
from sneaker_bot.services import subscriptions
from sneaker_bot.services.send_messages import record_and_send
from sneaker_bot.sub_checker import is_sub

router = Router()
logger = logging.getLogger(__name__)


def _list_keyboard(rows: list[dict]) -> InlineKeyboardMarkup:
    keyboard = []
    for row in rows:
        label = subscriptions.describe(row)
        if len(label) > 55:
            label = label[:54] + "…"
        keyboard.append(
            [
                InlineKeyboardButton(text=label, callback_data=f"subs:info:{row['id']}"),
                InlineKeyboardButton(
                    text="▶️" if not row["active"] else "⏸",
                    callback_data=f"subs:toggle:{row['id']}",
                ),
                InlineKeyboardButton(text="🗑", callback_data=f"subs:del:{row['id']}"),
            ]
        )
    keyboard.append([InlineKeyboardButton(text="🏠 В меню", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def _render_list(query: CallbackQuery, state: FSMContext) -> None:
    rows = subscriptions.list_for_user(query.from_user.id)
    if not rows:
        text = (
            "🔔 Подписок нет.\n"
            "Найдите модель и нажмите «Следить» под результатами."
        )
    else:
        active = sum(1 for row in rows if row["active"])
        text = (
            f"🔔 <b>Ваши подписки</b> ({active} из {subscriptions.MAX_PER_USER})\n"
            "Проверяю каждые 30 минут, пишу при падении цены "
            "и когда появляются новые объявления."
        )

    try:
        await query.message.edit_text(text, reply_markup=_list_keyboard(rows))
    except TelegramBadRequest as exc:
        logger.debug("could not edit the subscriptions message: %s", exc)


@router.callback_query(F.data == "sub:add")
@is_sub
async def add_subscription(query: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    results = data.get("results") or {}
    query_text = (results.get("query") or "").strip()
    if not query_text:
        await query.answer("Сначала запустите поиск", show_alert=True)
        return

    try:
        subscriptions.add(
            query.from_user.id,
            query_text,
            max_price=results.get("max_price"),
            condition=results.get("condition"),
            city=results.get("city"),
        )
    except ValueError as exc:
        await query.answer(str(exc), show_alert=True)
        return
    except Exception as exc:
        logger.exception("could not save the subscription: %s", exc)
        await query.answer("Не удалось сохранить подписку", show_alert=True)
        return

    parts = [f"🔔 Слежу за «{query_text}»"]
    if results.get("max_price"):
        parts.append(f"до {int(results['max_price'])} BYN")
    if results.get("condition") == "used":
        parts.append("только б/у")
    if results.get("city"):
        parts.append(results["city"])
    parts.append("Проверяю каждые 30 минут.")

    await query.answer("Подписка добавлена")
    await record_and_send(query, state, text=" · ".join(parts), reply_markup=back_menu)


@router.callback_query(F.data == "subs:list")
@is_sub
async def list_subscriptions(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    await _render_list(query, state)


@router.callback_query(F.data.startswith("subs:"))
@is_sub
async def manage_subscription(query: CallbackQuery, state: FSMContext) -> None:
    parts = (query.data or "").split(":")
    action = parts[1] if len(parts) > 1 else ""
    try:
        subscription_id = int(parts[2]) if len(parts) > 2 else 0
    except ValueError:
        await query.answer()
        return

    user_id = query.from_user.id

    if action == "del":
        removed = subscriptions.delete(subscription_id, user_id)
        await query.answer("Удалено" if removed else "Не найдено")
    elif action == "toggle":
        row = subscriptions.get(subscription_id)
        if not row or row["user_id"] != user_id:
            await query.answer("Не найдено", show_alert=True)
            return
        subscriptions.set_active(subscription_id, user_id, not row["active"])
        await query.answer("Включена" if not row["active"] else "На паузе")
    elif action == "info":
        await query.answer(
            "Проверяю каждые 30 минут. Тихие часы: 23:00-09:00.", show_alert=False
        )
        return
    else:
        await query.answer()
        return

    await _render_list(query, state)
