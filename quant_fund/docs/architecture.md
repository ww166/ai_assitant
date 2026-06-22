# Quant Fund Architecture

## System Overview

A production-grade A-share quantitative trading system built on top of
the [Hermes agent framework](https://hermes-agent.nousresearch.com).
The system follows a layered architecture with strict separation of
concerns.

```
                   ┌─────────────────────────────────┐
                   │   User (you) + decision power   │
                   └─────────────────────────────────┘
                                    │
                   ┌─────────────────────────────────┐
                   │  CLI scripts (Typer)            │
                   │  - download_data                │
                   │  - run_backtest                 │
                   │  - run_paper_trade              │
                   │  - start_dashboard              │
                   └─────────────────────────────────┘
                                    │
        ┌───────────────────────────┼────────────────────────────┐
        ↓                           ↓                            ↓
┌───────────────┐         ┌───────────────────┐        ┌──────────────────┐
│ Data Layer    │         │ Backtest Engine   │        │ Dashboard        │
│               │         │                   │        │ (FastAPI)        │
│ - akshare     │         │ - event-driven    │        │                  │
│ - baostock    │←────────│ - position model  │───────→│ - portfolio      │
│ - parquet     │         │ - metrics         │        │ - positions      │
│ - calendar    │         │ - risk + broker   │        │ - equity curve   │
└───────────────┘         └───────────────────┘        │ - alerts         │
                                                        │ - backtests      │
                                                        └──────────────────┘
                                                                  │
                                                                  ↓
                                                       ┌──────────────────┐
                                                       │ Scheduler        │
                                                       │ (APScheduler)    │
                                                       │                  │
                                                       │ - daily data sync│
                                                       │ - daily report   │
                                                       │ - paper trade    │
                                                       └──────────────────┘
```

## Module Map

```
src/quant_fund/
├── core/                # Domain primitives (Bar, Order, Fill, Position)
│   ├── types.py         # Bar, Quote, Instrument, Order, Fill, Position, Signal
│   ├── enums.py         # Side, OrderType, OrderStatus, Exchange, etc.
│   ├── events.py        # Event bus for cross-component communication
│   ├── exceptions.py    # Custom exception hierarchy
│   └── clock.py         # Time abstraction (live/backtest)
│
├── data/                # Data ingestion & storage
│   ├── sources/         # Adapters: akshare, baostock
│   ├── storage/         # Parquet store (Hive-style partitioned)
│   ├── universe.py      # Stock universe management
│   ├── calendar.py      # A-share trading calendar (holidays)
│   └── pipeline.py      # Data pipeline (cache + fetch)
│
├── signals/             # Technical indicators
│   ├── base.py          # Signal abstract base
│   ├── technical.py     # MA cross, RSI, MACD, Bollinger, ATR, etc.
│   └── registry.py      # Signal factory
│
├── strategies/          # Strategy library
│   ├── base.py          # Strategy abstract base
│   ├── trend_following.py    # MA + Donchian
│   ├── mean_reversion.py     # Bollinger + RSI
│   ├── momentum.py           # Cross-sectional momentum
│   ├── pairs_trading.py      # Z-score pairs
│   ├── factor_model.py       # Multi-factor composite
│   └── registry.py           # Strategy factory
│
├── portfolio/           # Position & cash tracking
│   ├── portfolio.py     # Portfolio with multi-symbol positions
│   └── sizing.py        # Vol-target, Kelly, equal-weight, fixed-fraction
│
├── risk/                # Risk management
│   ├── limits.py        # Pre-trade risk limits
│   ├── kill_switch.py   # Emergency disengage
│   └── engine.py        # Top-level risk engine
│
├── execution/           # Order execution
│   └── paper_broker.py  # Simulated broker (slippage, commission, T+1)
│
├── backtest/            # Backtest engine
│   ├── engine.py        # Event-driven backtest
│   └── metrics.py       # Sharpe, Sortino, Calmar, max DD, etc.
│
├── monitoring/          # Observability
│   ├── state.py         # In-memory state
│   └── dashboard/       # FastAPI app + HTML
│
├── scheduling/          # Cron jobs
│   ├── scheduler.py     # APScheduler wrapper
│   └── jobs.py          # Predefined jobs (data sync, pnl report)
│
└── utils/               # Cross-cutting
    ├── config.py        # YAML + env config
    └── logging.py       # Loguru setup
```

## Data Flow

### Backtest Flow

```
1. CLI parses args + loads config (YAML + env)
2. DataPipeline loads bars from local Parquet cache (or fetches via akshare/baostock)
3. BacktestEngine.run(strategy, bars):
   for each bar in chronological order:
       a. Mark to market (update portfolio prices)
       b. Update risk engine (peak equity, kill switch check)
       c. Build history up to current bar (no look-ahead)
       d. strategy.on_bars(history) -> list[Signal]
       e. Convert signals to target positions
       f. For each symbol, compute delta order from current -> target
       g. Risk check each order (limits, kill switch)
       h. Submit to paper broker
       i. Fill at next bar's open (T+1)
       j. Snapshot portfolio
4. Compute metrics (Sharpe, Sortino, Calmar, max DD, etc.)
5. Return BacktestResult
```

### Live / Paper Trading Flow

```
APScheduler cron job (e.g., every minute during market hours):
  1. DataPipeline.get_bars(symbols, recent N days)
  2. Build history
  3. strategy.on_bars(history) -> signals
  4. For each signal:
     a. Risk check (limits, kill switch)
     b. Submit order to paper broker
  5. Update portfolio state in monitoring.state
  6. Dashboard reads state via /api/* endpoints
```

## Design Principles

1. **Immutability**: All financial primitives (Bar, Quote, Order, Fill) are
   frozen dataclasses. Prevents accidental mutation.

2. **Decimal for cash, float for prices**: Cash uses `Decimal` to avoid
   float drift. Prices use `float` because the market uses float anyway.

3. **No look-ahead bias**: The engine builds history using only bars
   with `datetime <= current_time`. Verified by
   `test_lookahead_prevention`.

4. **Free data only**: No paid data sources. akshare and baostock are
   both open-source / no-auth.

5. **Idempotent operations**: setup_logging, reset_state, etc. can be
   called multiple times without side effects.

6. **Pluggable**: New strategies, signals, and data sources register
   themselves and can be looked up by name.

7. **Testable**: All modules have unit tests. End-to-end tests use real
   A-share data from the free sources.

## Known Limitations

- **No live broker**: The system has only a paper broker. Real money
  trading requires a broker with API access (e.g., Futu, Tiger,
  Interactive Brokers). The paper broker is designed to be swapped out
  via the same interface.

- **Daily bars only**: Minute-level and tick-level data are not
  supported. The 5M/15M/30M infrastructure exists but is not fully
  tested.

- **No transaction cost model beyond commission + slippage**: Real
  markets have borrowing costs, dividends, taxes, etc. Not modeled.

- **In-sample backtests are optimistic**: Use walk-forward analysis for
  realistic out-of-sample performance.
