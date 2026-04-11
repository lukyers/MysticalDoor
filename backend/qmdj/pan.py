"""
奇门遁甲排盘核心模块 — 地盘与天盘排布。

实现地盘（六仪三奇飞布）、旬首计算、值符值使确定以及天盘转动。
"""

from __future__ import annotations

from qmdj.constants import LIU_YI_ORDER

# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 洛书九宫顺序（阳遁顺飞）
LUO_SHU_FORWARD: list[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]
# 阴遁逆飞
LUO_SHU_BACKWARD: list[int] = [9, 8, 7, 6, 5, 4, 3, 2, 1]

# 六仪三奇共 9 个天干
TIANGAN_LIST: list[str] = LIU_YI_ORDER  # ["戊","己","庚","辛","壬","癸","丁","丙","乙"]

# 六甲旬首 → 仪仗映射
XUN_SHOU_YI_MAP: dict[str, str] = {
    "甲子": "戊",
    "甲戌": "己",
    "甲申": "庚",
    "甲午": "辛",
    "甲辰": "壬",
    "甲寅": "癸",
}

# 十天干
TEN_GAN: list[str] = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
# 十二地支
TWELVE_ZHI: list[str] = [
    "子", "丑", "寅", "卯", "辰", "巳",
    "午", "未", "申", "酉", "戌", "亥",
]

# 九宫本位星（宫位 → 星名）
PALACE_STAR: dict[int, str] = {
    1: "天蓬",
    2: "天芮",
    3: "天冲",
    4: "天辅",
    5: "天禽",
    6: "天心",
    7: "天柱",
    8: "天任",
    9: "天英",
}

# 九宫本位门（宫位 → 门名）
PALACE_DOOR: dict[int, str] = {
    1: "休门",
    2: "死门",
    3: "伤门",
    4: "杜门",
    5: "中五",   # 中五宫无门，寄坤二
    6: "开门",
    7: "惊门",
    8: "生门",
    9: "景门",
}


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _get_palace_sequence(is_yang: bool) -> list[int]:
    """返回阳遁或阴遁的九宫飞布序列。

    Parameters
    ----------
    is_yang : bool
        True 为阳遁（顺飞），False 为阴遁（逆飞）。

    Returns
    -------
    list[int]
        九宫数字序列。
    """
    return LUO_SHU_FORWARD if is_yang else LUO_SHU_BACKWARD


def _adjust_palace(palace: int) -> int:
    """中 5 宫寄坤 2 宫。

    Parameters
    ----------
    palace : int
        原始宫位（1~9）。

    Returns
    -------
    int
        调整后宫位，5 → 2，其余不变。
    """
    return 2 if palace == 5 else palace


# ---------------------------------------------------------------------------
# 地盘排布
# ---------------------------------------------------------------------------

def earth_plate(ju_number: int, is_yang: bool) -> dict[int, str]:
    """根据地盘局数和阴阳遁排布地盘。

    六仪三奇（戊己庚辛壬癸丁丙乙）按九宫飞布。阳遁从 *ju_number* 宫
    起戊，沿洛书顺序顺飞；阴遁逆飞。中 5 宫寄坤 2 宫。

    Parameters
    ----------
    ju_number : int
        局数（1~9），即戊的起始宫位。
    is_yang : bool
        True 为阳遁，False 为阴遁。

    Returns
    -------
    dict[int, str]
        {宫位: 天干} 映射，宫位范围 1~9（不含 5，中 5 寄 2）。
    """
    seq = _get_palace_sequence(is_yang)
    # 找到起始宫位在序列中的索引
    start_idx = seq.index(ju_number)

    result: dict[int, str] = {}
    for i, tian_gan in enumerate(TIANGAN_LIST):
        idx = (start_idx + i) % 9
        raw_palace = seq[idx]
        palace = _adjust_palace(raw_palace)

        # 如果该宫位已有天干（5 寄 2 的情况），则追加标记
        if palace in result:
            # 5 宫天干追加到 2 宔，用 / 分隔
            result[palace] = result[palace] + "/" + tian_gan
        else:
            result[palace] = tian_gan

    return result


