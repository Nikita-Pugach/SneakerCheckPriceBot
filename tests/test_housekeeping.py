"""History pruning and the order of the daily housekeeping steps."""

import asyncio

import pytest

from sneaker_bot.services import history, housekeeping


@pytest.fixture()
def db(tmp_path):
    path = str(tmp_path / "history.db")
    history.init(path)
    return path


def test_only_the_newest_searches_are_kept_per_user(db):
    for index in range(105):
        history.save_search(1, f"nike {index}", path=db)
    history.save_search(2, "adidas", path=db)

    removed = history.prune_searches(keep=100, path=db)

    assert removed == 5
    assert len(history.recent(1, limit=500, path=db)) == 100
    assert len(history.recent(2, limit=500, path=db)) == 1


def test_pruning_under_the_limit_changes_nothing(db):
    for index in range(10):
        history.save_search(1, f"nike {index}", path=db)

    assert history.prune_searches(keep=100, path=db) == 0
    assert len(history.recent(1, limit=500, path=db)) == 10


def test_housekeeping_runs_the_steps_in_order(monkeypatch):
    calls = []

    async def fake_health(bot):
        calls.append("health")
        return ["issue"]

    def fake_prune(keep):
        calls.append("prune")
        return 3

    def fake_backup():
        calls.append("backup")
        from pathlib import Path
        return Path("bot-2026-12-05.db"), 1

    monkeypatch.setattr(housekeeping.health, "run_check", fake_health)
    monkeypatch.setattr(housekeeping.history, "prune_searches", fake_prune)
    monkeypatch.setattr(housekeeping.backup, "make_backup", fake_backup)

    result = asyncio.run(housekeeping.run_once(object()))

    assert calls == ["health", "prune", "backup"]
    assert result["issues"] == ["issue"]
    assert result["searches_removed"] == 3
    assert result["backup"] == "bot-2026-12-05.db"
