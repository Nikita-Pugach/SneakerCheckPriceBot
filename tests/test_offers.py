"""Offers: filters and rendering under them."""

from sneaker_bot.menu.results_menu import CITY_MINSK, results_menu
from sneaker_bot.services.offers import (
    CONDITION_NEW,
    CONDITION_USED,
    FILTERED_OUT,
    NOT_FOUND,
    Offer,
    apply_filters,
    render,
)


def make(shop="kufar.by", title="Кроссовки", price="250 BYN", condition="", region=""):
    return Offer(shop=shop, title=title, price=price, url="https://x/1", condition=condition, region=region)


def test_price_cap_keeps_cheaper_offers():
    offers = [make(price="150 BYN"), make(price="300 BYN")]
    kept = apply_filters(offers, max_price=200)
    assert [offer.price for offer in kept] == ["150 BYN"]


def test_unpriced_offers_are_dropped():
    offers = [make(price="—"), make(price="ошибка"), make(price="100 BYN")]
    assert len(apply_filters(offers)) == 1


def test_condition_filter_used_only():
    offers = [
        make(title="new one", condition=CONDITION_NEW),
        make(title="used one", condition=CONDITION_USED),
    ]
    kept = apply_filters(offers, condition="used")
    assert [offer.title for offer in kept] == ["used one"]


def test_condition_filter_new_only():
    offers = [
        make(title="new one", condition=CONDITION_NEW),
        make(title="used one", condition=CONDITION_USED),
    ]
    kept = apply_filters(offers, condition="new")
    assert [offer.title for offer in kept] == ["new one"]


def test_unknown_condition_is_dropped_when_filtering():
    offers = [make(condition=""), make(condition=CONDITION_NEW)]
    assert len(apply_filters(offers, condition="new")) == 1


def test_price_and_condition_are_combined():
    offers = [
        make(price="100 BYN", condition=CONDITION_USED),
        make(price="900 BYN", condition=CONDITION_USED),
        make(price="100 BYN", condition=CONDITION_NEW),
    ]
    kept = apply_filters(offers, max_price=200, condition="used")
    assert len(kept) == 1


def test_empty_input_gives_not_found():
    assert render([]) == NOT_FOUND


def test_filters_that_remove_everything_explain_themselves():
    text = render([make(price="900 BYN")], max_price=100)
    assert text == FILTERED_OUT


def test_used_and_region_are_shown_next_to_the_title():
    offers = [make(price="200 BYN", condition=CONDITION_USED, region="Минск")]
    text = render(offers)
    assert "Кроссовки · б/у, Минск" in text


def test_new_offers_are_not_labelled():
    offers = [make(price="200 BYN", condition=CONDITION_NEW)]
    text = render(offers)
    assert "Кроссовки\n" in text


def test_price_drop_is_reported():
    offers = [make(price="180 BYN")]
    text = render(offers, previous_min=250)
    assert "📉 Подешевело на 70 BYN" in text


def test_price_growth_is_reported():
    offers = [make(price="280 BYN")]
    text = render(offers, previous_min=250)
    assert "📈 Подорожало на 30 BYN" in text


def test_same_price_has_no_delta_line():
    text = render([make(price="250 BYN")], previous_min=250)
    assert "Подешевело" not in text
    assert "Подорожало" not in text


def test_filters_keep_the_summary_of_the_visible_offers_only():
    offers = [make(price="100 BYN"), make(price="900 BYN")]
    text = render(offers, max_price=200)
    assert "Минимум: 100 BYN" in text
    assert "1 предложение" in text


def test_offers_survive_a_round_trip_through_a_dict():
    offer = make(price="250 BYN", condition=CONDITION_USED, region="Гомель")
    restored = Offer.from_dict(offer.to_dict())
    assert restored == offer


def test_limit_footer_reports_how_much_is_hidden():
    offers = [make(title=f"item {index}", price=f"{100 + index} BYN") for index in range(10)]
    text = render(offers, limit=6)
    assert "Показано 1-6 из 10." in text


