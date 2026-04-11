"""
奇门遁甲局数计算模块。

根据节气和元（上/中/下元）确定阳遁/阴遁以及具体局数(1-9)。
完整的 24节气 x 3元 = 72 种对应关系。
"""

from __future__ import annotations

from qmdj.calendar import get_current_jieqi, get_yuan
from qmdj.constants import (
    YANG_DUN_JU,
    YIN_DUN_JU,
    JIE_QI_TABLE,
)


# ---------------------------------------------------------------------------
# 遁类型判断
# ---------------------------------------------------------------------------

def get_dun_type(jieqi: str) -> str:
    """根据节气判断遁类型（阳遁或阴遁）。

    规则：
        冬至之后（含冬至）到芒种 → 阳遁
        夏至之后（含夏至）到大雪 → 阴遁

    Args:
        jieqi: 节气名称。

    Returns:
        "阳遁" 或 "阴遁"。

    Raises:
        ValueError: 如果节气名称无法识别。
    """
    # 在节气表中查找
    for jq in JIE_QI_TABLE:
        if jq.name == jieqi:
            return jq.dun_type

    raise ValueError(f"无法识别的节气: {jieqi}")


# ---------------------------------------------------------------------------
# 局数计算
# ---------------------------------------------------------------------------

def get_ju_number(jieqi: str, yuan: str) -> int:
    """根据节气和元计算局数(1-9)。

    完整的 24节气 x 3元 = 72 种对应关系：

    阳遁：
        冬至: 上元1 中元7 下元4
        小寒: 上元2 中元8 下元5
        大寒: 上元3 中元9 下元6
        立春: 上元8 中元5 下元2
        雨水: 上元9 中元6 下元3
        惊蛰: 上元1 中元7 下元4
        春分: 上元3 中元9 下元6
        清明: 上元4 中元1 下元7
        谷雨: 上元5 中元2 下元8
        立夏: 上元4 中元1 下元7
        小满: 上元5 中元2 下元8
        芒种: 上元6 中元3 下元9

    阴遁：
        夏至: 上元9 中元3 下元6
        小暑: 上元8 中元2 下元5
        大暑: 上元7 中元1 下元4
        立秋: 上元2 中元5 下元8
        处暑: 上元1 中元4 下元7
        白露: 上元9 中元3 下元6
        秋分: 上元7 中元1 下元4
        寒露: 上元6 中元9 下元3
        霜降: 上元5 中元8 下元2
        立冬: 上元6 中元9 下元3
        小雪: 上元5 中元8 下元2
        大雪: 上元4 中元7 下元1

    Args:
        jieqi: 节气名称。
        yuan: 元类型，"上元"、"中元" 或 "下元"。

    Returns:
        局数(1-9)。

    Raises:
        ValueError: 如果节气或元类型无法识别。
    """
    # 元类型到索引的映射
    yuan_index: dict[str, int] = {"上元": 0, "中元": 1, "下元": 2}

    if yuan not in yuan_index:
        raise ValueError(f"元类型必须为'上元'、'中元'或'下元'，当前值: {yuan}")

    idx = yuan_index[yuan]

    # 先在阳遁表中查找
    if jieqi in YANG_DUN_JU:
        return YANG_DUN_JU[jieqi][idx]

    # 再在阴遁表中查找
    if jieqi in YIN_DUN_JU:
        return YIN_DUN_JU[jieqi][idx]

    raise ValueError(f"无法识别的节气: {jieqi}")


# ---------------------------------------------------------------------------
# 综合局数计算
# ---------------------------------------------------------------------------

def get_ju(year: int, month: int, day: int, hour: int) -> tuple[str, int]:
    """根据公历日期时间综合计算遁类型和局数。

    整合节气判断、元推算、遁类型判断和局数计算。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。
        hour: 当前小时（24小时制）。

    Returns:
        元组 (遁类型, 局数)，例如 ("阳遁", 2)。

    Examples:
        >>> get_ju(2024, 1, 10, 10)
        ('阳遁', 2)  # 小寒上元，阳遁二局
    """
    jieqi = get_current_jieqi(year, month, day)
    dun_type = get_dun_type(jieqi)
    yuan = get_yuan(year, month, day)
    ju_number = get_ju_number(jieqi, yuan)

    return (dun_type, ju_number)


# ---------------------------------------------------------------------------
# 便捷查询函数
# ---------------------------------------------------------------------------

def get_full_ju_info(year: int, month: int, day: int, hour: int) -> dict[str, object]:
    """获取完整的局数信息（含节气、元、遁类型、局数）。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。
        hour: 当前小时（24小时制）。

    Returns:
        包含完整信息的字典：
        {
            "jieqi": 节气名称,
            "dun_type": 遁类型,
            "yuan": 元,
            "ju_number": 局数,
        }
    """
    jieqi = get_current_jieqi(year, month, day)
    dun_type = get_dun_type(jieqi)
    yuan = get_yuan(year, month, day)
    ju_number = get_ju_number(jieqi, yuan)

    return {
        "jieqi": jieqi,
        "dun_type": dun_type,
        "yuan": yuan,
        "ju_number": ju_number,
    }


def get_ju_by_jieqi(jieqi: str, yuan: str) -> tuple[str, int]:
    """直接根据节气和元获取遁类型和局数。

    适用于已知节气和元的情况，无需传入具体日期。

    Args:
        jieqi: 节气名称。
        yuan: 元类型，"上元"、"中元" 或 "下元"。

    Returns:
        元组 (遁类型, 局数)。

    Raises:
        ValueError: 如果节气或元类型无法识别。
    """
    dun_type = get_dun_type(jieqi)
    ju_number = get_ju_number(jieqi, yuan)
    return (dun_type, ju_number)


def list_all_ju() -> dict[str, dict[str, tuple[str, int]]]:
    """列出所有 72 种节气×元→(遁类型, 局数) 的对应关系。

    Returns:
        嵌套字典，格式为 {节气: {元: (遁类型, 局数)}}。
    """
    result: dict[str, dict[str, tuple[str, int]]] = {}

    for jieqi, ju_tuple in YANG_DUN_JU.items():
        dun_type = "阳遁"
        result[jieqi] = {
            "上元": (dun_type, ju_tuple[0]),
            "中元": (dun_type, ju_tuple[1]),
            "下元": (dun_type, ju_tuple[2]),
        }

    for jieqi, ju_tuple in YIN_DUN_JU.items():
        dun_type = "阴遁"
        result[jieqi] = {
            "上元": (dun_type, ju_tuple[0]),
            "中元": (dun_type, ju_tuple[1]),
            "下元": (dun_type, ju_tuple[2]),
        }

    return result
