"""Repozytorium aukcji.
Odpowiada za:
- przechowywanie aukcji,
- grupowanie lotów w jedną aukcję po `AuctionKey`.
"""

from dataclasses import dataclass, field
from typing import Protocol

from .models import Auction, AuctionKey


class AuctionRepository(Protocol):
    def get_or_create(self, key: AuctionKey, *, tz_abbr: str, region: str | None) -> Auction: ...
    def all(self) -> list[Auction]: ...


@dataclass
class InMemoryAuctionRepository:
    _items: dict[AuctionKey, Auction] = field(default_factory=dict)

    def get_or_create(self, key: AuctionKey, *, tz_abbr: str, region: str | None) -> Auction:
        # Jeśli aukcja już istnieje, zwracamy ją i ewentualnie uzupełniamy metadane
        a = self._items.get(key)
        if a is None:
            # Pierwsze pojawienie się danego klucza -> tworzymy nową aukcję
            a = self._items.setdefault(key, Auction(key=key, tz_abbr=tz_abbr, region=region))
        else:
            a.tz_abbr = a.tz_abbr or tz_abbr
            a.region = a.region or region
        return a

    def all(self) -> list[Auction]:
        # Zwracamy listę aukcji
        return list(self._items.values())
