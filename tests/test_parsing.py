from datetime import datetime, timezone
import pytest

from auction_data.parsing import parse_money_usd, parse_bool, parse_auction_dt_utc


def test_parse_money_usd() -> None:
    assert parse_money_usd("$8,411 USD") == 8411
    assert parse_money_usd("") is None
    assert parse_money_usd(None) is None


def test_parse_bool() -> None:
    assert parse_bool("YES") is True
    assert parse_bool("NO") is False
    assert parse_bool("") is None


def test_parse_auction_dt_utc_cst() -> None:
    dt, tz = parse_auction_dt_utc("Mon Mar 04, 8:30am CST", default_year=2024)
    assert tz == "CST"
    assert dt == datetime(2024, 3, 4, 14, 30, tzinfo=timezone.utc)


def test_parse_auction_dt_utc_unknown_tz_raises() -> None:
    with pytest.raises(ValueError):
        parse_auction_dt_utc("Mon Mar 04, 8:30am XXX", default_year=2024)
