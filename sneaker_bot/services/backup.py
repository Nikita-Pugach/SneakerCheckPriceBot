"""Consistent database snapshots, kept for two weeks."""

import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", "data/bot.db"))
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", "data/backups"))
KEEP_DAYS = 14
PREFIX = "bot-"


def prune(directory: Path | None = None, keep_days: int = KEEP_DAYS) -> int:
    """Delete snapshots older than `keep_days`; returns how many were removed."""
    target = directory or BACKUP_DIR
    cutoff = datetime.now() - timedelta(days=keep_days)
    removed = 0
    for old in target.glob(f"{PREFIX}*.db"):
        stamp = old.stem[len(PREFIX):]
        try:
            moment = datetime.strptime(stamp, "%Y-%m-%d")
        except ValueError:
            continue
        if moment < cutoff:
            old.unlink(missing_ok=True)
            removed += 1
    return removed


def make_backup(
    db_path: Path | None = None,
    backup_dir: Path | None = None,
) -> tuple[Path, int]:
    """Take one consistent snapshot and return (path, removed_old).

    A plain copy is not safe: the bot writes in WAL mode, so a copy can catch a
    half-written page. The SQLite backup API does not stop the running bot.
    """
    source_path = db_path or DB_PATH
    target_dir = backup_dir or BACKUP_DIR
    if not source_path.exists():
        raise FileNotFoundError(f"нет базы: {source_path}")

    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{PREFIX}{datetime.now():%Y-%m-%d}.db"

    source = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
    target = sqlite3.connect(target_path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()

    return target_path, prune(target_dir)
