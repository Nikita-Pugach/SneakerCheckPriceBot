"""The main menu: no placeholders, no links out of Telegram."""

from sneaker_bot.handlers.help_command import HELP_TEXT
from sneaker_bot.menu.head_menu import head_menu


def callbacks() -> list[str]:
    return [
        button.callback_data
        for row in head_menu.inline_keyboard
        for button in row
        if button.callback_data
    ]


def urls() -> list[str]:
    return [
        button.url
        for row in head_menu.inline_keyboard
        for button in row
        if button.url
    ]


def test_menu_has_the_working_actions():
    data = callbacks()
    assert "know_button" in data
    assert "news_button" in data
    assert "history_button" in data
    assert "help_button" in data


def test_the_order_placeholder_is_gone():
    assert "order_button" not in callbacks()


def test_menu_does_not_send_users_out_of_telegram():
    assert urls() == []


def test_help_text_has_no_external_links():
    assert "http://" not in HELP_TEXT
    assert "https://" not in HELP_TEXT


def test_every_row_has_at_most_two_buttons():
    assert all(len(row) <= 2 for row in head_menu.inline_keyboard)
