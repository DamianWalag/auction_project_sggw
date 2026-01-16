import csv
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Mapping, Final

from .models import AuctionKey, AuctionLot, USD, Vehicle

# Prosta mapa skrótów stref czasowych względem UTC
_TZ_OFFSETS: Final[dict[str, int]] = {
    "UTC": 0,
    "EST": -5,
    "EDT": -4,
    "CST": -6,
    "CDT": -5,
    "MST": -7,
    "MDT": -6,
    "PST": -8,
    "PDT": -7,
    "CET": 1,
    "CEST": 2,
    "CEDT": 2,  # European timezones
}

# potworny regex do parsowania daty aukcji
_AUCTION_RE: Final[re.Pattern[str]] = re.compile(
    r"^"
    r"(?:\w{3}\s+)?"  # opcjonalny dzień tygodnia: 'Wed '
    r"(?P<mon>\w{3})\s+(?P<day>\d{1,2}),"  # 'Sep 03,'
    r"\s*(?:(?P<year>\d{4})\s+)?"  # opcjonalny rok: '2024 '
    r"(?P<h>\d{1,2}):(?P<m>\d{2})"  # '3:30'
    r"\s*(?P<ampm>am|pm)"  # 'pm' (z opcjonalną spacją przed)
    r"\s+(?P<tz1>[A-Za-z]{2,5})"  # 'CEDT'
    r"(?:\s*/\s*(?P<tz2>[A-Za-z]{2,5}))?"  # opcjonalnie: ' / CEST'
    r"$",
    re.IGNORECASE,
)



def _clean(x: object) -> str | None:
    """Czyści dane tekstowe z CSV z znaków białych i wartości pustych."""
    if x is None:
        return None
    s = str(x).strip()
    return s if s and s.lower() not in {"nan", "none", "null"} else None


def parse_int(x: object) -> int | None:
    """Wyciąga liczbę całkowitą z tekstu (np. "$1,550 USD" -> 1550)."""
    s = _clean(x)
    if not s:
        return None
    m = re.search(r"-?\d+", s.replace(",", ""))
    return int(m.group(0)) if m else None


def parse_bool(x: object) -> bool | None:
    """Zamienia typowe wartości z CSV na bool."""
    s = (_clean(x) or "").strip().upper()
    if not s:
        return None
    return {
        "Y": True,
        "YES": True,
        "TRUE": True,
        "N": False,
        "NO": False,
        "FALSE": False,
    }.get(s)


def parse_money_usd(x: object) -> USD | None:
    s = _clean(x)
    if not s:
        return None
    digits = re.sub(r"[^\d]", "", s)
    return int(digits) if digits else None


def infer_year_from_filename(path: Path) -> int:
    """Wyciąga rok z nazwy pliku, lub zwraca bieżący rok."""
    m = re.search(r"(20\d{2})", path.stem)
    return int(m.group(0)) if m else datetime.now().year


def parse_auction_dt_utc(text: str, *, default_year: int) -> tuple[datetime, str]:
    m = _AUCTION_RE.match(text.strip())
    if not m:
        raise ValueError(f"Unrecognized Auction Date format: {text!r}")

    month = m["mon"].title()
    day = int(m["day"])
    year = int(m["year"]) if m["year"] else default_year

    hour12 = int(m["h"])
    minute = int(m["m"])
    ampm = m["ampm"].lower()

    if ampm == "am":
        hour24 = 0 if hour12 == 12 else hour12
    else:
        hour24 = 12 if hour12 == 12 else hour12 + 12

    tz1 = m["tz1"].upper()
    tz2 = (m["tz2"] or "").upper() or None

    # wybierz pierwszą znaną strefę
    tz_abbr: str | None = tz1 if tz1 in _TZ_OFFSETS else (tz2 if tz2 in _TZ_OFFSETS else None)
    if tz_abbr is None:
        raise ValueError(f"Unknown timezone abbrev: {tz1!r}" + (f" / {tz2!r}" if tz2 else ""))

    offset_h = _TZ_OFFSETS[tz_abbr]

    local = datetime.strptime(
        f"{year} {month} {day:02d} {hour24:02d}:{minute:02d}",
        "%Y %b %d %H:%M",
    ).replace(tzinfo=timezone(timedelta(hours=offset_h)))

    return local.astimezone(timezone.utc), tz_abbr


@dataclass(frozen=True)
class ParsedLot:
    """Wynik parsowania pojedynczego wiersza CSV."""

    auction_key: AuctionKey
    region: str | None
    tz_abbr: str
    lot: AuctionLot


class IAASalesListParser:
    """Parser dopasowany do formatu plików CSV z listami sprzedaży IAA."""

    def parse(self, row: Mapping[str, str], *, default_year: int) -> ParsedLot | None:
        ad, branch, stock = map(_clean, (row.get("Auction Date"), row.get("Branch Name"), row.get("Stock Number")))
        if not (ad and branch and stock):
            return None

        starts_utc, tz_abbr = parse_auction_dt_utc(ad, default_year=default_year)

        vehicle = Vehicle(
            year=parse_int(row.get("Year")),
            make=_clean(row.get("Make")) or "",
            model=_clean(row.get("Model")) or "",
            series=_clean(row.get("Series Name")),
            vin=_clean(row.get("Vin#")),
            odometer_miles=parse_int(row.get("Odometer")),
            fuel_type=_clean(row.get("Fuel Type")),
            cylinders=parse_int(row.get("Cylinders")),
            transmission=_clean(row.get("Transmission Type")),
            drive_line=_clean(row.get("Drive Line Type")),
            body_style=_clean(row.get("Body Style")),
        )

        lot = AuctionLot(
            stock_number=stock,
            vehicle=vehicle,
            acv_usd=parse_money_usd(row.get("ACV")),
            current_bid_usd=parse_money_usd(row.get("Current Bid")),
            seller=_clean(row.get("Seller")),
            lane=_clean(row.get("Lane")),
            run=parse_int(row.get("Run")),
            stall=parse_int(row.get("Stall")),
            public=parse_bool(row.get("Public")),
            primary_damage=_clean(row.get("Primary Damage")),
            secondary_damage=_clean(row.get("Secondary Damage")),
            loss_type=_clean(row.get("Loss Type")),
            title_doc=_clean(row.get("Title/Sale Document")),
            offsite=parse_bool(row.get("Offsite")),
        )

        return ParsedLot(
            auction_key=AuctionKey(starts_at_utc=starts_utc, branch_name=branch),
            region=_clean(row.get("Region")),
            tz_abbr=tz_abbr,
            lot=lot,
        )


def parse_csv_file(path: Path, *, parser: IAASalesListParser) -> list[ParsedLot]:
    """Czyta plik CSV i zwraca listę sparsowanych lotów."""
    year = infer_year_from_filename(path)
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = (parser.parse(r, default_year=year) for r in csv.DictReader(f))
        return [p for p in rows if p is not None]
