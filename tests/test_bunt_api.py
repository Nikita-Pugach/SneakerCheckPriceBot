"""bunt.by Store API: prices in minor units, stock and footwear filtering."""

from sneaker_bot.parsers.bunt_api import format_price, parse_products

PAYLOAD = [
    {
        "name": "Nike Dunk Low Retro SE &#171;Panda&#187;",
        "permalink": "https://bunt.by/catalog/nike-dunk-panda/",
        "is_in_stock": True,
        "prices": {"price": "45500", "currency_minor_unit": 2},
    },
    {
        "name": "Рюкзак Nike Brasilia",
        "permalink": "https://bunt.by/catalog/backpack/",
        "is_in_stock": True,
        "prices": {"price": "20500", "currency_minor_unit": 2},
    },
    {
        "name": "Nike Air Max 90",
        "permalink": "https://bunt.by/catalog/air-max-90/",
        "is_in_stock": False,
        "prices": {"price": "39900", "currency_minor_unit": 2},
    },
    {
        "name": "Nike Air Max 95",
        "permalink": "https://bunt.by/catalog/air-max-95/",
        "is_in_stock": True,
        "prices": {"price": "0", "currency_minor_unit": 2},
    },
    {
        "name": "adidas Samba OG",
        "permalink": "https://bunt.by/catalog/samba/",
        "is_in_stock": True,
        "prices": {"price": "31950", "currency_minor_unit": 2},
    },
]


def test_minor_units_are_converted_to_byn():
    assert format_price({"price": "45500", "currency_minor_unit": 2}) == "455 BYN"
    assert format_price({"price": "31950", "currency_minor_unit": 2}) == "319.50 BYN"


def test_price_without_minor_unit_defaults_to_two():
    assert format_price({"price": "10000"}) == "100 BYN"


def test_zero_and_missing_prices_have_no_text():
    assert format_price({"price": "0"}) == ""
    assert format_price({}) == ""


def test_only_in_stock_footwear_with_a_price_survives():
    items = parse_products(PAYLOAD, limit=10)
    assert [item["title"] for item in items] == [
        "Nike Dunk Low Retro SE «Panda»",
        "adidas Samba OG",
    ]


def test_limit_is_respected():
    assert len(parse_products(PAYLOAD, limit=1)) == 1


def test_empty_payload():
    assert parse_products([], limit=5) == []


def test_html_entities_in_names_are_decoded():
    items = parse_products(PAYLOAD, limit=1)
    assert "«Panda»" in items[0]["title"]
