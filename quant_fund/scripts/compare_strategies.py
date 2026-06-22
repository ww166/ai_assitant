"""多策略对比: 同一组数据, 5 个策略, 严格/理想回测对比."""
from __future__ import annotations
import sys, json, time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from loguru import logger
logger.remove()

from quant_fund.core.types import Bar
from quant_fund.backtest.engine import BacktestEngine, BacktestConfig
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.trend_following import TrendFollowingStrategy
from quant_fund.strategies.mean_reversion import MeanReversionStrategy
from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
from quant_fund.strategies.factor_model import FactorModelStrategy


def build_config(slippage_bps, risk_enabled, initial_capital):
    return BacktestConfig(
        initial_capital=initial_capital,
        commission_rate=0.00025,
        commission_min=5.0,
        stamp_tax_rate=0.0005,
        slippage_alpha=0.6,
        slippage_spread_bps=slippage_bps,
        target_vol=0.10,
        max_position_pct=0.10,
        enforce_limit_lock=risk_enabled,
        enforce_suspension=risk_enabled,
        enforce_t_plus_one=risk_enabled,
        enforce_min_commission=risk_enabled,
        enable_kill_switch=False,
        max_order_value_cny=500_000.0,
    )


def make_strategies():
    return {
        "trend_20_60":       TrendFollowingStrategy(short_window=20, long_window=60),
        "trend_10_30":       TrendFollowingStrategy(short_window=10, long_window=30),
        "mean_rev_bb_rsi":   MeanReversionStrategy(bb_period=20, bb_std=2.0, rsi_period=14),
        "momentum_60_5":     CrossSectionalMomentumStrategy(lookback=60, skip=5, top_k=0.2),
        "factor_composite":  FactorModelStrategy(top_k=20),
    }


def load_data(symbols, start, end):
    import akshare as ak
    bars = []
    for sym in symbols:
        try:
            code = sym.split(".")[0]
            code2 = ("sh" if sym.endswith(".SH") else "sz") + code
            df = ak.stock_zh_a_daily(symbol=code2, adjust="qfq")
            df["date"] = pd.to_datetime(df["date"])
            df = df.set_index("date").sort_index()
            df = df[start:end]
            for dt, row in df.iterrows():
                bars.append(Bar(
                    symbol=sym, datetime=dt.to_pydatetime(),
                    open=float(row["open"]), high=float(row["high"]),
                    low=float(row["low"]), close=float(row["close"]),
                    volume=float(row["volume"]),
                    amount=float(row.get("amount", row["volume"]*row["close"])),
                    frequency="1D", adj_type="qfq",
                ))
        except Exception as e:
            print(f"  {sym} FAIL: {e}")
    print(f"  共 {len(bars)} 条 bar, {len(set(b.symbol for b in bars))} 个 symbol")
    return bars


def run_one(strat, bars, config, risk_limits):
    eng = BacktestEngine(config=config, risk_limits=risk_limits)
    res = eng.run(strat, bars)
    metrics = res.metrics or {}
    equity_curve = res.equity_curve
    final_eq = float(equity_curve["equity"].iloc[-1]) if len(equity_curve) > 0 else config.initial_capital
    return {
        "return_pct": (final_eq - config.initial_capital) / config.initial_capital * 100,
        "sharpe": float(metrics.get("sharpe", 0) or 0),
        "max_dd": float(metrics.get("max_drawdown", 0) or 0) * 100,
        "n_orders": len(res.orders),
        "n_fills": len(res.fills),
        "rejections": dict(res.rejections),
        "limit_skips": res.limit_lock_skips,
        "susp_skips": res.suspension_skips,
        "t1_blocks": res.t1_blocks,
    }


def main():
    print("="*70)
    print("多策略对比: 5 个策略, 严格回测 vs 理想回测")
    print("="*70)
    
    symbols = [
        "600519.SH", "601318.SH", "000858.SZ", "600036.SH",
        "000333.SZ", "600276.SH", "601012.SH", "002594.SZ",
    ]
    start = "2023-01-01"
    end = "2025-06-01"
    initial_capital = 1_000_000.0

    print(f"标的: {len(symbols)} 只 (沪深 300 成分)")
    print(f"周期: {start} -> {end}")
    print(f"资金: ¥{initial_capital:,.0f}")
    print()
    print("拉取日线数据...")
    bars = load_data(symbols, start, end)
    if len(bars) < 1000:
        print("数据不足, 退出")
        return 1
    print()

    risk_limits = RiskLimits(
        max_position_pct=0.10,
        max_order_value_cny=500_000.0,
        max_total_leverage=1.0,
    )

    results = {}
    strategies = make_strategies()
    for name, strat in strategies.items():
        for mode in ["ideal", "strict"]:
            slippage = 5.0 if mode == "ideal" else 30.0
            risk = (mode == "strict")
            cfg = build_config(slippage, risk, initial_capital)
            t0 = time.time()
            try:
                r = run_one(strat, bars, cfg, risk_limits)
                elapsed = time.time() - t0
                results.setdefault(name, {})[mode] = r
                print(f"  {name:20s} | {mode:6s} | ret={r['return_pct']:+6.2f}% | Sharpe={r['sharpe']:5.2f} | DD={r['max_dd']:5.2f}% | orders={r['n_orders']:4d} | fills={r['n_fills']:3d} | {elapsed:4.1f}s")
            except Exception as e:
                print(f"  {name:20s} | {mode:6s} | ERROR: {e}")
                results.setdefault(name, {})[mode] = {"error": str(e)}

    print()
    print("="*70)
    print("汇总: 严格 vs 理想")
    print("="*70)
    print(f"{'策略':22s} | {'理想Sharpe':>10s} | {'严格Sharpe':>10s} | {'理想回撤':>8s} | {'严格回撤':>8s} | {'Sharpe衰减':>10s} | {'成交率(严)':>10s}")
    print("-"*105)
    for name, r in results.items():
        s_i = r.get("ideal", {})
        s_s = r.get("strict", {})
        sh_i = s_i.get("sharpe", 0)
        sh_s = s_s.get("sharpe", 0)
        dd_i = s_i.get("max_dd", 0)
        dd_s = s_s.get("max_dd", 0)
        decay = (1 - sh_s/sh_i)*100 if sh_i != 0 else 0
        fill_rate = (s_s.get("n_fills", 0) / s_s.get("n_orders", 1) * 100) if s_s.get("n_orders", 0) > 0 else 0
        print(f"{name:22s} | {sh_i:>10.2f} | {sh_s:>10.2f} | {dd_i:>7.2f}% | {dd_s:>7.2f}% | {decay:>9.1f}% | {fill_rate:>9.1f}%")

    out = ROOT / "logs" / f"compare_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n详细结果: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
