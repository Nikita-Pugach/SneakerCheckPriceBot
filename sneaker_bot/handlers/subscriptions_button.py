"""Price watches: subscribe from the results screen, manage the list."""

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from sneaker_bot.menu.back_menu import back_menu
from sneaker_bot.services import subscriptions
from sneaker_bot.services.ctx import bot_of, callback_message
from sneaker_bot.services.offers import Offer, value_of
from sneaker_bot.services.price_format import parse_price
from sneaker_bot.services.send_messages import record_and_send, send_prompt
from sneaker_bot.services.utils import delete_last_prompt_on_reply, replace_prompt
from sneaker_bot.sub_checker import is_sub

router = Router()
logger = logging.getLogger(__name__)


class SubSG(StatesGroup):
    waiting_for_target = State()


def _user_id(ctx) -> int:
    return ctx.from_user.id


def _bot(ctx):
    return ctx.bot


def _chat_id(ctx) -> int:
    if isinstance(ctx, CallbackQuery):
        return callback_message(ctx).chat.id
    return ctx.chat.id


async def _ack(ctx, text: str | None = None, alert: bool = False) -> None:
    if not isinstance(ctx, CallbackQuery):
        if text:
            await ctx.answer(text)
        return
    try:
        if text:
            await ctx.answer(text, show_alert=alert)
        else:
            await ctx.answer()
    except TelegramBadRequest:
        pass


def _target_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Любая цена", callback_data="subt:any"),
                InlineKeyboardButton(text="−10% от текущей", callback_data="subt:minus10"),
            ],
            [InlineKeyboardButton(text="Отмена", callback_data="subt:cancel")],
        ]
    )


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
            "Проверяю каждые 3 часа, пишу при падении цены, достижении "
            "цели и когда появляются новые объявления."
        )

    try:
        await callback_message(query).edit_text(text, reply_markup=_list_keyboard(rows))
    except TelegramBadRequest as exc:
        logger.debug("could not edit the subscriptions message: %s", exc)


def _cheapest(offers: list[dict]) -> float | None:
    values = []
    for item in offers:
        offer = Offer.from_dict(item)
        value = value_of(offer)
        if value is not None:
            values.append(value)
    return min(values) if values else None


async def _create(
    ctx,
    state: FSMContext,
    target: float | None,
) -> None:
    data = await state.get_data()
    results = data.get("results") or {}
    query_text = (results.get("query") or "").strip()
    if not query_text:
        await _ack(ctx, "Сначала запустите поиск", alert=True)
        return

    user_id = _user_id(ctx)
    try:
        subscriptions.add(
            user_id,
            query_text,
            max_price=results.get("max_price"),
            condition=results.get("condition"),
            city=results.get("city"),
            target_price=target,
        )
    except ValueError as exc:
        await _ack(ctx, str(exc), alert=True)
        return
    except Exception as exc:
        logger.exception("could not save the subscription: %s", exc)
        await _ack(ctx, "Не удалось сохранить подписку", alert=True)
        return

    parts = [f"🔔 Слежу за «{query_text}»"]
    if target:
        parts.append(f"сообщу, когда будет дешевле {int(target)} BYN")
    elif results.get("max_price"):
        parts.append(f"до {int(results['max_price'])} BYN")
    if results.get("condition") == "used":
        parts.append("только б/у")
    if results.get("city"):
        parts.append(results["city"])
    parts.append("Проверяю каждые 3 часа.")

    await state.update_data(results=results, pending_target=None)
    if isinstance(ctx, CallbackQuery):
        await ctx.answer("Подписка добавлена")
    await record_and_send(ctx, state, text=" · ".join(parts), reply_markup=back_menu)
    await delete_last_prompt_on_reply(state, _bot(ctx), _chat_id(ctx))


@router.callback_query(F.data == "sub:add")
@is_sub
async def add_subscription(query: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    results = data.get("results") or {}
    if not (results.get("query") or "").strip():
        await query.answer("Сначала запустите поиск", show_alert=True)
        return

    await query.answer()
    await state.set_state(SubSG.waiting_for_target)
    await send_prompt(
        query,
        state,
        text=(
            "До какой цены следить?\n"
            "Напишите число в BYN или нажмите «Любая цена»."
        ),
        reply_markup=_target_keyboard(),
    )


@router.callback_query(F.data == "subt:any")
@is_sub
async def target_any(query: CallbackQuery, state: FSMContext) -> None:
    await _create(query, state, None)


@router.callback_query(F.data == "subt:minus10")
@is_sub
async def target_minus10(query: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    cheapest = _cheapest((data.get("results") or {}).get("offers") or [])
    if cheapest is None:
        await query.answer("Нет цен, чтобы посчитать −10%", show_alert=True)
        return
    await _create(query, state, round(cheapest * 0.9, 2))


@router.callback_query(F.data == "subt:cancel")
@is_sub
async def target_cancel(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer("Отменено")
    await state.set_state(None)
    await record_and_send(query, state, text="Хорошо, не слежу.", reply_markup=back_menu)
    await delete_last_prompt_on_reply(state, bot_of(query), callback_message(query).chat.id)


@router.message(SubSG.waiting_for_target)
@is_sub
async def target_text(message: Message, state: FSMContext) -> None:
    value = parse_price(message.text or "")
    try:
        await message.delete()
    except TelegramBadRequest:
        pass

    if value is None:
        await replace_prompt(
            message,
            state,
            text="Не понял цену. Напишите число, например 300.",
            reply_markup=_target_keyboard(),
        )
        return

    await _create(message, state, value)
    await state.set_state(None)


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
            "Проверяю каждые 3 часа. Тихие часы: 23:00-09:00.", show_alert=False
        )
        return
    else:
        await query.answer()
        return

    await _render_list(query, state)
