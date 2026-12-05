"""Database backups: old snapshots are pruned, new ones are real copies."""

import sqlite3
from datetime import datetime, timedelta

from sneaker_bot.services.backup import KEEP_DAYS, PREFIX, make_backup, prune


def test_old_snapshots_are_removed(tmp_path):
    old = tmp_path / f"{PREFIX}{(datetime.now() - timedelta(days=KEEP_DAYS + 2)):%Y-%m-%d}.db"
    fresh = tmp_path / f"{PREFIX}{datetime.now():%Y-%m-%d}.db"
    old.write_bytes(b"x")
    fresh.write_bytes(b"x")

    removed = prune(tmp_path)

    assert removed == 1
    assert not old.exists()
    assert fresh.exists()


def test_unrelated_files_are_ignored(tmp_path):
    other = tmp_path / "notes.txt"
    other.write_text("keep me")

    assert prune(tmp_path) == 0
    assert other.exists()


def test_snapshot_is_a_working_database(tmp_path):
    source_path = tmp_path / "bot.db"
    source = sqlite3.connect(source_path)
    source.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY)")
    source.execute("INSERT INTO users (user_id) VALUES (1)")
    source.commit()
    source.close()

    target_path, removed = make_backup(source_path, tmp_path / "backups")

    assert removed == 0
    copy = sqlite3.connect(target_path)
    assert copy.execute("SELECT user_id FROM users").fetchone()[0] == 1
    copy.close()


def test_missing_database_is_reported(tmp_path):
    try:
        make_backup(tmp_path / "missing.db", tmp_path / "backups")
    except FileNotFoundError:
        pass
    else:  # pragma: no cover - the call must raise
        raise AssertionError("expected FileNotFoundError")
