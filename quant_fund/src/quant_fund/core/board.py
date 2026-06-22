"""A股板块识别与涨跌幅规则。

A 股不同板块的涨跌幅限制不同，这是回测和实盘必须严格区分的硬约束。

来源: 上交所/深交所/北交所交易规则
- 主板 (60/00/000 开头): ±10%
- 创业板 (30 开头): ±20% (2020-08 注册制改革)
- 科创板 (68 开头): ±20% (2019-07 设立)
- 北交所 (8/43 开头): ±30% (2021-11 设立)
- ST / *ST: ±5% (深交所风险警示板规则)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Board(str, Enum):
    """A 股板块枚举."""

    SH_MAIN = "SH_MAIN"      # 上交所主板
    SZ_MAIN = "SZ_MAIN"      # 深交所主板
    SME = "SME"              # 深交所中小企业板 (已并入主板, 但历史代码仍存在)
    CHINEXT = "CHINEXT"      # 创业板 (30 开头)
    STAR = "STAR"            # 科创板 (68 开头)
    BSE = "BSE"              # 北交所 (8/43 开头)
    ST = "ST"                # ST/*ST 风险警示
    UNKNOWN = "UNKNOWN"


# 板块默认涨跌幅 (百分比, 非小数)
DEFAULT_LIMIT_PCT: dict[Board, float] = {
    Board.SH_MAIN: 0.10,
    Board.SZ_MAIN: 0.10,
    Board.SME: 0.10,
    Board.CHINEXT: 0.20,
    Board.STAR: 0.20,
    Board.BSE: 0.30,
    Board.ST: 0.05,
    Board.UNKNOWN: 0.10,
}

# 板块默认最小买入单位 (A 股统一 100 股一手)
DEFAULT_LOT_SIZE: dict[Board, int] = {
    Board.SH_MAIN: 100,
    Board.SZ_MAIN: 100,
    Board.SME: 100,
    Board.CHINEXT: 100,    # 创业板也是 100 股一手 (注册制后)
    Board.STAR: 200,       # 科创板 200 股一手
    Board.BSE: 100,
    Board.ST: 100,
    Board.UNKNOWN: 100,
}

# 北交所涨跌幅实际是 30%, 但生效是阶梯式 ±5/10/20/30
BSE_TIERED_LIMITS = [0.30, 0.20, 0.10, 0.05]

# ST 涨跌幅实际是 5%, 但生效是 ±5
ST_LIMIT = 0.05

# 注册制新股上市首 5 个交易日不设涨跌幅
# 退市整理期 ±10%


def classify_board(symbol: str, is_st: bool = False) -> Board:
    """根据股票代码识别板块.

    Args:
        symbol: 股票代码 (e.g. "600000.SH", "300750.SZ", "688981.SH", "830799.BJ")
        is_st: 是否为 ST/*ST 风险警示股

    Returns:
        Board 枚举
    """
    if is_st:
        return Board.ST
    if "." not in symbol:
        return Board.UNKNOWN
    code, suffix = symbol.split(".", 1)
    suffix = suffix.upper()
    if not code.isdigit():
        return Board.UNKNOWN

    # 上交所
    if suffix == "SH":
        if code.startswith(("60", "90")):
            return Board.SH_MAIN
        if code.startswith("68"):
            return Board.STAR
        if code.startswith(("11", "13")):
            # 11 开头是上交所可转债, 13 开头是逆回购
            return Board.UNKNOWN
    # 深交所
    elif suffix == "SZ":
        if code.startswith("00") or code.startswith("001") or code.startswith("002"):
            return Board.SZ_MAIN
        if code.startswith("30"):
            return Board.CHINEXT
        if code.startswith("20"):
            # 20 开头是 B 股
            return Board.UNKNOWN
    # 北交所
    elif suffix == "BJ":
        if code.startswith(("8", "43")):
            return Board.BSE

    return Board.UNKNOWN


def get_limit_pct(board: Board) -> float:
    """获取板块的日涨跌幅限制 (小数)."""
    return DEFAULT_LIMIT_PCT[board]


def get_lot_size(board: Board) -> int:
    """获取板块的最小买入单位 (股数)."""
    return DEFAULT_LOT_SIZE[board]


@dataclass(frozen=True, slots=True)
class LimitRule:
    """涨跌停规则: 价格上下限, 触板判定."""

    upper_limit: float
    lower_limit: float
    is_upper_locked: bool   # 当日触及涨停
    is_lower_locked: bool   # 当日触及跌停

    def is_at_upper(self, price: float, tolerance: float = 1e-4) -> bool:
        """价格是否等于涨停价."""
        return abs(price - self.upper_limit) <= tolerance * self.upper_limit

    def is_at_lower(self, price: float, tolerance: float = 1e-4) -> bool:
        """价格是否等于跌停价."""
        return abs(price - self.lower_limit) <= tolerance * self.lower_limit

    def can_fill_buy(self, order_price: float, bar_high: float) -> bool:
        """买单是否能成交 (涨停时不能买入).

        即使买单价格 <= 涨停价, 如果当日封板则无法成交.
        """
        # 涨停时, 卖盘为 0, 任何买单都无法成交
        if self.is_upper_locked:
            return False
        # 限价买单: 委托价 >= 最高价时能成交
        if order_price >= bar_high:
            return True
        return False

    def can_fill_sell(self, order_price: float, bar_low: float) -> bool:
        """卖单是否能成交 (跌停时不能卖出)."""
        if self.is_lower_locked:
            return False
        # 限价卖单: 委托价 <= 最低价时能成交
        if order_price <= bar_low:
            return True
        return False


def compute_limit_rule(
    prev_close: float,
    board: Board,
    is_first_day: bool = False,
    is_delisting_period: bool = False,
) -> LimitRule:
    """根据前收价和板块计算当日涨跌停规则.

    Args:
        prev_close: 前一交易日收盘价
        board: 板块
        is_first_day: 是否为上市首日 (注册制下前 5 个交易日不设涨跌幅)
        is_delisting_period: 是否为退市整理期 (统一 ±10%)

    Returns:
        LimitRule 对象
    """
    if is_first_day:
        # 注册制新股上市首日不设涨跌幅
        return LimitRule(
            upper_limit=float("inf"),
            lower_limit=-float("inf"),
            is_upper_locked=False,
            is_lower_locked=False,
        )
    if is_delisting_period:
        limit = 0.10
    else:
        limit = get_limit_pct(board)
    upper = round(prev_close * (1 + limit), 2)
    lower = round(prev_close * (1 - limit), 2)
    return LimitRule(
        upper_limit=upper,
        lower_limit=lower,
        is_upper_locked=False,
        is_lower_locked=False,
    )
