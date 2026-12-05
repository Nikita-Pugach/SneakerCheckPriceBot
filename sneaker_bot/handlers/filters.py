"""Filter buttons under the results: price, condition, city, "show more"."""

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from sneaker_bot.menu.results_menu import CITY_MINSK, PAGE_SIZE, results_menu
from sneaker_bot.services.ctx import callback_message
from sneaker_bot.services.offers import Offer, apply_filters, render
from sneaker_bot.sub_checker import is_sub

router = Router()
logger = logging.getLogger(__name__)

MAX_MESSAGE = 3900


def _trim(text: str) -> str:
    """Telegram rejects anything over 4096 characters; keep a safe margin."""
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 1] + "…"


async def _rerender(
    query: CallbackQuery,
    state: FSMContext,
    max_price: float | None,
    condition: str | None,
    shown: int,
    city: str | None,
) -> None:
    data = await state.get_data()
    results = data.get("results") or {}
    offers = [Offer.from_dict(item) for item in results.get("offers", [])]

    total = len(
        apply_filters(offers, max_price=max_price, condition=condition, city=city)
    )
    text = render(
        offers,
        max_price=max_price,
        condition=condition,
        previous_min=results.get("previous_min"),
        limit=shown,
        city=city,
        size_note=results.get("size_note", ""),
    )
    keyboard = results_menu(
        max_price=max_price,
        condition=condition,
        has_more=shown < total,
        city=city,
    )

    try:
        await callback_message(query).edit_text(
            _trim(text), reply_markup=keyboard, disable_web_page_preview=True
        )
    except TelegramBadRequest as exc:
        # Usually "message is not modified" when the same filter is pressed twice.
        logger.debug("could not edit the results message: %s", exc)

    results.update(max_price=max_price, condition=condition, shown=shown, city=city)
    await state.update_data(results=results)


@router.callback_query(F.data.startswith("flt:"))
@is_sub
async def filter_results(query: CallbackQuery, state: FSMContext) -> None:
    parts = (query.data or "").split(":")
    if len(parts) < 2:
        await query.answer()
        return

    kind = parts[1]
    value = parts[2] if len(parts) > 2 else ""

    data = await state.get_data()
    results = data.get("results") or {}
    if not results:
        await query.answer("Сначала запустите поиск", show_alert=True)
        return

    max_price = results.get("max_price")
    condition = results.get("condition")
    city = results.get("city")
    shown = results.get("shown") or PAGE_SIZE

    if kind == "price":
        try:
            max_price = None if value == "0" else float(value)
        except ValueError:
            await query.answer()
            return
        shown = PAGE_SIZE
    elif kind == "cond":
        condition = None if value == "any" else value
        shown = PAGE_SIZE
    elif kind == "city":
        city = CITY_MINSK if value == "minsk" else None
        shown = PAGE_SIZE
    elif kind == "reset":
        max_price, condition, city, shown = None, None, None, PAGE_SIZE
    elif kind == "more":
        shown += PAGE_SIZE
    else:
        await query.answer()
        return

    await query.answer()
    await _rerender(query, state, max_price, condition, shown, city)
