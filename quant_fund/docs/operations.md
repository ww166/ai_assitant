# Operations

This document covers day-to-day operations: running the system,
monitoring it, and troubleshooting.

## Installation

```bash
git clone <repo> quant_fund
cd quant_fund
uv venv --python 3.12.13 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Requires Python 3.12 or later. Python 3.14 is also supported.

## Configuration

The system loads config from `config/default.yaml` with environment
overrides via the `QNT_` prefix.

| Env var | Purpose |
|---------|---------|
| `QNT_ENV` | `dev` / `staging` / `prod` / `test` |
| `QNT_CONFIG_PATH` | Path to config YAML |
| `QNT_LOG_LEVEL` | DEBUG / INFO / WARNING / ERROR |
| `QNT_DATA_STORAGE_PATH` | Override data path |

## Daily Workflow

### 1. Sync Data (once per day, before market open)

```bash
python scripts/download_data.py \
    --universe hs300 \
    --start 2020-01-01 \
    --end 2024-12-31
```

This is incremental: it only fetches data not already in the local
Parquet cache.

### 2. Run Backtest (research)

```bash
# Single strategy
python scripts/run_backtest.py \
    --strategy trend_following \
    --start 2022-01-01 \
    --end 2024-12-31 \
    --max-symbols 50 \
    --output results/trend_2022_2024.json

# Multiple strategies
python scripts/run_backtest.py \
    --strategies trend_following,mean_reversion,momentum,factor_model \
    --start 2022-01-01 \
    --end 2024-12-31 \
    --max-symbols 50
```

### 3. Paper Trade (continuous during market hours)

```bash
# In a separate terminal / under systemd
python scripts/run_paper_trade.py \
    --strategies trend_following,mean_reversion \
    --universe hs300 \
    --max-symbols 20 \
    --interval-seconds 60
```

This polls data every 60 seconds during market hours, generates
signals, and submits paper orders.

### 4. Monitor (always running)

```bash
python scripts/start_dashboard.py --port 8765
```

Open http://localhost:8765 in a browser. The dashboard refreshes every
5 seconds with:
- Portfolio equity, cash, market value
- Open positions with unrealized PnL
- Recent fills
- Risk alerts
- Backtest results

## Scheduled Jobs

The system includes pre-built jobs in `quant_fund.scheduling.jobs`:

```python
from quant_fund.scheduling.scheduler import JobScheduler
from quant_fund.scheduling.jobs import daily_data_sync_job, daily_pnl_report_job
from quant_fund.data.pipeline import DataPipeline
from quant_fund.portfolio.portfolio import Portfolio

pipeline = DataPipeline.from_config(config)
scheduler = JobScheduler(pipeline)

# 6:00 PM every weekday - data sync
scheduler.add_cron_job(
    "data_sync", daily_data_sync_job,
    cron="0 18 * * 1-5",
    pipeline=pipeline,
    universe_name="hs300",
    lookback_days=7,
)

# 4:00 PM every weekday - PnL report
scheduler.add_cron_job(
    "pnl_report", daily_pnl_report_job,
    cron="0 16 * * 1-5",
    portfolio=portfolio,
)

scheduler.start()
```

Cron format: `min hour day month day_of_week`.

## Testing

```bash
# All tests (unit + integration)
pytest

# Just unit tests
pytest tests/unit/

# Just integration (requires network)
pytest -m integration

# With coverage
pytest --cov=quant_fund --cov-report=html
open htmlcov/index.html
```

## Troubleshooting

### AKShare returns 0 bars or times out

AKShare scrapes from 东方财富 and other providers. During peak hours
or when the providers change their API, it can fail. Solutions:

1. Use BaoStock as the primary source (it has its own data center).
   Edit `config/default.yaml` to put `baostock` first.
2. Increase retry count and backoff in `config/default.yaml`:
   ```yaml
   sources:
     - name: akshare
       max_retries: 5
       timeout_seconds: 60.0
   ```
3. Use a VPN if you're in a region that's blocked.

### Backtest shows 0 trades

- Check that the strategy has enough history (warmup_period).
- Cross-sectional strategies (momentum, factor) need 10+ symbols.
- Use `--log-level DEBUG` to see signal generation.

### Dashboard shows 502

- Check that the dashboard process is running.
- Check the port is not in use: `lsof -i :8765`.
- View logs in `logs/quant_fund.log`.

### Memory usage grows over time

The in-memory state (parquet cache) grows with the data. To manage:

1. Use `data_storage_path` to point to a larger disk.
2. Run `python scripts/cleanup_data.py` (TODO) to drop old data.
3. Increase system RAM or use a smaller universe.

## Logging

Logs go to:
- Console (stderr)
- `logs/quant_fund.log` (rotated at 50 MB, 30-day retention)

Set `QNT_LOG_LEVEL=DEBUG` for verbose output.

## Deployment

For production deployment:

1. **Systemd service** (Linux): Create `/etc/systemd/system/quant-fund.service`
2. **Docker**: See `docker-compose.yml` (TODO).
3. **Cloud**: Deploy to a VPS or Kubernetes. The system is stateless
   except for the data/ directory and the dashboard's in-memory state.

## Backup

Critical state to back up:
- `data/` (Parquet cache)
- `config/` (especially `prod.yaml` overrides)
- Trade journal (from `monitoring.state`)
- Backtest results (from `monitoring.state.backtest_results`)

Schedule a daily cron to rsync `data/` to a backup location.

## Security

- Never commit API keys to git.
- Use environment variables for secrets in production.
- Restrict dashboard access to localhost or a VPN.
- Use a non-root user to run the system.

## License

MIT - see LICENSE file.
