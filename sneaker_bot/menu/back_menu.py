from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

back_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🚪Назад🚪",
                callback_data="back_main"
            )
        ]
    ]
)