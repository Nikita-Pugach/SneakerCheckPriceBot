"""Keyboard under the search results: price, condition, city, history, more."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

PRICE_CAPS = [200, 300, 500]

# How many offers one screen shows before "show more".
PAGE_SIZE = 6

CONDITION_LABELS = {"new": "🆕 Новые", "used": "👟 Б/у", "any": "Любое"}

# Only the marketplaces publish a city; the shops ship from a warehouse.
CITY_MINSK = "Минск"


def _mark(text: str, active: bool) -> str:
    return f"✅ {text}" if active else text


def results_menu(
    max_price: float | None = None,
    condition: str | None = None,
    has_more: bool = False,
    has_previous: bool = False,
    city: str | None = None,
) -> InlineKeyboardMarkup:
    """Price row, condition row, city row, page row, then navigation."""
    price_row = [
        InlineKeyboardButton(
            text=_mark(f"до {cap}", max_price == cap),
            callback_data=f"flt:price:{cap}",
        )
        for cap in PRICE_CAPS
    ]
    price_row.append(
        InlineKeyboardButton(
            text=_mark("Любая", max_price is None),
            callback_data="flt:price:0",
        )
    )

    condition_row = [
        InlineKeyboardButton(
            text=_mark(CONDITION_LABELS["new"], condition == "new"),
            callback_data="flt:cond:new",
        ),
        InlineKeyboardButton(
            text=_mark(CONDITION_LABELS["used"], condition == "used"),
            callback_data="flt:cond:used",
        ),
        InlineKeyboardButton(
            text=_mark(CONDITION_LABELS["any"], condition is None),
            callback_data="flt:cond:any",
        ),
    ]

    city_row = [
        InlineKeyboardButton(
            text=_mark(f"🏙 {CITY_MINSK}", city == CITY_MINSK),
            callback_data="flt:city:minsk",
        ),
        InlineKeyboardButton(
            text=_mark("🌍 Вся Беларусь", city is None),
            callback_data="flt:city:any",
        ),
    ]

    rows = [price_row, condition_row, city_row]
    page_buttons = []
    if has_previous:
        page_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data="flt:back")
        )
    if has_more:
        page_buttons.append(
            InlineKeyboardButton(text="⬇️ Показать ещё", callback_data="flt:more")
        )
    if page_buttons:
        rows.append(page_buttons)
    rows.append(
        [
            InlineKeyboardButton(text="🔔 Следить", callback_data="sub:add"),
            InlineKeyboardButton(text="🕓 История", callback_data="history_button"),
            InlineKeyboardButton(text="🏠 В меню", callback_data="back_main"),
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=rows)
