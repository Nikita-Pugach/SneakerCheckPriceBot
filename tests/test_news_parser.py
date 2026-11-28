"""News feed selection survives a dead primary source."""

import time

from sneaker_bot.parsers import news_parser


def test_configured_feed_is_tried_first():
    assert news_parser.feeds()[0] == news_parser.NEWS_URL


def test_fallback_feeds_are_present_and_unique():
    urls = news_parser.feeds()
    assert len(urls) == len(set(urls))
    assert len(urls) >= 2


def test_missing_date_has_no_timestamp():
    assert news_parser._timestamp({}) is None


def test_published_date_is_converted():
    assert news_parser._timestamp({"published_parsed": time.gmtime(0)}) == 0


def test_updated_date_is_used_when_published_is_absent():
    assert news_parser._timestamp({"updated_parsed": time.gmtime(0)}) == 0
