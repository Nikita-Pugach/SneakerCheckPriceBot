"""The same model in several shops: find it and show one compact line."""

import re
from html import escape
from typing import TYPE_CHECKING

from sneaker_bot.services.price_format import format_amount, parse_price

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids an import cycle
    from sneaker_bot.services.offers import Offer

# Colourways, fits and conditions that shops add to the same model name.
_NOISE = {
    # colours and fits in English
    "black", "white", "red", "blue", "green", "grey", "gray", "brown", "beige",
    "pink", "purple", "yellow", "orange", "multicolor", "multi",
    "w", "wn's", "wmns", "women's", "men's", "gs", "td", "ps",
    # colours and generic nouns in Russian
    "белый", "белые", "белая", "черный", "чёрный", "черные", "чёрные",
    "красный", "красные", "синий", "синие", "зеленый", "зелёный", "зеленые",
    "серый", "серые", "коричневый", "бежевый", "розовый", "желтый", "жёлтый",
    "оранжевый", "фиолетовый",
    "кроссовки", "кроссовок", "кеды", "ботинки", "обувь", "мужские", "женские",
    # condition
    "б/у", "бу", "новое", "новый", "новая",
}

_PUNCTUATION = re.compile(r"[^a-zа-я0-9' ]+")


def _value(offer: "Offer") -> float | None:
    return parse_price(offer.price)


def model_key(title: str) -> str:
    """A comparable name: brand and model up to its number, nothing else.

    Shops append SKUs and colourways ("Nike Air Max 90 CN8490-100 Black"), so
    everything after the first model number is dropped. Without a number the
    whole cleaned name is used, which keeps different models apart.
    """
    text = (title or "").lower().replace("’", "'")
    text = _PUNCTUATION.sub(" ", text)

    tokens = []
    for token in text.split():
        if token in _NOISE:
            continue
        if token.isdigit() and 30 <= int(token) <= 50:
            continue
        tokens.append(token)
        if token.isdigit():
            break

    key = " ".join(tokens)
    return key if len(tokens) >= 2 else ""


def find_groups(offers: list["Offer"], min_shops: int = 2) -> list[list["Offer"]]:
    """Offers that describe the same model in at least `min_shops` shops."""
    buckets: dict[str, list[Offer]] = {}
    for offer in offers:
        key = model_key(offer.title)
        if not key:
            continue
        buckets.setdefault(key, []).append(offer)

    groups = []
    for items in buckets.values():
        shops = {offer.shop for offer in items}
        priced = [offer for offer in items if _value(offer) is not None]
        if len(shops) >= min_shops and len(priced) >= min_shops:
            groups.append(priced)

    groups.sort(key=lambda group: min(_value(offer) or 0 for offer in group))
    return groups


def display_name(title: str) -> str:
    """The shortest useful name for a group: no colours, fits or sizes."""
    words = []
    for word in (title or "").split():
        clean = word.strip(".,'’")
        lowered = clean.lower()
        if lowered in _NOISE:
            continue
        if clean.isdigit() and 30 <= int(clean) <= 50:
            continue
        words.append(word)
    return " ".join(words).strip() or (title or "").strip()


def _shop_line(group: list["Offer"]) -> str:
    cheapest_first = sorted(group, key=lambda offer: _value(offer) or 0)
    parts = []
    seen: set[str] = set()
    for offer in cheapest_first:
        if offer.shop in seen:
            continue
        seen.add(offer.shop)
        parts.append(
            f'<a href="{escape(offer.url, quote=True)}">{offer.shop}</a>'
            f" {format_amount(_value(offer) or 0)}"
        )
    return " · ".join(parts)


def render_comparison(offers: list["Offer"], limit: int = 3) -> str:
    """A short block above the list, or an empty string when nothing repeats."""
    groups = find_groups(offers)
    if not groups:
        return ""

    lines = ["🔁 <b>Одна модель в разных магазинах</b>"]
    for group in groups[:limit]:
        shortest = min((offer.title for offer in group), key=len)
        lines.append(f"{escape(display_name(shortest))}\n   {_shop_line(group)}")

    return "\n".join(lines)
