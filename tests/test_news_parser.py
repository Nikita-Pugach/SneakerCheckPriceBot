"""Sneaker news feeds: selection, filtering and date handling."""

import time

from sneaker_bot.parsers import news_parser


def entry(title="", summary="", tags=()):
    return {
        "title": title,
        "summary": summary,
        "tags": [{"term": tag} for tag in tags],
    }


def test_configured_feed_is_tried_first():
    assert news_parser.feeds()[0] == news_parser.NEWS_URL


def test_fallback_feeds_are_present_and_unique():
    urls = news_parser.feeds()
    assert len(urls) == len(set(urls))
    assert len(urls) >= 2


def test_missing_date_has_no_timestamp():
    assert news_parser._timestamp(entry()) is None


def test_published_date_is_converted():
    assert news_parser._timestamp({"published_parsed": time.gmtime(0)}) == 0


def test_updated_date_is_used_when_published_is_absent():
    assert news_parser._timestamp({"updated_parsed": time.gmtime(0)}) == 0


def test_sneaker_story_is_kept():
    assert news_parser.is_sneaker_entry(entry("Air Jordan 1 Low 'Sashiko' Releases in December"))


def test_brand_in_title_is_enough():
    assert news_parser.is_sneaker_entry(entry("UNDERCOVER and Nike Return With a Minimalist Runner"))


def test_boots_count_as_footwear():
    assert news_parser.is_sneaker_entry(entry("Timberland Wraps Its 6-Inch Boot in Denim"))


def test_tags_alone_can_mark_a_story():
    assert news_parser.is_sneaker_entry(entry("Something quiet", tags=["Nike", "Air Force 1"]))


def test_film_and_tv_news_is_dropped():
    assert not news_parser.is_sneaker_entry(entry("Apple TV Picks up 'Ted Lasso' for a Fifth Season"))
    assert not news_parser.is_sneaker_entry(
        entry("Spielberg and Paul Thomas Anderson Team up for 'The Heart in Winter'")
    )


def test_music_and_general_fashion_is_dropped():
    assert not news_parser.is_sneaker_entry(entry("A New Album From the Weeknd", tags=["Music"]))
