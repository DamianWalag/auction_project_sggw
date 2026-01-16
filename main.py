import argparse
import asyncio
import json
from collections import Counter
from pathlib import Path

from auction_data.parsing import IAASalesListParser
from auction_data.pipeline import load
from auction_data.repository import InMemoryAuctionRepository


def main() -> int:
    ap = argparse.ArgumentParser(description="Process US car auction CSV(s) -> dataclasses (Auction/Vehicle).")
    ap.add_argument("folder", type=Path, help="Folder containing CSV files")
    ap.add_argument("--out", type=Path, default=None, help="optional JSON output")
    args = ap.parse_args()

    if not args.folder.is_dir():
        print(f"{args.folder} is not a directory")
        return 1
    
    csv_files = list(args.folder.rglob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {args.folder}")
        return 1
    
    repo = InMemoryAuctionRepository()
    asyncio.run(load(csv_files, parser=IAASalesListParser(), repo=repo))

    auctions = repo.all()
    lots = [lot for a in auctions for lot in a.lots]

    # Przykładowe podsumowanie: 10 najczęstszych marek
    top_makes = Counter(l.vehicle.make for l in lots if l.vehicle.make).most_common(10)

    summary = {
        "n_files": len(csv_files),
        "n_auctions": len(auctions),
        "n_lots": len(lots),
        "top_makes": top_makes,
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))

    # Zapis do pliku (opcjonalny)
    if args.out:
        args.out.write_text(json.dumps({
            "summary": summary,
            "auctions": [{
                "starts_at_utc": a.key.starts_at_utc.isoformat(),
                "branch_name": a.key.branch_name,
                "region": a.region,
                "tz_abbr": a.tz_abbr,
                "lots": [{
                    "stock_number": l.stock_number,
                    "year": l.vehicle.year,
                    "make": l.vehicle.make,
                    "model": l.vehicle.model,
                    "vin": l.vehicle.vin,
                    "odometer_miles": l.vehicle.odometer_miles,
                    "acv_usd": l.acv_usd,
                    "current_bid_usd": l.current_bid_usd,
                    "primary_damage": l.primary_damage,
                } for l in a.lots],
            } for a in auctions]
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0
    

if __name__ == "__main__":
    raise SystemExit(main())
