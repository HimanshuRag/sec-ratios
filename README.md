# sec-ratios

A lightweight Python library and CLI for fetching SEC EDGAR XBRL filings (`companyfacts`) and computing core financial ratios with local SQLite caching.

## Features

- **Ticker-to-CIK resolution** directly from the official SEC EDGAR directory
- **Core financial ratios**: Net Margin, Return on Equity (ROE), Debt-to-Equity, and Current Ratio
- **Built-in SQLite caching** with configurable TTL to respect SEC EDGAR rate limits
- **Zero paid API keys required** — uses the free public SEC EDGAR API

## Installation

Install from PyPI:

```bash
python -m pip install sec-ratios
```

Or install directly from source for development:

```bash
pip install -e ".[dev]"
```

## Quick Start

### CLI Usage

SEC EDGAR requires a descriptive `User-Agent` header containing your name and contact email.

```bash
sec-ratios AAPL --user-agent "YourName you@example.com"
```

Example output:

```json
{
  "ticker": "AAPL",
  "financials": {
    "revenue": 391035000000.0,
    "net_income": 93736000000.0,
    "shareholders_equity": 56950000000.0
  },
  "ratios": {
    "net_margin": 0.2397,
    "roe": 1.6459,
    "debt_to_equity": 1.6966,
    "current_ratio": 0.8673
  }
}
```

With multiple tickers, the CLI prints a side-by-side table of ratios in input
order. A missing ratio is shown as `-`. Single-ticker output stays JSON.

```bash
sec-ratios AAPL MSFT GOOGL --user-agent "YourName you@example.com"
```

Use `--export` to write a file instead of printing a table or JSON on stdout.
CSV has one row per ticker with ratio columns; JSON is an array of records
containing the ticker, raw financials and ratios. Missing ratios are blank in
CSV and `null` in JSON.

```bash
sec-ratios AAPL MSFT GOOGL --export ratios.csv --user-agent "YourName you@example.com"
sec-ratios AAPL MSFT GOOGL --export ratios.json --user-agent "YourName you@example.com"
```

### Python API

```python
from sec_ratios import CacheStore, EdgarClient, compute_ratios

cache = CacheStore(db_path=".sec_ratios_cache.db", ttl_seconds=86400)
client = EdgarClient(user_agent="YourName you@example.com", cache=cache)

financials = client.fetch_financials("AAPL")
ratios = compute_ratios(financials)
print(ratios)
```

## Development

```bash
ruff check src tests
pytest
```

## Contributing

Contributions are welcome! Check out [CONTRIBUTING.md](CONTRIBUTING.md) and our open `good first issue` tickets.

## License

MIT License — see [LICENSE](LICENSE) for details.
