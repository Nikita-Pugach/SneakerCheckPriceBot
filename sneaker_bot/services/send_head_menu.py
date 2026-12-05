
from aiogram.types import CallbackQuery, Message

from sneaker_bot.menu.head_menu import head_menu
from sneaker_bot.services.send_messages import record_and_send


async def send_head_menu(
        source: Message | CallbackQuery,
        state,
        text):
    return await record_and_send(source, state, text, reply_markup=head_menu)