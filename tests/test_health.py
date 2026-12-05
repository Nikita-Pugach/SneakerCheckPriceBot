"""The daily source check: what counts as a problem, and what does not."""

from datetime import datetime, timedelta

from sneaker_bot.services.health import build_issues, seconds_until_check

HEALTHY = {"bunt.by": 3, "sneakers.by": 5, "kufar.by": 5}


def test_healthy_sources_produce_no_issues():
    assert build_issues(HEALTHY, streak=0) == []


def test_complete_outage_is_reported_once():
    issues = build_issues({}, streak=0)
    assert len(issues) == 1
    assert "0 предложений" in issues[0]


def test_a_silent_shop_is_reported():
    issues = build_issues({"bunt.by": 0, "sneakers.by": 5, "kufar.by": 5}, streak=0)
    assert any("bunt.by: 0" in issue for issue in issues)


def test_low_total_is_reported():
    issues = build_issues({"bunt.by": 1, "sneakers.by": 1, "kufar.by": 1}, streak=0)
    assert any("всего 3" in issue for issue in issues)


def test_empty_streak_needs_both_numbers():
    counts = HEALTHY
    assert build_issues(counts, streak=10, zeros_today=2) == []
    assert build_issues(counts, streak=4, zeros_today=9) == []
    assert build_issues(counts, streak=10, zeros_today=5)


def test_check_runs_in_the_morning():
    before = seconds_until_check(datetime(2026, 12, 5, 9, 0))
    after = seconds_until_check(datetime(2026, 12, 5, 12, 0))
    assert 60 * 80 <= before <= 60 * 91
    assert 20 * 3600 < after < 24 * 3600


def test_check_time_is_local():
    moment = datetime(2026, 12, 5, 10, 29)
    assert seconds_until_check(moment) <= 60
    assert seconds_until_check(datetime(2026, 12, 5, 12, 0)) > 20 * 3600
