"""Stored price watches: limits, duplicates, pause and state updates."""

import pytest

from sneaker_bot.services import subscriptions


@pytest.fixture()
def db(tmp_path):
    path = str(tmp_path / "subs.db")
    subscriptions.add(0, "warmup", path=path)
    subscriptions.delete(1, 0, path=path)
    return path


def test_add_and_list(db):
    subscriptions.add(1, "nike air max 90", max_price=300, city="Минск", path=db)
    rows = subscriptions.list_for_user(1, path=db)
    assert len(rows) == 1
    assert rows[0]["query"] == "nike air max 90"
    assert rows[0]["max_price"] == 300
    assert rows[0]["city"] == "Минск"


def test_duplicate_is_refused(db):
    subscriptions.add(1, "nike", path=db)
    with pytest.raises(ValueError):
        subscriptions.add(1, "nike", path=db)


def test_same_query_with_other_filters_is_allowed(db):
    subscriptions.add(1, "nike", max_price=300, path=db)
    subscriptions.add(1, "nike", max_price=500, path=db)
    assert len(subscriptions.list_for_user(1, path=db)) == 2


def test_limit_is_three(db):
    for price in (100, 200, 300):
        subscriptions.add(1, f"nike {price}", path=db)
    with pytest.raises(ValueError):
        subscriptions.add(1, "nike 400", path=db)


def test_deleting_frees_a_slot(db):
    for price in (100, 200, 300):
        subscriptions.add(1, f"nike {price}", path=db)
    first = subscriptions.list_for_user(1, path=db)[0]
    assert subscriptions.delete(first["id"], 1, path=db)
    subscriptions.add(1, "nike 400", path=db)
    assert len(subscriptions.list_for_user(1, path=db)) == 3


def test_pause_and_resume(db):
    subscription_id = subscriptions.add(1, "nike", path=db)
    subscriptions.set_active(subscription_id, 1, False, path=db)
    assert subscriptions.active_for_user(1, path=db) == []

    subscriptions.set_active(subscription_id, 1, True, path=db)
    assert len(subscriptions.active_for_user(1, path=db)) == 1


def test_paused_subscription_can_be_resumed_by_adding_again(db):
    subscription_id = subscriptions.add(1, "nike", path=db)
    subscriptions.set_active(subscription_id, 1, False, path=db)
    again = subscriptions.add(1, "nike", path=db)
    assert again == subscription_id
    assert subscriptions.get(subscription_id, path=db)["active"] == 1


def test_other_users_cannot_delete(db):
    subscription_id = subscriptions.add(1, "nike", path=db)
    assert not subscriptions.delete(subscription_id, 2, path=db)
    assert subscriptions.get(subscription_id, path=db) is not None


def test_state_is_saved(db):
    subscription_id = subscriptions.add(1, "nike", path=db)
    subscriptions.update_state(subscription_id, 210.0, ["a", "b"], path=db)
    row = subscriptions.get(subscription_id, path=db)
    assert row["last_min"] == 210.0
    assert subscriptions.url_list(row) == ["a", "b"]
    assert row["last_checked"]


def test_notified_flag_sets_timestamp(db):
    subscription_id = subscriptions.add(1, "nike", path=db)
    subscriptions.update_state(subscription_id, 200.0, ["a"], path=db, notified=True)
    assert subscriptions.get(subscription_id, path=db)["last_notified"]


def test_describe_mentions_filters_and_price(db):
    subscription_id = subscriptions.add(
        1, "nike", max_price=300, condition="used", city="Минск", path=db
    )
    subscriptions.update_state(subscription_id, 210.0, [], path=db)
    text = subscriptions.describe(subscriptions.get(subscription_id, path=db))
    assert "nike" in text
    assert "до 300" in text
    assert "б/у" in text
    assert "Минск" in text
    assert "было 210 BYN" in text


def test_target_price_is_stored_and_described(db):
    subscription_id = subscriptions.add(1, "nike", target_price=250, path=db)
    row = subscriptions.get(subscription_id, path=db)
    assert row["target_price"] == 250
    assert "цель 250" in subscriptions.describe(row)


def test_schema_gets_the_target_column_on_an_old_database(tmp_path):
    import sqlite3

    path = str(tmp_path / "old.db")
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE subscriptions ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,"
        " query TEXT NOT NULL, max_price REAL, condition TEXT, city TEXT,"
        " last_min REAL, last_urls TEXT NOT NULL DEFAULT '', last_checked TEXT,"
        " last_notified TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)"
    )
    connection.commit()
    connection.close()

    subscriptions.add(1, "nike", target_price=200, path=path)
    assert subscriptions.list_for_user(1, path=path)[0]["target_price"] == 200
