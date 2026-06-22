"""程序化交易报告生成器.

依据: 2024-05 证监会《证券市场程序化交易管理规定》第七条:
"投资者从事程序化交易, 应当向所在会员单位报告账户基本信息、
资金来源、交易策略、技术系统、应急方案等."
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

from quant_fund.compliance.monitor import ComplianceMonitor


class AccountType(StrEnum):
    INDIVIDUAL = "INDIVIDUAL"
    INSTITUTIONAL = "INSTITUTIONAL"
    PRIVATE_FUND = "PRIVATE_FUND"
    PUBLIC_FUND = "PUBLIC_FUND"


class ReportType(StrEnum):
    INITIAL = "INITIAL"             # 首次报告
    CHANGE = "CHANGE"               # 重大变更
    ANNUAL = "ANNUAL"               # 年度报告
    PERIODIC = "PERIODIC"           # 定期 (如有要求)


@dataclass(slots=True)
class AccountInfo:
    """账户基本信息."""
    account_id: str
    account_name: str
    account_type: AccountType
    controller: str                  # 控制人 (自然人或机构)
    id_number: str = ""              # 身份证号 / 机构代码
    capital_source: str = "自有资金"  # 资金来源
    initial_capital: float = 0.0
    broker: str = ""                 # 所在券商


@dataclass(slots=True)
class StrategyInfo:
    """策略信息."""
    name: str
    version: str
    description: str
    instruments: list[str] = field(default_factory=list)
    target_capital: float = 0.0
    max_position_pct: float = 0.0
    frequency: str = "1D"            # 策略频率
    is_high_frequency: bool = False  # 是否高频


@dataclass(slots=True)
class TechnicalSystem:
    """技术系统信息."""
    language: str = "Python"
    framework: str = ""
    server_location: str = ""       # 部署位置
    latency_ms: float = 0.0         # 平均延迟
    has_drill: bool = False         # 是否有灾备
    has_failover: bool = False      # 是否有 failover
    monitoring: str = ""            # 监控系统描述
    test_environment: str = ""      # 测试环境


@dataclass(slots=True)
class ContingencyPlan:
    """应急方案."""
    kill_switch_procedure: str = ""
    data_loss_recovery: str = ""
    broker_disconnect: str = ""
    abnormal_behavior_response: str = ""


@dataclass(slots=True)
class ProgrammaticReport:
    """程序化交易报告 (完整结构)."""
    report_type: ReportType
    report_time: datetime
    account: AccountInfo
    strategies: list[StrategyInfo]
    technical_system: TechnicalSystem
    contingency: ContingencyPlan
    period_start: datetime | None = None
    period_end: datetime | None = None
    trade_statistics: dict[str, Any] = field(default_factory=dict)
    additional_notes: str = ""


class ProgrammaticReportGenerator:
    """程序化交易报告生成器.

    报告用途: 提交给所在会员单位 (券商), 由券商汇总提交给交易所.
    """

    def __init__(self, monitor: ComplianceMonitor | None = None) -> None:
        self.monitor = monitor

    def build_report(
        self,
        report_type: ReportType,
        account: AccountInfo,
        strategies: list[StrategyInfo],
        technical_system: TechnicalSystem,
        contingency: ContingencyPlan,
        period_start: datetime | None = None,
        period_end: datetime | None = None,
        trade_statistics: dict[str, Any] | None = None,
        additional_notes: str = "",
    ) -> ProgrammaticReport:
        """构建报告对象."""
        stats = trade_statistics or {}
        if self.monitor and period_end:
            stats = dict(stats)
            stats["monitor_window"] = self.monitor.statistics()
        return ProgrammaticReport(
            report_type=report_type,
            report_time=datetime.now(),
            account=account,
            strategies=strategies,
            technical_system=technical_system,
            contingency=contingency,
            period_start=period_start,
            period_end=period_end,
            trade_statistics=stats,
            additional_notes=additional_notes,
        )

    def to_dict(self, report: ProgrammaticReport) -> dict[str, Any]:
        """转为可序列化的 dict."""
        return {
            "report_type": report.report_type.value,
            "report_time": report.report_time.isoformat(),
            "account": {
                "account_id": report.account.account_id,
                "account_name": report.account.account_name,
                "account_type": report.account.account_type.value,
                "controller": report.account.controller,
                "id_number": report.account.id_number,
                "capital_source": report.account.capital_source,
                "initial_capital": report.account.initial_capital,
                "broker": report.account.broker,
            },
            "strategies": [
                {
                    "name": s.name, "version": s.version,
                    "description": s.description,
                    "instruments": s.instruments,
                    "target_capital": s.target_capital,
                    "max_position_pct": s.max_position_pct,
                    "frequency": s.frequency,
                    "is_high_frequency": s.is_high_frequency,
                }
                for s in report.strategies
            ],
            "technical_system": {
                "language": report.technical_system.language,
                "framework": report.technical_system.framework,
                "server_location": report.technical_system.server_location,
                "latency_ms": report.technical_system.latency_ms,
                "has_drill": report.technical_system.has_drill,
                "has_failover": report.technical_system.has_failover,
                "monitoring": report.technical_system.monitoring,
                "test_environment": report.technical_system.test_environment,
            },
            "contingency": {
                "kill_switch_procedure": report.contingency.kill_switch_procedure,
                "data_loss_recovery": report.contingency.data_loss_recovery,
                "broker_disconnect": report.contingency.broker_disconnect,
                "abnormal_behavior_response": report.contingency.abnormal_behavior_response,
            },
            "period_start": (report.period_start.isoformat()
                              if report.period_start else None),
            "period_end": (report.period_end.isoformat()
                            if report.period_end else None),
            "trade_statistics": report.trade_statistics,
            "additional_notes": report.additional_notes,
        }

    def to_json(self, report: ProgrammaticReport,
                indent: int = 2) -> str:
        """转为 JSON 字符串."""
        return json.dumps(self.to_dict(report), indent=indent,
                          ensure_ascii=False)

    def to_text(self, report: ProgrammaticReport) -> str:
        """转为可读文本 (用于人工 review 和提交券商)."""
        lines: list[str] = []
        lines.append("=" * 60)
        lines.append(f"程序化交易报告 - {report.report_type.value}")
        lines.append(f"报告时间: {report.report_time.isoformat()}")
        lines.append("=" * 60)
        lines.append("")
        lines.append("【账户基本信息】")
        acc = report.account
        lines.append(f"  账户 ID: {acc.account_id}")
        lines.append(f"  账户名称: {acc.account_name}")
        lines.append(f"  账户类型: {acc.account_type.value}")
        lines.append(f"  控制人: {acc.controller}")
        lines.append(f"  身份证号/机构代码: {acc.id_number}")
        lines.append(f"  资金来源: {acc.capital_source}")
        lines.append(f"  初始资金: ¥{acc.initial_capital:,.2f}")
        lines.append(f"  所在券商: {acc.broker}")
        lines.append("")
        lines.append("【策略信息】")
        for i, s in enumerate(report.strategies, 1):
            lines.append(f"  策略 {i}: {s.name} v{s.version}")
            lines.append(f"    描述: {s.description}")
            lines.append(f"    频率: {s.frequency}")
            lines.append(f"    是否高频: {s.is_high_frequency}")
            lines.append(f"    目标资金: ¥{s.target_capital:,.2f}")
            lines.append(f"    最大单票仓位: {s.max_position_pct:.1%}")
            if s.instruments:
                lines.append(f"    标的池 ({len(s.instruments)} 只): {', '.join(s.instruments[:5])}"
                              + (f" ... 等 {len(s.instruments)} 只" if len(s.instruments) > 5 else ""))
        lines.append("")
        lines.append("【技术系统】")
        ts = report.technical_system
        lines.append(f"  开发语言: {ts.language}")
        lines.append(f"  框架: {ts.framework}")
        lines.append(f"  服务器位置: {ts.server_location}")
        lines.append(f"  平均延迟: {ts.latency_ms} ms")
        lines.append(f"  灾备: {'有' if ts.has_drill else '无'}")
        lines.append(f"  Failover: {'有' if ts.has_failover else '无'}")
        lines.append(f"  监控系统: {ts.monitoring}")
        lines.append(f"  测试环境: {ts.test_environment}")
        lines.append("")
        lines.append("【应急方案】")
        c = report.contingency
        lines.append(f"  Kill Switch 流程: {c.kill_switch_procedure}")
        lines.append(f"  数据丢失恢复: {c.data_loss_recovery}")
        lines.append(f"  经纪商断连: {c.broker_disconnect}")
        lines.append(f"  异常行为响应: {c.abnormal_behavior_response}")
        lines.append("")
        if report.period_start and report.period_end:
            lines.append("【报告周期】")
            lines.append(f"  开始: {report.period_start.isoformat()}")
            lines.append(f"  结束: {report.period_end.isoformat()}")
        if report.trade_statistics:
            lines.append("")
            lines.append("【交易统计】")
            for k, v in report.trade_statistics.items():
                lines.append(f"  {k}: {v}")
        if report.additional_notes:
            lines.append("")
            lines.append("【附加说明】")
            lines.append(f"  {report.additional_notes}")
        lines.append("")
        lines.append("=" * 60)
        lines.append("报告人: ________________  日期: ________________")
        lines.append("=" * 60)
        return "\n".join(lines)

    def save(self, report: ProgrammaticReport, path: Path | str,
              format: str = "json") -> None:
        """保存报告到文件."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if format == "json":
            p.write_text(self.to_json(report))
        elif format == "text":
            p.write_text(self.to_text(report))
        else:
            raise ValueError(f"unsupported format: {format}")
