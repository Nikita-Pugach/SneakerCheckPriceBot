"""bunt.by through its public WooCommerce Store API.

The catalogue pages no longer contain product cards in the HTML (everything is
rendered by JavaScript), but the shop ships an open Store API that returns
names, prices and links in one request.
"""

import html
import logging

import aiohttp

from sneaker_bot.services.products import is_footwear

logger = logging.getLogger(__name__)

SEARCH_URL = "https://bunt.by/wp-json/wc/store/v1/products"


def format_price(prices: dict) -> str:
    """WooCommerce reports minor units: 20500 with minor_unit 2 is 205 BYN."""
    raw = prices.get("price")
    if raw is None:
        return ""
    try:
        minor = int(prices.get("currency_minor_unit") or 2)
        value = int(raw) / (10 ** minor)
    except (TypeError, ValueError):
        return ""
    if value <= 0:
        return ""
    if value.is_integer():
        return f"{int(value)} BYN"
    return f"{value:.2f} BYN"


def parse_products(payload: list, limit: int) -> list[dict]:
    """Turn the API answer into offers: in stock, priced, footwear only."""
    items: list[dict] = []
    for product in payload or []:
        title = html.unescape((product.get("name") or "").strip())
        url = (product.get("permalink") or "").strip()
        if not title or not url:
            continue
        if not product.get("is_in_stock", True):
            continue

        price = format_price(product.get("prices") or {})
        if not price:
            continue
        if not is_footwear(title):
            continue

        items.append({"title": title, "price": price, "url": url})
        if len(items) >= limit:
            break
    return items


async def search(session: aiohttp.ClientSession, query: str, limit: int = 5) -> list[dict]:
    params: dict[str, str | int] = {"search": query or "", "per_page": max(limit * 4, 20)}
    try:
        async with session.get(SEARCH_URL, params=params, timeout=aiohttp.ClientTimeout(total=20)) as response:
            if response.status != 200:
                logger.warning("bunt API returned HTTP %s", response.status)
                return []
            payload = await response.json(content_type=None)
    except Exception as exc:
        logger.warning("bunt API search failed: %s", exc)
        return []

    return parse_products(payload, limit)
