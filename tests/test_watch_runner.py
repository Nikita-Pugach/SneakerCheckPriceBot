"""Watch notifications: what gets sent, and when it stays quiet."""

from datetime import datetime, timedelta, timezone

from sneaker_bot.services.offers import Offer
from sneaker_bot.services.watch_runner import build_message, in_quiet_hours


def make(price="200 BYN", shop="kufar.by", condition="", region="Минск"):
    return Offer(
        shop=shop,
        title="Nike Air Max 90",
        price=price,
        url="https://example/item/1",
        condition=condition,
        region=region,
    )


def test_price_drop_message():
    row = {"query": "nike air max 90", "last_min": 240.0}
    text = build_message(row, [make("210 BYN")], new_count=0)
    assert "📉" in text
    assert "210 BYN" in text
    assert "было 240 BYN" in text
    assert "−30 BYN" in text
    assert "https://example/item/1" in text


def test_new_listings_message():
    row = {"query": "adidas samba", "last_min": 180.0}
    text = build_message(row, [make("190 BYN")], new_count=2)
    assert "🆕" in text
    assert "2 новых" in text


def test_price_drop_wins_over_new_listings():
    row = {"query": "adidas samba", "last_min": 220.0}
    text = build_message(row, [make("190 BYN")], new_count=2)
    assert "📉" in text
    assert "🆕" not in text


def test_nothing_changed_means_no_message():
    row = {"query": "nike", "last_min": 200.0}
    assert build_message(row, [make("200 BYN")], new_count=0) == ""


def test_price_growth_alone_is_not_reported():
    row = {"query": "nike", "last_min": 200.0}
    assert build_message(row, [make("260 BYN")], new_count=0) == ""


def test_message_without_prices_is_empty():
    row = {"query": "nike", "last_min": 200.0}
    assert build_message(row, [make("—")], new_count=0) == ""


def test_quiet_hours_cover_the_night():
    night = datetime(2026, 11, 28, 2, 0)
    morning = datetime(2026, 11, 28, 10, 0)
    evening = datetime(2026, 11, 28, 23, 30)
    assert in_quiet_hours(night)
    assert in_quiet_hours(evening)
    assert not in_quiet_hours(morning)


def test_quiet_hours_boundaries():
    assert in_quiet_hours(datetime(2026, 11, 28, 23, 0))
    assert not in_quiet_hours(datetime(2026, 11, 28, 9, 0))
    assert not in_quiet_hours(datetime(2026, 11, 28, 15, 0))
