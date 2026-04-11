"""回测报告生成模块。

根据回测记录和关联分析结果，生成 Markdown、JSON、CSV 格式的报告。
"""

from __future__ import annotations

import csv
import json
import logging
from datetime import date
from pathlib import Path
from typing import Any

from analysis.correlator import Correlator, _MIN_SAMPLE_SIZE
from analysis.models import (
    BacktestRecord,
    BacktestReport,
    DoorStats,
    DunStats,
    JuStats,
    PatternStats,
    StarStats,
)

logger = logging.getLogger(__name__)

# 显著性标记
_SIGNIFICANCE_STAR = "*"
_SIGNIFICANCE_HIGHLY = "**"
_SIGNIFICANCE_NONE = ""


class Reporter:
    """回测报告生成器。

    将回测记录和关联分析结果整理为可读的中文报告。

    Parameters
    ----------
    min_sample : int
        样本量警告阈值，低于此值的格局在报告中标注警告。
    """

    def __init__(self, min_sample: int = _MIN_SAMPLE_SIZE) -> None:
        self.min_sample = min_sample

    # ------------------------------------------------------------------
    # 报告生成
    # ------------------------------------------------------------------

    def generate_report(
        self,
        records: list[BacktestRecord],
        correlator: Correlator,
        code: str,
    ) -> BacktestReport:
        """生成完整回测报告。

        Parameters
        ----------
        records : list[BacktestRecord]
            回测记录列表。
        correlator : Correlator
            已完成关联分析的 Correlator 实例。
        code : str
            股票/指数代码。

        Returns
        -------
        BacktestReport
            完整回测报告。
        """
        if not records:
            return BacktestReport(
                code=code,
                start_date=date.today(),
                end_date=date.today(),
                total_days=0,
                up_days=0,
                down_days=0,
                flat_days=0,
                avg_change=0.0,
                pattern_stats={},
                door_stats={},
                star_stats={},
                dun_stats={},
                ju_stats={},
                significance={},
                top_auspicious=[],
                top_inauspicious=[],
                sample_warnings=["无回测记录"],
            )

        # 基本统计
        start_date = records[0].date
        end_date = records[-1].date
        total_days = len(records)
        up_days = sum(1 for r in records if r.day_change > 0)
        down_days = sum(1 for r in records if r.day_change < 0)
        flat_days = total_days - up_days - down_days
        avg_change = (
            sum(r.day_change for r in records) / total_days
            if total_days > 0
            else 0.0
        )

        # 关联分析
        pattern_stats = correlator.analyze_by_pattern()
        door_stats = correlator.analyze_by_door()
        star_stats = correlator.analyze_by_star()
        dun_stats = correlator.analyze_by_dun_type()
        ju_stats = correlator.analyze_by_ju_number()
        significance = correlator.significance_test()

        # 样本量警告
        sample_warnings = correlator.get_sample_warnings(pattern_stats)

        # 命中率最高的吉格（按上涨概率降序）
        auspicious = [
            (name, s) for name, s in pattern_stats.items()
            if s.pattern_type == "吉"
        ]
        auspicious.sort(key=lambda x: x[1].up_rate, reverse=True)
        top_auspicious = [
            name for name, s in auspicious
            if s.count >= self.min_sample
        ]

        # 命中率最高的凶格（按下跌概率降序，即上涨概率升序）
        inauspicious = [
            (name, s) for name, s in pattern_stats.items()
            if s.pattern_type == "凶"
        ]
        inauspicious.sort(key=lambda x: x[1].up_rate)
        top_inauspicious = [
            name for name, s in inauspicious
            if s.count >= self.min_sample
        ]

        return BacktestReport(
            code=code,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            up_days=up_days,
            down_days=down_days,
            flat_days=flat_days,
            avg_change=round(avg_change, 4),
            pattern_stats=pattern_stats,
            door_stats=door_stats,
            star_stats=star_stats,
            dun_stats=dun_stats,
            ju_stats=ju_stats,
            significance=significance,
            top_auspicious=top_auspicious,
            top_inauspicious=top_inauspicious,
            sample_warnings=sample_warnings,
        )

    # ------------------------------------------------------------------
    # Markdown 输出
    # ------------------------------------------------------------------

    def to_markdown(self, report: BacktestReport) -> str:
        """输出 Markdown 格式报告。

        Parameters
        ----------
        report : BacktestReport
            回测报告。

        Returns
        -------
        str
            Markdown 格式的中文报告文本。
        """
        lines: list[str] = []

        # ---- 标题 ----
        lines.append(f"# 奇门遁甲回测报告")
        lines.append("")
        lines.append(f"**标的代码**: {report.code}")
        lines.append(f"**回测区间**: {report.start_date} ~ {report.end_date}")
        lines.append(f"**交易日数**: {report.total_days}")
        lines.append("")

        # ---- 概览 ----
        lines.append("## 一、概览")
        lines.append("")
        lines.append("| 指标 | 数值 |")
        lines.append("|------|------|")
        lines.append(f"| 上涨天数 | {report.up_days} |")
        lines.append(f"| 下跌天数 | {report.down_days} |")
        lines.append(f"| 平盘天数 | {report.flat_days} |")
        lines.append(f"| 上涨占比 | {report.up_days / report.total_days * 100:.2f}% |" if report.total_days > 0 else "| 上涨占比 | N/A |")
        lines.append(f"| 平均涨跌幅 | {report.avg_change:+.4f}% |")
        lines.append("")

        # ---- 格局统计 ----
        lines.append("## 二、格局统计")
        lines.append("")
        if report.pattern_stats:
            lines.append(
                "| 格局 | 类型 | 出现次数 | 次日上涨率 | 次日均涨幅 | T+5均涨幅 | T+20均涨幅 | 显著性 |"
            )
            lines.append(
                "|------|------|---------|-----------|-----------|----------|-----------|--------|"
            )
            # 按出现次数降序
            sorted_patterns = sorted(
                report.pattern_stats.items(),
                key=lambda x: x[1].count,
                reverse=True,
            )
            for name, s in sorted_patterns:
                sig = _format_significance(report.significance.get(name))
                sample_warn = " ⚠" if s.count < self.min_sample else ""
                lines.append(
                    f"| {name} | {s.pattern_type} | {s.count}{sample_warn} "
                    f"| {s.up_rate:.2%} | {s.avg_change:+.4f}% "
                    f"| {s.week_avg_change:+.4f}% | {s.month_avg_change:+.4f}% "
                    f"| {sig} |"
                )
        else:
            lines.append("*回测期间未检测到格局*")
        lines.append("")

        # ---- 命中率排名 ----
        lines.append("## 三、命中率排名")
        lines.append("")

        lines.append("### 最佳吉格（次日上涨概率最高）")
        lines.append("")
        if report.top_auspicious:
            for i, name in enumerate(report.top_auspicious[:10], 1):
                s = report.pattern_stats[name]
                sig = _format_significance(report.significance.get(name))
                lines.append(f"{i}. **{name}** — 上涨率 {s.up_rate:.2%}，样本 {s.count} 次 {sig}")
        else:
            lines.append("*无符合条件的吉格*")
        lines.append("")

        lines.append("### 最强凶格（次日下跌概率最高）")
        lines.append("")
        if report.top_inauspicious:
            for i, name in enumerate(report.top_inauspicious[:10], 1):
                s = report.pattern_stats[name]
                sig = _format_significance(report.significance.get(name))
                lines.append(f"{i}. **{name}** — 上涨率 {s.up_rate:.2%}，样本 {s.count} 次 {sig}")
        else:
            lines.append("*无符合条件的凶格*")
        lines.append("")

        # ---- 八门统计 ----
        lines.append("## 四、八门统计")
        lines.append("")
        if report.door_stats:
            lines.append(
                "| 门名 | 出现次数 | 次日上涨率 | 次日均涨幅 | T+5均涨幅 | T+20均涨幅 |"
            )
            lines.append(
                "|------|---------|-----------|-----------|----------|-----------|"
            )
            sorted_doors = sorted(
                report.door_stats.items(),
                key=lambda x: x[1].up_rate,
                reverse=True,
            )
            for name, s in sorted_doors:
                lines.append(
                    f"| {name}门 | {s.count} "
                    f"| {s.up_rate:.2%} | {s.avg_change:+.4f}% "
                    f"| {s.week_avg_change:+.4f}% | {s.month_avg_change:+.4f}% |"
                )
        else:
            lines.append("*无数据*")
        lines.append("")

        # ---- 九星统计 ----
        lines.append("## 五、九星统计")
        lines.append("")
        if report.star_stats:
            lines.append(
                "| 星名 | 出现次数 | 次日上涨率 | 次日均涨幅 | T+5均涨幅 | T+20均涨幅 |"
            )
            lines.append(
                "|------|---------|-----------|-----------|----------|-----------|"
            )
            sorted_stars = sorted(
                report.star_stats.items(),
                key=lambda x: x[1].up_rate,
                reverse=True,
            )
            for name, s in sorted_stars:
                lines.append(
                    f"| {name} | {s.count} "
                    f"| {s.up_rate:.2%} | {s.avg_change:+.4f}% "
                    f"| {s.week_avg_change:+.4f}% | {s.month_avg_change:+.4f}% |"
                )
        else:
            lines.append("*无数据*")
        lines.append("")

        # ---- 阴阳遁统计 ----
        lines.append("## 六、阴阳遁统计")
        lines.append("")
        if report.dun_stats:
            lines.append(
                "| 遁类型 | 出现次数 | 次日上涨率 | 次日均涨幅 | T+5均涨幅 | T+20均涨幅 |"
            )
            lines.append(
                "|--------|---------|-----------|-----------|----------|-----------|"
            )
            for name in ["阳遁", "阴遁"]:
                s = report.dun_stats.get(name)
                if s:
                    lines.append(
                        f"| {name} | {s.count} "
                        f"| {s.up_rate:.2%} | {s.avg_change:+.4f}% "
                        f"| {s.week_avg_change:+.4f}% | {s.month_avg_change:+.4f}% |"
                    )
        else:
            lines.append("*无数据*")
        lines.append("")

        # ---- 局数统计 ----
        lines.append("## 七、局数统计")
        lines.append("")
        if report.ju_stats:
            lines.append(
                "| 局数 | 出现次数 | 次日上涨率 | 次日均涨幅 | T+5均涨幅 | T+20均涨幅 |"
            )
            lines.append(
                "|------|---------|-----------|-----------|----------|-----------|"
            )
            for ju_num in sorted(report.ju_stats.keys()):
                s = report.ju_stats[ju_num]
                lines.append(
                    f"| {ju_num}局 | {s.count} "
                    f"| {s.up_rate:.2%} | {s.avg_change:+.4f}% "
                    f"| {s.week_avg_change:+.4f}% | {s.month_avg_change:+.4f}% |"
                )
        else:
            lines.append("*无数据*")
        lines.append("")

        # ---- 显著性检验 ----
        lines.append("## 八、统计显著性检验")
        lines.append("")
        lines.append(
            "使用卡方检验判断各格局的涨跌分布是否显著异于随机基准。"
            " p < 0.05 标记 \\*，p < 0.01 标记 \\*\\*。"
        )
        lines.append("")
        if report.significance:
            lines.append("| 格局 | p-value | 显著性 |")
            lines.append("|------|---------|--------|")
            sorted_sig = sorted(report.significance.items(), key=lambda x: x[1])
            for name, p_val in sorted_sig:
                sig = _format_significance(p_val)
                lines.append(f"| {name} | {p_val:.4f} | {sig} |")
        else:
            lines.append("*无数据*")
        lines.append("")

        # ---- 警告 ----
        if report.sample_warnings:
            lines.append("## 九、数据质量警告")
            lines.append("")
            for w in report.sample_warnings:
                lines.append(f"- {w}")
            lines.append("")

        # ---- 免责声明 ----
        lines.append("---")
        lines.append("")
        lines.append(
            "*免责声明：本报告基于历史数据和奇门遁甲理论的统计关联分析，"
            "不构成任何投资建议。过去的统计规律不代表未来走势。*"
        )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # JSON 输出
    # ------------------------------------------------------------------

    def to_json(self, report: BacktestReport) -> dict[str, Any]:
        """输出 JSON 格式报告。

        Parameters
        ----------
        report : BacktestReport
            回测报告。

        Returns
        -------
        dict[str, Any]
            可直接序列化为 JSON 的字典。
        """
        return {
            "code": report.code,
            "start_date": report.start_date.isoformat(),
            "end_date": report.end_date.isoformat(),
            "total_days": report.total_days,
            "up_days": report.up_days,
            "down_days": report.down_days,
            "flat_days": report.flat_days,
            "avg_change": report.avg_change,
            "pattern_stats": {
                k: _pattern_stats_to_dict(v)
                for k, v in report.pattern_stats.items()
            },
            "door_stats": {
                k: _door_stats_to_dict(v)
                for k, v in report.door_stats.items()
            },
            "star_stats": {
                k: _star_stats_to_dict(v)
                for k, v in report.star_stats.items()
            },
            "dun_stats": {
                k: _dun_stats_to_dict(v)
                for k, v in report.dun_stats.items()
            },
            "ju_stats": {
                str(k): _ju_stats_to_dict(v)
                for k, v in report.ju_stats.items()
            },
            "significance": report.significance,
            "top_auspicious": report.top_auspicious,
            "top_inauspicious": report.top_inauspicious,
            "sample_warnings": report.sample_warnings,
        }

    # ------------------------------------------------------------------
    # CSV 导出
    # ------------------------------------------------------------------

    def export_csv(
        self,
        records: list[BacktestRecord],
        filepath: str,
    ) -> None:
        """导出 CSV 供外部分析。

        每行一条回测记录，包含日期、盘面信息和涨跌数据。

        Parameters
        ----------
        records : list[BacktestRecord]
            回测记录列表。
        filepath : str
            输出文件路径。
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "date",
            "code",
            "ju_type",
            "ju_number",
            "zhi_fu",
            "zhi_shi",
            "patterns",
            "day_change",
            "next_day_change",
            "week_change",
            "month_change",
        ]

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for rec in records:
                writer.writerow({
                    "date": rec.date.isoformat(),
                    "code": rec.code,
                    "ju_type": rec.ju_type,
                    "ju_number": rec.ju_number,
                    "zhi_fu": rec.zhi_fu,
                    "zhi_shi": rec.zhi_shi,
                    "patterns": "|".join(rec.patterns),
                    "day_change": rec.day_change,
                    "next_day_change": rec.next_day_change,
                    "week_change": rec.week_change,
                    "month_change": rec.month_change,
                })

        logger.info("CSV 导出完成: %s (%d 条记录)", filepath, len(records))


# ---------------------------------------------------------------------------
# 内部辅助函数
# ---------------------------------------------------------------------------

def _format_significance(p_value: float | None) -> str:
    """格式化显著性标记。

    Parameters
    ----------
    p_value : float | None
        p-value。

    Returns
    -------
    str
        显著性标记字符串。
    """
    if p_value is None:
        return "-"
    if p_value < 0.01:
        return _SIGNIFICANCE_HIGHLY
    if p_value < 0.05:
        return _SIGNIFICANCE_STAR
    return _SIGNIFICANCE_NONE


def _pattern_stats_to_dict(s: PatternStats) -> dict[str, Any]:
    """将 PatternStats 转为可序列化字典。"""
    return {
        "pattern_name": s.pattern_name,
        "pattern_type": s.pattern_type,
        "count": s.count,
        "up_count": s.up_count,
        "up_rate": s.up_rate,
        "avg_change": s.avg_change,
        "week_avg_change": s.week_avg_change,
        "month_avg_change": s.month_avg_change,
    }


def _door_stats_to_dict(s: DoorStats) -> dict[str, Any]:
    """将 DoorStats 转为可序列化字典。"""
    return {
        "door_name": s.door_name,
        "count": s.count,
        "up_count": s.up_count,
        "up_rate": s.up_rate,
        "avg_change": s.avg_change,
        "week_avg_change": s.week_avg_change,
        "month_avg_change": s.month_avg_change,
    }


def _star_stats_to_dict(s: StarStats) -> dict[str, Any]:
    """将 StarStats 转为可序列化字典。"""
    return {
        "star_name": s.star_name,
        "count": s.count,
        "up_count": s.up_count,
        "up_rate": s.up_rate,
        "avg_change": s.avg_change,
        "week_avg_change": s.week_avg_change,
        "month_avg_change": s.month_avg_change,
    }


def _dun_stats_to_dict(s: DunStats) -> dict[str, Any]:
    """将 DunStats 转为可序列化字典。"""
    return {
        "dun_type": s.dun_type,
        "count": s.count,
        "up_count": s.up_count,
        "up_rate": s.up_rate,
        "avg_change": s.avg_change,
        "week_avg_change": s.week_avg_change,
        "month_avg_change": s.month_avg_change,
    }


def _ju_stats_to_dict(s: JuStats) -> dict[str, Any]:
    """将 JuStats 转为可序列化字典。"""
    return {
        "ju_number": s.ju_number,
        "count": s.count,
        "up_count": s.up_count,
        "up_rate": s.up_rate,
        "avg_change": s.avg_change,
        "week_avg_change": s.week_avg_change,
        "month_avg_change": s.month_avg_change,
    }