def test_offset_shows_the_next_page_and_continues_numbering():
    offers = [make(title=f"item {index}", price=f"{100 + index} BYN") for index in range(10)]
    text = render(offers, limit=6, offset=6)
    assert "7. item 6" in text
    assert "Показано 7-10 из 10." in text
    assert "1. item 0" not in text


def test_titles_and_regions_are_escaped():
    offer = make(title="Nike <Air> & Force", region="Минск & область")
    text = render([offer])
    assert "&lt;Air&gt;" in text
    assert "&amp;" in text


def test_summary_counts_all_offers_not_only_the_visible_page():
    offers = [make(title=f"item {index}", price=f"{100 + index} BYN") for index in range(10)]
    text = render(offers, limit=6)
    assert "Минимум: 100 BYN" in text
    assert "10 предложений" in text


def test_no_footer_when_everything_is_visible():
    offers = [make(title=f"item {index}", price="100 BYN") for index in range(3)]
    text = render(offers, limit=6)
    assert "Показано" not in text


def test_size_note_is_appended_at_the_end():
    text = render([make(price="200 BYN")], size_note="note")
    assert text.endswith("note")



def test_city_filter_keeps_only_the_matching_marketplace_offers():
    minsk = Offer(shop="kufar.by", title="Minsk pair", price="200 BYN", url="u1", region="Минск")
    gomel = Offer(shop="kufar.by", title="Gomel pair", price="200 BYN", url="u2", region="Гомель")
    kept = apply_filters([minsk, gomel], city="Минск")
    assert [offer.title for offer in kept] == ["Minsk pair"]


def test_city_filter_keeps_shops_that_have_no_region():
    shop = Offer(shop="bunt.by", title="Shop pair", price="300 BYN", url="u1")
    kufar = Offer(shop="kufar.by", title="Gomel pair", price="200 BYN", url="u2", region="Гомель")
    kept = apply_filters([shop, kufar], city="Минск")
    assert [offer.title for offer in kept] == ["Shop pair"]


def test_city_filter_is_case_insensitive():
    offer = Offer(shop="kufar.by", title="pair", price="200 BYN", url="u", region="минск")
    assert len(apply_filters([offer], city="Минск")) == 1


def test_no_city_means_everywhere():
    offers = [
        Offer(shop="kufar.by", title="a", price="200 BYN", url="u1", region="Минск"),
        Offer(shop="kufar.by", title="b", price="200 BYN", url="u2", region="Гомель"),
    ]
    assert len(apply_filters(offers, city=None)) == 2


def test_city_buttons_mark_the_active_choice():
    callbacks = [
        button.callback_data
        for row in results_menu(city=CITY_MINSK).inline_keyboard
        for button in row
        if button.callback_data
    ]
    assert "flt:city:minsk" in callbacks
    assert "flt:city:any" in callbacks


def test_page_buttons_follow_the_position():
    def callbacks(**kwargs) -> list[str]:
        return [
            button.callback_data
            for row in results_menu(**kwargs).inline_keyboard
            for button in row
            if button.callback_data
        ]

    first = callbacks(has_more=True)
    assert "flt:more" in first
    assert "flt:back" not in first

    middle = callbacks(has_more=True, has_previous=True)
    assert "flt:more" in middle
    assert "flt:back" in middle

    last = callbacks(has_previous=True)
    assert "flt:more" not in last
    assert "flt:back" in last

    texts = [
        button.text
        for row in results_menu(city=CITY_MINSK).inline_keyboard
        for button in row
    ]
    assert any(text.startswith("✅") and "Минск" in text for text in texts)


def test_minsk_also_accepts_the_minsk_region():
    region = Offer(shop="kufar.by", title="oblast pair", price="200 BYN", url="u", region="Минская область")
    other = Offer(shop="kufar.by", title="brest pair", price="200 BYN", url="u2", region="Брестская область")
    kept = apply_filters([region, other], city="Минск")
    assert [offer.title for offer in kept] == ["oblast pair"]
