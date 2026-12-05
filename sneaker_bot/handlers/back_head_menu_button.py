# handlers/back_head_menu_button.py
import logging

from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from sneaker_bot.services.ctx import callback_message
from sneaker_bot.services.messages import purge
from sneaker_bot.services.send_head_menu import send_head_menu

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(lambda c: c.data == "back_main")
async def back_head_menu_button(query: CallbackQuery, state):
    try:
        await query.answer(cache_time=2)
    except TelegramBadRequest:
        pass

    try:
        # Keep the menu the user tapped until the new one is sent: an empty
        # chat in between makes Telegram show its start button.
        message = callback_message(query)
        keep = (message.chat.id, message.message_id)
        await purge(state, query.bot, keep=keep)
    except Exception as exc:
        logger.warning("purge failed: %s", exc)

    sent = await send_head_menu(
        query,
        state,
        text="📩Выберите дальнейшее действие:📩"
    )

    try:
        await callback_message(query).delete()
    except TelegramBadRequest:
        pass

    # Leaving a flow through the menu button must not leave its FSM state
    # behind: the next typed message would be read as an answer to it.
    await state.clear()
    try:
        await state.update_data(menu_msg_id=sent.message_id)
    except Exception:
        pass
