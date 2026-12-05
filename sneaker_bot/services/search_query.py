"""Turning the three FSM answers into one search query."""

import re

# "42", "44.5" and "44,5" are sizes; everything else is a word to match.
_SIZE = re.compile(r"^\d{1,2}([.,]5)?$")
# Model numbers ("90", "95", "4") share the shape, so only a plausible shoe
# size range counts: 34-50 covers adults and most kids.
_MIN_SIZE = 34.0
_MAX_SIZE = 50.0


def _is_size(word: str) -> bool:
    if not _SIZE.match(word):
        return False
    try:
        value = float(word.replace(",", "."))
    except ValueError:  # pragma: no cover - guarded by the regex
        return False
    return _MIN_SIZE <= value <= _MAX_SIZE


def build_query(brand: str = "", model: str = "", size: str = "") -> str:
    """Join the non-empty parts of the guided search into a query string.

    "Посмотреть все" is stored as an empty model, and "нет" means the size does
    not matter, so both are skipped instead of being searched for.
    """
    parts = [brand.strip(), model.strip()]
    if size.strip() and size.strip().lower() not in {"нет", "no"}:
        parts.append(size.strip())
    return " ".join(part for part in parts if part)


def title_tokens(query: str) -> list[str]:
    """Words of the query that should appear in a product title.

    Sizes are excluded: shop titles almost never contain "42", so keeping them
    made every search match nothing and crawl every catalogue page.
    """
    return [
        word
        for word in (query or "").lower().split()
        if word and not _is_size(word)
    ]


def extract_size(query: str) -> float | None:
    """The first size-like word in the query, as a number.

    Used by the Kufar filter: the guided search and typed queries both keep the
    size in the query string, so no extra argument has to travel through the
    history replay.
    """
    for word in (query or "").split():
        if _is_size(word):
            return float(word.replace(",", "."))
    return None


def matches_title(title: str, tokens: list[str]) -> bool:
    """True when every token is found in the title. No tokens means "anything"."""
    if not tokens:
        return True
    haystack = (title or "").lower()
    return all(token in haystack for token in tokens)
