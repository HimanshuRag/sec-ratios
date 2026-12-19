from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import TypedDict

from .edgar import EdgarClient
from .ratios import compute_ratios
from .storage import CacheStore


class TickerResult(TypedDict):
    ticker: str
    financials: dict[str, float]
    ratios: dict[str, float | None]


def _comparison_table(results: list[TickerResult]) -> str:
    rows = [["ratio", *(record["ticker"] for record in results)]]
    for ratio in results[0]["ratios"]:
        values = [record["ratios"][ratio] for record in results]
        rows.append([ratio, *("-" if value is None else str(value) for value in values)])

    widths = [max(map(len, column)) for column in zip(*rows)]
    return "\n".join(
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip()
        for row in rows
    )


def _write_export(path: Path, results: list[TickerResult]) -> None:
    if path.suffix.lower() == ".json":
        path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        return

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["ticker", *results[0]["ratios"]])
        writer.writeheader()
        writer.writerows(
            {"ticker": record["ticker"], **record["ratios"]} for record in results
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch SEC EDGAR filings and compute financial ratios."
    )
    parser.add_argument(
        "ticker", nargs="+", help="One or more stock ticker symbols (e.g., AAPL MSFT)"
    )
    parser.add_argument(
        "--user-agent",
        required=True,
        help="SEC EDGAR User-Agent with contact email (e.g., 'Name you@example.com')",
    )
    parser.add_argument(
        "--cache-db",
        default=".sec_ratios_cache.db",
        help="Path to local SQLite cache file",
    )
    parser.add_argument(
        "--export", type=Path, metavar="FILE", help="Save results to a .csv or .json file"
    )
    args = parser.parse_args(argv)

    cache_path = Path(args.cache_db)
    if args.export is not None:
        if args.export.suffix.lower() not in {".csv", ".json"}:
            parser.error("--export requires a .csv or .json filename")
        if args.export.resolve() == cache_path.resolve():
            parser.error("--export must not overwrite the cache database")

    cache = CacheStore(db_path=cache_path)
    client = EdgarClient(user_agent=args.user_agent, cache=cache)
    results: list[TickerResult] = []
    for symbol in args.ticker:
        ticker = symbol.strip().upper()
        financials = client.fetch_financials(ticker)
        results.append({
            "ticker": ticker,
            "financials": financials,
            "ratios": compute_ratios(financials),
        })

    if args.export is not None:
        try:
            _write_export(args.export, results)
        except OSError as error:
            parser.error(f"cannot write export: {error}")
    elif len(results) == 1:
        print(json.dumps(results[0], indent=2))
    else:
        print(_comparison_table(results))
