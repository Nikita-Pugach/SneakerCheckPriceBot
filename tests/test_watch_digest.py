"""Target prices and the morning digest."""

from datetime import datetime

from sneaker_bot.services.offers import Offer
from sneaker_bot.services.watch_runner import (
    build_digest,
    build_message,
    seconds_until_digest,
)


def make(price="200 BYN"):
    return Offer(
        shop="kufar.by",
        title="Nike Air Max 90",
        price=price,
        url="https://example/item/1",
        condition="Б/у",
        region="Минск",
    )


def test_target_price_is_reported_on_the_first_run():
    row = {"query": "nike", "last_min": None, "target_price": 250.0}
    text = build_message(row, [make("200 BYN")], new_count=0, first_run=True)
    assert "🎯" in text
    assert "твой порог 250 BYN" in text


def test_target_price_is_reported_on_a_new_low():
    row = {"query": "nike", "last_min": 300.0, "target_price": 250.0}
    text = build_message(row, [make("240 BYN")], new_count=0)
    assert "🎯" in text


def test_drops_above_the_target_stay_silent():
    row = {"query": "nike", "last_min": 400.0, "target_price": 250.0}
    assert build_message(row, [make("380 BYN")], new_count=0) == ""


def test_target_already_reached_is_not_repeated():
    row = {"query": "nike", "last_min": 200.0, "target_price": 250.0}
    assert build_message(row, [make("200 BYN")], new_count=0) == ""


def test_digest_lists_every_watch():
    rows = [
        {"query": "nike", "last_min": 210.0, "target_price": 250.0},
        {"query": "samba", "last_min": 180.0},
    ]
    text = build_digest(rows)
    assert "Дайджест подписок" in text
    assert "nike - от 210 BYN 🎯" in text
    assert "samba - от 180 BYN" in text


def test_digest_handles_a_watch_without_prices():
    text = build_digest([{"query": "zzz", "last_min": None}])
    assert "пока без предложений" in text


def test_empty_digest_is_empty():
    assert build_digest([]) == ""


def test_seconds_until_digest_before_the_time():
    seconds = seconds_until_digest(datetime(2026, 11, 28, 8, 0))
    assert 60 * 70 <= seconds <= 60 * 71


def test_seconds_until_digest_after_the_time_waits_for_tomorrow():
    seconds = seconds_until_digest(datetime(2026, 11, 28, 12, 0))
    assert 20 * 3600 < seconds < 24 * 3600
