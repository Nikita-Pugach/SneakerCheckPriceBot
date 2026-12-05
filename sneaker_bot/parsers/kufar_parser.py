"""Kufar search through their public JSON API, no HTML parsing involved."""

import logging

import aiohttp

logger = logging.getLogger(__name__)

SEARCH_URL = "https://api.kufar.by/search-api/v2/search/rendered-paginated"
FOOTWEAR_HINTS = (
    "кроссовк",
    "кед",
    "обувь",
    "ботинк",
    "мокасин",
    "слипон",
    "сандал",
    "босонож",
)

_SIZE_KEYS = {"men_shoes_size", "women_shoes_size", "shoes_size"}


def format_price(value) -> str:
    """Kufar reports prices in kopecks; 0 means the seller did not set one."""
    if not value:
        return ""
    try:
        number = float(value) / 100
    except (TypeError, ValueError):
        return ""
    if number <= 0:
        return ""
    if number.is_integer():
        return f"{int(number)} BYN"
    return f"{number:.2f} BYN"


def _condition_and_region(ad: dict) -> tuple[str, str]:
    """Kufar keeps everything in ad_parameters; condition and city are useful."""
    condition = ""
    region = ""
    for param in ad.get("ad_parameters") or []:
        key = str(param.get("p") or "").lower()
        value = param.get("vl")
        if not isinstance(value, str):
            continue
        if key == "condition" and not condition:
            condition = value
        elif key == "region" and not region:
            region = value
    return condition, region


def _sizes(ad: dict) -> list[str]:
    """Every size the seller listed, as the strings Kufar uses ("42,5")."""
    sizes: list[str] = []
    for param in ad.get("ad_parameters") or []:
        key = str(param.get("p") or "").lower()
        if key not in _SIZE_KEYS:
            continue
        value = param.get("vl")
        if isinstance(value, list):
            sizes.extend(str(item) for item in value if item)
        elif value:
            sizes.append(str(value))
    return sizes


def _size_number(raw: str) -> float | None:
    """A numeric size, or None for buckets like "<38"."""
    text = raw.strip().replace(",", ".")
    if not text or text[0] in "<>":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def size_matches(sizes: list[str], wanted: float, adidas: bool = False) -> bool:
    """True when one of the ad's sizes is the wanted one.

    Kufar only has half sizes. Adidas prints thirds, and a third is rounded
    down before the search, so the next half is accepted as well.
    """
    accepted = {wanted}
    if adidas:
        accepted.add(wanted + 0.5)
    return any(_size_number(raw) in accepted for raw in sizes)


def parse_ads(payload: dict, limit: int) -> list[dict]:
    """Turn an API response into offers: footwear, with a price."""
    items: list[dict] = []
    for ad in payload.get("ads", []):
        title = (ad.get("subject") or "").strip()
        url = (ad.get("ad_link") or "").strip()
        price = format_price(ad.get("price_byn"))
        if not title or not url or not price:
            continue
        if not any(hint in title.lower() for hint in FOOTWEAR_HINTS):
            continue
        condition, region = _condition_and_region(ad)
        items.append(
            {
                "title": title,
                "price": price,
                "url": url,
                "condition": condition,
                "region": region,
                "sizes": _sizes(ad),
            }
        )
        if len(items) >= limit:
            break
    return items


async def search(
    session: aiohttp.ClientSession,
    query: str,
    limit: int = 5,
    page_size: int | None = None,
) -> list[dict]:
    params: dict[str, str | int] = {
        "query": query or "",
        "size": page_size or max(limit * 4, 20),
    }
    try:
        async with session.get(SEARCH_URL, params=params, timeout=aiohttp.ClientTimeout(total=20)) as response:
            if response.status != 200:
                logger.warning("kufar returned HTTP %s", response.status)
                return []
            payload = await response.json(content_type=None)
    except Exception as exc:
        logger.warning("kufar search failed: %s", exc)
        return []

    return parse_ads(payload, limit)
