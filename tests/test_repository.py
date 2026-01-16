from datetime import datetime, timezone

from auction_data.models import AuctionKey
from auction_data.repository import InMemoryAuctionRepository


def test_repo_get_or_create_reuses_instance_and_merges_metadata() -> None:
    repo = InMemoryAuctionRepository()
    key = AuctionKey(
        starts_at_utc=datetime(2024, 3, 4, 14, 30, tzinfo=timezone.utc),
        branch_name="New Castle",
    )

    a1 = repo.get_or_create(key, tz_abbr="CST", region=None)
    a2 = repo.get_or_create(key, tz_abbr="CST", region="East")

    assert a1 is a2
    assert a2.region == "East"
    assert a2.tz_abbr == "CST"
