import asyncio
import logging
from pathlib import Path
from typing import Iterable

from .parsing import IAASalesListParser, parse_csv_file
from .repository import AuctionRepository

"""Pipeline łączący:
- listę plików CSV,
- parser (zamiana CSV -> dataclasses),
- repozytorium (grupowanie lotów w aukcje)."""

logger = logging.getLogger(__name__)


async def load(paths: Iterable[Path], *, parser: IAASalesListParser, repo: AuctionRepository) -> None:
    paths = list(paths)
    logger.info("Start: %d file(s)", len(paths))
    # tworzymy taski do równoległego parsowania plików. 
    tasks = [asyncio.to_thread(parse_csv_file, p, parser=parser) for p in paths]
    # gather zbiera wyniki ze wszystkich tasków
    parsed_lists = await asyncio.gather(*tasks)

    for lst in parsed_lists:
        for item in lst:
            repo.get_or_create(item.auction_key, tz_abbr=item.tz_abbr, region=item.region).add(item.lot)


    logger.info("Done: %d auction(s)", len(repo.all()))

