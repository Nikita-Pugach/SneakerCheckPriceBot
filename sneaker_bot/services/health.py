"""Daily health check: is every shop still answering with products?

A crash is visible; a shop that quietly returns nothing is not. The bot keeps
working and says "nothing found", which looks like a normal answer. This module
runs one known-good query a day and complains to the owner when a source
returns nothing, or when searches stop finding anything at all.
"""

import asyncio
import logging
import os
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from sneaker_bot.services import history
from sneaker_bot.services.offers import value_of
from sneaker_bot.services.price_search import _kufar_offers, _shop_offers

logger = logging.getLogger(__name__)

CANARY_QUERY = "nike"
MIN_TOTAL = 5
ZERO_STREAK = 10
ZERO_MIN_TODAY = 5
CHECK_HOUR = 10
CHECK_MINUTE = 30

_last_alert_date: str | None = None


def seconds_until_check(now: datetime | None = None) -> float:
    moment = (now or datetime.now()).astimezone()
    target = moment.replace(hour=CHECK_HOUR, minute=CHECK_MINUTE, second=0, microsecond=0)
    if target <= moment:
        target += timedelta(days=1)
    return (target - moment).total_seconds()


async def collect_counts() -> dict[str, int]:
    """Priced offers per shop for the canary query."""
    offers = await _shop_offers(CANARY_QUERY) + await _kufar_offers(CANARY_QUERY)
    counts: dict[str, int] = {}
    for offer in offers:
        if value_of(offer) is None:
            continue
        counts[offer.shop] = counts.get(offer.shop, 0) + 1
    return counts


def build_issues(counts: dict[str, int], streak: int, zeros_today: int = 0) -> list[str]:
    """Human-readable problems, empty list when everything looks healthy."""
    issues = []
    total = sum(counts.values())

    if total == 0:
        issues.append("все магазины вернули 0 предложений на проверочный запрос")
        return issues

    for shop in ("bunt.by", "sneakers.by", "kufar.by"):
        if counts.get(shop, 0) == 0:
            issues.append(f"{shop}: 0 предложений на запрос «{CANARY_QUERY}»")

    if total < MIN_TOTAL:
        issues.append(f"всего {total} предложений, обычно больше {MIN_TOTAL}")

    if streak >= ZERO_STREAK and zeros_today >= ZERO_MIN_TODAY:
        issues.append(f"{streak} поисков подряд без результатов, {zeros_today} из них сегодня")

    return issues


async def send_alert(bot: Bot, issues: list[str]) -> bool:
    target = (os.getenv("ADMIN_ID") or "").strip()
    if not target:
        logger.warning("no ADMIN_ID, health alert not sent: %s", "; ".join(issues))
        return False

    text = "⚠️ Проверка источников\n" + "\n".join(f"• {issue}" for issue in issues)
    try:
        await bot.send_message(target, text, disable_web_page_preview=True)
        return True
    except TelegramBadRequest as exc:
        logger.warning("cannot send the health alert: %s", exc)
        return False


async def run_check(bot: Bot, now: datetime | None = None) -> list[str]:
    global _last_alert_date

    moment = (now or datetime.now()).astimezone()
    today = moment.strftime("%Y-%m-%d")

    try:
        counts = await collect_counts()
    except Exception as exc:
        logger.exception("health check failed: %s", exc)
        return []

    streak, zeros_today = history.zero_stats()
    issues = build_issues(counts, streak, zeros_today)
    logger.info("health check: counts=%s streak=%s zeros_today=%s", counts, streak, zeros_today)

    if issues and _last_alert_date != today:
        if await send_alert(bot, issues):
            _last_alert_date = today

    return issues


async def loop(bot: Bot) -> None:
    """One check a day, after the morning digest."""
    while True:
        await asyncio.sleep(seconds_until_check())
        try:
            await run_check(bot)
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("health loop failed")
        await asyncio.sleep(60)
