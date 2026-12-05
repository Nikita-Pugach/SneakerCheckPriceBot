"""One daily housekeeping pass: health check, history prune, backup."""

import asyncio
import logging

from aiogram import Bot

from sneaker_bot.services import backup, health, history

logger = logging.getLogger(__name__)

HISTORY_KEEP = 100


async def run_once(bot: Bot) -> dict:
    """Three steps in order, each isolated so one failure does not stop the rest.

    Pruning goes before the snapshot: the backup then contains the lean table
    instead of a copy that is about to lose rows.
    """
    result: dict = {"issues": []}

    try:
        result["issues"] = await health.run_check(bot)
    except Exception:
        logger.exception("health check failed")

    try:
        result["searches_removed"] = history.prune_searches(HISTORY_KEEP)
    except Exception:
        logger.exception("history prune failed")

    try:
        path, removed = backup.make_backup()
        result["backup"] = path.name
        result["backups_removed"] = removed
    except Exception:
        logger.exception("backup failed")

    logger.info("housekeeping: %s", result)
    return result


async def loop(bot: Bot) -> None:
    """Run once a day, after the morning digest."""
    while True:
        await asyncio.sleep(health.seconds_until_check())
        try:
            await run_once(bot)
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("housekeeping loop failed")
        await asyncio.sleep(60)
