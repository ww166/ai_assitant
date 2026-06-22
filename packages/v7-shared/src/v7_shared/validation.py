"""v7 公共 Pydantic constrained types。"""

from __future__ import annotations

import re
from decimal import Decimal

from pydantic import Field, condecimal, constr


# 强类型字符串约束

NonEmptyStr = constr(strip_whitespace=True, min_length=1, max_length=1_000_000)
"""非空字符串(去除首尾空白,长度 ≥ 1)。"""

ShortStr = constr(strip_whitespace=True, min_length=1, max_length=10_000)
"""中短字符串(描述、note 等)。"""

LongStr = constr(strip_whitespace=True, min_length=1, max_length=1_000_000)
"""长字符串(完整 prompt 等)。"""


ULID_RE_PATTERN = r"^[0-9A-HJKMNP-TV-Z]{26}$"
ULIDStr = constr(pattern=ULID_RE_PATTERN)
"""ULID 字符串。"""

EmailStr = constr(pattern=r"^[\w._%+-]+@[\w.-]+\.[A-Za-z]{2,}$", max_length=320)
"""Email 字符串。"""


# 数字约束

USDSafe = condecimal(ge=Decimal("0"), le=Decimal("1_000_000_000"), max_digits=12, decimal_places=4)
"""安全的美元金额(0 ~ 10 亿,4 位小数)。"""

Probability = condecimal(ge=Decimal("0"), le=Decimal("1"), max_digits=4, decimal_places=4)
"""概率值 [0, 1]。"""


# 常量

V7_ID_PREFIX = r"[a-z][a-z0-9_]*"
V7_ID_RE = re.compile(rf"^(?:{V7_ID_PREFIX}_)?[0-9A-HJKMNP-TV-Z]{{26}}$")


def is_valid_v7_id(value: str) -> bool:
    """校验字符串是否符合 v7 ID 格式(可选 prefix + ULID)。"""
    return bool(V7_ID_RE.match(value))


# re-export
__all__ = [
    "NonEmptyStr",
    "ShortStr",
    "LongStr",
    "ULIDStr",
    "EmailStr",
    "USDSafe",
    "Probability",
    "V7_ID_PREFIX",
    "V7_ID_RE",
    "is_valid_v7_id",
    # Field 转发,方便 `field: int = Field(ge=0)`
    "Field",
]