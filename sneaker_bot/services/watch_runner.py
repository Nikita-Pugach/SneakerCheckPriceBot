"""Background price watches: re-check a query and tell the owner what changed."""

import asyncio
import logging
import random
from datetime import datetime, timedelta, timezone

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from sneaker_bot.services import subscriptions
from sneaker_bot.services.offers import Offer, apply_filters, value_of
from sneaker_bot.services.price_format import format_amount
from sneaker_bot.services.price_search import _kufar_offers, _shop_offers

logger = logging.getLogger(__name__)

CHECK_INTERVAL = 3 * 60 * 60
JITTER = 5 * 60
NOTIFY_COOLDOWN = 6 * 3600
QUIET_FROM_HOUR = 23
QUIET_TO_HOUR = 9


def in_quiet_hours(now: datetime | None = None) -> bool:
    moment = (now or datetime.now()).astimezone()
    hour = moment.hour
    if QUIET_FROM_HOUR <= QUIET_TO_HOUR:  # pragma: no cover - not our case
        return QUIET_FROM_HOUR <= hour < QUIET_TO_HOUR
    return hour >= QUIET_FROM_HOUR or hour < QUIET_TO_HOUR


def _cooldown_passed(row: dict, now: datetime) -> bool:
    raw = row.get("last_notified")
    if not raw:
        return True
    try:
        last = datetime.fromisoformat(raw)
    except ValueError:
        return True
    return (now - last).total_seconds() >= NOTIFY_COOLDOWN


def build_message(row: dict, offers: list[Offer], new_count: int) -> str:
    """The notification text: a price drop first, then new listings."""
    prices = [value for value in (value_of(offer) for offer in offers) if value is not None]
    if not prices:
        return ""
    cheapest = min(
        (offer for offer in offers if value_of(offer) is not None),
        key=lambda offer: value_of(offer) or 0,
    )
    price = value_of(cheapest) or 0
    details = [cheapest.shop]
    if cheapest.condition:
        details.append(cheapest.condition.lower())
    if cheapest.region:
        details.append(cheapest.region)
    tail = f"{' · '.join(details)}\n{cheapest.url}"

    previous = row.get("last_min")
    if previous is not None and price < previous - 0.5:
        drop = previous - price
        return (
            f"🔔 {row['query']}\n"
            f"📉 {format_amount(price)}, было {format_amount(previous)} "
            f"(−{format_amount(drop)})\n{tail}"
        )

    if new_count > 0:
        return (
            f"🆕 {row['query']}: {new_count} новых\n"
            f"от {format_amount(price)}\n{tail}"
        )

    return ""


async def collect_offers(query: str) -> list[Offer]:
    """A fresh search: the query cache is bypassed on purpose."""
    return await _shop_offers(query) + await _kufar_offers(query)


async def check_one(bot: Bot, row: dict, now: datetime | None = None) -> bool:
    """Check one subscription. Returns True when a message was sent."""
    moment = now or datetime.now(timezone.utc)
    offers = await collect_offers(row["query"])
    filtered = apply_filters(
        offers,
        max_price=row.get("max_price"),
        condition=row.get("condition"),
        city=row.get("city"),
    )
    if not filtered:
        subscriptions.update_state(row["id"], row.get("last_min"), subscriptions.url_list(row))
        return False

    urls = [offer.url for offer in filtered]
    known = set(subscriptions.url_list(row))
    new_urls = [url for url in urls if url not in known]
    prices = [value for value in (value_of(offer) for offer in filtered) if value is not None]
    cheapest = min(prices) if prices else None

    has_baseline = bool(known)
    message = ""
    if has_baseline and _cooldown_passed(row, moment) and not in_quiet_hours():
        new_count = len(new_urls) if row.get("max_price") is None or (
            cheapest is not None and cheapest <= (row.get("max_price") or 0)
        ) else 0
        message = build_message(row, filtered, new_count)

    if message:
        try:
            await bot.send_message(row["user_id"], message, disable_web_page_preview=True)
        except TelegramBadRequest as exc:
            logger.warning("cannot notify user %s: %s", row["user_id"], exc)
            message = ""

    subscriptions.update_state(
        row["id"], cheapest, urls, notified=bool(message)
    )
    return bool(message)


async def run_checks(bot: Bot) -> int:
    sent = 0
    for row in subscriptions.all_active():
        try:
            if await check_one(bot, row):
                sent += 1
        except Exception as exc:  # one broken watch must not stop the rest
            logger.exception("subscription %s failed: %s", row.get("id"), exc)
        await asyncio.sleep(2)
    return sent


async def loop(bot: Bot) -> None:
    """Run forever: check, sleep three hours plus jitter."""
    await asyncio.sleep(60)
    while True:
        try:
            sent = await run_checks(bot)
            if sent:
                logger.info("subscriptions: sent %s notifications", sent)
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("subscription loop failed")

        delay = CHECK_INTERVAL + random.randint(-JITTER, JITTER)
        await asyncio.sleep(delay)
