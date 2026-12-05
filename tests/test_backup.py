"""Database backups: old snapshots are pruned, new ones are real copies."""

import sqlite3
from datetime import datetime, timedelta

from backup_db import KEEP_DAYS, PREFIX, prune


def make(path, day):
    path.write_bytes(b"x")
    return path


def test_old_snapshots_are_removed(tmp_path):
    old = tmp_path / f"{PREFIX}{(datetime.now() - timedelta(days=KEEP_DAYS + 2)):%Y-%m-%d}.db"
    fresh = tmp_path / f"{PREFIX}{datetime.now():%Y-%m-%d}.db"
    make(old, 0)
    make(fresh, 0)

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

    target_path = tmp_path / "copy.db"
    target = sqlite3.connect(target_path)
    source.backup(target)
    target.close()
    source.close()

    copy = sqlite3.connect(target_path)
    assert copy.execute("SELECT user_id FROM users").fetchone()[0] == 1
    copy.close()
