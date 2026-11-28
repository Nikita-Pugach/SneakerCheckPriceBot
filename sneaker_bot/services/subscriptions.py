"""Saved price watches: who follows which query, and what it looked like last time."""

import os
import sqlite3
from datetime import datetime, timezone

DEFAULT_PATH = os.getenv("DB_PATH", os.path.join("data", "bot.db"))

MAX_PER_USER = 3

_SCHEMA = """
CREATE TABLE IF NOT EXISTS subscriptions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    query         TEXT    NOT NULL,
    max_price     REAL,
    condition     TEXT,
    city          TEXT,
    last_min      REAL,
    last_urls     TEXT    NOT NULL DEFAULT '',
    last_checked  TEXT,
    last_notified TEXT,
    target_price  REAL,
    active        INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_subs_user ON subscriptions(user_id, id);
CREATE INDEX IF NOT EXISTS idx_subs_active ON subscriptions(active);
"""


def _connect(path: str | None = None) -> sqlite3.Connection:
    target = path or DEFAULT_PATH
    parent = os.path.dirname(os.path.abspath(target))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = sqlite3.connect(target, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.executescript(_SCHEMA)
    _migrate(connection)
    return connection


def _migrate(connection: sqlite3.Connection) -> None:
    """Add the columns introduced after the first release."""
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(subscriptions)").fetchall()
    }
    if "target_price" not in columns:
        connection.execute("ALTER TABLE subscriptions ADD COLUMN target_price REAL")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add(
    user_id: int,
    query: str,
    max_price: float | None = None,
    condition: str | None = None,
    city: str | None = None,
    target_price: float | None = None,
    limit: int = MAX_PER_USER,
    path: str | None = None,
) -> int:
    """Create a watch. Raises ValueError with a user-facing reason."""
    query = (query or "").strip()
    if not query:
        raise ValueError("Пустой запрос")

    with _connect(path) as connection:
        existing = connection.execute(
            "SELECT id, active FROM subscriptions WHERE user_id = ? AND query = ?"
            " AND IFNULL(max_price, -1) = IFNULL(?, -1)"
            " AND IFNULL(condition, '') = IFNULL(?, '')"
            " AND IFNULL(city, '') = IFNULL(?, '')",
            (user_id, query, max_price, condition, city),
        ).fetchone()
        if existing:
            if existing["active"]:
                raise ValueError("Такая подписка уже есть")
            connection.execute(
                "UPDATE subscriptions SET active = 1, target_price = ? WHERE id = ?",
                (target_price, existing["id"]),
            )
            return int(existing["id"])

        count = connection.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE user_id = ? AND active = 1",
            (user_id,),
        ).fetchone()[0]
        if count >= limit:
            raise ValueError(f"Больше {limit} подписок нельзя")

        cursor = connection.execute(
            "INSERT INTO subscriptions"
            " (user_id, query, max_price, condition, city, target_price, active, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
            (user_id, query, max_price, condition, city, target_price, _now()),
        )
        return int(cursor.lastrowid)


def list_for_user(user_id: int, path: str | None = None) -> list[dict]:
    with _connect(path) as connection:
        rows = connection.execute(
            "SELECT * FROM subscriptions WHERE user_id = ? ORDER BY id",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def active_for_user(user_id: int, path: str | None = None) -> list[dict]:
    return [row for row in list_for_user(user_id, path=path) if row.get("active")]


def all_active(path: str | None = None) -> list[dict]:
    with _connect(path) as connection:
        rows = connection.execute(
            "SELECT * FROM subscriptions WHERE active = 1 ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def get(subscription_id: int, path: str | None = None) -> dict | None:
    with _connect(path) as connection:
        row = connection.execute(
            "SELECT * FROM subscriptions WHERE id = ?", (subscription_id,)
        ).fetchone()
    return dict(row) if row else None


def delete(subscription_id: int, user_id: int, path: str | None = None) -> bool:
    with _connect(path) as connection:
        cursor = connection.execute(
            "DELETE FROM subscriptions WHERE id = ? AND user_id = ?",
            (subscription_id, user_id),
        )
        return bool(cursor.rowcount)


def set_active(subscription_id: int, user_id: int, active: bool, path: str | None = None) -> bool:
    with _connect(path) as connection:
        cursor = connection.execute(
            "UPDATE subscriptions SET active = ? WHERE id = ? AND user_id = ?",
            (1 if active else 0, subscription_id, user_id),
        )
        return bool(cursor.rowcount)


def update_state(
    subscription_id: int,
    last_min: float | None,
    urls: list[str],
    path: str | None = None,
    notified: bool = False,
) -> None:
    payload = ",".join(urls[-200:])
    with _connect(path) as connection:
        if notified:
            connection.execute(
                "UPDATE subscriptions SET last_min = ?, last_urls = ?,"
                " last_checked = ?, last_notified = ? WHERE id = ?",
                (last_min, payload, _now(), _now(), subscription_id),
            )
        else:
            connection.execute(
                "UPDATE subscriptions SET last_min = ?, last_urls = ?,"
                " last_checked = ? WHERE id = ?",
                (last_min, payload, _now(), subscription_id),
            )


def url_list(row: dict) -> list[str]:
    raw = (row.get("last_urls") or "").strip()
    return [part for part in raw.split(",") if part]


def describe(row: dict) -> str:
    """One line for the subscriptions screen."""
    parts = [row["query"]]
    if row.get("target_price"):
        parts.append(f"цель {int(row['target_price'])}")
    elif row.get("max_price"):
        parts.append(f"до {int(row['max_price'])}")
    if row.get("condition") == "used":
        parts.append("б/у")
    elif row.get("condition") == "new":
        parts.append("новые")
    if row.get("city"):
        parts.append(row["city"])
    if row.get("last_min") is not None:
        parts.append(f"было {int(row['last_min'])} BYN")
    if not row.get("active"):
        parts.append("пауза")
    return " · ".join(parts)
