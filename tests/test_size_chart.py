"""Size tables: the published values, the nearest lookup, and the input parser."""

from sneaker_bot.handlers.size_button import parse_foot, parse_foot_cm, render_sizes
from sneaker_bot.services.size_chart import (
    BRANDS,
    search_size,
    size_for,
    sizes_for_brand,
    table_for,
)


def test_every_brand_has_a_chart():
    assert len(BRANDS) == 12
    assert len(table_for("men", 27.0)) == 12
    assert len(table_for("women", 25.0)) == 12


def test_27_cm_in_men_tables():
    assert size_for("Nike", "men", 27.0) == "42.5"
    assert size_for("Jordan", "men", 27.0) == "42.5"
    assert size_for("Adidas", "men", 27.0) == "42⅔"
    assert size_for("Puma", "men", 27.0) == "42"
    assert size_for("New Balance", "men", 27.0) == "42.5"
    assert size_for("Reebok", "men", 27.0) == "42"
    assert size_for("Vans", "men", 27.0) == "42"
    assert size_for("Mizuno", "men", 27.0) == "42"
    assert size_for("Under Armour", "men", 27.0) == "42.5"
    assert size_for("Saucony", "men", 27.0) == "42.5"


def test_jordan_uses_nike_sizes():
    for centimetres in (25.0, 27.0, 27.5, 30.0):
        assert size_for("Jordan", "men", centimetres) == size_for(
            "Nike", "men", centimetres
        )
        assert size_for("Jordan", "women", centimetres) == size_for(
            "Nike", "women", centimetres
        )


def test_mizuno_and_saucony_share_the_men_and_women_columns():
    for brand in ("Mizuno", "Saucony"):
        for centimetres in (24.0, 27.0, 27.5, 30.0):
            assert size_for(brand, "men", centimetres) == size_for(
                brand, "women", centimetres
            )


def test_under_armour_at_27_5():
    assert size_for("Under Armour", "men", 27.5) == "43"


def test_brand_sizes_are_in_range_and_ordered():
    nike = sizes_for_brand("Nike")
    assert nike[0] == "39"
    assert nike[-1] == "46"
    assert "42.5" in nike

    adidas = sizes_for_brand("Adidas")
    assert "42⅔" in adidas
    assert "42.5" not in adidas


def test_unknown_brand_falls_back_to_whole_sizes():
    assert sizes_for_brand("Zzz") == [str(size) for size in range(39, 47)]


def test_search_size_rounds_adidas_thirds_down():
    assert search_size("42⅔") == "42.5"
    assert search_size("43⅓") == "43"
    assert search_size("42.5") == "42.5"
    assert search_size("42") == "42"


def test_reebok_is_not_a_full_size_above_the_others():
    assert size_for("Reebok", "men", 27.5) == "42.5"
    assert size_for("Nike", "men", 27.5) == "43"


def test_25_cm_in_women_tables():
    assert size_for("Nike", "women", 25.0) == "39"
    assert size_for("Adidas", "women", 25.0) == "40"


def test_a_chart_that_does_not_cover_the_length_returns_none():
    assert size_for("Puma", "women", 30.0) is None
    assert size_for("Vans", "men", 23.0) is None


def test_a_tie_goes_to_the_larger_size():
    # 31.0 sits between Converse 30.5 (46.5) and 31.5 (48).
    assert size_for("Converse", "men", 31.0) == "48"


def test_parse_accepts_comma_dot_and_units():
    assert parse_foot_cm("27") == 27.0
    assert parse_foot_cm("27,5 см") == 27.5
    assert parse_foot_cm("27.5cm") == 27.5


def test_parse_rounds_to_half_a_centimetre():
    assert parse_foot_cm("27.3") == 27.5
    assert parse_foot_cm("27.2") == 27.0


def test_parse_keeps_the_entered_value():
    assert parse_foot("27,3") == (27.3, 27.5)
    assert parse_foot("27.5") == (27.5, 27.5)
    assert parse_foot("abc") is None


def test_parse_rejects_junk_and_out_of_range():
    for text in ("", "abc", "20", "34", "100"):
        assert parse_foot_cm(text) is None


def test_rendered_message_has_the_table_and_the_caveat():
    text = render_sizes(27.0, "men")
    assert "Стопа: <b>27 см</b> · мужской" in text
    assert "Nike" in text
    assert "42.5" in text
    assert "ориентир" in text.lower()


def test_rendered_message_explains_rounding():
    text = render_sizes(27.5, "men", entered_cm=27.3)
    assert "Ввели 27,3 см, округлил до 27,5 см." in text


def test_rendered_message_is_quiet_without_rounding():
    assert "округлил" not in render_sizes(27.5, "men")
    assert "округлил" not in render_sizes(27.5, "men", entered_cm=27.5)
