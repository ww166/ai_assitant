# Strategy Library

The system ships with 5 production-quality strategies. Each is a Python
class that inherits from `Strategy` and implements `on_bars()` to return
a list of `Signal` objects.

## 1. Trend Following (`trend_following`)

Classic MA cross + Donchian channel confirmation. Long-only variant
(adapted from managed-futures systems).

**Parameters**:
- `fast` (default 20): Fast MA period
- `slow` (default 60): Slow MA period
- `donchian` (default 80): Donchian channel period

**Logic**:
- LONG when fast MA > slow MA AND close > middle Donchian
- SHORT when fast MA < slow MA AND close < middle Donchian
- Signal strength proportional to MA gap (capped at 1.0)

**Use case**: Capturing long-term trends; works on indexes, large-caps.

## 2. Mean Reversion (`mean_reversion`)

Bollinger Band + RSI double-confirmation.

**Parameters**:
- `bb_period` (default 20): Bollinger band period
- `bb_std` (default 2.0): Bollinger band std multiplier
- `rsi_period` (default 14): RSI period
- `rsi_oversold` (default 30): RSI oversold threshold
- `rsi_overbought` (default 70): RSI overbought threshold

**Logic**:
- BUY when close <= lower BB AND RSI < oversold
- SELL when close >= upper BB AND RSI > overbought
- Signal strength: how far below oversold / above overbought

**Use case**: Range-bound markets, oversold bounces.

## 3. Cross-Sectional Momentum (`momentum`)

Ranks the universe by 12-1 month return (skip last month to avoid
mean-reversion at short horizons) and goes long top decile, short
bottom decile.

**Parameters**:
- `lookback` (default 252): lookback for momentum
- `skip` (default 21): skip recent days (avoid reversal)
- `top_pct` (default 0.10): top decile
- `bottom_pct` (default 0.10): bottom decile

**Logic**:
- For each symbol, compute return over [t-skip-lookback, t-skip]
- Rank all symbols
- Long top 10%, short bottom 10%

**Use case**: Capturing trend across the universe; needs at least 10
symbols to be meaningful.

## 4. Pairs Trading (`pairs_trading`)

Z-score stat arb on cointegrated pairs. User supplies the pair list via
`set_pairs()` before calling `on_bars()`.

**Parameters**:
- `lookback` (default 60): rolling window for z-score
- `entry_z` (default 2.0): z-score to enter
- `exit_z` (default 0.5): z-score to exit

**Logic**:
- For each pair (base, quote): compute spread = base - beta * quote
- Compute z-score of spread
- When |z| > entry_z, enter (long spread if z < -entry_z, short if z > +entry_z)
- When |z| < exit_z, exit

**Use case**: Market-neutral returns from cointegrated pairs (e.g.,
sector ETF + futures, related stocks).

**Note**: Requires `set_pairs([(base1, quote1), (base2, quote2), ...])`
before use. Pair selection should be based on cointegration tests
(out of scope for this library).

## 5. Factor Model (`factor_model`)

Multi-factor composite: momentum + short-term mean-reversion + low-vol.

**Parameters**:
- `momentum_lookback` (default 252): momentum period
- `mr_lookback` (default 5): mean-reversion period
- `vol_lookback` (default 60): vol estimation period
- `top_pct` (default 0.20): top quintile
- `bottom_pct` (default 0.20): bottom quintile
- `weights` (default {mom: 0.5, mr: 0.3, vol: 0.2}): factor weights

**Logic**:
- For each symbol, compute composite score = w_mom * momentum + w_mr * (-short-term reversal) + w_vol * (-vol_z)
- Cross-sectionally rank
- Long top 20%, short bottom 20%

**Use case**: Diversified, low-turnover factor exposure.

## Signal-to-Order Flow

Each `on_bars()` returns signals with `strength` in [-1, 1]. The
backtest engine converts to target positions:

```
target_notional = |strength| * max_position_pct * equity
order = delta from current to target position
```

So a signal of strength=1.0 means "use full position cap (default 10%)
of equity in this symbol". A signal of strength=0.5 means "use 5%".

## Adding a New Strategy

1. Subclass `Strategy` in `src/quant_fund/strategies/`
2. Implement `warmup_period()` and `on_bars()`
3. Register in `strategies/registry.py`
4. Write tests in `tests/unit/test_signals_strategies.py`

```python
from quant_fund.strategies.base import Strategy
from quant_fund.core.types import Signal
from quant_fund.strategies.registry import StrategyRegistry

class MyStrategy(Strategy):
    name = "my_strategy"
    def __init__(self, param1=10, **kwargs):
        super().__init__(param1=param1, **kwargs)
    def warmup_period(self) -> int:
        return self.params["param1"] + 1
    def on_bars(self, history, current_time) -> list[Signal]:
        # Your logic
        return [Signal(symbol="X", datetime=current_time, side=Side.BUY, strength=1.0)]

StrategyRegistry.register("my_strategy", MyStrategy)
```
