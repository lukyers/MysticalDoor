"""
奇门遁甲历法转换模块。

提供公历与农历转换、天干地支计算、节气判断、元（上/中/下元）推算等功能。
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from lunardate import LunarDate  # type: ignore[import-untyped]

from qmdj.constants import (
    EARTHLY_BRANCHES,
    JIE_QI_TABLE,
    STEMS,
    YEAR_STEM_TO_MONTH_START,
    DAY_STEM_TO_HOUR_START,
)


# ---------------------------------------------------------------------------
# 农历转换
# ---------------------------------------------------------------------------

def solar_to_lunar(
    year: int, month: int, day: int
) -> tuple[int, int, int, bool]:
    """将公历日期转换为农历日期。

    Args:
        year: 公历年。
        month: 公历月。
        day: 公历日。

    Returns:
        元组 (农历年, 农历月, 农历日, 是否闰月)。
        闰月为负数表示（lunardate库约定），此函数统一转换为正数。

    Examples:
        >>> solar_to_lunar(2024, 2, 10)  # 2024年春节
        (2024, 1, 1, False)
    """
    lunar = LunarDate.fromSolarDate(year, month, day)
    is_leap = lunar.month < 0
    lunar_month = abs(lunar.month)
    return (lunar.year, lunar_month, lunar.day, is_leap)


# ---------------------------------------------------------------------------
# 天干地支计算
# ---------------------------------------------------------------------------

def get_gan_zhi_year(year: int) -> tuple[str, str]:
    """计算指定年份的年柱天干地支。

    以立春为界，立春前属于上一年。
    注意：此函数仅按年份粗略计算，精确计算需结合立春日期。

    计算方法：
        天干索引 = (year - 4) % 10
        地支索引 = (year - 4) % 12

    Args:
        year: 公历年份。

    Returns:
        元组 (天干, 地支)。

    Examples:
        >>> get_gan_zhi_year(2024)
        ('甲', '辰')
        >>> get_gan_zhi_year(1984)
        ('甲', '子')
    """
    stem_idx = (year - 4) % 10
    branch_idx = (year - 4) % 12
    return (STEMS[stem_idx], EARTHLY_BRANCHES[branch_idx])


def get_gan_zhi_year_exact(year: int, month: int, day: int) -> tuple[str, str]:
    """精确计算年柱天干地支（以立春为界）。

    立春之前算上一年，立春之后算本年。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        元组 (天干, 地支)。
    """
    # 获取当年立春大致日期（2月4日左右）
    lichun_month, lichun_day = _get_lichun_date(year)

    if (month, day) < (lichun_month, lichun_day):
        # 立春前属于上一年
        return get_gan_zhi_year(year - 1)
    return get_gan_zhi_year(year)


def get_gan_zhi_month(year: int, month: int, day: int) -> tuple[str, str]:
    """计算月柱天干地支。

    以节气为界划分月份（非农历月）：
        立春→寅月, 惊蛰→卯月, 清明→辰月, 立夏→巳月,
        芒种→午月, 小暑→未月, 立秋→申月, 白露→酉月,
        寒露→戌月, 立冬→亥月, 大雪→子月, 小寒→丑月。

    月干根据年干推算（甲己之年丙作首...）。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        元组 (天干, 地支)。
    """
    # 获取年干（以立春为界）
    year_stem, _ = get_gan_zhi_year_exact(year, month, day)

    # 确定月支和月干
    month_branch, month_stem_offset = _get_month_branch_and_offset(year, month, day)

    # 根据年干推正月天干
    start_stem = YEAR_STEM_TO_MONTH_START[year_stem]
    start_stem_idx = STEMS.index(start_stem)

    # 月干 = 正月天干 + 偏移
    month_stem_idx = (start_stem_idx + month_stem_offset) % 10
    month_stem = STEMS[month_stem_idx]

    return (month_stem, month_branch)


def get_gan_zhi_day(year: int, month: int, day: int) -> tuple[str, str]:
    """计算日柱天干地支。

    使用蔡勒公式计算儒略日，再推算天干地支。
    基准：公元1年1月1日为甲子日（天干索引0，地支索引0）。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        元组 (天干, 地支)。
    """
    d = date(year, month, day)

    # 计算从公元1年1月1日到指定日期的总天数
    # 公元1年1月1日为甲子日
    origin = date(1, 1, 1)
    delta = (d - origin).days

    # 甲子日的天干索引为0，地支索引为0
    stem_idx = delta % 10
    branch_idx = delta % 12

    # 确保索引为正
    stem_idx = stem_idx % 10
    branch_idx = branch_idx % 12

    return (STEMS[stem_idx], EARTHLY_BRANCHES[branch_idx])


def get_gan_zhi_hour(day_stem: str, hour: int) -> tuple[str, str]:
    """计算时柱天干地支。

    使用日上起时法（甲己还加甲，乙庚丙作初...）。
    23点后属于次日子时（早子时/晚子时问题按传统处理）。

    时辰对应：
        23-1子, 1-3丑, 3-5寅, 5-7卯, 7-9辰, 9-11巳,
        11-13午, 13-15未, 15-17申, 17-19酉, 19-21戌, 21-23亥。

    Args:
        day_stem: 日天干。
        hour: 当前小时（24小时制）。

    Returns:
        元组 (天干, 地支)。
    """
    # 确定时辰地支
    branch_idx = _hour_to_branch_index(hour)
    branch = EARTHLY_BRANCHES[branch_idx]

    # 根据日干确定子时天干
    start_stem = DAY_STEM_TO_HOUR_START[day_stem]
    start_stem_idx = STEMS.index(start_stem)

    # 时干 = 子时天干 + 时辰序号
    stem_idx = (start_stem_idx + branch_idx) % 10
    stem = STEMS[stem_idx]

    return (stem, branch)


# ---------------------------------------------------------------------------
# 四柱计算
# ---------------------------------------------------------------------------

def get_si_zhu(year: int, month: int, day: int, hour: int) -> dict[str, tuple[str, str]]:
    """计算完整四柱（年柱、月柱、日柱、时柱）。

    注意：如果时辰为子时(23-1点)且 hour >= 23，日柱应使用次日计算。
    此处按传统"子时归当日"处理，即23点后日柱不变，时柱用当日子时。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。
        hour: 当前小时（24小时制）。

    Returns:
        字典 {"year": (天干, 地支), "month": ..., "day": ..., "hour": ...}。
    """
    year_stem, year_branch = get_gan_zhi_year_exact(year, month, day)
    month_stem, month_branch = get_gan_zhi_month(year, month, day)
    day_stem, day_branch = get_gan_zhi_day(year, month, day)

    # 子时跨日处理：23点后算次日子时
    actual_year, actual_month, actual_day = year, month, day
    if hour >= 23:
        next_day = date(year, month, day) + timedelta(days=1)
        actual_year, actual_month, actual_day = next_day.year, next_day.month, next_day.day
        # 日柱取次日
        day_stem, day_branch = get_gan_zhi_day(actual_year, actual_month, actual_day)
        # 月柱和年柱也可能跨月/跨年，需重新计算
        year_stem, year_branch = get_gan_zhi_year_exact(actual_year, actual_month, actual_day)
        month_stem, month_branch = get_gan_zhi_month(actual_year, actual_month, actual_day)

    hour_stem, hour_branch = get_gan_zhi_hour(day_stem, hour)

    return {
        "year": (year_stem, year_branch),
        "month": (month_stem, month_branch),
        "day": (day_stem, day_branch),
        "hour": (hour_stem, hour_branch),
    }


# ---------------------------------------------------------------------------
# 节气判断
# ---------------------------------------------------------------------------

def get_current_jieqi(year: int, month: int, day: int) -> str:
    """获取指定日期所在的节气。

    二十四节气按公历日期表判断，每个节气大约持续15天，
    到下一个节气开始为止。

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        当前节气名称。

    Raises:
        ValueError: 如果无法确定节气。
    """
    d = (month, day)

    # 构建完整的节气日期表（含冬至在年末的特殊处理）
    # 从冬至开始（上年12月22日左右）到本年大雪结束
    jieqi_dates: list[tuple[str, tuple[int, int]]] = []

    # 上一年的冬至（12月22日左右），属于阳遁
    jieqi_dates.append(("冬至", (12, 22)))

    # 本年的节气（从小寒到大雪）
    for jq in JIE_QI_TABLE:
        if jq.name != "冬至":
            jieqi_dates.append((jq.name, (jq.month, jq.day)))

    # 在节气表中找到当前日期所在的节气
    # 从后往前查找第一个 日期 <= 当前日期 的节气
    for i in range(len(jieqi_dates) - 1, -1, -1):
        jq_name, jq_date = jieqi_dates[i]
        if d >= jq_date:
            return jq_name

    # 如果日期在冬至之前（1月1日-1月5日），属于上一年的冬至
    if d < (1, 6):
        return "冬至"

    raise ValueError(f"无法确定 {year}-{month:02d}-{day:02d} 的节气")


# ---------------------------------------------------------------------------
# 元（上元/中元/下元）推算
# ---------------------------------------------------------------------------

def get_yuan(year: int, month: int, day: int) -> str:
    """推算指定日期属于哪个元（上元/中元/下元）。

    每个节气分为三元，每元5天。根据日干支序号判断：
        日干支序号 % 5 == 0 → 当日为甲日或己日
        上元：甲子、甲午日起
        中元：甲辰、甲寅日起（推算5天后）
        下元：推算10天后

    简化算法：根据进入当前节气后的天数判断。
        节气开始日到当前日的天数 n：
        0 <= n < 5  → 上元
        5 <= n < 10 → 中元
        10 <= n < 15 → 下元

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        "上元"、"中元" 或 "下元"。
    """
    jieqi = get_current_jieqi(year, month, day)
    jieqi_date = _get_jieqi_start_date(jieqi, year)

    if jieqi_date is None:
        return "上元"  # 默认值

    # 计算进入节气后的天数
    current = date(year, month, day)
    start = date(year, *jieqi_date)
    days_since = (current - start).days

    if days_since < 0:
        # 跨年处理：如果当前日期在节气开始日之前
        # 可能是上一年的节气
        prev_year = year - 1
        jieqi_date_prev = _get_jieqi_start_date(jieqi, prev_year)
        if jieqi_date_prev:
            start = date(prev_year, *jieqi_date_prev)
            days_since = (current - start).days

    if 0 <= days_since < 5:
        return "上元"
    elif 5 <= days_since < 10:
        return "中元"
    else:
        return "下元"


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _hour_to_branch_index(hour: int) -> int:
    """将24小时制的小时转换为地支索引。

    Args:
        hour: 小时（0-23）。

    Returns:
        地支索引（0=子, 1=丑, ..., 11=亥）。
    """
    # 23点算子时（索引0）
    if hour == 23:
        return 0
    # 其他时辰：1-2→丑(1), 3-4→寅(2), ..., 21-22→亥(11)
    # 子时=0/23时, 丑时=1/2时, 寅时=3/4时, ...
    return (hour + 1) // 2


def _get_lichun_date(year: int) -> tuple[int, int]:
    """获取指定年份立春的大致公历日期。

    立春通常在2月3日-5日之间，此处取近似值2月4日。
    精确计算需要天文算法，此处使用查表法简化。

    Args:
        year: 公历年份。

    Returns:
        元组 (月, 日)。
    """
    # 立春日期查表（部分年份精确值，其他年份取2月4日）
    _lichun_table: dict[int, tuple[int, int]] = {
        2020: (2, 4), 2021: (2, 3), 2022: (2, 4), 2023: (2, 4),
        2024: (2, 4), 2025: (2, 3), 2026: (2, 4), 2027: (2, 4),
        2028: (2, 4), 2029: (2, 3), 2030: (2, 4),
    }
    return _lichun_table.get(year, (2, 4))


def _get_month_branch_and_offset(
    year: int, month: int, day: int
) -> tuple[str, int]:
    """根据公历日期确定月支和月干偏移量。

    以节气为界划分月份：
        寅月(正月) 从立春开始
        卯月(二月) 从惊蛰开始
        ...
        丑月(十二月) 从小寒开始

    Args:
        year: 公历年份。
        month: 公历月份。
        day: 公历日。

    Returns:
        元组 (月支, 月干偏移量)。
        月干偏移量是相对于正月的偏移。
    """
    # 节气与月份对应表：(月, 大致日) → (月支名, 月支索引)
    # 月支固定：正月寅、二月卯、三月辰...十一月(子)、十二月(丑)
    # 月支索引：寅=2, 卯=3, 辰=4, 巳=5, 午=6, 未=7, 申=8, 酉=9, 戌=10, 亥=11, 子=0, 丑=1
    jieqi_month_map: list[tuple[str, int, tuple[int, int]]] = [
        # (节气名, 月支在12地支中的索引, (月, 大致日))
        ("立春",  2, (2, 4)),    # 寅月
        ("惊蛰",  3, (3, 6)),    # 卯月
        ("清明",  4, (4, 5)),    # 辰月
        ("立夏",  5, (5, 6)),    # 巳月
        ("芒种",  6, (6, 6)),    # 午月
        ("小暑",  7, (7, 7)),    # 未月
        ("立秋",  8, (8, 7)),    # 申月
        ("白露",  9, (9, 8)),    # 酉月
        ("寒露", 10, (10, 8)),   # 戌月
        ("立冬", 11, (11, 7)),   # 亥月
        ("大雪",  0, (12, 7)),   # 子月
        ("小寒",  1, (1, 6)),    # 丑月
    ]

    d = (month, day)

    # 从后往前查找当前所在的节气月
    # 先检查是否在小寒之前（即还在上年丑月中或冬至后的子月）
    current_branch_idx = 2  # 默认寅月
    offset = 0  # 默认偏移为0（正月）

    for i in range(len(jieqi_month_map) - 1, -1, -1):
        _, branch_idx, jq_date = jieqi_month_map[i]
        if d >= jq_date:
            current_branch_idx = branch_idx
            # 计算偏移：以寅月(正月)为基准，偏移=月支索引-2
            offset = (branch_idx - 2) % 12
            break

    branch = EARTHLY_BRANCHES[current_branch_idx]
    return (branch, offset)


def _get_jieqi_start_date(
    jieqi_name: str, year: int
) -> Optional[tuple[int, int]]:
    """获取指定节气在指定年份的大致开始日期。

    Args:
        jieqi_name: 节气名称。
        year: 公历年份。

    Returns:
        元组 (月, 日)，如果未找到返回None。
    """
    for jq in JIE_QI_TABLE:
        if jq.name == jieqi_name:
            if jq.name == "冬至":
                # 冬至特殊处理：属于上一年的冬至
                return (12, 22)
            return (jq.month, jq.day)
    return None
