"""Foot length in centimetres to EU size, per brand.

The tables are the CM columns published by the brands themselves, or by the
retailer copy of a chart when the official page blocks automated access. They
are a guide, not a promise: the last of a particular model can differ by half a
size, and a shoe that fits well is a better reference than any table.

Sources checked 2026-12-05: nike.com/size-fit, adidas.com/help/size_charts,
newbalance.com/size-guide, vans.com size chart, converse.com size-chart-guide,
asics.com size-fit-guide, mizuno.com.au, underarmour.com and saucony.com;
Puma and Reebok through size.ly and Bergfreunde (official pages were not
reachable).

Reebok publishes measured foot length, not the CM label printed on the box.
Its US/EU pairs are aligned here with the label convention used by the other
brands, otherwise 27,5 cm would land a full size higher than everywhere else.

Jordan is a Nike brand and uses the Nike chart. Mizuno and Saucony print the
same centimetre/EU pairs for men and women, only the US numbering differs.
"""

BRANDS = (
    "Nike",
    "Jordan",
    "Adidas",
    "Puma",
    "New Balance",
    "Reebok",
    "Vans",
    "Converse",
    "Asics",
    "Mizuno",
    "Under Armour",
    "Saucony",
)


def _parse(points: str) -> dict[float, str]:
    table: dict[float, str] = {}
    for pair in points.split():
        centimetres, size = pair.split(":")
        table[float(centimetres)] = size
    return table


# The men's and women's charts of these two share the centimetre/EU columns.
_MIZUNO = _parse(
    "22.5:36 23:36.5 23.5:37 24:38 24.5:38.5 25:39 25.5:40 26:40.5"
    " 26.5:41 27:42 27.5:42.5 28:43 28.5:44 29:44.5 29.5:45 30:46"
    " 30.5:46.5 31:47 32:48.5"
)

_SAUCONY = _parse(
    "21:35 21.5:35.5 22:36 22.5:37 23:37.5 23.5:38 24:38.5 24.5:39"
    " 25:40 25.5:40.5 26:41 26.5:42 27:42.5 27.5:43 28:44 28.5:44.5"
    " 29:45 29.5:46 30:46.5 30.5:47 31:48 31.5:48.5 32:49 32.5:49.5"
    " 33:50 34:51.5 35:53"
)


MEN = {
    "Nike": _parse(
        "22.5:35.5 23:36 23.5:37.5 24:38.5 24.5:39 25:40 25.5:40.5 26:41"
        " 26.5:42 27:42.5 27.5:43 28:44 28.5:44.5 29:45 29.5:45.5 30:46"
        " 30.5:47 31:47.5 31.5:48 32:48.5 32.5:49 33:49.5"
    ),
    "Adidas": _parse(
        "22:36 22.5:36⅔ 23:37⅓ 23.5:38 24:38⅔ 24.5:39⅓ 25:40 25.5:40⅔"
        " 26:41⅓ 26.5:42 27:42⅔ 27.5:43⅓ 28:44 28.5:44⅔ 29:45⅓ 29.5:46"
        " 30:46⅔ 30.5:47⅓ 31:48 31.5:48⅔ 32:49⅓ 32.5:50 33:50⅔"
    ),
    "Puma": _parse(
        "24:38 24.5:38.5 25:39 25.5:40 26:40.5 26.5:41 27:42 27.5:42.5"
        " 28:43 28.5:44 29:44.5 29.5:45 30:46 30.5:46.5 31:47 31.5:48.5"
        " 32:49.5 32.5:51"
    ),
    "New Balance": _parse(
        "22:36 22.5:37 23:37.5 23.5:38 24:38.5 24.5:39.5 25:40 25.5:40.5"
        " 26:41.5 26.5:42 27:42.5 27.5:43 28:44 28.5:44.5 29:45 29.5:45.5"
        " 30:46.5 30.5:47 31:47.5 31.5:48.5 32:49 33:50"
    ),
    "Reebok": _parse(
        "24.5:38.5 25:39 25.5:40 26:40.5 26.5:41 27:42 27.5:42.5"
        " 28:43 28.5:44 29:44.5 29.5:45 30:45.5 30.5:46 31:47 31.5:48"
        " 32:48.5 33:50"
    ),
    "Vans": _parse(
        "24:38 24.5:38.5 25:39 25.5:40 26:40.5 26.5:41 27:42 27.5:42.5"
        " 28:43 28.5:44 29:44.5 29.5:45 30:46 31:47 32:48 33:49"
    ),
    "Converse": _parse(
        "22:35 22.5:36 23:36.5 23.5:37 24:37.5 24.5:39 25:39.5 25.5:40"
        " 26:41 26.5:41.5 27:42 27.5:42.5 28:43 28.5:44 29:44.5 29.5:45"
        " 30:46 30.5:46.5 31:48 31.5:48 32:49 33:50"
    ),
    "Asics": _parse(
        "22.5:36 23:37 23.5:37.5 24:38 24.5:39 25:39.5 25.5:40 26:41.5"
        " 26.5:42 27:42.5 27.5:43.5 28:44 28.5:45 29:46 29.5:46.5 30:47"
        " 30.5:48 31:49 31.5:49.5 32:50.5"
    ),
    "Mizuno": _MIZUNO,
    "Under Armour": _parse(
        "25:40 25.5:40.5 26:41 26.5:42 27:42.5 27.5:43 28:44 28.5:44.5"
        " 29:45 29.5:45.5 30:46 30.5:47 31:47.5 31.5:48 32:48.5 32.5:49"
        " 33:49.5 33.5:50 34:50.5"
    ),
    "Saucony": _SAUCONY,
}

