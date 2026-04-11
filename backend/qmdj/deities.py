"""
奇门遁甲八神排布模块。

实现八神的排布。八神排布不按九宫数字顺序，而是按方位顺/逆时针方向。
阳遁顺时针：坎1→艮8→震3→巽4→离9→坤2→兑7→乾6
阴遁逆时针：乾6→兑7→坤2→离9→巽4→震3→艮8→坎1
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 八神顺序（阳遁）
DEITY_ORDER_YANG: list[str] = [
    "值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天",
]

# 八神顺序（阴遁）— 白虎→勾陈，玄武→朱雀
DEITY_ORDER_YIN: list[str] = [
    "值符", "腾蛇", "太阴", "六合", "勾陈", "朱雀", "九地", "九天",
]

# 九宫顺时针方向（按方位排列：北→东北→东→东南→南→西南→西→西北）
# 即 坎→艮→震→巽→离→坤→兑→乾
CLOCKWISE_PALACES: list[int] = [1, 8, 3, 4, 9, 2, 7, 6]

# 九宫逆时针方向
COUNTER_CLOCKWISE_PALACES: list[int] = [6, 7, 2, 9, 4, 3, 8, 1]


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _adjust_palace(palace: int) -> int:
    """中 5 宫寄坤 2 宫。

    Parameters
    ----------
    palace : int
        原始宫位。

    Returns
    -------
    int
        调整后宫位。
    """
    return 2 if palace == 5 else palace


# ---------------------------------------------------------------------------
# 八神排布
# ---------------------------------------------------------------------------

def arrange_deities(
    zhi_fu_palace: int,
    is_yang: bool,
) -> dict[int, str]:
    """排布八神。

    值符神随值符（星）落宫，其余七神按顺序排布。
    阳遁按顺时针方向（坎1→艮8→震3→巽4→离9→坤2→兑7→乾6）。
    阴遁按逆时针方向。

    Parameters
    ----------
    zhi_fu_palace : int
        值符星的落宫（即时干所在宫位），八神值符从该宫起排。
    is_yang : bool
        True 为阳遁（顺时针），False 为阴遁（逆时针）。

    Returns
    -------
    dict[int, str]
        {宫位: 神名}，八神只占 8 个宫位（不含中 5 宫）。
    """
    deity_order = DEITY_ORDER_YANG if is_yang else DEITY_ORDER_YIN
    direction = CLOCKWISE_PALACES if is_yang else COUNTER_CLOCKWISE_PALACES

    # 值符宫位调整（5 寄 2）
    start_palace = _adjust_palace(zhi_fu_palace)

    # 在顺/逆时针序列中找到起始宫位的索引
    start_idx = direction.index(start_palace)

    result: dict[int, str] = {}

    for i, deity in enumerate(deity_order):
        idx = (start_idx + i) % len(direction)
        palace = direction[idx]
        result[palace] = deity

    return result
