"""Walk-forward 端到端参数寻优 (Stage 10 真实部署).

用法:
    python scripts/walk_forward_e2e.py --start 2022-01-01 --end 2024-06-01
    python scripts/walk_forward_e2e.py --start 2023-01-01 --end 2024-06-01 --n-symbols 5

设计:
- 训练 (in-sample) 找最优参数 (e.g. fast MA / slow MA)
- 测试 (out-of-sample) 验证是否过拟合
- detect_overfit() 自动判别

输出:
- logs/walk_forward.json (详细每 fold)
- 终端打印 Sharpe 衰减 + OOS 总收益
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
        description="Walk-forward 端到端寻优 (Stage 10 真实部署)"
    )
    parser.add_argument("--start", default="2022-01-01",
                          help="回测开始日期")
    parser.add_argument("--end", default="2024-06-01",
                          help="回测结束日期")
    parser.add_argument("--n-symbols", type=int, default=5,
                          help="HS300 标的数 (小一些跑得快)")
    parser.add_argument("--strategy", default="trend_following",
                          help="策略名")
    parser.add_argument("--train-days", type=int, default=120,
                          help="训练期 (默认 1 年)")
    parser.add_argument("--test-days", type=int, default=30,
                          help="测试期 (默认 3 月)")
    parser.add_argument("--out", default="logs/walk_forward.json",
                          help="结果输出")
    args = parser.parse_args()

    from quant_fund.strategies.trend_following import TrendFollowingStrategy
    from quant_fund.optimization.walk_forward import (
        WalkForwardOptimizer, OptimizeMetric,
        detect_overfit, generate_param_combinations,
    )
    from quant_fund.backtest.engine import BacktestConfig
    from quant_fund.data.sources.akshare_source import AkshareDataSource
    from quant_fund.core.types import Bar
    import akshare as ak
    import pandas as pd

    print(f"=== Walk-forward 端到端寻优 ===")
    print(f"区间: {args.start} -> {args.end}")
    print(f"策略: {args.strategy}, 标的: {args.n_symbols}")
    print(f"训练期 {args.train_days} 天, 测试期 {args.test_days} 天")
    print()

    # 1. 拉数据
    print("拉取 HS300 + 指数数据...")
    src = AkshareDataSource()
    end_dt = datetime.fromisoformat(args.end)
    start_dt = datetime.fromisoformat(args.start) - timedelta(days=120)

    # 指数
    all_bars: list[Bar] = []
    try:
        df_idx = ak.stock_zh_index_daily(symbol="sh000300")
        df_idx["date"] = pd.to_datetime(df_idx["date"])
        df_idx = df_idx.set_index("date").sort_index()
        for dt, row in df_idx.iterrows():
            d = pd.to_datetime(dt).to_pydatetime()
            all_bars.append(Bar(
                symbol="000300.SH", datetime=d,
                open=float(row["open"]), high=float(row["high"]),
                low=float(row["low"]), close=float(row["close"]),
                volume=float(row["volume"]), amount=0,
                frequency="1D", adj_type="qfq",
            ))
        print(f"  000300.SH: {len(df_idx)} bars")
    except Exception as e:
        print(f"  000300.SH 失败: {e}")
        return 1

    # HS300 成分股
    df_universe = ak.index_stock_cons_weight_csindex(symbol="000300")
    weights = df_universe.sort_values("权重", ascending=False).head(
        args.n_symbols * 2)
    symbols: list[str] = []
    for _, row in weights.iterrows():
        code = str(row["成分券代码"])
        if code.startswith(("60", "68", "11", "13", "5")):
            symbols.append(f"{code}.SH")
        else:
            symbols.append(f"{code}.SZ")
    symbols = symbols[:args.n_symbols]
    print(f"  HS300 标的: {symbols[:5]}...")

    n_loaded = 0
    for sym in symbols:
        try:
            bars = src.fetch_bars(sym, start_dt, end_dt,
                                    frequency="1D", adjust="qfq")
            if bars and len(bars) > 60:
                all_bars.extend(bars)
                n_loaded += 1
        except Exception:
            pass
    print(f"  加载 {n_loaded} 只股票")
    if n_loaded < 3:
        print("数据不足, 至少 3 只")
        return 1
    print()

    # 2. 构造策略 + 参数网格
    # 自动调整: 数据量 vs train+test 长度
    total_data_days = (end_dt - datetime.fromisoformat(args.start)).days
    if args.train_days + args.test_days > total_data_days:
        # 缩短 train, 让至少 1 fold 能跑
        old_train = args.train_days
        old_test = args.test_days
        args.train_days = max(30, int(total_data_days * 0.6))
        args.test_days = max(15, int(total_data_days * 0.2))
        print(f"  数据 {total_data_days} 天, 调整 train {old_train}->{args.train_days}, "
              f"test {old_test}->{args.test_days}")
    print("构造参数网格 + 跑 walk-forward...")
    if args.strategy == "trend_following":
        param_grid = generate_param_combinations({
            "fast": [5, 10, 20, 30],
            "slow": [40, 60, 90, 120],
            "donchian": [60, 80, 120],
        })
        # 过滤 fast < slow
        param_grid = [p for p in param_grid if p["fast"] < p["slow"]]
        # 也过滤 donchian >= slow
        param_grid = [p for p in param_grid if p["donchian"] >= p["slow"]]
        strategy_class = TrendFollowingStrategy
    else:
        print(f"未知策略 {args.strategy}")
        return 1

    print(f"  参数组合数: {len(param_grid)}")

    # 3. 跑 walk-forward
    bt_config = BacktestConfig(
        initial_capital=1_000_000.0,
        commission_rate=0.00025,
        commission_min=5.0,
        stamp_tax_rate=0.0005,
        slippage_alpha=0.6,
        max_position_pct=0.10,
        t_plus_one=True,
        lot_size=100,
        close_on_no_signal=True,
    )
    optimizer = WalkForwardOptimizer(
        strategy_class=strategy_class,
        param_grid=param_grid,
        bars=all_bars,
        backtest_config=bt_config,
        train_period_days=args.train_days,
        test_period_days=args.test_days,
        optimize_metric=OptimizeMetric.SHARPE,
    )
    try:
        # run() 无参, 用 bars 自身算 start/end
        result = optimizer.run()
    except Exception as e:
        print(f"  walk-forward 失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # 4. 输出结果
    print()
    print("=" * 60)
    print("Walk-forward 结果")
    print("=" * 60)
    print(f"Folds: {len(result.folds)}")
    print()
    print(f"{'Fold':<5} {'Train':<12} {'Test':<12} {'IS Sharpe':<12} {'OOS Sharpe':<12} {'最优参数':<20}")
    print("-" * 80)
    for fold in result.folds:
        is_sharpe = fold.in_sample_metrics.get("sharpe", 0.0)
        oos_sharpe = fold.out_of_sample_metrics.get("sharpe", 0.0)
        params_str = ", ".join(f"{k}={v}" for k, v in fold.best_params.items())
        print(f"{fold.fold:<5} {str(fold.train_start.date())[:10]:<12} "
              f"{str(fold.test_start.date())[:10]:<12} "
              f"{is_sharpe:<12.2f} "
              f"{oos_sharpe:<12.2f} "
              f"{params_str[:20]:<20}")

    if result.folds:
        avg_is = sum(f.in_sample_metrics.get("sharpe", 0.0)
                       for f in result.folds) / len(result.folds)
        avg_oos = sum(f.out_of_sample_metrics.get("sharpe", 0.0)
                         for f in result.folds) / len(result.folds)
        print()
        print(f"平均 IS Sharpe: {avg_is:.2f}")
        print(f"平均 OOS Sharpe: {avg_oos:.2f}")
        if avg_is > 0:
            sharpe_decay = (avg_is - avg_oos) / abs(avg_is) if avg_is != 0 else 0
            print(f"Sharpe 衰减: {sharpe_decay:.1%}")

        is_overfit, reason = detect_overfit(
            result.folds, avg_is=avg_is, avg_oos=avg_oos,
        )
        print(f"过拟合检测: {'是 ⚠' if is_overfit else '否 ✓'} ({reason})")

    # 5. 保存
    output = {
        "config": {
            "start": args.start, "end": args.end,
            "n_symbols": args.n_symbols,
            "strategy": args.strategy,
            "train_days": args.train_days,
            "test_days": args.test_days,
            "n_param_combinations": len(param_grid),
        },
        "folds": [{
            "fold": f.fold,
            "train_start": str(f.train_start.date()),
            "train_end": str(f.train_end.date()),
            "test_start": str(f.test_start.date()),
            "test_end": str(f.test_end.date()),
            "in_sample_sharpe": f.in_sample_metrics.get("sharpe", 0.0),
            "out_of_sample_sharpe": f.out_of_sample_metrics.get("sharpe", 0.0),
            "in_sample_metrics": f.in_sample_metrics,
            "out_of_sample_metrics": f.out_of_sample_metrics,
            "best_params": f.best_params,
        } for f in result.folds],
        "summary": {
            "n_folds": len(result.folds),
            "avg_is_sharpe": avg_is if result.folds else 0,
            "avg_oos_sharpe": avg_oos if result.folds else 0,
            "is_overfit": is_overfit,
            "reason": reason,
        },
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(output, ensure_ascii=False, indent=2,
                                          default=str))
    print(f"\n结果写入: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
