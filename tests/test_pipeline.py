import asyncio
from pathlib import Path

from auction_data.parsing import IAASalesListParser
from auction_data.pipeline import load
from auction_data.repository import InMemoryAuctionRepository


def _run(coro):
    return asyncio.run(coro)


def test_pipeline_groups_lots(tmp_path: Path) -> None:
    p = tmp_path / "Sales_List_03042024.csv"
    p.write_text(
        "Auction Date,Branch Name,Stock Number,Year,Make,Model,Series Name,Current Bid,ACV,Public,Vin#,Odometer,Region\n"
        "\"Mon Mar 04, 8:30am CST\",New Castle,38577785,2004,CHEVROLET,SILVERADO 1500,LS,,\"$8,411 USD\",NO,1GCEC14V64Z000000,112648,East\n"
        "\"Mon Mar 04, 8:30am CST\",New Castle,38092336,2001,CHEVROLET,SILVERADO 2500HD,,\"$1,000 USD\",\"$4,217 USD\",NO,1GCHK24U01E000000,215000,East\n",
        encoding="utf-8",
    )

    repo = InMemoryAuctionRepository()
    _run(load([p], parser=IAASalesListParser(), repo=repo))

    auctions = repo.all()
    assert len(auctions) == 1
    assert len(auctions[0].lots) == 2
