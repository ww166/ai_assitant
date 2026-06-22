"""v7 横切关注点包。

包含所有 v7 子包共享的基础设施:
- 强类型 IDs
- 结构化错误(V7Error)
- 配置加载(HarnessConfig)
- 结构化日志(structlog)
- 时间工具
- 公共 Pydantic 验证类型
"""

from v7_shared._version import __version__

__all__ = ["__version__"]