"""格局与涨跌的关联分析模块。

对回测记录进行多维度的统计分析，包括格局、八门、九星、阴阳遁、局数等维度，
以及统计显著性检验。
"""

from __future__ import annotations

import logging
import math
from collections import defaultdict
from typing import Any

from analysis.models import (
    BacktestRecord,
    DoorStats,
    DunStats,
    JuStats,
    PatternStats,
    StarStats,
)

logger = logging.getLogger(__name__)

# 显著性水平阈值
_SIGNIFICANCE_THRESHOLD = 0.05

# 样本量警告阈值（低于此值的格局在报告中标注警告）
_MIN_SAMPLE_SIZE = 10


class Correlator:
    """格局与涨跌的关联分析器。

    对回测记录进行多维度统计，揭示奇门遁甲各要素（格局、门、星、遁类型、局数）
    与股价涨跌之间的关联性。

    Parameters
    ----------
    records : list[BacktestRecord]
        回测记录列表。
    """

    def __init__(self, records: list[BacktestRecord]) -> None:
        self.records = records

        # 预构建格局 → 类型映射（从盘面中提取）
        self._pattern_type_map: dict[str, str] = {}
        self._build_pattern_type_map()

    # ------------------------------------------------------------------
    # 预处理
    # ------------------------------------------------------------------

    def _build_pattern_type_map(self) -> None:
        """从回测记录的盘面数据中构建格局名称到类型的映射。

        由于 BacktestRecord 仅保存了格局名称列表（patterns），
        需要从关联的 QMDJPan 中识别格局类型。此处通过重新排盘获取格局详情。
        为避免重复排盘，使用延迟导入并在首次需要时构建。
        """
        # 简化方案：遍历记录，使用 patterns 名称的常见规则推断类型
        # 吉格集合（与 qmdj/patterns.py 中的定义对应）
        auspicious = {
            "青龙返首", "飞鸟跌穴", "天遁", "地遁", "人遁", "神遁",
            "龙遁", "虎遁", "风遁", "云遁", "三奇得使", "三奇升殿",
        }
        inauspicious = {
            "青龙逃走", "白虎猖狂", "朱雀投江", "腾蛇夭矫",
            "太白入荧", "荧入太白", "大格", "小格", "悖格",
            "伏吟", "反吟", "飞宫格", "伏宫格", "时墓",
            "门迫", "门制", "门墓",
        }

        for rec in self.records:
            for p in rec.patterns:
                if p in auspicious:
                    self._pattern_type_map[p] = "吉"
                elif p in inauspicious:
                    self._pattern_type_map[p] = "凶"
                else:
                    self._pattern_type_map[p] = "其他"

    # ------------------------------------------------------------------
    # 格局分析
    # ------------------------------------------------------------------

    def analyze_by_pattern(self) -> dict[str, PatternStats]:
        """按格局统计涨跌。

        Returns
        -------
        dict[str, PatternStats]
            键为格局名称，值为该格局的统计指标。

        Notes
        -----
        仅计入 next_day_change 非空的记录。如果一个交易日出现多个格局，
        每个格局都会被独立计数。
        """
        buckets: dict[str, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            for p in rec.patterns:
                buckets[p].append(rec)

        stats: dict[str, PatternStats] = {}
        for name, recs in buckets.items():
            s = _compute_generic_stats(
                recs,
                label=name,
                pattern_type=self._pattern_type_map.get(name, "其他"),
            )
            stats[name] = PatternStats(
                pattern_name=name,
                pattern_type=s["pattern_type"],
                count=s["count"],
                up_count=s["up_count"],
                up_rate=s["up_rate"],
                avg_change=s["avg_change"],
                week_avg_change=s["week_avg_change"],
                month_avg_change=s["month_avg_change"],
            )

        return stats

    # ------------------------------------------------------------------
    # 八门分析
    # ------------------------------------------------------------------

    def analyze_by_door(self) -> dict[str, DoorStats]:
        """按八门统计涨跌。

        对每个交易日出现的所有门分别统计。
        一个交易日的八门分布在多个宫位，每出现一次门就算一条记录。

        Returns
        -------
        dict[str, DoorStats]
            键为门名，值为统计指标。
        """
        buckets: dict[str, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            # 收集当日出现的所有门（去重）
            seen_doors: set[str] = set()
            for door_name in rec.doors.values():
                norm = _norm_door(door_name)
                if norm and norm not in seen_doors:
                    seen_doors.add(norm)
                    buckets[norm].append(rec)

        stats: dict[str, DoorStats] = {}
        for name, recs in buckets.items():
            s = _compute_generic_stats(recs, label=name)
            stats[name] = DoorStats(
                door_name=name,
                count=s["count"],
                up_count=s["up_count"],
                up_rate=s["up_rate"],
                avg_change=s["avg_change"],
                week_avg_change=s["week_avg_change"],
                month_avg_change=s["month_avg_change"],
            )

        return stats

    # ------------------------------------------------------------------
    # 九星分析
    # ------------------------------------------------------------------

    def analyze_by_star(self) -> dict[str, StarStats]:
        """按九星统计涨跌。

        对每个交易日出现的所有星分别统计。

        Returns
        -------
        dict[str, StarStats]
            键为星名，值为统计指标。
        """
        buckets: dict[str, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            seen_stars: set[str] = set()
            for star_name in rec.stars.values():
                if star_name and star_name not in seen_stars:
                    seen_stars.add(star_name)
                    buckets[star_name].append(rec)

        stats: dict[str, StarStats] = {}
        for name, recs in buckets.items():
            s = _compute_generic_stats(recs, label=name)
            stats[name] = StarStats(
                star_name=name,
                count=s["count"],
                up_count=s["up_count"],
                up_rate=s["up_rate"],
                avg_change=s["avg_change"],
                week_avg_change=s["week_avg_change"],
                month_avg_change=s["month_avg_change"],
            )

        return stats

    # ------------------------------------------------------------------
    # 阴阳遁分析
    # ------------------------------------------------------------------

    def analyze_by_dun_type(self) -> dict[str, DunStats]:
        """按阴阳遁统计涨跌。

        Returns
        -------
        dict[str, DunStats]
            键为"阳遁"或"阴遁"，值为统计指标。
        """
        buckets: dict[str, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            buckets[rec.ju_type].append(rec)

        stats: dict[str, DunStats] = {}
        for name, recs in buckets.items():
            s = _compute_generic_stats(recs, label=name)
            stats[name] = DunStats(
                dun_type=name,
                count=s["count"],
                up_count=s["up_count"],
                up_rate=s["up_rate"],
                avg_change=s["avg_change"],
                week_avg_change=s["week_avg_change"],
                month_avg_change=s["month_avg_change"],
            )

        return stats

    # ------------------------------------------------------------------
    # 局数分析
    # ------------------------------------------------------------------

    def analyze_by_ju_number(self) -> dict[int, JuStats]:
        """按局数(1-9)统计涨跌。

        Returns
        -------
        dict[int, JuStats]
            键为局数 (1-9)，值为统计指标。
        """
        buckets: dict[int, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            buckets[rec.ju_number].append(rec)

        stats: dict[int, JuStats] = {}
        for ju_num, recs in buckets.items():
            s = _compute_generic_stats(recs, label=str(ju_num))
            stats[ju_num] = JuStats(
                ju_number=ju_num,
                count=s["count"],
                up_count=s["up_count"],
                up_rate=s["up_rate"],
                avg_change=s["avg_change"],
                week_avg_change=s["week_avg_change"],
                month_avg_change=s["month_avg_change"],
            )

        return stats

    # ------------------------------------------------------------------
    # 显著性检验
    # ------------------------------------------------------------------

    def significance_test(self) -> dict[str, float]:
        """统计显著性检验（卡方检验）。

        对每个格局做卡方检验，判断该格局出现时次日涨跌分布
        是否显著异于整体基准分布。

        Returns
        -------
        dict[str, float]
            键为格局名，值为 p-value。p-value 越小表示该格局
            对涨跌的预测能力越显著。

        Notes
        -----
        - 使用 Yates 修正的卡方检验，适用于小样本。
        - 样本量 < 5 时跳过检验，p-value 记为 1.0。
        - 基准比例为全部记录中次日上涨的比例。
        """
        # 计算整体基准上涨概率
        valid_records = [
            r for r in self.records if r.next_day_change is not None
        ]
        if not valid_records:
            return {}

        total_up = sum(1 for r in valid_records if r.next_day_change > 0)
        total_count = len(valid_records)
        base_rate = total_up / total_count if total_count > 0 else 0.5

        # 按格局分组
        buckets: dict[str, list[BacktestRecord]] = defaultdict(list)
        for rec in self.records:
            for p in rec.patterns:
                if rec.next_day_change is not None:
                    buckets[p].append(rec)

        result: dict[str, float] = {}
        for name, recs in buckets.items():
            p_value = _chi_square_test(recs, base_rate)
            result[name] = p_value

        return result

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    def get_sample_warnings(
        self,
        stats: dict[str, PatternStats],
    ) -> list[str]:
        """生成样本量过少的警告信息。

        Parameters
        ----------
        stats : dict[str, PatternStats]
            格局统计结果。

        Returns
        -------
        list[str]
            警告信息列表。
        """
        warnings: list[str] = []
        for name, s in stats.items():
            if s.count < _MIN_SAMPLE_SIZE:
                warnings.append(
                    f"格局「{name}」样本量仅 {s.count} 次"
                    f"（建议 >= {_MIN_SAMPLE_SIZE}），"
                    f"统计结论可能不可靠"
                )
        return warnings


# ---------------------------------------------------------------------------
# 内部辅助函数
# ---------------------------------------------------------------------------

def _norm_door(door: str) -> str:
    """标准化门名，去掉"门"字后缀。

    Parameters
    ----------
    door : str
        原始门名，如 "休门" 或 "休"。

    Returns
    -------
    str
        不带"门"字的门名。
    """
    return door.replace("门", "") if door else ""


def _compute_generic_stats(
    records: list[BacktestRecord],
    label: str = "",
    pattern_type: str = "",
) -> dict[str, Any]:
    """计算通用统计指标。

    Parameters
    ----------
    records : list[BacktestRecord]
        记录列表。
    label : str
        标签名（用于日志）。
    pattern_type : str
        格局类型（吉/凶/其他），仅用于 PatternStats。

    Returns
    -------
    dict[str, Any]
        统计指标字典。
    """
    count = len(records)

    # 次日涨跌统计
    valid_next = [r for r in records if r.next_day_change is not None]
    up_count = sum(1 for r in valid_next if r.next_day_change is not None and r.next_day_change > 0)
    valid_next_count = len(valid_next)
    up_rate = up_count / valid_next_count if valid_next_count > 0 else 0.0
    avg_change = (
        sum(r.next_day_change for r in valid_next if r.next_day_change is not None)
        / valid_next_count
        if valid_next_count > 0
        else 0.0
    )

    # T+5 统计
    valid_week = [r for r in records if r.week_change is not None]
    week_avg = (
        sum(r.week_change for r in valid_week) / len(valid_week)
        if valid_week
        else 0.0
    )

    # T+20 统计
    valid_month = [r for r in records if r.month_change is not None]
    month_avg = (
        sum(r.month_change for r in valid_month) / len(valid_month)
        if valid_month
        else 0.0
    )

    return {
        "count": count,
        "up_count": up_count,
        "up_rate": round(up_rate, 4),
        "avg_change": round(avg_change, 4),
        "week_avg_change": round(week_avg, 4),
        "month_avg_change": round(month_avg, 4),
        "pattern_type": pattern_type,
    }


def _chi_square_test(
    records: list[BacktestRecord],
    base_up_rate: float,
) -> float:
    """对单组记录做卡方检验。

    零假设 H0：该格局出现时次日上涨概率等于基准上涨概率。

    Parameters
    ----------
    records : list[BacktestRecord]
        记录列表。
    base_up_rate : float
        整体基准上涨概率。

    Returns
    -------
    float
        p-value。样本量不足时返回 1.0。
    """
    n = len(records)
    if n < 5:
        return 1.0

    observed_up = sum(
        1 for r in records
        if r.next_day_change is not None and r.next_day_change > 0
    )
    observed_down = n - observed_up

    expected_up = n * base_up_rate
    expected_down = n * (1 - base_up_rate)

    if expected_up == 0 or expected_down == 0:
        return 1.0

    # Yates 修正的卡方统计量
    chi2 = (
        (abs(observed_up - expected_up) - 0.5) ** 2 / expected_up
        + (abs(observed_down - expected_down) - 0.5) ** 2 / expected_down
    )

    # 自由度 df = 1，计算 p-value
    p_value = _chi2_survival(chi2, df=1)

    return round(p_value, 6)


def _chi2_survival(x: float, df: int = 1) -> float:
    """计算卡方分布的生存函数 P(X >= x)。

    对于 df=1 的特殊情况，使用精确公式：
    P(X >= x) = erfc(sqrt(x/2))

    Parameters
    ----------
    x : float
        卡方统计量。
    df : int
        自由度，默认 1。

    Returns
    -------
    float
        p-value。
    """
    if x <= 0:
        return 1.0

    if df == 1:
        # 使用 math.erfc 计算
        return math.erfc(math.sqrt(x / 2.0))

    # 通用近似（Gamma 不完全函数的近似）
    # 对于 df > 1 的情况使用 Wilson-Hilferty 近似
    z = ((x / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
    # 标准正态生存函数
    p = 0.5 * math.erfc(z / math.sqrt(2.0))
    return max(0.0, min(1.0, p))
