import asyncio
import logging
from html import escape

from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from sneaker_bot.menu.watching_news_menu import make_nav_kb
from sneaker_bot.parsers.news_parser import fetch_news
from sneaker_bot.services.ctx import bot_of, callback_message
from sneaker_bot.services.send_messages import record_and_send
from sneaker_bot.tasks import tasks

logger = logging.getLogger(__name__)

NO_NEWS = "Не удалось получить новости. Попробуйте ещё раз через минуту."
NOTHING_RECENT = "Свежих новостей за сутки нет. Вот последние:"


async def process_news_flow(query: CallbackQuery, state: FSMContext) -> None:
    chat_id = query.from_user.id
    loading = None
    try:
        loading = await record_and_send(query, state, text="Ищем интересные новости...")

        try:
            await callback_message(query).delete()
        except TelegramBadRequest:
            pass

        entries, fresh = await fetch_news()

        if not entries:
            await record_and_send(query, state, text=NO_NEWS)
            return

        await state.update_data(rss_entries=entries, rss_index=0)
        entry = entries[0]
        keyboard = make_nav_kb(0, len(entries) - 1)
        prefix = "" if fresh else f"{NOTHING_RECENT}\n\n"
        await record_and_send(
            query,
            state,
            text=(
                f"{prefix}<b>{escape(entry.title)}</b>\n"
                f'<a href="{escape(entry.link, quote=True)}">Читать</a>'
            ),
            reply_markup=keyboard,
            disable_web_page_preview=False,
        )

    except asyncio.CancelledError:
        return
    except Exception as exc:
        # The loading message used to stay on screen forever when a feed failed.
        logger.exception("news flow failed: %s", exc)
        try:
            await record_and_send(query, state, text=NO_NEWS)
        except Exception:
            logger.warning("could not tell the user about the failed news load")
    finally:
        if loading is not None:
            try:
                await bot_of(query).delete_message(
                    chat_id=loading.chat.id, message_id=loading.message_id
                )
            except TelegramBadRequest:
                pass
            except Exception as exc:
                logger.warning("could not delete the news loading message: %s", exc)
        tasks.pop(chat_id, None)
