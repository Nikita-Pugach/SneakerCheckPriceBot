"""Sneaker news from RSS: several feeds, a time window and a safe fallback."""

import asyncio
import logging
import os
import time
from calendar import timegm

import aiohttp
import feedparser
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

# Defaults matter: without .env these lines used to raise TypeError at import,
# so the whole bot refused to start instead of using sane values.
LAST_HOURS = int(os.getenv("LAST_HOURS") or 24)
MAX_PAGES = int(os.getenv("MAX_PAGES") or 3)
NEWS_URL = os.getenv("NEWS_URL") or "https://sneakerbardetroit.com/feed/"

# sneakernews.com/feed answers 403 to non-browser clients and kicksonfire has
# gone quiet, so the fallbacks are general streetwear feeds. They are filtered
# by keywords below, otherwise film and TV news leaks into a sneaker bot.
FALLBACK_FEEDS = [
    "https://hypebeast.com/feed",
    "https://www.highsnobiety.com/feed/",
]

# A story is sneaker news when a tag or the title mentions footwear.
SNEAKER_KEYWORDS = (
    "sneaker",
    "shoe",
    "boot",
    "trainer",
    "footwear",
    "jordan",
    "nike",
    "adidas",
    "yeezy",
    "dunk",
    "air max",
    "air force",
    "new balance",
    "asics",
    "puma",
    "reebok",
    "converse",
    "vans",
    "salomon",
    "hoka",
    "mizuno",
    "saucony",
    "timberland",
    "ugg",
    "crocs",
)

HEADERS = {
    "User-Agent": os.getenv(
        "USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    ),
    "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
}

REQUEST_TIMEOUT = 10
RECENT_LIMIT = 10


def feeds() -> list[str]:
    """The configured feed first, then the working fallbacks, without duplicates."""
    ordered = [NEWS_URL, *FALLBACK_FEEDS]
    seen: set[str] = set()
    result = []
    for url in ordered:
        if url and url not in seen:
            seen.add(url)
            result.append(url)
    return result


def _timestamp(entry) -> int | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return timegm(parsed) if parsed else None


def is_sneaker_entry(entry) -> bool:
    """True when the story is about footwear, not films, music or fashion only.

    Only the tags and the headline count: the summary in these feeds is HTML
    that often carries a "related stories" block, which made a smartphone
    market report look like sneaker news.
    """
    tags = " ".join(str(tag.get("term", "")) for tag in entry.get("tags", []) or [])
    title = str(entry.get("title", ""))

    haystack = f"{tags} {title}".lower()
    return any(keyword in haystack for keyword in SNEAKER_KEYWORDS)


async def fetch_rss_page(session: aiohttp.ClientSession, page: int, base_url: str) -> list:
    url = base_url if page == 1 else f"{base_url}?paged={page}"
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)) as response:
        if response.status == 404:
            return []
        response.raise_for_status()
        text = await response.text()
    return feedparser.parse(text).entries


async def _collect_from(session: aiohttp.ClientSession, base_url: str) -> list:
    """All entries of one feed, newest first, or an empty list on any failure."""
    collected = []
    seen: set[str] = set()

    for page in range(1, MAX_PAGES + 1):
        try:
            entries = await fetch_rss_page(session, page, base_url)
        except Exception as exc:  # one dead feed must not break the news section
            logger.warning("news feed %s page %s failed: %s", base_url, page, exc)
            break
        if not entries:
            break

        # Paged feeds often repeat the first page, so the same item must not
        # appear three times in the list.
        for entry in entries:
            key = entry.get("id") or entry.get("link") or entry.get("title") or ""
            if key and key in seen:
                continue
            seen.add(key)
            collected.append(entry)

        if page < MAX_PAGES:
            await asyncio.sleep(0.5)

    collected.sort(key=lambda item: _timestamp(item) or 0, reverse=True)
    return collected


async def fetch_news(limit: int = RECENT_LIMIT) -> tuple[list, bool]:
    """Entries and a flag: True when they fit the LAST_HOURS window.

    When every feed is down the list is empty; when the feeds answer but have
    nothing new, the latest entries are returned with fresh=False, so the
    section never ends in a dead end.
    """
    cutoff = time.time() - LAST_HOURS * 3600

    async with aiohttp.ClientSession(headers=HEADERS) as session:
        for base_url in feeds():
            entries = await _collect_from(session, base_url)
            if not entries:
                continue

            sneakers = [entry for entry in entries if is_sneaker_entry(entry)]
            if not sneakers:
                logger.info("no sneaker stories on %s, trying the next feed", base_url)
                continue

            recent = [
                entry
                for entry in sneakers
                if (_timestamp(entry) or 0) >= cutoff
            ]
            if recent:
                return recent[:limit], True

            logger.info("news feed %s has nothing in the last %s h", base_url, LAST_HOURS)
            return sneakers[:limit], False

    logger.warning("no news feed answered")
    return [], False


async def fetch_entries_last_day() -> list:
    """Backwards-compatible helper: only the entries inside the window."""
    entries, fresh = await fetch_news()
    return entries if fresh else []
