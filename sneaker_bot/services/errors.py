"""A readable Telegram message for an unhandled crash."""

import html
import traceback

MAX_LENGTH = 3500


def crash_text(exc: BaseException, tb: str | None = None) -> str:
    """Short headline plus the tail of the traceback, safe for parse_mode=HTML."""
    details = (tb if tb is not None else traceback.format_exc()).strip().splitlines()
    tail = "\n".join(details[-6:]) if details else "no traceback"

    message = (
        "⚠️ <b>Бот упал</b>\n"
        f"<code>{html.escape(type(exc).__name__)}: {html.escape(str(exc))}</code>\n"
        f"<pre>{html.escape(tail)}</pre>"
    )
    if len(message) > MAX_LENGTH:
        message = message[: MAX_LENGTH - 1] + "…"
    return message
