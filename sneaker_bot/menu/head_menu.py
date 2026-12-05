from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

head_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔍Узнать цены🔍",
                callback_data="know_button"
            ),
            InlineKeyboardButton(
                text="📰Новости📰",
                callback_data="news_button"
            )
        ],
        [
            InlineKeyboardButton(
                text="🕓История🕓",
                callback_data="history_button"
            ),
            InlineKeyboardButton(
                text="❓Помощь❓",
                callback_data="help_button"
            )
        ],
        [
            InlineKeyboardButton(
                text="📏Узнать размер📏",
                callback_data="size_button"
            ),
            InlineKeyboardButton(
                text="🔔Мои подписки🔔",
                callback_data="subs:list"
            )
        ],
    ]
)
