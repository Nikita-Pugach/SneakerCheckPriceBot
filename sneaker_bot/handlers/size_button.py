"""The size tab: foot length to EU sizes across brands, remembered per user."""

import logging
import re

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
from sneaker_bot.services import size_memo
from sneaker_bot.services.ctx import callback_message, message_user
from sneaker_bot.services.send_messages import record_and_send, send_prompt
from sneaker_bot.services.size_chart import table_for
from sneaker_bot.services.utils import delete_last_prompt_on_reply, replace_prompt
from sneaker_bot.setting import bot

router = Router()
logger = logging.getLogger(__name__)

MIN_CM = 21.0
MAX_CM = 33.0
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")

INTRO = (
    "📏 <b>Узнать размер</b>\n\n"
    "Измерьте стопу: встаньте на лист бумаги, отметьте пятку и самый "
    "длинный палец, измерьте расстояние. Лучше вечером и в носках.\n\n"
    "Если есть пара, которая сидит идеально, подойдёт цифра CM с её ярлыка.\n\n"
    "Сначала выберите, для кого считаем."
)

ASK_FOOT = (
    "Напишите длину стопы в сантиметрах.\n"
    "Например: 27 или 27,5."
)

BAD_FOOT = (
    "Не понял длину. Напишите число от 21 до 33, например 27 или 27,5."
)

DISCLAIMER = (
    "Это ориентир по таблицам брендов; Jordan считается по сетке Nike. "
    "У разных моделей посадка отличается, унисекс-модели считайте по "
    "мужской таблице. «—» значит, что бренд не публикует такой размер."
)


class SizeSG(StatesGroup):
    waiting_for_foot = State()


def parse_foot(text: str) -> tuple[float, float] | None:
    """(entered, rounded to the nearest half centimetre), or None."""
    match = _NUMBER.search(text or "")
    if not match:
        return None
    try:
        value = float(match.group(0).replace(",", "."))
    except ValueError:
        return None
    if not MIN_CM <= value <= MAX_CM:
        return None
    return value, int(value * 2 + 0.5) / 2


def parse_foot_cm(text: str) -> float | None:
    """The rounded value, for callers that do not need the original."""
    parsed = parse_foot(text)
    return parsed[1] if parsed else None


def _gender_label(gender: str) -> str:
    return "мужской" if gender == "men" else "женский"


def _format_cm(foot_cm: float) -> str:
    return f"{foot_cm:g}".replace(".", ",")


def render_sizes(
    foot_cm: float,
    gender: str,
    entered_cm: float | None = None,
) -> str:
    rows = [
        f"{brand:<13}{size or '—':>5}" for brand, size in table_for(gender, foot_cm)
    ]
    note = ""
    if entered_cm is not None and abs(entered_cm - foot_cm) > 0.001:
        note = (
            f"\n<i>Ввели {_format_cm(entered_cm)} см, "
            f"округлил до {_format_cm(foot_cm)} см.</i>"
        )
    return (
        "📏 <b>Твой размер</b>\n\n"
        f"Стопа: <b>{_format_cm(foot_cm)} см</b> · {_gender_label(gender)}"
        f"{note}\n\n"
        f"<pre>{chr(10).join(rows)}</pre>\n\n"
        f"{DISCLAIMER}"
    )


def _gender_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👨 Мужской", callback_data="size:gender:men"),
                InlineKeyboardButton(text="👩 Женский", callback_data="size:gender:women"),
            ],
            [InlineKeyboardButton(text="🏠 В меню", callback_data="back_main")],
        ]
    )


def _table_keyboard(has_memo: bool) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="🔁 Другая длина", callback_data="size:again"),
            InlineKeyboardButton(text="🚻 Пол", callback_data="size:gender"),
        ],
    ]
    if has_memo:
        rows.append(
            [InlineKeyboardButton(text="🗑 Удалить памятку", callback_data="size:delete")]
        )
    rows.append([InlineKeyboardButton(text="🏠 В меню", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _drop_old(query: CallbackQuery) -> None:
    try:
        await callback_message(query).delete()
    except TelegramBadRequest:
        pass


async def _ask_foot(query: CallbackQuery, state: FSMContext, gender: str) -> None:
    await state.update_data(size_gender=gender)
    await state.set_state(SizeSG.waiting_for_foot)
    await replace_prompt(query, state, text=ASK_FOOT, reply_markup=back_menu)


async def _show_memo(query: CallbackQuery, state: FSMContext, memo: dict) -> None:
    await record_and_send(
        query,
        state,
        text=render_sizes(memo["foot_cm"], memo["gender"]),
        reply_markup=_table_keyboard(has_memo=True),
    )
    await _drop_old(query)


@router.callback_query(F.data == "size_button")
async def size_button(query: CallbackQuery, state: FSMContext) -> None:
    try:
        await query.answer()
    except TelegramBadRequest:
        pass

    await state.set_state(None)
    await state.update_data(prompt_refs=[])
    memo = size_memo.get(query.from_user.id)
    if memo:
        await _show_memo(query, state, memo)
        return

    await send_prompt(query, state, text=INTRO, reply_markup=_gender_keyboard())
    await _drop_old(query)


@router.callback_query(F.data.startswith("size:gender:"))
async def gender_chosen(query: CallbackQuery, state: FSMContext) -> None:
    try:
        await query.answer()
    except TelegramBadRequest:
        pass
    gender = (query.data or "").rsplit(":", 1)[-1]
    if gender not in ("men", "women"):
        return
    await _ask_foot(query, state, gender)


@router.callback_query(F.data == "size:again")
async def again(query: CallbackQuery, state: FSMContext) -> None:
    try:
        await query.answer()
    except TelegramBadRequest:
        pass
    memo = size_memo.get(query.from_user.id)
    if memo:
        await _ask_foot(query, state, memo["gender"])
    else:
        await size_button(query, state)
        return
    await _drop_old(query)


@router.callback_query(F.data == "size:gender")
async def change_gender(query: CallbackQuery, state: FSMContext) -> None:
    try:
        await query.answer()
    except TelegramBadRequest:
        pass
    await state.set_state(None)
    await state.update_data(prompt_refs=[])
    await send_prompt(query, state, text=INTRO, reply_markup=_gender_keyboard())
    await _drop_old(query)


@router.callback_query(F.data == "size:delete")
async def delete_memo(query: CallbackQuery, state: FSMContext) -> None:
    try:
        await query.answer()
    except TelegramBadRequest:
        pass
    size_memo.delete(query.from_user.id)
    await state.set_state(None)
    await record_and_send(
        query,
        state,
        text="🗑 Памятка удалена. Можно посчитать размер заново.",
        reply_markup=back_menu,
    )
    await _drop_old(query)


@router.message(SizeSG.waiting_for_foot)
async def foot_text(message: Message, state: FSMContext) -> None:
    parsed = parse_foot(message.text or "")
    if parsed is None:
        await replace_prompt(message, state, text=BAD_FOOT, reply_markup=back_menu)
        try:
            await message.delete()
        except TelegramBadRequest:
            pass
        return

    entered_cm, foot_cm = parsed
    data = await state.get_data()
    gender = data.get("size_gender") or "men"
    size_memo.save(message_user(message).id, foot_cm, gender)

    await record_and_send(
        message,
        state,
        text=render_sizes(foot_cm, gender, entered_cm=entered_cm),
        reply_markup=_table_keyboard(has_memo=True),
    )
    await delete_last_prompt_on_reply(state, bot, message.chat.id)
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
    await state.set_state(None)
