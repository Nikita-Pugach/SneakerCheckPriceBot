from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

sub_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="😻Подписаться на канал😻",
                url="https://t.me/SneakerPriceCheck"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔍Проверить🔍",
                callback_data="check_button"
            )
        ]
    ]
)