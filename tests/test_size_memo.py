"""The size memo: one row per user, replaced on a second visit, removable."""

from sneaker_bot.services import size_memo


def test_round_trip(tmp_path):
    db = str(tmp_path / "bot.db")

    assert size_memo.get(1, path=db) is None
    size_memo.save(1, 27.0, "men", path=db)

    memo = size_memo.get(1, path=db)
    assert memo["foot_cm"] == 27.0
    assert memo["gender"] == "men"
    assert memo["updated_at"]


def test_a_second_visit_replaces_the_memo(tmp_path):
    db = str(tmp_path / "bot.db")
    size_memo.save(1, 27.0, "men", path=db)
    size_memo.save(1, 25.5, "women", path=db)

    memo = size_memo.get(1, path=db)
    assert memo["foot_cm"] == 25.5
    assert memo["gender"] == "women"


def test_users_do_not_share_a_memo(tmp_path):
    db = str(tmp_path / "bot.db")
    size_memo.save(1, 27.0, "men", path=db)
    size_memo.save(2, 23.0, "women", path=db)

    assert size_memo.get(1, path=db)["foot_cm"] == 27.0
    assert size_memo.get(2, path=db)["foot_cm"] == 23.0


def test_delete_removes_only_that_user(tmp_path):
    db = str(tmp_path / "bot.db")
    size_memo.save(1, 27.0, "men", path=db)
    size_memo.save(2, 23.0, "women", path=db)

    assert size_memo.delete(1, path=db) == 1
    assert size_memo.get(1, path=db) is None
    assert size_memo.get(2, path=db) is not None
    assert size_memo.delete(1, path=db) == 0
