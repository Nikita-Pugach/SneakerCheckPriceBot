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
DIGEST_HOUR = 9
DIGEST_MINUTE = 10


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


def build_message(
    row: dict, offers: list[Offer], new_count: int, first_run: bool = False
) -> str:
    """The notification text: target price, then a drop, then new listings."""
    priced = [offer for offer in offers if value_of(offer) is not None]
    if not priced:
        return ""
    cheapest = min(priced, key=lambda offer: value_of(offer) or 0)
    price = value_of(cheapest) or 0
    details = [cheapest.shop]
    if cheapest.condition:
        details.append(cheapest.condition.lower())
    if cheapest.region:
        details.append(cheapest.region)
    tail = f"{' · '.join(details)}\n{cheapest.url}"

    previous = row.get("last_min")
    target = row.get("target_price")

    if target is not None and price <= target:
        # On the first run the target itself is the news; later only a new low.
        if first_run or previous is None or price < previous - 0.5:
            return (
                f"🎯 {row['query']}\n"
                f"{format_amount(price)}, твой порог {format_amount(target)}\n{tail}"
            )

    if previous is not None and price < previous - 0.5:
        if target is None or price <= target:
            drop = previous - price
            return (
                f"🔔 {row['query']}\n"
                f"📉 {format_amount(price)}, было {format_amount(previous)} "
                f"(−{format_amount(drop)})\n{tail}"
            )

    if new_count > 0 and (target is None or price <= target):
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
    target = row.get("target_price")
    meets_target = (
        target is not None and cheapest is not None and cheapest <= target
    )

    message = ""
    if _cooldown_passed(row, moment) and not in_quiet_hours():
        if has_baseline or meets_target:
            new_count = len(new_urls) if row.get("max_price") is None or (
                cheapest is not None and cheapest <= (row.get("max_price") or 0)
            ) else 0
            message = build_message(
                row, filtered, new_count, first_run=not has_baseline
            )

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


def seconds_until_digest(now: datetime | None = None) -> float:
    """Seconds until the next morning digest."""
    moment = (now or datetime.now()).astimezone()
    target = moment.replace(
        hour=DIGEST_HOUR, minute=DIGEST_MINUTE, second=0, microsecond=0
    )
    if target <= moment:
        target += timedelta(days=1)
    return (target - moment).total_seconds()


def build_digest(rows: list[dict]) -> str:
    """One morning message for all watches of a single person."""
    if not rows:
        return ""

    lines = ["☀️ <b>Дайджест подписок</b>", ""]
    for row in rows:
        if row.get("last_min") is None:
            lines.append(f"• {row['query']}: пока без предложений")
            continue
        price = format_amount(row["last_min"])
        mark = ""
        target = row.get("target_price")
        if target and row["last_min"] <= target:
            mark = " 🎯"
        lines.append(f"• {row['query']} — от {price}{mark}")

    lines.append("")
    lines.append("Полный список: «🔔 Мои подписки».")
    return "\n".join(lines)


async def send_digests(bot: Bot) -> int:
    by_user: dict[int, list[dict]] = {}
    for row in subscriptions.all_active():
        by_user.setdefault(row["user_id"], []).append(row)

    sent = 0
    for user_id, rows in by_user.items():
        text = build_digest(rows)
        if not text:
            continue
        try:
            await bot.send_message(user_id, text, disable_web_page_preview=True)
            sent += 1
        except TelegramBadRequest as exc:
            logger.warning("cannot send the digest to %s: %s", user_id, exc)
        await asyncio.sleep(1)
    return sent


async def digest_loop(bot: Bot) -> None:
    """Send one summary every morning, right after the quiet hours end."""
    while True:
        await asyncio.sleep(seconds_until_digest())
        try:
            await send_digests(bot)
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("digest failed")
        await asyncio.sleep(60)
