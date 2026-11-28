"""Crash reports must be short, readable and HTML-safe."""

from sneaker_bot.services.errors import MAX_LENGTH, crash_text


def test_text_contains_the_exception_type_and_message():
    text = crash_text(ValueError("bad config"), tb="Traceback (most recent call last):\n  ...\nValueError: bad config")
    assert "Бот упал" in text
    assert "ValueError" in text
    assert "bad config" in text


def test_html_is_escaped():
    text = crash_text(RuntimeError("<script>&"), tb="RuntimeError: <script>&")
    assert "&lt;script&gt;" in text
    assert "&amp;" in text
    assert "<script>" not in text


def test_only_the_tail_of_the_traceback_is_kept():
    tb = "\n".join(f"frame {index}" for index in range(50)) + "\nRuntimeError: boom"
    text = crash_text(RuntimeError("boom"), tb=tb)
    assert "frame 49" in text
    assert "frame 10" not in text


def test_message_is_never_longer_than_the_limit():
    tb = "\n".join("x" * 100 for _ in range(200))
    text = crash_text(RuntimeError("boom"), tb=tb)
    assert len(text) <= MAX_LENGTH


def test_missing_traceback_still_produces_text():
    text = crash_text(RuntimeError("boom"), tb="")
    assert "no traceback" in text
