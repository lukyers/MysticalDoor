"""
奇门遁甲九星排布模块。

实现九星（天蓬、天芮、天冲、天辅、天禽、天心、天柱、天任、天英）的排盘，
以值符星为起点。
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 九星固定排布顺序（蓬芮冲辅禽心柱任英）
STAR_ORDER: list[str] = [
    "天蓬", "天芮", "天冲", "天辅", "天禽",
    "天心", "天柱", "天任", "天英",
]

# 九星原始宫位
STAR_ORIGIN_PALACE: dict[str, int] = {
    "天蓬": 1,
    "天芮": 2,
    "天冲": 3,
    "天辅": 4,
    "天禽": 5,
    "天心": 6,
    "天柱": 7,
    "天任": 8,
    "天英": 9,
}

# 洛书九宫顺序
LUO_SHU_FORWARD: list[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]
LUO_SHU_BACKWARD: list[int] = [9, 8, 7, 6, 5, 4, 3, 2, 1]


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _adjust_palace_star(palace: int, is_yang: bool) -> int:
    """天禽星特殊处理：阳遁寄坤 2，阴遁寄艮 8。

    其他中 5 宫也做同样处理。

    Parameters
    ----------
    palace : int
        原始宫位。
    is_yang : bool
        True 为阳遁，False 为阴遁。

    Returns
    -------
    int
        调整后宫位。
    """
    if palace == 5:
        return 2 if is_yang else 8
    return palace


# ---------------------------------------------------------------------------
# 九星排布
# ---------------------------------------------------------------------------

def arrange_stars(
    zhi_fu: str,
    zhi_fu_palace: int,
    is_yang: bool,
) -> dict[int, str]:
    """排布九星。

    值符星转到时干落宫（zhi_fu_palace），其余八星按固定顺序（蓬芮冲辅禽心柱任英）
    跟随排布。天禽星特殊：阳遁寄坤 2，阴遁寄艮 8。

    Parameters
    ----------
    zhi_fu : str
        值符星名称（如 "天蓬"），由 ``pan.get_zhi_fu_zhi_shi`` 返回的值符。
    zhi_fu_palace : int
        值符星的目标落宫（即时干所在宫位）。
    is_yang : bool
        True 为阳遁（顺排），False 为阴遁（逆排）。

    Returns
    -------
    dict[int, str]
        {宫位: 星名}，天禽星已按阴阳遁寄宫。
    """
    seq = LUO_SHU_FORWARD if is_yang else LUO_SHU_BACKWARD

    # 值符星在 STAR_ORDER 中的索引
    start_star_idx = STAR_ORDER.index(zhi_fu)

    # 值符星落到 zhi_fu_palace 宫（天禽特殊处理不在此时做，因为天禽本身不在转盘序列的值符位）
    target_palace = zhi_fu_palace
    if target_palace == 5:
        target_palace = 2 if is_yang else 8

    # 在 seq 中找到目标宫位的索引
    target_idx = seq.index(target_palace)

    result: dict[int, str] = {}

    for i, star in enumerate(STAR_ORDER):
        # 该星相对于值符星的偏移
        star_offset = (i - start_star_idx) % 9

        if is_yang:
            pos_idx = (target_idx + star_offset) % 9
        else:
            pos_idx = (target_idx - star_offset) % 9

        raw_palace = seq[pos_idx]

        # 天禽星特殊：阳遁寄坤 2，阴遁寄艮 8
        if star == "天禽":
            palace = _adjust_palace_star(raw_palace, is_yang)
        else:
            # 普通 5 宫也做调整
            if raw_palace == 5:
                palace = 2 if is_yang else 8
            else:
                palace = raw_palace

        if palace in result:
            result[palace] = result[palace] + "/" + star
        else:
            result[palace] = star

    return result