# ---------------------------------------------------------------------------
# 旬首计算
# ---------------------------------------------------------------------------

def get_xun_shou(
    day_gan: str,
    day_zhi: str,
    hour_gan: str,
    hour_zhi: str,
) -> tuple[str, str]:
    """根据时柱天干地支确定当前旬首。

    六甲旬首共六个：甲子、甲戌、甲申、甲午、甲辰、甲寅。
    以时柱（时干 + 时支）为准，找到其所属旬。

    Parameters
    ----------
    day_gan : str
        日柱天干。
    day_zhi : str
        日柱地支。
    hour_gan : str
        时柱天干。
    hour_zhi : str
        时柱地支。

    Returns
    -------
    tuple[str, str]
        (旬首名, 对应仪仗)，例如 ("甲子", "戊")。
    """
    # 六甲旬首对应的地支索引和名称
    xun_heads: list[tuple[str, int]] = [
        ("甲子", 0),   # 子=0
        ("甲戌", 10),  # 戌=10
        ("甲申", 8),   # 申=8
        ("甲午", 6),   # 午=6
        ("甲辰", 4),   # 辰=4
        ("甲寅", 2),   # 寅=2
    ]

    zhi_idx = TWELVE_ZHI.index(hour_zhi)
    gan_idx = TEN_GAN.index(hour_gan)

    # 计算时柱在六十甲子中的位置
    # 天干地支组合的序号差 = (gan_idx - zhi_idx) % 10 应当是偶数（甲=0）
    # 找到离此时柱最近的旬首
    # 时柱距甲的偏移量 = gan_idx (甲=0, 乙=1, ...)
    # 旬首地支 = (zhi_idx - gan_idx) % 12，但需要落到甲x旬上

    # 用更直观的方法：遍历六旬，检查时柱是否在该旬内
    # 每旬包含 10 个干支组合
    # 旬首地支索引从 0,2,4,6,8,10 中取，且天干为甲
    # 旬首在六十甲子中的序号 = xun_zhi_idx（因为甲=0, 天干起始）

    for xun_name, xun_zhi in xun_heads:
        # 旬首在六十甲子中的位置 = xun_zhi（因为甲对应天干索引0，地支就是 xun_zhi）
        # 从旬首往后数 10 个就是这一旬的范围
        # 时柱在六十甲子中的位置：gan_idx 和 zhi_idx 同余 60 甲子
        # 六十甲子序号 = 满足 (序号 % 10 == gan_idx) and (序号 % 12 == zhi_idx) 的最小非负整数
        xun_start = xun_zhi  # 旬首在六十甲子中的序号
        # 检查时柱是否在 [xun_start, xun_start+10) 范围内
        for offset in range(10):
            pos = xun_start + offset
            if pos % 10 == gan_idx and pos % 12 == zhi_idx:
                yi = XUN_SHOU_YI_MAP[xun_name]
                return (xun_name, yi)

    # 理论上不会走到这里，为安全返回默认值
    return ("甲子", "戊")


# ---------------------------------------------------------------------------
# 值符、值使
# ---------------------------------------------------------------------------

def get_zhi_fu_zhi_shi(
    xun_shou_yi: str,
    earth: dict[int, str],
) -> tuple[str, str]:
    """根据旬首仪仗和地盘确定值符（星）和值使（门）。

    值符 = 旬首仪仗在地盘所落宫位的本位星。
    值使 = 旬首仪仗在地盘所落宫位的本位门。

    Parameters
    ----------
    xun_shou_yi : str
        旬首仪仗（如 "戊"）。
    earth : dict[int, str]
        地盘 {宫位: 天干}。

    Returns
    -------
    tuple[str, str]
        (值符星名, 值使门名)，例如 ("天蓬", "休门")。
    """
    # 找到旬首仪仗在地盘的宫位
    yi_palace = _find_tiangian_palace(xun_shou_yi, earth)

    star = PALACE_STAR[yi_palace]
    door = PALACE_DOOR[yi_palace]

    return (star, door)


