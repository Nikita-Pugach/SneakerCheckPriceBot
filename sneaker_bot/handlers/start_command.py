import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from sneaker_bot.menu.sub_menu import sub_menu
from sneaker_bot.services import history
from sneaker_bot.services.ctx import message_user
from sneaker_bot.services.messages import purge
from sneaker_bot.services.send_head_menu import send_head_menu
from sneaker_bot.services.send_messages import send_prompt
from sneaker_bot.setting import bot
from sneaker_bot.sub_checker import checker_sub
from sneaker_bot.tasks import tasks

router = Router()
logger = logging.getLogger(__name__)



@router.message(Command("start"))
async def start_command(message: Message, state: FSMContext):
    user = message_user(message)
    user_id = user.id
    chat_id = message.chat.id

    # Reach: how many people opened the bot at all, not only those who searched.
    try:
        history.touch_user(
            user.id,
            username=user.username or "",
            first_name=user.first_name or "",
        )
    except Exception as exc:
        logger.warning("could not record the visit: %s", exc)

    # отменяем задачу, если была
    if task := tasks.pop(user_id, None):
        task.cancel()

    # убираем всё, что бот отправлял в этом чате, и очищаем состояние
    await purge(state, bot)
    await state.clear()

    # отправляем стартовое сообщение / подсказку
    if not await checker_sub(bot, user_id):
        sent = await send_prompt(message, state, "👻Чтобы пользоваться, подпишись на канал👻", reply_markup=sub_menu)
    else:
        # send_head_menu может возвращать Message; если нет - используем record_and_send
        sent = await send_head_menu(message, state, text='📩Выберите дальнейшее действие📩')

    # удаляем команду пользователя, чтобы не засорять чат
    try:
        await bot.delete_message(chat_id, message.message_id)
    except Exception:
        pass

    # сохраняем id меню (если нужно)
    try:
        await state.update_data(menu_msg_id=sent.message_id)
    except Exception:
        pass
