# Risk Management

The risk engine is the most important component of any trading system.
This document explains the layered risk controls.

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│ Trading Decision (Strategy)                              │
│   → emits Signal                                          │
└──────────────────────────────────────────────────────────┘
                          ↓
┌──────────────────────────────────────────────────────────┐
│ Signal → Target Position                                  │
│   → engine._target_to_order()                            │
└──────────────────────────────────────────────────────────┘
                          ↓
┌──────────────────────────────────────────────────────────┐
│ Risk Engine (pre-trade)                                  │
│   → KillSwitch check                                      │
│   → RiskLimits.check_order()                             │
│   → on_violation: record_violation()                     │
│   → on_compliance: record_compliance()                   │
└──────────────────────────────────────────────────────────┘
                          ↓
┌──────────────────────────────────────────────────────────┐
│ Paper Broker                                             │
│   → submit_order() / fill_order()                        │
└──────────────────────────────────────────────────────────┘
```

## Limits

| Limit | Default | Description |
|-------|---------|-------------|
| `max_position_pct` | 0.10 | Max % of equity in one position |
| `max_strategy_pct` | 0.30 | Max % of equity from one strategy |
| `max_total_leverage` | 1.0 | Max sum of |exposures| / equity |
| `max_drawdown_pct` | 0.25 | Max drawdown (peak to trough) |
| `max_daily_loss_pct` | 0.05 | Max % lost in a single day |
| `max_correlation` | 0.70 | Max correlation between positions |
| `max_orders_per_day` | 100 | Max orders per day |
| `max_order_value_cny` | 100K | Max single order notional |

All limits are configurable via `config/default.yaml`.

## Kill Switch

The kill switch is an emergency disengage that prevents ALL new orders
from being submitted. It is engaged automatically on:

- Drawdown >= `kill_switch_drawdown_pct` (default 20%)
- Daily loss >= -10% (hard floor regardless of config)
- N consecutive risk violations (default 5)

Once engaged, all new orders are rejected until manually reset via
`kill_switch.disengage()` (which logs a CRITICAL message and the
disengagement timestamp).

**Production note**: For backtest, the kill switch is disabled by
default. For live/paper trading, enable it via
`BacktestEngine(enable_kill_switch=True)`.

## Position Sizing

Several sizing models are provided (`quant_fund.portfolio.sizing`):

### Volatility Targeting
```python
Sizer(method="vol_target", target_vol=0.10, max_position_pct=0.10)
```
Sizes position so that annualized vol equals `target_vol`. Cap at
`max_position_pct` of equity.

### Kelly (Fractional)
```python
Sizer(method="kelly", kelly_fraction=0.25, ...)
```
1/4 Kelly: uses win rate and win/loss ratio to size the bet.

### Equal Weight
```python
Sizer(method="equal_weight", ...)
```
1/N of equity per position.

### Fixed Fraction
```python
Sizer(method="fixed_fraction", fixed_fraction=0.10, ...)
```
X% of equity per position.

## Backtest Engine Position Model

The backtest engine treats each signal as a **target position weight**:

```
target_notional = |signal.strength| * max_position_pct * equity
order = delta from current_position to target_position
```

This avoids the "always adding to position" bug and matches how real
portfolio managers think.

## Circuit Breakers

In addition to the limits above, the system implements:

1. **Daily loss limit**: If the day's PnL drops below
   `max_daily_loss_pct`, all new orders are rejected for the rest of
   the day.

2. **Drawdown stop**: If equity drops below
   `peak * (1 - max_drawdown_pct)`, all new orders are rejected
   until peak is recovered.

3. **Consecutive violations**: If N orders in a row are rejected
   (e.g., due to a position size change that makes the new order too
   large), the kill switch engages.

## Risk Monitoring

The dashboard exposes:

- `/api/positions` - current positions with unrealized PnL
- `/api/alerts` - recent risk alerts
- `/api/summary` - portfolio summary including kill switch state

Set up alerts via the `MonitoringConfig.alert_webhook` (Slack,
DingTalk, Feishu) or `telegram_bot_token` (Telegram).