WOMEN = {
    "Nike": _parse(
        "21:34.5 21.5:35 22:35.5 22.5:36 23:36.5 23.5:37.5 24:38 24.5:38.5"
        " 25:39 25.5:40 26:40.5 26.5:41 27:42 27.5:42.5 28:43 28.5:44"
        " 29:44.5 29.5:45 30:45.5 30.5:46 31:47 31.5:47.5 32:48"
    ),
    "Adidas": _parse(
        "22:36 22.5:36⅔ 23:37⅓ 23.5:38 24:38⅔ 24.5:39⅓ 25:40 25.5:40⅔"
        " 26:41⅓ 26.5:42 27:42⅔ 27.5:43⅓ 28:44 28.5:44⅔ 29:45⅓ 29.5:46"
        " 30:46⅔ 30.5:47⅓ 31:48 31.5:48⅔ 32:49⅓ 32.5:50"
    ),
    "Puma": _parse(
        "22:35.5 22.5:36 23:37 23.5:37.5 24:38 24.5:38.5 25:39 25.5:40"
        " 26:40.5 26.5:41 27:42 27.5:42.5"
    ),
    "New Balance": _parse(
        "21:34 21.5:34.5 22:35 22.5:36 23:36.5 23.5:37 24:37.5 24.5:38"
        " 25:39 25.5:40 26:40.5 26.5:41 27:41.5 27.5:42.5 28:43 28.5:43.5"
        " 29:44 29.5:45 30:45.5 30.5:46 31:46.5 32:48 32.5:49"
    ),
    "Reebok": _parse(
        "22:35 22.5:35.5 23:36 23.5:37 24:37.5 24.5:38 25:38.5"
        " 25.5:39 26:40 26.5:40.5 27:41 27.5:42 28:42.5 28.5:43 29:44"
    ),
    "Vans": _parse(
        "21.5:34.5 22:35 22.5:36 23:36.5 23.5:37 24:38 24.5:38.5 25:39"
        " 25.5:40 26:40.5 26.5:41 27:42 27.5:42.5 28:43"
    ),
    "Converse": _parse(
        "22:35 22.5:36 23:36.5 23.5:37 24:37.5 24.5:39 25:39.5 25.5:40"
        " 26:41 26.5:41.5 27:42 27.5:42.5 28:43 28.5:44 29:44.5 29.5:45"
        " 30:46 30.5:46.5 31:48 31.5:48 32:49 33:50"
    ),
    "Asics": _parse(
        "21.5:34.5 22:35 22.5:35.5 23:37 23.5:37.5 24:38 24.5:39 25:39.5"
        " 25.5:40 26:41.5 26.5:42 27:42.5 27.5:43.5 28:44 28.5:44.5 29:46"
    ),
    "Mizuno": _MIZUNO,
    "Under Armour": _parse(
        "22.5:35.5 23:36 23.5:37.5 24:38.5 24.5:39 25:40 25.5:40.5 26:41"
        " 26.5:42 27:42.5 27.5:43 28:44 28.5:44.5"
    ),
    "Saucony": _SAUCONY,
}

# Jordan is a Nike brand; the chart is the same, so there is no second source.
MEN["Jordan"] = MEN["Nike"]
WOMEN["Jordan"] = WOMEN["Nike"]

_FRACTIONS = {"⅓": 1 / 3, "⅔": 2 / 3}


def _size_value(label: str) -> float:
    """Numeric value of "42", "42.5" or "42⅔"."""
    for symbol, fraction in _FRACTIONS.items():
        if label.endswith(symbol):
            return float(label[:-1]) + fraction
    return float(label.replace(",", "."))


def search_size(label: str) -> str:
    """The value to put into a search query.

    Adidas prints thirds, while Kufar only has half sizes. A third is rounded
    down to the nearest half, and the Kufar filter accepts the next half too.
    """
    if label.endswith(("⅓", "⅔")):
        return f"{int(_size_value(label) * 2) / 2:g}"
    return label


def sizes_for_brand(
    brand: str,
    gender: str = "men",
    low: float = 39,
    high: float = 46,
) -> list[str]:
    """The brand's published EU sizes in a range, in ascending order."""
    table = MEN if gender == "men" else WOMEN
    lookup = {name.lower(): name for name in table}
    points = table.get(lookup.get(brand.strip().lower(), ""))
    if not points:
        return [str(size) for size in range(int(low), int(high) + 1)]

    found: list[tuple[float, str]] = []
    for label in points.values():
        value = _size_value(label)
        if low <= value <= high:
            found.append((value, label))

    seen: set[str] = set()
    ordered: list[str] = []
    for _, label in sorted(found):
        if label not in seen:
            seen.add(label)
            ordered.append(label)
    return ordered


def size_for(brand: str, gender: str, foot_cm: float) -> str | None:
    """The nearest published EU size, or None when the chart does not cover it.

    Ties go to the larger size: a shoe that is a little loose is better than one
    that cannot be worn, and most brands say the same.
    """
    table = MEN if gender == "men" else WOMEN
    points = table.get(brand)
    if not points:
        return None

    nearest = min(points, key=lambda centimetres: (abs(centimetres - foot_cm), -centimetres))
    if abs(nearest - foot_cm) > 0.5:
        return None
    return points[nearest]


def table_for(gender: str, foot_cm: float) -> list[tuple[str, str | None]]:
    """One (brand, size) row per brand, in a stable order."""
    return [(brand, size_for(brand, gender, foot_cm)) for brand in BRANDS]
