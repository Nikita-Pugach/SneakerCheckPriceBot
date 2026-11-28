"""The /stats screen: readable text, owner-only access."""

import os

from sneaker_bot.handlers.stats_command import build_stats_text, is_owner

DATA = {
    "users_total": 12,
    "users_today": 3,
    "users_week": 8,
    "starts_total": 27,
    "users_with_searches": 9,
    "searches_total": 31,
    "searches_today": 5,
    "top_queries": [("nike dunk 44", 4), ("nike", 2)],
}


def test_text_shows_reach_and_activity():
    text = build_stats_text(DATA)
    assert "Открывали бота: <b>12</b>" in text
    assert "Искали цены: <b>9</b>" in text
    assert "Поисков всего: 31" in text
    assert "4x nike dunk 44" in text


def test_text_survives_empty_stats():
    text = build_stats_text({"users_total": 0})
    assert "Открывали бота" in text
    assert "Частые запросы" not in text


def test_owner_check(monkeypatch):
    monkeypatch.setenv("ADMIN_ID", "646860958")
    assert is_owner(646860958)
    assert not is_owner(1)


def test_no_admin_id_means_nobody_is_owner(monkeypatch):
    monkeypatch.delenv("ADMIN_ID", raising=False)
    assert not is_owner(1)


def test_non_owner_is_refused(monkeypatch):
    monkeypatch.setenv("ADMIN_ID", "646860958")
    assert not os.environ.get("SOMETHING_UNRELATED")
    assert is_owner(646860958) and not is_owner(999)
