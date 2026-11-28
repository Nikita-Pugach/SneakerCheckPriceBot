"""Reach tracking: /start visitors and the numbers behind /stats."""

import pytest

from sneaker_bot.services import history


@pytest.fixture()
def db(tmp_path):
    path = str(tmp_path / "users.db")
    history.init(path)
    return path


def test_first_visit_is_recorded(db):
    history.touch_user(1, username="niko", first_name="Nikita", path=db)
    data = history.stats(path=db)
    assert data["users_total"] == 1
    assert data["starts_total"] == 1


def test_repeat_visits_count_but_do_not_duplicate_the_user(db):
    history.touch_user(1, path=db)
    history.touch_user(1, path=db)
    history.touch_user(1, path=db)
    data = history.stats(path=db)
    assert data["users_total"] == 1
    assert data["starts_total"] == 3


def test_two_people_are_two_users(db):
    history.touch_user(1, path=db)
    history.touch_user(2, path=db)
    assert history.stats(path=db)["users_total"] == 2


def test_new_user_today_is_counted(db):
    history.touch_user(1, path=db)
    assert history.stats(path=db)["users_today"] == 1


def test_stats_count_searches_and_searchers(db):
    history.touch_user(1, path=db)
    history.touch_user(2, path=db)
    history.save_search(1, "nike", found=3, min_price=100, path=db)
    history.save_search(1, "nike", found=2, min_price=90, path=db)
    history.save_search(2, "adidas", found=1, min_price=50, path=db)

    data = history.stats(path=db)
    assert data["searches_total"] == 3
    assert data["users_with_searches"] == 2
    assert data["searches_today"] == 3


def test_top_queries_are_sorted_by_count(db):
    for _ in range(2):
        history.save_search(1, "nike", path=db)
    history.save_search(1, "adidas", path=db)

    top = history.stats(path=db)["top_queries"]
    assert top[0] == ("nike", 2)
    assert top[1] == ("adidas", 1)
