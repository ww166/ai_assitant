"""Pre-flight 风险审计 CLI.

Usage:
    python -m quant_fund.risk audit [--json]
"""

from __future__ import annotations

import argparse
import json
import sys

from quant_fund.risk.preflight import PreFlightAudit


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pre-flight 风险审计 (实盘前必跑)"
    )
    parser.add_argument("--json", action="store_true",
                          help="输出 JSON")
    parser.add_argument("--out", help="写入文件")
    args = parser.parse_args()

    audit = PreFlightAudit()
    report = audit.run_all()

    if args.json or args.out:
        data = report.to_dict()
        text = json.dumps(data, ensure_ascii=False, indent=2)
        if args.out:
            import os
            os.makedirs(os.path.dirname(args.out) or ".",
                          exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"written to {args.out}")
        else:
            print(text)
    else:
        print(report.print_summary())

    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
