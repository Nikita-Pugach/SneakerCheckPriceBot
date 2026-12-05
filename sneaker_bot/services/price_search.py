"""Price search scenario: scrape the stores, build the message, answer."""

import asyncio
import logging
from collections.abc import Awaitable
from html import escape
from typing import Any

import aiohttp
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from bs4 import BeautifulSoup

from sneaker_bot.menu.know_menu import know_menu
from sneaker_bot.menu.results_menu import PAGE_SIZE, results_menu
from sneaker_bot.parsers.bunt_api import search as bunt_search
from sneaker_bot.parsers.kufar_parser import search as kufar_search
from sneaker_bot.parsers.kufar_parser import size_matches
from sneaker_bot.parsers.price_parser import (
    HEADERS,
    MAX_PAGES_SNEAK,
    PAGE_DELAY,
    PER_CAT,
    PRICE_CONCURRENCY,
    SNEAKERS,
    extract_price,
    fetch_html,
    find_title_and_link,
)
from sneaker_bot.services import cache, history
from sneaker_bot.services.ctx import bot_of
from sneaker_bot.services.offers import CONDITION_NEW, Offer, apply_filters, render, value_of
from sneaker_bot.services.products import is_footwear, is_new
from sneaker_bot.services.search_query import extract_size, matches_title, title_tokens
from sneaker_bot.services.send_messages import record_and_send
from sneaker_bot.tasks import tasks

logger = logging.getLogger(__name__)

PRODUCT_CARD_SELECTOR = (
    "div[class*='product'], li[class*='product'], article[class*='product']"
)
ANY_CARD_SELECTOR = "div, li, article"

SHOPS_BUSY_NOTE = "⏳ Ищем ещё в bunt.by и sneakers.by…"


async def _price_of(session: aiohttp.ClientSession, item: tuple[str, str]) -> tuple[str, str, str]:
    """Fetch a product page and return (title, price, url)."""
    title, url = item
    try:
        response = await session.get(url, timeout=aiohttp.ClientTimeout(total=20))
        response.raise_for_status()
        soup = BeautifulSoup(await response.text(), "lxml")
        price = extract_price(soup)
        if price and price not in {"—", "ошибка"} and " " not in price:
            # Both stores are Belarusian and often print the bare number.
            price = f"{price} BYN"
        return title, price or "—", url
    except Exception as exc:  # a dead product link must not kill the whole search
        logger.warning("price fetch failed for %s: %s", url, exc)
        return title, "ошибка", url


def _cards(soup: BeautifulSoup) -> list:
    cards = soup.select(PRODUCT_CARD_SELECTOR)
    return cards or soup.select(ANY_CARD_SELECTOR)


def _sneakers_page(url: str, page: int) -> str:
    return url if page == 1 else f"{url}?page={page}"


async def _cards_for(session: aiohttp.ClientSession, url: str) -> list[tuple[str, str]]:
    """Parsed cards of one catalogue page, cached for ten minutes.

    A different size of the same query used to re-download every catalogue
    page; now only the first run pays for it.
    """
    key = "page::" + url
    cached = cache.get(key)
    if cached is not None:
        return [(item.get("title", ""), item.get("url", "")) for item in cached]

    soup = await fetch_html(session, url)
    if soup is None:
        return []

    cards: list[dict] = []
    for card in _cards(soup):
        # The catalogue URL is the right base for relative links; the global
        # BASE points at bunt.by and used to break sneakers.by product links.
        found = find_title_and_link(card, url)
        if found:
            cards.append({"title": found[0], "url": found[1]})

    cache.put(key, cards)
    return [(item["title"], item["url"]) for item in cards]


async def _collect_catalog(
    session: aiohttp.ClientSession,
    url: str,
    page_url,
    tokens: list[str],
    limit: int,
    max_pages: int,
) -> list[tuple[str, str]]:
    """First `limit` matching products of one catalogue."""
    seen: set[str] = set()
    items: list[tuple[str, str]] = []

    for page in range(1, max_pages + 1):
        cards = await _cards_for(session, page_url(url, page))
        if not cards:
            break

        for title, item_url in cards:
            if not matches_title(title, tokens):
                continue
            if not is_footwear(title):
                continue
            if not is_new(seen, title, item_url):
                continue
            items.append((title, item_url))
            if len(items) >= limit:
                return items

        if page < max_pages:
            await asyncio.sleep(PAGE_DELAY)

    return items


