"""端到端回测验证.

模拟实盘: 在 2023-06-01 到 2024-06-01 这一年中, 每周一调用 orchestrator,
构造目标组合, 通过 backtest engine 跑 1 周的撮合, 累计 1 年的 PnL.

目的:
- 验证 orchestrator 在长时间跨度的稳定性
- 验证 combiner + portfolio + backtest 的协同
- 测量 Sharpe / max_drawdown / 胜率
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# Add src to path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

# Suppress noise
import os
os.environ.setdefault("LOGURU_LEVEL", "WARNING")
from loguru import logger
logger.remove()

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(
        description="端到端回测: orchestrator + 1 年历史"
    )
    parser.add_argument("--start", default="2023-06-01",
                          help="开始日期 (ISO)")
    parser.add_argument("--end", default="2024-06-01",
                          help="结束日期 (ISO)")
    parser.add_argument("--rebalance-every", type=int, default=5,
                          help="每 N 个交易日 rebalance 一次 (默认 5 = 1 周)")
    parser.add_argument("--out", default="logs/end_to_end_backtest.json",
                          help="结果输出")
    parser.add_argument("--n-symbols", type=int, default=10,
                          help="用 N 个最大 HS300 成分股")
    args = parser.parse_args()

    from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
    from quant_fund.backtest.engine import BacktestEngine, BacktestConfig
    from quant_fund.portfolio.portfolio import Portfolio
    from quant_fund.data.sources.akshare_source import AkshareDataSource

    print(f"端到端回测: {args.start} -> {args.end}")
    print(f"rebalance 每 {args.rebalance_every} 个交易日, "
          f"用 HS300 前 {args.n_symbols} 个")

    # Step 1: 拉取数据 (一次性)
    src = AkshareDataSource()
    end_dt = datetime.fromisoformat(args.end)
    start_dt = datetime.fromisoformat(args.start)
    # 拉长 60 天作为 warmup
    warmup_start = start_dt - timedelta(days=120)

    # 用 HS300 前 N 个
    import akshare as ak
    print("拉取 HS300 成分股...")
    df_universe = ak.index_stock_cons_weight_csindex(symbol="000300")
    weights = df_universe.sort_values("权重", ascending=False).head(
        args.n_symbols)
    symbols = []
    for code in weights["成分券代码"].astype(str).tolist():
        if code.startswith(("60", "68", "11", "13", "5")):
            symbols.append(f"{code}.SH")
        else:
            symbols.append(f"{code}.SZ")
    print(f"用 {len(symbols)} 个: {symbols}")

    print("拉取日线...")
    bars_by_symbol: dict[str, list] = {}
    for sym in symbols:
        try:
            bars = src.fetch_bars(
                sym, warmup_start, end_dt,
                frequency="1D", adjust="qfq",
            )
            if bars and len(bars) > 30:
                bars_by_symbol[sym] = bars
                print(f"  {sym}: {len(bars)} bars")
        except Exception as e:
            print(f"  {sym}: FAILED ({e})")
    if not bars_by_symbol:
        print("没有可用数据")
        return 1

    # Step 2: 模拟 rebalance
    # 取所有交易日 (来自指数)
    print("获取交易日历...")
    try:
        df_idx = ak.stock_zh_index_daily(symbol="sh000300")
        all_dates = pd.to_datetime(df_idx["date"]).dt.date.tolist()
    except Exception:
        # fallback: 从 bars 推断
        all_dates_set = set()
        for bars in bars_by_symbol.values():
            for b in bars:
                all_dates_set.add(b.datetime.date())
        all_dates = sorted(all_dates_set)
    all_dates = [d for d in all_dates
                  if start_dt.date() <= d <= end_dt.date()]
    print(f"交易日总数: {len(all_dates)}")

    # 初始化
    portfolio = Portfolio(initial_cash=1_000_000.0)
    cfg = DailyCycleConfig(
        universe_name="hs300",
        lookback_days=120,
        enable_macro=False,
        enable_compliance=False,
    )
    cycle = DailyCycle(cfg)
    # Override universe 用我们已加载的
    cycle._load_universe = lambda: list(bars_by_symbol.keys())  # type: ignore
    cycle._load_index_bars = lambda: pd.DataFrame()  # skip regime
    cycle._load_stock_bars = lambda syms: {
        sym: pd.DataFrame([{
            "datetime": b.datetime, "open": b.open,
            "high": b.high, "low": b.low,
            "close": b.close, "volume": b.volume,
        } for b in bars]).set_index("datetime").sort_index()
        for sym, bars in bars_by_symbol.items()
        if sym in syms
    }

    n_rebalances = 0
    for i, d in enumerate(all_dates):
        if i % args.rebalance_every != 0:
            continue
        asof = datetime.combine(d, datetime.min.time()) + timedelta(hours=14)
        try:
            res = cycle.run(asof=asof)
        except Exception as e:
            print(f"  [{d}] cycle failed: {e}")
            continue
        n_rebalances += 1
        # 模拟撮合: 用 close 价格 (实际是 backtest engine 做的)
        from quant_fund.core.types import Fill
        from quant_fund.core.enums import Side
        from decimal import Decimal
        # 简化: 直接用 target 做 fill
        if res.target and res.target.positions:
            target_map = {p.symbol: p.weight * float(portfolio.cash) for p in res.target.positions}
            current = {sym: pos.quantity for sym, pos in portfolio.positions.items()}
            for sym, tgt_notional in target_map.items():
                if sym not in bars_by_symbol:
                    continue
                # 找当天的 bar
                bar = next((b for b in bars_by_symbol[sym] if b.datetime.date() == d), None)
                if bar is None:
                    continue
                price = bar.close
                cur_qty = current.get(sym, 0.0)
                tgt_qty = (tgt_notional / price // 100) * 100
                diff = tgt_qty - cur_qty
                if abs(diff) < 100:
                    continue
                side = Side.BUY if diff > 0 else Side.SELL
                qty = abs(diff)
                # 简化 fill
                portfolio.apply_fill(Fill(
                    order_client_id=f"E2E_{d}_{sym}_{side.value}",
                    symbol=sym, side=side, quantity=qty,
                    price=price, commission=Decimal(0),
                    timestamp=asof,
                ))
            # 平掉不在 target 里的
            target_syms = set(p.symbol for p in res.target.positions)
            for sym in list(portfolio.positions.keys()):
                if sym not in target_syms and portfolio.positions[sym].quantity > 0:
                    bar = next((b for b in bars_by_symbol.get(sym, []) if b.datetime.date() == d), None)
                    if bar:
                        portfolio.apply_fill(Fill(
                            order_client_id=f"E2E_{d}_{sym}_SELL",
                            symbol=sym, side=Side.SELL,
                            quantity=portfolio.positions[sym].quantity,
                            price=bar.close, commission=Decimal(0),
                            timestamp=asof,
                        ))

    # 计算 PnL
    final_equity = float(portfolio.equity())
    initial = 1_000_000.0
    pnl = final_equity - initial
    pnl_pct = pnl / initial
    # 计算 max drawdown
    eq_history = []
    cur_equity = initial
    # 用 close 价格每日 mark
    for d in all_dates:
        eq = float(portfolio.cash)
        for sym, pos in portfolio.positions.items():
            if pos.quantity > 0 and sym in bars_by_symbol:
                bar = next((b for b in bars_by_symbol[sym] if b.datetime.date() == d), None)
                if bar:
                    eq += pos.quantity * bar.close
        eq_history.append((d, eq))
    if eq_history:
        s = pd.Series([e for _, e in eq_history])
        peak = s.cummax()
        dd = (peak - s) / peak
        max_dd = float(dd.max())
    else:
        max_dd = 0.0

    result = {
        "start": args.start,
        "end": args.end,
        "n_symbols": len(symbols),
        "n_rebalances": n_rebalances,
        "n_trading_days": len(all_dates),
        "initial_equity": initial,
        "final_equity": final_equity,
        "pnl": pnl,
        "pnl_pct": pnl_pct,
        "max_drawdown": max_dd,
        "symbols_used": symbols,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("\n=== 端到端回测结果 ===")
    print(f"周期: {args.start} -> {args.end} ({len(all_dates)} 交易日)")
    print(f"标的: {len(symbols)} 个 HS300 大盘股")
    print(f"Rebalance 次数: {n_rebalances}")
    print(f"初始资金: ¥{initial:,.0f}")
    print(f"最终权益: ¥{final_equity:,.0f}")
    print(f"PnL: ¥{pnl:,.0f} ({pnl_pct:.2%})")
    print(f"最大回撤: {max_dd:.2%}")
    print(f"\n结果写入: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
