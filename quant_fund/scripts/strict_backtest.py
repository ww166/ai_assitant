"""严格回测: 用完整 BacktestEngine (含 microstructure) 验证真实滑点下的 PnL.

对比:
- 简化 fill (orchestrator 内) - 没滑点, 100% 成交
- 严格回测 (backtest engine) - 涨跌停拒单, T+1, 停牌, 滑点, 5元最低佣金

目的: 看 PnL 在真实约束下会差多少.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

import os
os.environ.setdefault("LOGURU_LEVEL", "WARNING")
from loguru import logger
logger.remove()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="严格回测: 完整 microstructure"
    )
    parser.add_argument("--start", default="2023-06-01",
                          help="开始日期 (ISO)")
    parser.add_argument("--end", default="2024-06-01",
                          help="结束日期 (ISO)")
    parser.add_argument("--n-symbols", type=int, default=10,
                          help="HS300 标的数")
    parser.add_argument("--initial-capital", type=float, default=1_000_000.0,
                          help="初始资金 (元)")
    parser.add_argument("--max-position-pct", type=float, default=0.10,
                          help="单只最大仓位")
    parser.add_argument("--out", default="logs/strict_backtest.json",
                          help="结果输出")
    args = parser.parse_args()

    from quant_fund.strategies.multi_strategy import RegimeAwareMultiStrategy
    from quant_fund.strategies.trend_following import TrendFollowingStrategy
    from quant_fund.strategies.mean_reversion import MeanReversionStrategy
    from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
    from quant_fund.strategies.factor_model import FactorModelStrategy
    from quant_fund.backtest.engine import BacktestEngine, BacktestConfig
    from quant_fund.data.sources.akshare_source import AkshareDataSource
    from quant_fund.core.types import Bar

    print(f"严格回测: {args.start} -> {args.end}")
    print(f"标的数: {args.n_symbols}, 初始资金: ¥{args.initial_capital:,.0f}")
    print(f"单只最大仓位: {args.max_position_pct:.1%}")
    print()

    # 1. 拉取 HS300 成分股
    import akshare as ak
    print("拉取 HS300 成分股...")
    df_universe = ak.index_stock_cons_weight_csindex(symbol="000300")
    weights = df_universe.sort_values("权重", ascending=False).head(
        args.n_symbols)
    symbols: list[str] = []
    for code in weights["成分券代码"].astype(str).tolist():
        if code.startswith(("60", "68", "11", "13", "5")):
            symbols.append(f"{code}.SH")
        else:
            symbols.append(f"{code}.SZ")
    print(f"用 {len(symbols)} 个: {symbols[:5]}...")

    # 2. 拉取日线 (包含 000300.SH 作为 index)
    print("拉取日线...")
    src = AkshareDataSource()
    end_dt = datetime.fromisoformat(args.end)
    start_dt = datetime.fromisoformat(args.start) - timedelta(days=120)

    all_bars: list[Bar] = []
    # 沪深 300 指数 (必须 000300.SH 包含)
    try:
        df_idx = ak.stock_zh_index_daily(symbol="sh000300")
        df_idx["date"] = pd.to_datetime(df_idx["date"])
        df_idx = df_idx.set_index("date").sort_index()
        # 用 close 构造 bar
        for dt, row in df_idx.iterrows():
            d = pd.to_datetime(dt).to_pydatetime()
            all_bars.append(Bar(
                symbol="000300.SH", datetime=d,
                open=float(row["open"]), high=float(row["high"]),
                low=float(row["low"]), close=float(row["close"]),
                volume=float(row["volume"]), amount=0,
                frequency="1D", adj_type="qfq",
            ))
        print(f"  000300.SH (指数): {len(df_idx)} bars")
    except Exception as e:
        print(f"  000300.SH 失败: {e}")
        return 1

    # 各成分股
    n_loaded = 0
    for sym in symbols:
        try:
            bars = src.fetch_bars(
                sym, start_dt, end_dt,
                frequency="1D", adjust="qfq",
            )
            if bars and len(bars) > 60:
                all_bars.extend(bars)
                n_loaded += 1
        except Exception as e:
            print(f"  {sym}: FAILED ({e})")
    print(f"  {n_loaded} 个股票加载完成")
    if n_loaded < 3:
        print("数据不足")
        return 1

    # 3. 构造多策略
    print("构造策略组合...")
    multi = RegimeAwareMultiStrategy(
        strategies=[
            TrendFollowingStrategy(short_window=20, long_window=60),
            MeanReversionStrategy(bb_period=20, bb_std=2.0,
                                    rsi_period=14, rsi_oversold=30,
                                    rsi_overbought=70),
            CrossSectionalMomentumStrategy(lookback=60, top_k=0.2),
            FactorModelStrategy(top_k=20),
        ],
        index_symbol="000300.SH",
        max_combined_weight=args.max_position_pct,
    )
    # 设置 regime-aware 权重
    from quant_fund.regime.detector import MarketRegime
    multi.combiner.set_regime_weights(MarketRegime.BULL, {
        "trend_following": 0.35, "momentum": 0.30, "factor_model": 0.20,
        "mean_reversion": 0.10, "cross_momentum": 0.05,
    })
    multi.combiner.set_regime_weights(MarketRegime.BEAR, {
        "mean_reversion": 0.40, "factor_model": 0.30,
        "trend_following": 0.15, "momentum": 0.10, "cross_momentum": 0.05,
    })
    multi.combiner.set_regime_weights(MarketRegime.SIDEWAYS, {
        "mean_reversion": 0.35, "factor_model": 0.25,
        "trend_following": 0.20, "momentum": 0.10, "cross_momentum": 0.10,
    })
    multi.combiner.set_regime_weights(MarketRegime.CRASH, {
        "mean_reversion": 0.40, "factor_model": 0.30,
        "trend_following": 0.10, "momentum": 0.10, "cross_momentum": 0.10,
    })

    # 4. Backtest engine
    print("运行严格回测 (含 microstructure)...")
    cfg = BacktestConfig(
        initial_capital=args.initial_capital,
        commission_rate=0.00025,  # 万 2.5
        commission_min=5.0,
        stamp_tax_rate=0.0005,   # 千 0.5 (卖出)
        slippage_alpha=0.6,
        slippage_spread_bps=5.0,
        max_position_pct=args.max_position_pct,
        t_plus_one=True,
        lot_size=100,
        close_on_no_signal=True,
        enforce_limit_lock=True,
        enforce_suspension=True,
        enforce_t_plus_one=True,
    )
    engine = BacktestEngine(config=cfg)
    result = engine.run(strategy=multi, bars=all_bars)

    # 5. 报告
    print()
    print("=" * 60)
    print("严格回测结果")
    print("=" * 60)
    m = result.metrics
    print(f"周期: {args.start} -> {args.end}")
    print(f"标的数: {len(symbols)}")
    print(f"初始资金: ¥{args.initial_capital:,.0f}")
    print(f"最终资金: ¥{m.get('final_equity', 0):,.0f}")
    pnl = m.get("total_return", 0) * args.initial_capital
    print(f"总收益: ¥{pnl:,.0f} ({m.get('total_return', 0):.2%})")
    print(f"年化收益: {m.get('annual_return', 0):.2%}")
    print(f"Sharpe: {m.get('sharpe', 0):.2f}")
    print(f"最大回撤: {m.get('max_drawdown', 0):.2%}")
    print(f"波动率 (年化): {m.get('volatility', 0):.2%}")
    print(f"胜率: {m.get('win_rate', 0):.1%}")
    print()
    print("微观结构统计 (真实约束下):")
    print(f"  涨跌停拒单: {result.limit_lock_skips}")
    print(f"  停牌跳过: {result.suspension_skips}")
    print(f"  T+1 限制卖出: {result.t1_blocks}")
    print(f"  拒绝类型: {dict(result.rejections)}")
    print(f"  订单总数: {len(result.orders)}")
    print(f"  成交总数: {len(result.fills)}")
    if result.orders:
        print(f"  成交率: {len(result.fills) / len(result.orders):.1%}")
    print()

    # 保存
    output = {
        "config": {
            "start": args.start, "end": args.end,
            "n_symbols": len(symbols),
            "initial_capital": args.initial_capital,
            "max_position_pct": args.max_position_pct,
        },
        "symbols": symbols,
        "metrics": m,
        "microstructure": {
            "limit_lock_skips": result.limit_lock_skips,
            "suspension_skips": result.suspension_skips,
            "t1_blocks": result.t1_blocks,
            "rejections": dict(result.rejections),
            "n_orders": len(result.orders),
            "n_fills": len(result.fills),
            "fill_rate": (len(result.fills) / len(result.orders)
                          if result.orders else 0),
        },
        "equity_curve": result.equity_curve.reset_index().to_dict("records")
            if not result.equity_curve.empty else [],
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(output, ensure_ascii=False, indent=2,
                                          default=str))
    print(f"结果写入: {args.out}")
    return 0


if __name__ == "__main__":
    import pandas as pd
    sys.exit(main())
