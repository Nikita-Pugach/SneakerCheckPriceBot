"""build_query turns the three FSM answers into a search string."""

import pytest

from sneaker_bot.services.search_query import (
    build_query,
    extract_size,
    matches_title,
    title_tokens,
)


@pytest.mark.parametrize(
    "brand, model, size, expected",
    [
        ("nike", "", "", "nike"),
        ("nike", "air max", "", "nike air max"),
        ("nike", "air max", "42", "nike air max 42"),
        ("nike", "", "42", "nike 42"),
        # "show everything" stores an empty model, "no" means size does not matter
        ("nike", "", "нет", "nike"),
        ("nike", "air max", "нет", "nike air max"),
        ("nike", "air max", "НЕТ", "nike air max"),
        ("  nike  ", "  air max  ", "  42  ", "nike air max 42"),
        ("", "", "", ""),
    ],
)
def test_build_query(brand, model, size, expected):
    assert build_query(brand, model, size) == expected


def test_size_is_not_a_title_token():
    assert title_tokens("nike air max 42") == ["nike", "air", "max"]


def test_decimal_sizes_are_dropped_too():
    assert title_tokens("adidas samba 44,5") == ["adidas", "samba"]
    assert title_tokens("adidas samba 44.5") == ["adidas", "samba"]


def test_two_digit_model_numbers_stay():
    # "90" is part of the model name, not a shoe size.
    assert title_tokens("nike air max 90") == ["nike", "air", "max", "90"]


def test_extract_size_reads_a_decimal_size():
    assert extract_size("nike air max 42.5") == 42.5
    assert extract_size("adidas samba 42,5") == 42.5


def test_extract_size_ignores_model_numbers_and_missing_sizes():
    assert extract_size("nike air max 90") is None
    assert extract_size("nike air max") is None
    assert extract_size("") is None


def test_every_token_must_match():
    assert matches_title("Nike Air Max 90 Essential", ["nike", "air max"])
    assert not matches_title("Nike Dunk Low", ["nike", "air max"])


def test_no_tokens_matches_everything():
    assert matches_title("anything at all", [])


def test_matching_ignores_case():
    assert matches_title("NIKE DUNK LOW", ["nike", "dunk"])
