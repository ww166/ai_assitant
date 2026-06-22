"""Domain enums for the trading system.

Centralized enumeration definitions. Using StrEnum (Python 3.11+) for
better serialization and human-readable string representations.
"""

from __future__ import annotations

from enum import StrEnum


class Side(StrEnum):
    """Order side - direction of the trade."""

    BUY = "BUY"
    SELL = "SELL"


class OrderType(StrEnum):
    """Supported order types."""

    MARKET = "MARKET"
    LIMIT = "LIMIT"


class TimeInForce(StrEnum):
    """Time-in-force policy for orders."""

    DAY = "DAY"
    GTC = "GTC"
    IOC = "IOC"
    FOK = "FOK"


class OrderStatus(StrEnum):
    """Lifecycle status of an order."""

    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    PARTIAL = "PARTIAL"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class PositionSide(StrEnum):
    """Position side (long/short/flat)."""

    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


class AssetClass(StrEnum):
    """Asset class."""

    STOCK = "STOCK"
    ETF = "ETF"
    INDEX = "INDEX"
    BOND = "BOND"
    FUND = "FUND"


class Exchange(StrEnum):
    """Chinese exchanges and HK/US for completeness."""

    SSE = "SSE"  # Shanghai
    SZSE = "SZSE"  # Shenzhen
    BSE = "BSE"  # Beijing
    HKEX = "HKEX"
    NYSE = "NYSE"
    NASDAQ = "NASDAQ"


class MarketRegime(StrEnum):
    """Market regime classification."""

    BULL = "BULL"
    BEAR = "BEAR"
    SIDEWAYS = "SIDEWAYS"
    CRASH = "CRASH"


class Frequency(StrEnum):
    """Strategy / data frequency."""

    TICK = "TICK"
    SECOND_1 = "1S"
    MINUTE_1 = "1M"
    MINUTE_5 = "5M"
    MINUTE_15 = "15M"
    MINUTE_30 = "30M"
    HOUR_1 = "1H"
    DAY_1 = "1D"
    WEEK_1 = "1W"
    MONTH_1 = "1MO"


class AdjustmentType(StrEnum):
    """Price adjustment type for backtest data."""

    NONE = "NONE"
    FORWARD = "FORWARD"  # 前复权
    BACKWARD = "BACKWARD"  # 后复权
    EQUAL = "EQUAL"  # 等比前复权
