"""Performance metrics: Sharpe, Sortino, Calmar, max drawdown, etc."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd


def total_return(equity: pd.Series) -> float:
    if equity is None or len(equity) < 2:
        return 0.0
    return float(equity.iloc[-1] / equity.iloc[0] - 1.0)


def annualized_return(equity: pd.Series, periods_per_year: int = 252) -> float:
    if equity is None or len(equity) < 2:
        return 0.0
    n_periods = len(equity)
    years = n_periods / periods_per_year
    if years <= 0:
        return 0.0
    total = equity.iloc[-1] / equity.iloc[0]
    if total <= 0:
        return 0.0
    return float(total ** (1 / years) - 1)


def annualized_vol(returns: pd.Series, periods_per_year: int = 252) -> float:
    if returns is None or len(returns) < 2:
        return 0.0
    return float(returns.std(ddof=0) * math.sqrt(periods_per_year))


def sharpe_ratio(returns: pd.Series, risk_free: float = 0.0,
                 periods_per_year: int = 252) -> float:
    """Annualized Sharpe ratio (no risk-free adjustment by default)."""
    if returns is None or len(returns) < 2:
        return 0.0
    excess = returns - risk_free / periods_per_year
    std = excess.std(ddof=0)
    if std == 0 or pd.isna(std):
        return 0.0
    return float(excess.mean() / std * math.sqrt(periods_per_year))


def sortino_ratio(returns: pd.Series, risk_free: float = 0.0,
                  periods_per_year: int = 252) -> float:
    if returns is None or len(returns) < 2:
        return 0.0
    excess = returns - risk_free / periods_per_year
    downside = excess[excess < 0]
    if len(downside) < 2:
        return 0.0
    dd_std = downside.std(ddof=0)
    if dd_std == 0 or pd.isna(dd_std):
        return 0.0
    return float(excess.mean() / dd_std * math.sqrt(periods_per_year))


def max_drawdown(equity: pd.Series) -> tuple[float, datetime | None, datetime | None]:
    """Return (max_drawdown, peak_date, trough_date)."""
    if equity is None or len(equity) < 2:
        return 0.0, None, None
    running_max = equity.cummax()
    drawdown = (equity - running_max) / running_max
    min_dd = float(drawdown.min())
    if pd.isna(min_dd):
        return 0.0, None, None
    trough_date = drawdown.idxmin()
    # Find peak before trough
    peak_date = equity.loc[:trough_date].idxmax() if trough_date is not None else None
    return min_dd, peak_date, trough_date


def calmar_ratio(returns: pd.Series, equity: pd.Series,
                 periods_per_year: int = 252) -> float:
    ar = annualized_return(equity, periods_per_year)
    dd, _, _ = max_drawdown(equity)
    if dd == 0:
        return 0.0
    return float(ar / abs(dd))


def win_rate(returns: pd.Series) -> float:
    if returns is None or len(returns) == 0:
        return 0.0
    return float((returns > 0).sum() / len(returns))


def profit_factor(returns: pd.Series) -> float:
    if returns is None or len(returns) == 0:
        return 0.0
    gains = returns[returns > 0].sum()
    losses = -returns[returns < 0].sum()
    if losses == 0:
        return float("inf") if gains > 0 else 0.0
    return float(gains / losses)


def compute_all(equity: pd.Series, returns: pd.Series,
                risk_free: float = 0.0,
                periods_per_year: int = 252) -> dict[str, Any]:
    """Compute a full set of performance metrics."""
    dd, peak, trough = max_drawdown(equity)
    return {
        "total_return": total_return(equity),
        "annualized_return": annualized_return(equity, periods_per_year),
        "annualized_vol": annualized_vol(returns, periods_per_year),
        "sharpe": sharpe_ratio(returns, risk_free, periods_per_year),
        "sortino": sortino_ratio(returns, risk_free, periods_per_year),
        "calmar": calmar_ratio(returns, equity, periods_per_year),
        "max_drawdown": dd,
        "drawdown_peak": peak,
        "drawdown_trough": trough,
        "win_rate": win_rate(returns),
        "profit_factor": profit_factor(returns),
        "n_periods": len(returns),
        "start_date": equity.index[0] if len(equity) > 0 else None,
        "end_date": equity.index[-1] if len(equity) > 0 else None,
    }
