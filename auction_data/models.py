from dataclasses import dataclass, field
from datetime import datetime, timezone

type USD = int  # dolary jako int (najprostszy alias typów)


@dataclass(frozen=True)
class AuctionKey:
    """Klucz aukcji. Unikalnie identyfikuje aukcję na podstawie daty i nazwy oddziału."""

    starts_at_utc: datetime
    branch_name: str

    def __post_init__(self) -> None:
        if self.starts_at_utc.tzinfo != timezone.utc:
            raise ValueError("starts_at_utc must be tz-aware UTC")
        if not self.branch_name.strip():
            raise ValueError("branch_name must be non-empty")


@dataclass
class Vehicle:
    """Dane pojazdu."""

    year: int | None
    make: str
    model: str
    series: str | None = None
    vin: str | None = None
    odometer_miles: int | None = None
    fuel_type: str | None = None
    cylinders: int | None = None
    transmission: str | None = None
    drive_line: str | None = None
    body_style: str | None = None


@dataclass
class AuctionLot:
    """Pojedyncza pozycja (lot) w aukcji."""

    stock_number: str
    vehicle: Vehicle
    acv_usd: USD | None = None
    current_bid_usd: USD | None = None
    seller: str | None = None
    lane: str | None = None
    run: int | None = None
    stall: int | None = None
    public: bool | None = None
    primary_damage: str | None = None
    secondary_damage: str | None = None
    loss_type: str | None = None
    title_doc: str | None = None
    offsite: bool | None = None


@dataclass
class Auction:
    """Aukcja.
    - jeden obiekt `Auction` reprezentuje jeden termin + oddział,
    - w środku trzyma listę `lots` (czyli pojazdów/pozycji).
    """

    key: AuctionKey
    tz_abbr: str | None = None
    region: str | None = None
    lots: list[AuctionLot] = field(default_factory=list)

    def add(self, lot: AuctionLot) -> None:
        self.lots.append(lot)
