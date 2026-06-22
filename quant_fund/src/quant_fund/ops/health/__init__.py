"""健康检查: 数据源 / 策略 / broker / 状态.

HealthMonitor 定期检查所有组件, 输出:
- 健康 (OK)
- 警告 (WARN) - 性能下降
- 错误 (ERROR) - 不可用
- 离线 (OFFLINE) - 完全无法通讯

配合 Alert 系统自动通知.
"""

from .monitor import (
    HealthCheck, HealthMonitor, HealthStatus, ComponentHealth,
    RecoveryAction, RecoveryManager,
)

__all__ = [
    "HealthCheck", "HealthMonitor", "HealthStatus", "ComponentHealth",
    "RecoveryAction", "RecoveryManager",
]
