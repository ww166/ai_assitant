"""Custom exceptions for the trading system.

Hierarchy:
    QuantFundError (base)
    ├── ConfigError
    ├── DataError
    │   ├── DataSourceError
    │   ├── DataValidationError
    │   └── DataNotFoundError
    ├── StrategyError
    │   ├── SignalGenerationError
    │   └── InvalidSignalError
    ├── RiskError
    │   ├── RiskLimitExceeded
    │   └── KillSwitchTriggered
    ├── ExecutionError
    │   ├── OrderRejected
    │   ├── BrokerError
    │   └── InsufficientFunds
    └── BacktestError
        └── LookAheadBiasDetected
"""

from __future__ import annotations


class QuantFundError(Exception):
    """Base exception for the quant fund system."""


class ConfigError(QuantFundError):
    """Configuration is invalid or missing."""


class DataError(QuantFundError):
    """Base class for data-related errors."""


class DataSourceError(DataError):
    """Data source (akshare, baostock) raised an error."""


class DataValidationError(DataError):
    """Data failed schema or sanity validation."""


class DataNotFoundError(DataError):
    """Requested data is not available."""


class StrategyError(QuantFundError):
    """Base class for strategy errors."""


class SignalGenerationError(StrategyError):
    """Strategy failed to generate signals."""


class InvalidSignalError(StrategyError):
    """Strategy produced a signal that violates domain constraints."""


class RiskError(QuantFundError):
    """Base class for risk errors."""


class RiskLimitExceeded(RiskError):
    """An order would breach a configured risk limit."""


class KillSwitchTriggered(RiskError):
    """Kill switch has been engaged - no new orders allowed."""


class ExecutionError(QuantFundError):
    """Base class for execution errors."""


class OrderRejected(ExecutionError):
    """Broker rejected the order."""


class BrokerError(ExecutionError):
    """Broker connection or protocol error."""


class InsufficientFunds(ExecutionError):
    """Insufficient cash to execute the order."""


class BacktestError(QuantFundError):
    """Base class for backtest errors."""


class LookAheadBiasDetected(BacktestError):
    """Backtest attempted to access future data."""
