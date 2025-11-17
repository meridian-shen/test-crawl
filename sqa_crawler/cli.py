from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from typing import Optional

from .search import perform_search
from .types import CabinClass, SearchParams


CABIN_CHOICES = [c.value for c in CabinClass]


def _parse_date(value: str) -> datetime.date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Crawl Singapore Airlines award availability.")
    parser.add_argument("origin", help="Origin airport code (e.g. SIN)")
    parser.add_argument("destination", help="Destination airport code (e.g. JFK)")
    parser.add_argument("depart_date", type=_parse_date, help="Departure date (YYYY-MM-DD)")
    parser.add_argument("--return-date", type=_parse_date, help="Return date for round trips")
    parser.add_argument("--adults", type=int, default=1, help="Number of adult passengers")
    parser.add_argument("--children", type=int, default=0, help="Number of child passengers")
    parser.add_argument("--infants", type=int, default=0, help="Number of infants")
    parser.add_argument("--cabin", choices=CABIN_CHOICES, default=CabinClass.ECONOMY.value, help="Cabin to search for")
    parser.add_argument("--headful", action="store_true", help="Run the browser in visible mode for debugging")
    parser.add_argument("--username", help="Optional KrisFlyer username to log in")
    parser.add_argument("--password", help="Optional KrisFlyer password to log in")
    return parser


async def _run_async(args: argparse.Namespace) -> None:
    params = SearchParams(
        origin=args.origin,
        destination=args.destination,
        depart_date=args.depart_date,
        return_date=args.return_date,
        adults=args.adults,
        children=args.children,
        infants=args.infants,
        one_way=args.return_date is None,
        cabin=CabinClass(args.cabin),
    )

    credentials: Optional[dict] = None
    if args.username and args.password:
        credentials = {"username": args.username, "password": args.password}

    result = await perform_search(params, credentials=credentials, headless=not args.headful)

    if not result.options:
        print("No redemption quotes found; try re-running with --headful to debug selectors")
        return

    print(f"Search: {params.origin}->{params.destination} on {params.depart_date.isoformat()} ({params.cabin})")
    for cabin, option in result.lowest_by_cabin.items():
        cash = f" {option.currency}{option.cash_component:.2f}" if option.cash_component is not None else ""
        print(f"{cabin.value.title():<16} {option.miles:>8} miles{cash} [{option.availability}] flight {option.flight_number}")


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    asyncio.run(_run_async(args))


if __name__ == "__main__":
    main()
