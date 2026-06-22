"""人工干预 CLI.

Usage:
    python -m quant_fund.ops.cli stop [--reason "..."]
    python -m quant_fund.ops.cli pause [--reason "..."]
    python -m quant_fund.ops.cli resume
    python -m quant_fund.ops.cli cancel-all
    python -m quant_fund.ops.cli flatten [--symbol X.SH]
    python -m quant_fund.ops.cli blacklist <add|remove|list> [SYMBOL] [--reason "..."]
    python -m quant_fund.ops.cli kill-switch-disengage
    python -m quant_fund.ops.cli status

所有操作写入审计日志 (logs/audit.log).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from quant_fund.ops.alerter import Alerter
from quant_fund.ops.override import (
    Blacklist, OverrideAction, OverrideController,
)
from quant_fund.risk.kill_switch import KillSwitch
from quant_fund.utils.logging import setup_logging


def build_controller() -> OverrideController:
    """构造控制器 (使用默认配置)."""
    setup_logging(log_level="INFO", log_path=Path("logs"))
    alerter = Alerter(log_path="logs/alerts.log")
    return OverrideController(
        kill_switch=KillSwitch.load("logs/kill_switch.json"),
        blacklist=Blacklist.load("logs/blacklist.json"),
        alerter=alerter,
        audit_log_path="logs/audit.log",
        actor="cli",
        state_path="logs/override_state.json",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Quant Fund 人工干预 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_stop = sub.add_parser("stop", help="紧急停机 (engages kill switch)")
    p_stop.add_argument("--reason", default="user stop")
    p_pause = sub.add_parser("pause", help="暂停新订单")
    p_pause.add_argument("--reason", default="user pause")
    sub.add_parser("resume", help="恢复")
    sub.add_parser("cancel-all", help="撤销所有未成交订单")
    p = sub.add_parser("flatten", help="清仓")
    p.add_argument("--symbol", help="只清仓指定股票")

    p = sub.add_parser("blacklist", help="管理黑名单")
    bl_sub = p.add_subparsers(dest="bl_command", required=True)
    add = bl_sub.add_parser("add", help="加入黑名单")
    add.add_argument("symbol")
    add.add_argument("--reason", default="")
    add.add_argument("--days", type=int, default=0,
                    help="0=永不过期, 否则 N 天后过期")
    rm = bl_sub.add_parser("remove", help="移除黑名单")
    rm.add_argument("symbol")
    bl_sub.add_parser("list", help="查看黑名单")

    sub.add_parser("kill-switch-disengage", help="解除 kill switch")
    sub.add_parser("status", help="查看系统状态")

    args = parser.parse_args()
    ctrl = build_controller()

    if args.command == "stop":
        reason = getattr(args, "reason", "") or "user requested"
        ctrl.stop(reason=reason)
        print(f"✓ 系统已停机: {reason}")
    elif args.command == "pause":
        reason = getattr(args, "reason", "") or "user requested"
        ctrl.pause(reason=reason)
        print(f"✓ 系统已暂停: {reason}")
    elif args.command == "resume":
        ctrl.resume()
        print("✓ 系统已恢复")
    elif args.command == "cancel-all":
        n = ctrl.cancel_all()
        print(f"✓ 已撤销 {n} 笔订单")
    elif args.command == "flatten":
        n = ctrl.flatten(symbol=args.symbol)
        if args.symbol:
            print(f"✓ 已清仓 {args.symbol} (共 {n} 笔)")
        else:
            print(f"✓ 已清仓所有持仓 (共 {n} 笔)")
    elif args.command == "blacklist":
        if args.bl_command == "add":
            from datetime import datetime, timedelta
            until = None
            if args.days > 0:
                until = datetime.now() + timedelta(days=args.days)
            ctrl.blacklist_add(args.symbol, reason=args.reason, until=until)
            ctrl.blacklist.save("logs/blacklist.json")
            print(f"✓ {args.symbol} 已加入黑名单" +
                  (f" ({args.days} 天后过期)" if until else " (永不过期)"))
        elif args.bl_command == "remove":
            if ctrl.blacklist_remove(args.symbol):
                ctrl.blacklist.save("logs/blacklist.json")
                print(f"✓ {args.symbol} 已从黑名单移除")
            else:
                print(f"✗ {args.symbol} 不在黑名单中")
        elif args.bl_command == "list":
            bl = ctrl.blacklist_list()
            if not bl:
                print("黑名单为空")
            else:
                print(f"黑名单 ({len(bl)} 项):")
                for sym, info in bl.items():
                    print(f"  {sym} | 原因: {info.get('reason', '')} | "
                          f"添加者: {info.get('added_by', '')}")
    elif args.command == "kill-switch-disengage":
        if ctrl.kill_switch_disengage():
            print("✓ Kill switch 已解除")
        else:
            print("✗ Kill switch 未触发")
    elif args.command == "status":
        print("Kill switch:", "ENGAGED" if ctrl.kill_switch.is_engaged else "OK")
        print("Paused:", ctrl.is_paused())
        bl = ctrl.blacklist_list()
        print(f"黑名单: {len(bl)} 项")
    return 0


if __name__ == "__main__":
    sys.exit(main())
