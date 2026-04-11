"""
奇门遁甲八门排布模块。

实现八门（休生伤杜景死惊开）的排盘，以值使门为起点。
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 八门固定排布顺序（休生伤杜景死惊开）
DOOR_ORDER: list[str] = ["休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门"]

# 八门原始宫位
DOOR_ORIGIN_PALACE: dict[str, int] = {
    "休门": 1,
    "死门": 2,
    "伤门": 3,
    "杜门": 4,
    "开门": 6,
    "惊门": 7,
    "生门": 8,
    "景门": 9,
}

# 洛书九宫顺序
LUO_SHU_FORWARD: list[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]
LUO_SHU_BACKWARD: list[int] = [9, 8, 7, 6, 5, 4, 3, 2, 1]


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


def _get_door_start_index(door_name: str) -> int:
    """获取值使门在 DOOR_ORDER 中的索引。

    Parameters
    ----------
    door_name : str
        门名称，如 "休门"。

    Returns
    -------
    int
        在 DOOR_ORDER 中的索引。
    """
    # 需要找到"值使门"对应的在 DOOR_ORDER 中的位置
    # DOOR_ORDER 是休生伤杜景死惊开
    # 但传入的可能是 PALACE_DOOR 的名称如 "休门", "生门" 等
    return DOOR_ORDER.index(door_name)


# ---------------------------------------------------------------------------
# 八门排布
# ---------------------------------------------------------------------------

def arrange_doors(
    zhi_shi: str,
    zhi_shi_palace: int,
    is_yang: bool,
) -> dict[int, str]:
    """排布八门。

    值使门从其原始宫位飞到时干落宫（zhi_shi_palace），
    其余七门按固定顺序（休生伤杜景死惊开）跟随排布。

    Parameters
    ----------
    zhi_shi : str
        值使门名称（如 "休门"），由 ``pan.get_zhi_fu_zhi_shi`` 返回的值使。
    zhi_shi_palace : int
        值使门的目标落宫（即时干所在宫位）。
    is_yang : bool
        True 为阳遁（按九宫数字顺序 1→9 排布），False 为阴遁（逆序排布）。

    Returns
    -------
    dict[int, str]
        {宫位: 门名}，8 个有效宫位（不含中 5）。
    """
    # 有效宫位序列（排除中 5 宫）
    if is_yang:
        eff_seq = [1, 2, 3, 4, 6, 7, 8, 9]
    else:
        eff_seq = [9, 8, 7, 6, 4, 3, 2, 1]

    # 值使门在 DOOR_ORDER 中的起始索引
    start_door_idx = _get_door_start_index(zhi_shi)

    # 值使门落到目标宫（中 5 寄坤 2）
    target_palace = _adjust_palace(zhi_shi_palace)

    # 在有效宫位序列中找到目标宫的索引
    target_idx = eff_seq.index(target_palace)

    result: dict[int, str] = {}

    for i, door in enumerate(DOOR_ORDER):
        # 该门相对于值使门的偏移
        door_offset = (i - start_door_idx) % len(DOOR_ORDER)

        # 在 8 个有效宫位中循环
        pos_idx = (target_idx + door_offset) % 8

        palace = eff_seq[pos_idx]
        result[palace] = door

    return result
