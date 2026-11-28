"""Cross-shop duplicates: the same model must not look like three products."""

from sneaker_bot.services.duplicates import find_groups, model_key, render_comparison
from sneaker_bot.services.offers import Offer


def make(shop, title, price="200 BYN", url="u"):
    return Offer(shop=shop, title=title, price=price, url=url)


def test_model_key_ignores_colours_and_sizes():
    assert model_key("Nike Air Max 90 Essential Black") == "nike air max 90"
    assert model_key("Nike Air Max 90 Essential") == "nike air max 90"
    assert model_key("Nike Air Max 90 Essential 42") == "nike air max 90"


def test_model_key_keeps_the_model_number():
    assert "90" in model_key("Nike Air Max 90")


def test_model_key_rejects_short_names():
    assert model_key("Nike") == ""
    assert model_key("") == ""


def test_same_model_in_two_shops_is_a_group():
    offers = [
        make("bunt.by", "Nike Air Max 90 Essential"),
        make("kufar.by", "Nike Air Max 90 Essential Black", "210 BYN"),
    ]
    groups = find_groups(offers)
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_one_shop_alone_is_not_a_group():
    offers = [
        make("bunt.by", "Nike Air Max 90"),
        make("bunt.by", "Nike Air Max 90 Essential"),
    ]
    assert find_groups(offers) == []


def test_different_models_do_not_merge():
    offers = [
        make("bunt.by", "Nike Air Max 90"),
        make("kufar.by", "Nike Air Max 95"),
    ]
    assert find_groups(offers) == []


def test_comparison_names_the_shops_with_prices():
    offers = [
        make("bunt.by", "Nike Air Max 90", "340 BYN", "https://bunt/1"),
        make("kufar.by", "Nike Air Max 90 белый", "210 BYN", "https://kufar/1"),
    ]
    text = render_comparison(offers)
    assert "Одна модель в разных магазинах" in text
    assert "kufar.by</a> 210 BYN" in text
    assert "bunt.by</a> 340 BYN" in text


def test_comparison_is_empty_without_duplicates():
    assert render_comparison([make("bunt.by", "Nike Air Max 90")]) == ""


def test_comparison_lists_the_cheapest_first():
    offers = [
        make("bunt.by", "adidas Samba OG", "400 BYN"),
        make("kufar.by", "adidas Samba OG black", "150 BYN"),
    ]
    text = render_comparison(offers)
    assert text.index("kufar.by") < text.index("bunt.by")


def test_sku_after_the_model_number_is_ignored():
    assert model_key("Кроссовки Nike Air Max 90 CN8490-100") == "nike air max 90"
    assert model_key("Nike Air Max 90 W Black") == "nike air max 90"


def test_names_without_a_number_are_compared_whole():
    assert model_key("adidas Samba OG") == "adidas samba og"
    assert model_key("adidas Samba OG brown") == "adidas samba og"


def test_display_name_drops_colours_fits_and_sizes():
    from sneaker_bot.services.duplicates import display_name

    assert display_name("Nike Air Max 90 W Black") == "Nike Air Max 90"
    assert display_name("Кроссовки Nike Air Max 90 42") == "Nike Air Max 90"


def test_display_name_keeps_a_name_with_nothing_to_drop():
    from sneaker_bot.services.duplicates import display_name

    assert display_name("Air Jordan 1 Low") == "Air Jordan 1 Low"
