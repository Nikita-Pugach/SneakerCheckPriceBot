import asyncio
import logging
import logging.handlers
import os
import sys

from aiogram import Bot

from sneaker_bot.handlers import router as main_router
from sneaker_bot.services import housekeeping, watch_runner
from sneaker_bot.services.errors import crash_text
from sneaker_bot.setting import BOT_TOKEN, bot, dp
from sneaker_bot.startup import set_commands

dp.include_router(main_router)

LOG_PATH = os.getenv("LOG_PATH", os.path.join("data", "bot.log"))
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
ADMIN_ID = os.getenv("ADMIN_ID") or os.getenv("ID_CHANNEL")


def setup_logging() -> None:
    """Console plus a rotating file: the log can never fill the disk."""
    directory = os.path.dirname(os.path.abspath(LOG_PATH))
    if directory:
        os.makedirs(directory, exist_ok=True)

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        handlers.append(
            logging.handlers.RotatingFileHandler(
                LOG_PATH, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
            )
        )
    except OSError as exc:  # a read-only folder should not stop the bot
        print(f"cannot open {LOG_PATH}: {exc}", file=sys.stderr)

    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, handlers=handlers)


async def notify_admin(text: str) -> None:
    """Tell the owner the bot died. Never raises: the original error matters more."""
    if not ADMIN_ID:
        logging.getLogger(__name__).warning("no ADMIN_ID, crash not reported")
        return

    client = Bot(token=BOT_TOKEN)
    try:
        await client.send_message(ADMIN_ID, text)
    finally:
        await client.session.close()


async def main() -> None:
    await set_commands(bot)
    watcher = asyncio.create_task(watch_runner.loop(bot))
    digester = asyncio.create_task(watch_runner.digest_loop(bot))
    checker = asyncio.create_task(housekeeping.loop(bot))
    try:
        await dp.start_polling(bot, skip_updates=False)
    finally:
        watcher.cancel()
        digester.cancel()
        checker.cancel()


if __name__ == '__main__':
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("starting, log file: %s", LOG_PATH)

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("stopped by the user")
    except Exception as exc:
        logger.exception("the bot crashed")
        try:
            asyncio.run(notify_admin(crash_text(exc)))
        except Exception:
            logger.warning("could not report the crash to the admin")
        sys.exit(1)
