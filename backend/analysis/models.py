"""回测分析数据模型定义。

包含回测记录、统计指标和报告等核心数据结构。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from qmdj.models import PalaceInfo


# ---------------------------------------------------------------------------
# 回测记录
# ---------------------------------------------------------------------------

@dataclass
class BacktestRecord:
    """单日回测记录。

    将奇门遁甲盘面信息与股票行情数据对齐后的一条完整记录。

    Attributes
    ----------
    date : date
        交易日。
    code : str
        股票/指数代码。
    ju_type : str
        阳遁或阴遁。
    ju_number : int
        局数 (1-9)。
    zhi_fu : str
        值符（本位星名）。
    zhi_shi : str
        值使（本位门名）。
    patterns : list[str]
        当日盘面检测到的格局名称列表。
    day_change : float
        当日涨跌幅（百分比）。
    next_day_change : float | None
        次日（T+1）涨跌幅，数据缺失时为 None。
    week_change : float | None
        T+5 涨跌幅，数据缺失时为 None。
    month_change : float | None
        T+20 涨跌幅，数据缺失时为 None。
    doors : dict[int, str]
        八门分布，键为宫位编号，值为门名。
    stars : dict[int, str]
        九星分布，键为宫位编号，值为星名。
    palaces : dict[int, PalaceInfo]
        完整盘面信息，键为宫位编号。
    """

    date: date
    code: str
    ju_type: str
    ju_number: int
    zhi_fu: str
    zhi_shi: str
    patterns: list[str]
    day_change: float
    next_day_change: float | None
    week_change: float | None
    month_change: float | None
    doors: dict[int, str]
    stars: dict[int, str]
    palaces: dict[int, PalaceInfo]


# ---------------------------------------------------------------------------
# 统计指标
# ---------------------------------------------------------------------------

@dataclass
class PatternStats:
    """格局统计指标。

    Attributes
    ----------
    pattern_name : str
        格局名称。
    pattern_type : str
        格局类型：吉/凶/其他。
    count : int
        出现次数。
    up_count : int
        次日上涨次数（仅计入 next_day_change 非空的记录）。
    up_rate : float
        次日上涨概率 (0.0 ~ 1.0)。
    avg_change : float
        次日平均涨跌幅。
    week_avg_change : float
        T+5 平均涨跌幅。
    month_avg_change : float
        T+20 平均涨跌幅。
    """

    pattern_name: str
    pattern_type: str
    count: int
    up_count: int
    up_rate: float
    avg_change: float
    week_avg_change: float
    month_avg_change: float


@dataclass
class DoorStats:
    """八门统计指标。

    Attributes
    ----------
    door_name : str
        门名。
    count : int
        出现次数。
    up_count : int
        次日上涨次数。
    up_rate : float
        次日上涨概率。
    avg_change : float
        次日平均涨跌幅。
    week_avg_change : float
        T+5 平均涨跌幅。
    month_avg_change : float
        T+20 平均涨跌幅。
    """

    door_name: str
    count: int
    up_count: int
    up_rate: float
    avg_change: float
    week_avg_change: float
    month_avg_change: float


@dataclass
class StarStats:
    """九星统计指标。

    Attributes
    ----------
    star_name : str
        星名。
    count : int
        出现次数。
    up_count : int
        次日上涨次数。
    up_rate : float
        次日上涨概率。
    avg_change : float
        次日平均涨跌幅。
    week_avg_change : float
        T+5 平均涨跌幅。
    month_avg_change : float
        T+20 平均涨跌幅。
    """

    star_name: str
    count: int
    up_count: int
    up_rate: float
    avg_change: float
    week_avg_change: float
    month_avg_change: float


@dataclass
class DunStats:
    """阴阳遁统计指标。

    Attributes
    ----------
    dun_type : str
        阳遁或阴遁。
    count : int
        出现次数。
    up_count : int
        次日上涨次数。
    up_rate : float
        次日上涨概率。
    avg_change : float
        次日平均涨跌幅。
    week_avg_change : float
        T+5 平均涨跌幅。
    month_avg_change : float
        T+20 平均涨跌幅。
    """

    dun_type: str
    count: int
    up_count: int
    up_rate: float
    avg_change: float
    week_avg_change: float
    month_avg_change: float


@dataclass
class JuStats:
    """局数统计指标。

    Attributes
    ----------
    ju_number : int
        局数 (1-9)。
    count : int
        出现次数。
    up_count : int
        次日上涨次数。
    up_rate : float
        次日上涨概率。
    avg_change : float
        次日平均涨跌幅。
    week_avg_change : float
        T+5 平均涨跌幅。
    month_avg_change : float
        T+20 平均涨跌幅。
    """

    ju_number: int
    count: int
    up_count: int
    up_rate: float
    avg_change: float
    week_avg_change: float
    month_avg_change: float


# ---------------------------------------------------------------------------
# 回测报告
# ---------------------------------------------------------------------------

@dataclass
class BacktestReport:
    """完整回测报告。

    Attributes
    ----------
    code : str
        股票/指数代码。
    start_date : date
        回测起始日期。
    end_date : date
        回测截止日期。
    total_days : int
        总交易日数。
    up_days : int
        上涨天数。
    down_days : int
        下跌天数。
    flat_days : int
        平盘天数。
    avg_change : float
        全部交易日平均涨跌幅。
    pattern_stats : dict[str, PatternStats]
        格局统计，键为格局名称。
    door_stats : dict[str, DoorStats]
        八门统计，键为门名。
    star_stats : dict[str, StarStats]
        九星统计，键为星名。
    dun_stats : dict[str, DunStats]
        阴阳遁统计。
    ju_stats : dict[int, JuStats]
        局数统计，键为局数。
    significance : dict[str, float]
        显著性检验结果，键为格局名，值为 p-value。
    top_auspicious : list[str]
        命中率最高的吉格列表（按上涨概率降序）。
    top_inauspicious : list[str]
        命中率最高的凶格列表（按下跌概率降序）。
    sample_warnings : list[str]
        样本量过少的警告信息。
    """

    code: str
    start_date: date
    end_date: date
    total_days: int
    up_days: int
    down_days: int
    flat_days: int
    avg_change: float
    pattern_stats: dict[str, PatternStats]
    door_stats: dict[str, DoorStats]
    star_stats: dict[str, StarStats]
    dun_stats: dict[str, DunStats]
    ju_stats: dict[int, JuStats]
    significance: dict[str, float]
    top_auspicious: list[str]
    top_inauspicious: list[str]
    sample_warnings: list[str] = field(default_factory=list)
