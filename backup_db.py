"""A consistent copy of the bot database, kept for two weeks.

Plain file copy is not safe while the bot is writing: SQLite runs in WAL mode,
so a copy can catch a half-written page. The backup API takes a consistent
snapshot without stopping the bot.
"""

import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", "data/bot.db"))
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", "data/backups"))
KEEP_DAYS = 14
PREFIX = "bot-"


def prune(directory: Path, keep_days: int = KEEP_DAYS) -> int:
    """Delete snapshots older than `keep_days`; returns how many were removed."""
    cutoff = datetime.now() - timedelta(days=keep_days)
    removed = 0
    for old in directory.glob(f"{PREFIX}*.db"):
        stamp = old.stem[len(PREFIX):]
        try:
            moment = datetime.strptime(stamp, "%Y-%m-%d")
        except ValueError:
            continue
        if moment < cutoff:
            old.unlink(missing_ok=True)
            removed += 1
    return removed


def main() -> int:
    if not DB_PATH.exists():
        print(f"нет базы: {DB_PATH}")
        return 1

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target_path = BACKUP_DIR / f"{PREFIX}{datetime.now():%Y-%m-%d}.db"

    source = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    target = sqlite3.connect(target_path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()

    removed = prune(BACKUP_DIR)
    size_kb = target_path.stat().st_size / 1024
    total = len(list(BACKUP_DIR.glob(f"{PREFIX}*.db")))
    print(f"бэкап: {target_path} ({size_kb:.0f} КБ)")
    print(f"копий в папке: {total}, удалено старых: {removed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
