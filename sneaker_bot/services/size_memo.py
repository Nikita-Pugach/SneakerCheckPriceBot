"""A remembered foot length per user: the size tab can show it next time."""

import os
import sqlite3
from datetime import UTC, datetime

DEFAULT_PATH = os.getenv("DB_PATH", os.path.join("data", "bot.db"))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS size_memos (
    user_id    INTEGER PRIMARY KEY,
    foot_cm    REAL NOT NULL,
    gender     TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _connect(path: str | None = None) -> sqlite3.Connection:
    target = path or DEFAULT_PATH
    parent = os.path.dirname(os.path.abspath(target))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = sqlite3.connect(target, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.executescript(_SCHEMA)
    return connection


def save(
    user_id: int,
    foot_cm: float,
    gender: str,
    path: str | None = None,
) -> None:
    """Store one memo per user; a second visit replaces the first."""
    with _connect(path) as connection:
        connection.execute(
            "INSERT INTO size_memos (user_id, foot_cm, gender, updated_at)"
            " VALUES (?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            " foot_cm = excluded.foot_cm,"
            " gender = excluded.gender,"
            " updated_at = excluded.updated_at",
            (
                user_id,
                foot_cm,
                gender,
                datetime.now(UTC).isoformat(timespec="seconds"),
            ),
        )


def get(user_id: int, path: str | None = None) -> dict | None:
    with _connect(path) as connection:
        row = connection.execute(
            "SELECT foot_cm, gender, updated_at FROM size_memos WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def delete(user_id: int, path: str | None = None) -> int:
    with _connect(path) as connection:
        cursor = connection.execute(
            "DELETE FROM size_memos WHERE user_id = ?", (user_id,)
        )
        return int(cursor.rowcount or 0)
