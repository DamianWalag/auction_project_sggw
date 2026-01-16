from datetime import datetime, timedelta, timezone
import pytest
from auction_data.models import AuctionKey


def test_auction_key_requires_utc() -> None:
    not_utc = datetime(2024, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError):
        AuctionKey(starts_at_utc=not_utc, branch_name="X")