def _catalog_specs() -> list[tuple[str, str, str, object, int]]:
    """Only sneakers.by is crawled now: bunt.by has a JSON API instead."""
    specs: list[tuple[str, str, str, object, int]] = []

    for kind, base in SNEAKERS.items():
        if not base or not base.strip():
            continue
        category = "Мужские" if kind == "мужские" else "Женские"
        specs.append(("sneakers.by", category, base, _sneakers_page, MAX_PAGES_SNEAK))

    return specs


async def _shop_offers(query: str) -> list[Offer]:
    """bunt.by through its API, sneakers.by through the catalogue, in parallel."""
    tokens = title_tokens(query)
    specs = _catalog_specs()
    phrase = " ".join(tokens)

    async with aiohttp.ClientSession(headers=HEADERS) as session:
        tasks: list[Awaitable[Any]] = [bunt_search(session, phrase, PER_CAT)]
        tasks += [
            _collect_catalog(session, url, page_url, tokens, PER_CAT, max_pages)
            for _shop, _category, url, page_url, max_pages in specs
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        bunt_result, catalog_results = results[0], results[1:]

        offers: list[Offer] = []
        if isinstance(bunt_result, BaseException):
            logger.warning("bunt API failed: %s", bunt_result)
        else:
            for item in bunt_result:
                offers.append(
                    Offer(
                        shop="bunt.by",
                        title=item["title"],
                        price=item["price"],
                        url=item["url"],
                        condition=CONDITION_NEW,
                    )
                )

        found: list[tuple[str, str, str, str]] = []
        for spec, result in zip(specs, catalog_results, strict=True):
            shop, category, url = spec[0], spec[1], spec[2]
            if isinstance(result, BaseException):
                logger.warning("catalogue %s failed: %s", url, result)
                continue
            for title, item_url in result:
                found.append((shop, category, title, item_url))

        semaphore = asyncio.Semaphore(PRICE_CONCURRENCY)

        async def priced(entry: tuple[str, str, str, str]) -> Offer:
            shop, category, title, item_url = entry
            async with semaphore:
                final_title, price, final_url = await _price_of(session, (title, item_url))
            return Offer(
                shop=shop,
                title=final_title,
                price=price,
                url=final_url,
                category=category,
                condition=CONDITION_NEW,
            )

        offers += list(await asyncio.gather(*[priced(entry) for entry in found]))

    return offers


KUFAR_SIZE_LIMIT = 20
KUFAR_SIZE_PAGE = 200


def _kufar_text_query(query: str) -> str:
    """Kufar searches text; the size is applied as a field filter, not a word."""
    return " ".join(title_tokens(query)) or query


def _kufar_limit(size: float | None) -> int:
    return KUFAR_SIZE_LIMIT if size is not None else PER_CAT


def _matches_any_title_token(title: str, tokens: list[str]) -> bool:
    """Kufar matches tags too; keep an ad only when its title has a query word."""
    if not tokens:
        return True
    haystack = (title or "").lower()
    return any(token in haystack for token in tokens)


async def _kufar_offers(query: str) -> list[Offer]:
    """Kufar answers in well under a second, so it goes first."""
    size = extract_size(query)
    text_query = _kufar_text_query(query)
    tokens = title_tokens(query)
    # A size filter throws away most ads, so read a bigger page before it.
    limit = KUFAR_SIZE_PAGE if size is not None else PER_CAT
    page_size = KUFAR_SIZE_PAGE if size is not None else None
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        items = await kufar_search(session, text_query, limit, page_size=page_size)
    items = [
        item
        for item in items
        if _matches_any_title_token(item.get("title", ""), tokens)
    ]
    if size is not None:
        adidas = "adidas" in query.lower()
        items = [
            item
            for item in items
            if size_matches(item.get("sizes", []), size, adidas=adidas)
        ]
    return _offers_from_kufar(items[: _kufar_limit(size)])


def _offers_from_kufar(items: list[dict]) -> list[Offer]:
    return [
        Offer(
            shop="kufar.by",
            title=item.get("title", ""),
            price=item.get("price", ""),
            url=item.get("url", ""),
            condition=item.get("condition", ""),
            region=item.get("region", ""),
        )
        for item in items
    ]


def _size_note(size: float | None) -> str:
    if size is None:
        return ""
    text = f"{size:g}".replace(".", ",")
    return (
        f"📏 Kufar: только размер {text}. "
        "bunt.by и sneakers.by: размер не проверен."
    )


async def process_price_search(
    user_id: int,
    query_ctx: Message | CallbackQuery,
    state: FSMContext,
    query: str,
    stale_prompt: dict | None = None,
) -> None:
    """Search every shop for `query` and present the result message."""
    logger.info("price search started for user %s, query=%r", user_id, query)
    size = extract_size(query)
    note = _size_note(size)
    loading = None
    early_message = None

    async def drop_prompt() -> None:
        """Remove the step prompt only once something else is on screen."""
        if not stale_prompt:
            return
        chat_id = stale_prompt.get("chat_id")
        message_id = stale_prompt.get("message_id")
        if chat_id is None or message_id is None:
            return
        try:
            await bot_of(query_ctx).delete_message(
                chat_id=chat_id,
                message_id=message_id,
            )
        except Exception:
            pass

    try:
        cached = cache.get(query)
        if cached is None:
            loading = await record_and_send(
                query_ctx,
                state,
                text=(
                    f"🔎 Ищем: <b>{escape(query.strip() or 'все кроссовки')}</b>\n"
                    "Проверяем bunt.by, sneakers.by и kufar.by."
                ),
            )
            await drop_prompt()

            kufar = await _kufar_offers(query)
            priced_kufar = [offer for offer in kufar if value_of(offer) is not None]
            if priced_kufar:
                # Show what Kufar already found instead of a minute of silence.
                early_message = await record_and_send(
                    query_ctx,
                    state,
                    text=f"{render(kufar, limit=PAGE_SIZE)}\n\n{SHOPS_BUSY_NOTE}",
                    disable_web_page_preview=True,
                )

            offers = await _shop_offers(query) + kufar
            cache.put(query, [offer.to_dict() for offer in offers])
        else:
            offers = [Offer.from_dict(item) for item in cached]
            await drop_prompt()
            logger.info("cache hit for user %s, query=%r", user_id, query)

        prices = [value for value in (value_of(offer) for offer in offers) if value is not None]
        cheapest = min(prices) if prices else None
        previous = history.previous_min(user_id, query)
        try:
            history.save_search(user_id, query, found=len(prices), min_price=cheapest)
        except Exception as exc:  # history must never break a search
            logger.warning("could not save the search to history: %s", exc)

        logger.info(
            "price search finished for user %s: %s priced offers, cheapest=%s, cached=%s",
            user_id,
            len(prices),
            cheapest,
            cached is not None,
        )

        if not prices:
            await record_and_send(
                query_ctx,
                state,
                text=(
                    "😔 Ничего не найдено. Попробуйте изменить запрос или снять фильтры."
                    + (f"\n\n{note}" if note else "")
                ),
                reply_markup=know_menu,
            )
            return

        text = render(offers, previous_min=previous, limit=PAGE_SIZE, size_note=note)
        total = len(apply_filters(offers))
        keyboard = results_menu(has_more=total > PAGE_SIZE)

        if early_message is not None:
            try:
                await early_message.edit_text(
                    text, reply_markup=keyboard, disable_web_page_preview=True
                )
            except TelegramBadRequest:
                early_message = None

        if early_message is None:
            await record_and_send(
                query_ctx,
                state,
                text=text,
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )

        await state.update_data(
            results={
                "query": query,
                "offers": [offer.to_dict() for offer in offers],
                "max_price": None,
                "condition": None,
                "city": None,
                "previous_min": previous,
                "shown": PAGE_SIZE,
                "size_note": note,
            }
        )

    except asyncio.CancelledError:
        logger.info("price search cancelled for user %s", user_id)
        return
    finally:
        # The loading message must disappear even if scraping blew up halfway;
        # previously the cleanup lived after the try block and was skipped.
        if loading is not None:
            try:
                await bot_of(query_ctx).delete_message(
                    chat_id=loading.chat.id, message_id=loading.message_id
                )
            except TelegramBadRequest:
                pass
            except Exception as exc:
                logger.warning("could not delete the loading message: %s", exc)
        tasks.pop(user_id, None)
