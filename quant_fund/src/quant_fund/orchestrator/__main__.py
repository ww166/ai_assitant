"""CLI: python -m quant_fund.orchestrator run [--asof YYYY-MM-DD] [--strategies ...]"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from quant_fund.orchestrator.daily import DailyCycle, DailyCycleConfig
from quant_fund.utils.logging import setup_logging


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Quant Fund Orchestrator: 日级运行",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="执行一次 daily cycle")
    p_run.add_argument("--asof", help="ISO 日期 (默认今天)")
    p_run.add_argument("--universe", default="hs300", help="股票池")
    p_run.add_argument("--lookback", type=int, default=120, help="回看天数")
    p_run.add_argument("--no-macro", action="store_true", help="关闭宏观评估")
    p_run.add_argument("--no-compliance", action="store_true", help="关闭合规")
    p_run.add_argument("--max-single", type=float, default=0.10, help="单只最大权重")
    p_run.add_argument("--max-position", type=float, default=0.95, help="总仓位上限")
    p_run.add_argument("--out", help="结果输出 JSON 文件")

    p_status = sub.add_parser("status", help="查看 orchestrator 状态")
    p_status.add_argument("--state-path", default="logs/orchestrator_state.json",
                            help="状态文件路径")

    args = parser.parse_args()

    if args.command == "run":
        setup_logging(log_level="INFO", log_path=Path("logs"))
        asof = datetime.fromisoformat(args.asof) if args.asof else None
        cfg = DailyCycleConfig(
            universe_name=args.universe,
            lookback_days=args.lookback,
            max_single_weight=args.max_single,
            max_position_pct=args.max_position,
            enable_macro=not args.no_macro,
            enable_compliance=not args.no_compliance,
        )
        dc = DailyCycle(cfg)
        res = dc.run(asof=asof)
        d = res.to_dict()
        if args.out:
            Path(args.out).write_text(json.dumps(d, ensure_ascii=False, indent=2))
            print(f"result written to {args.out}")
        else:
            print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0 if res.ok else 1

    elif args.command == "status":
        from quant_fund.orchestrator.state import OrchestratorState
        s = OrchestratorState.load(args.state_path)
        print(json.dumps(s.to_dict(), ensure_ascii=False, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