def find_tiangian_palace(tian_gan: str, plate: dict[int, str]) -> int:
    """在盘面中找到某天干所落的宫位（公开接口）。

    如果天干出现在多个宫位（因 5 寄 2），返回第一个匹配的宫位。

    Parameters
    ----------
    tian_gan : str
        目标天干。
    plate : dict[int, str]
        盘面 {宫位: 天干}，可能包含 "/" 分隔的多个天干。

    Returns
    -------
    int
        宫位编号。
    """
    for palace, gan_str in plate.items():
        if tian_gan in gan_str.split("/"):
            return palace
    raise ValueError(f"天干 '{tian_gan}' 未在盘面中找到")


def _find_tiangian_palace(tian_gan: str, plate: dict[int, str]) -> int:
    """在天盘或地盘中找到某天干所落的宫位。

    如果天干出现在多个宫位（因 5 寄 2），优先取非 2 宫的原始宫位，
    再考虑 2 宫。

    Parameters
    ----------
    tian_gan : str
        目标天干。
    plate : dict[int, str]
        盘面 {宫位: 天干}，可能包含 "/" 分隔的多个天干。

    Returns
    -------
    int
        宫位编号。
    """
    for palace, gan_str in plate.items():
        if tian_gan in gan_str.split("/"):
            return palace
    raise ValueError(f"天干 '{tian_gan}' 未在盘面中找到")


def _find_tiangian_palace_single(tian_gan: str, plate: dict[int, str]) -> int:
    """在盘面中找到仅包含该天干的宫位（精确匹配）。

    Parameters
    ----------
    tian_gan : str
        目标天干。
    plate : dict[int, str]
        盘面 {宫位: 天干}。

    Returns
    -------
    int
        宫位编号。
    """
    for palace, gan_str in plate.items():
        if gan_str == tian_gan:
            return palace
    # 如果精确匹配失败，尝试在组合天干中查找
    for palace, gan_str in plate.items():
        if tian_gan in gan_str.split("/"):
            return palace
    raise ValueError(f"天干 '{tian_gan}' 未在盘面中找到")


# ---------------------------------------------------------------------------
# 天盘排布
# ---------------------------------------------------------------------------

def heaven_plate(
    hour_gan: str,
    xun_shou_yi: str,
    earth: dict[int, str],
    is_yang: bool,
) -> dict[int, str]:
    """排布天盘。

    天盘 = 地盘整体转动。将旬首仪仗所在宫位的天干转到时干在地盘的落宫，
    其余天干保持相对位置跟随转动。

    Parameters
    ----------
    hour_gan : str
        时干（用于定位时干落宫）。
    xun_shou_yi : str
        旬首仪仗（如 "戊"）。
    earth : dict[int, str]
        地盘 {宫位: 天干}。
    is_yang : bool
        True 为阳遁（顺转），False 为阴遁（逆转）。

    Returns
    -------
    dict[int, str]
        天盘 {宫位: 天干}。
    """
    # 1. 时干在地盘的落宫
    hour_gan_palace = _find_tiangian_palace(hour_gan, earth)

    # 2. 旬首仪仗在地盘的宫位
    yi_palace = _find_tiangian_palace(xun_shou_yi, earth)

    # 3. 计算转动步数
    seq = _get_palace_sequence(is_yang)
    yi_idx = seq.index(yi_palace)
    hour_idx = seq.index(hour_gan_palace)

    if is_yang:
        steps = (hour_idx - yi_idx) % 9
    else:
        steps = (yi_idx - hour_idx) % 9

    # 4. 转动地盘所有天干
    # 取得地盘按飞布顺序的天干列表
    earth_by_seq: list[str] = []
    for palace in seq:
        if palace in earth:
            earth_by_seq.append(earth[palace])
        else:
            earth_by_seq.append("")  # 5 宫不在 result 中时占位

    # 转动
    result: dict[int, str] = {}
    for i, palace in enumerate(seq):
        if is_yang:
            src_idx = (i - steps) % 9
        else:
            src_idx = (i + steps) % 9
        gan = earth_by_seq[src_idx]
        if gan:
            adj = _adjust_palace(palace)
            if adj in result:
                result[adj] = result[adj] + "/" + gan
            else:
                result[adj] = gan

    return result
