"""Orchestrator: 端到端 daily run cycle.

将 quant_fund 的所有组件串成一个生产可用的日级运行流程:
1. 加载数据 (data sources) + 数据质量检查
2. 检测市场状态 (RegimeDetector) + 宏观状态 (MacroRegimeScorer)
3. 运行所有策略 (strategies)
4. 用 StrategyCombiner 合并信号 (regime-aware)
5. 应用合规模块 (compliance) + 人工干预 (override: kill switch / blacklist / pause)
6. 构造目标组合 + 转换为订单
7. 提交到 paper broker / 真实券商
8. 更新 PnL / 策略表现 / 状态

设计原则:
- 单一职责: 每个子步骤独立可测
- 真实数据: 所有数据源来自 akshare, 不 mock
- 工业级: 类型注解, 错误处理, 状态持久化, 审计日志
- 日级别: 不做高频, 强调稳定和可持续
"""

from .daily import DailyCycle, DailyCycleConfig, DailyCycleResult
from .portfolio import TargetPortfolio, TargetPosition
from .state import OrchestratorState, state_path_default

__all__ = [
    "DailyCycle",
    "DailyCycleConfig",
    "DailyCycleResult",
    "TargetPortfolio",
    "TargetPosition",
    "OrchestratorState",
    "state_path_default",
]
