# Data Sources

The system uses two free Chinese A-share data sources. Both are
open-source and require no API key.

## AKShare

[AKShare](https://akshare.akfamily.xyz/) is a curated collection of
Chinese financial data interfaces built by [albertandking](https://github.com/albertandking).
It aggregates from many underlying providers (东方财富, 新浪, 腾讯, etc.).

**Pros**:
- Comprehensive coverage (A-shares, ETFs, funds, indices, futures, options, FX, crypto, macro)
- No API key
- Active community

**Cons**:
- Scraping-based; unreliable during peak hours or when providers change their API
- Rate limits per underlying provider

**Methods used**:
- `stock_zh_a_daily`: A-share daily OHLCV (the workhorse)
- `stock_zh_a_spot_em`: A-share full market snapshot
- `stock_info_a_code_name`: All A-share symbols
- `index_stock_cons_weight_csindex`: Index constituents

## BaoStock

[BaoStock](http://baostock.com) is a Python-centric data service by
[Seannyong](https://github.com/seannyong). It is more reliable than
AKShare for daily historical bars because it has its own data center.

**Pros**:
- Reliable for daily bars (no scraping)
- No API key
- Long history (back to 2005)

**Cons**:
- Limited real-time data
- Limited coverage (A-shares, indices only; no futures/options/FX)
- No fundamental data (only prices + valuation)

**Methods used**:
- `query_history_k_data_plus`: Daily/weekly/monthly OHLCV
- `query_all_stock`: All listed stocks
- `query_hs300_stocks`, `query_sz50_stocks`, `query_zz500_stocks`: Index constituents

## Data Format

Bars are normalized to:
```python
@dataclass(frozen=True, slots=True)
class Bar:
    symbol: str          # "600000.SH"
    datetime: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float        # 成交额 (turnover)
    frequency: str       # "1D"
    adj_type: str        # "qfq" (前复权) or "hfq" (后复权)
```

Adjustment types:
- `qfq` (前复权): Adjusted forward - all historical prices adjusted so
  the most recent price matches the current price. Best for backtesting
  to avoid artificial jumps from dividends/splits.
- `hfq` (后复权): Adjusted backward - most recent price is highest,
  historical prices scaled down. Useful for PnL tracking.
- `none` / `""`: No adjustment.

**Recommendation**: Use `qfq` (前复权) for backtests.

## Storage Layout

Data is stored as Parquet files with Hive-style partitioning:

```
data/
├── bars/
│   └── 1D/
│       ├── symbol=600000.SH/
│       │   ├── year=2023/
│       │   │   └── data.parquet
│       │   └── year=2024/
│       │       └── data.parquet
│       └── symbol=000001.SZ/
│           └── ...
├── universe/
│   ├── hs300.parquet
│   ├── sz50.parquet
│   └── ...
└── metadata/
    └── fetch_log.parquet
```

This layout enables efficient queries like "all bars of 600000.SH
in 2024" or "all bars of all symbols in 2024-06".

## Caching Strategy

The `DataPipeline.get_bars()` method:
1. First checks local Parquet cache
2. For missing symbols or date ranges, fetches from the primary source
3. Writes new data to cache (additive, not destructive)
4. Logs the fetch in `metadata/fetch_log.parquet`

This means after the first download, subsequent calls are instant.

## Usage

```python
from quant_fund.utils.config import load_config
from quant_fund.data.pipeline import DataPipeline

config = load_config()
pipeline = DataPipeline.from_config(config)

# Get universe
universe = pipeline.get_universe("hs300")
print(f"{len(universe)} symbols")

# Get bars
from datetime import datetime
bars = pipeline.get_bars(
    universe.symbols[:50],
    datetime(2023, 1, 1), datetime(2024, 12, 31),
)
print(f"{len(bars)} bars")
```

## Adding a New Source

1. Subclass `DataSource` in `src/quant_fund/data/sources/`
2. Implement `fetch_bars()`, `fetch_quote()`, `list_symbols()`
3. Add to `config/default.yaml` under `data.sources`
4. Add integration tests in `tests/integration/test_data_sources.py`
