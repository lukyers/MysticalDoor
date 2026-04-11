"""奇门遁甲回测引擎。

遍历历史交易日，为每个交易日排盘，对齐盘面与行情数据，
生成 BacktestRecord 列表供后续关联分析使用。

T+N 涨跌幅定义：从 T 日收盘到 T+N 日收盘的累计涨跌幅。
"""

from __future__ import annotations

import logging
from datetime import date, timedelta

from qmdj.engine import create_pan
from qmdj.models import PalaceInfo, QMDJPan
from qmdj.patterns import identify_patterns
from stock.models import StockDaily
from stock.storage import StockStorage

from analysis.models import BacktestRecord

logger = logging.getLogger(__name__)

# T+N 偏移参数
_T1_OFFSET = 1   # 次日
_T5_OFFSET = 5   # 周线
_T20_OFFSET = 20  # 月线


class BacktestEngine:
    """奇门遁甲回测引擎。

    将奇门遁甲排盘与股票历史行情对齐，生成每日的回测记录。

    Parameters
    ----------
    stock_storage : StockStorage
        股票数据存储实例，用于查询日线数据。
    """

    def __init__(self, stock_storage: StockStorage) -> None:
        self.storage = stock_storage

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------

    def run(
        self,
        code: str,
        start_date: str,
        end_date: str,
        hour: int = 10,
    ) -> list[BacktestRecord]:
        """执行完整回测。

        对每个交易日：
        1. 拉取当日日线数据 (open, close, change_pct)；
        2. 用 create_pan() 排盘；
        3. 用 identify_patterns() 识别格局；
        4. 获取 T+1, T+5, T+20 的涨跌数据；
        5. 组装 BacktestRecord。

        Parameters
        ----------
        code : str
            股票/指数代码，如 "000001"。
        start_date : str
            起始日期，格式 "YYYYMMDD"。
        end_date : str
            截止日期，格式 "YYYYMMDD"。
        hour : int
            排盘使用的时辰（24 小时制），默认 10（巳时）。

        Returns
        -------
        list[BacktestRecord]
            回测记录列表，按日期升序排列。
        """
        sd = _parse_date(start_date)
        ed = _parse_date(end_date)

        # 多拉一些数据用于 T+N 偏移查询（最多需要额外 40 个交易日）
        extended_end = ed + timedelta(days=90)
        daily_list = self.storage.get_daily_data(code, sd, extended_end)

        if not daily_list:
            logger.warning("未找到代码 %s 在 %s ~ %s 之间的数据", code, sd, ed)
            return []

        # 按日期升序排列
        daily_list.sort(key=lambda d: d.date)

        # 构建快速查找结构
        date_to_daily: dict[date, StockDaily] = {d.date: d for d in daily_list}
        trade_dates = sorted(date_to_daily.keys())
        trade_date_to_idx: dict[date, int] = {d: i for i, d in enumerate(trade_dates)}

        # 收盘价映射
        close_map: dict[date, float] = {d.date: d.close for d in daily_list}

        records: list[BacktestRecord] = []

        for td in trade_dates:
            if td < sd or td > ed:
                continue

            daily = date_to_daily[td]
            day_change = daily.change_pct

            # ---- 排盘 ----
            pan = create_pan(td.year, td.month, td.day, hour)
            patterns = identify_patterns(pan)
            pattern_names = [p.name for p in patterns]

            # ---- T+N 累计涨跌幅 ----
            next_day_change = _calc_offset_change(
                trade_dates, trade_date_to_idx, close_map, td, _T1_OFFSET,
            )
            week_change = _calc_offset_change(
                trade_dates, trade_date_to_idx, close_map, td, _T5_OFFSET,
            )
            month_change = _calc_offset_change(
                trade_dates, trade_date_to_idx, close_map, td, _T20_OFFSET,
            )

            # ---- 八门/九星分布 ----
            doors: dict[int, str] = {}
            stars: dict[int, str] = {}
            palaces: dict[int, PalaceInfo] = {}
            for pos, palace in pan.palaces.items():
                doors[pos] = palace.door
                stars[pos] = palace.star
                palaces[pos] = palace

            record = BacktestRecord(
                date=td,
                code=code,
                ju_type=pan.ju_type,
                ju_number=pan.ju_number,
                zhi_fu=pan.zhi_fu,
                zhi_shi=pan.zhi_shi,
                patterns=pattern_names,
                day_change=day_change,
                next_day_change=next_day_change,
                week_change=week_change,
                month_change=month_change,
                doors=doors,
                stars=stars,
                palaces=palaces,
            )
            records.append(record)

        logger.info(
            "回测完成: code=%s, %s ~ %s, 共 %d 条记录",
            code, sd, ed, len(records),
        )
        return records

    def run_incremental(
        self,
        code: str,
        hour: int = 10,
    ) -> list[BacktestRecord]:
        """增量回测：只处理未回测的新交易日。

        根据数据库中已有的日线数据，找到尚未回测的日期范围，
        仅对新数据进行排盘和记录。

        Parameters
        ----------
        code : str
            股票/指数代码。
        hour : int
            排盘使用的时辰，默认 10。

        Returns
        -------
        list[BacktestRecord]
            新增的回测记录列表。

        Notes
        -----
        增量回测依赖于数据库中存储的日线数据日期范围。
        当前实现对最近 30 个交易日进行回测。如果需要精确的增量回测，
        应结合已存储的 BacktestRecord 来确定起始日期。
        """
        sync_status = self.storage.get_sync_status(code)
        if sync_status is None:
            logger.warning("代码 %s 没有同步状态，请先同步数据", code)
            return []

        # 查询所有可用日线数据
        earliest_data = self.storage.get_daily_data(
            code,
            date(2000, 1, 1),
            sync_status.last_sync_date,
        )
        if not earliest_data:
            logger.warning("代码 %s 没有可用的日线数据", code)
            return []

        all_dates = sorted(d.date for d in earliest_data)
        if not all_dates:
            return []

        # 取最近 30 个交易日
        recent_dates = all_dates[-30:] if len(all_dates) > 30 else all_dates
        start = recent_dates[0]
        end = recent_dates[-1]

        logger.info("增量回测: code=%s, %s ~ %s", code, start, end)
        return self.run(
            code,
            start.strftime("%Y%m%d"),
            end.strftime("%Y%m%d"),
            hour=hour,
        )


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _parse_date(date_str: str) -> date:
    """将 YYYYMMDD 字符串转为 date 对象。

    Parameters
    ----------
    date_str : str
        日期字符串，格式 "YYYYMMDD"。

    Returns
    -------
    date
        对应的 date 对象。
    """
    return date(
        int(date_str[:4]),
        int(date_str[4:6]),
        int(date_str[6:8]),
    )


def _calc_offset_change(
    trade_dates: list[date],
    index_map: dict[date, int],
    close_map: dict[date, float],
    current: date,
    offset: int,
) -> float | None:
    """计算从 T 日到 T+N 日的累计涨跌幅。

    公式：(close[T+N] - close[T]) / close[T] * 100

    Parameters
    ----------
    trade_dates : list[date]
        所有交易日列表（升序）。
    index_map : dict[date, int]
        日期到列表索引的映射。
    close_map : dict[date, float]
        日期到收盘价的映射。
    current : date
        当前交易日（T 日）。
    offset : int
        向后偏移的交易天数。

    Returns
    -------
    float | None
        累计涨跌幅（百分比），数据不足或除零时返回 None。
    """
    cur_idx = index_map.get(current)
    if cur_idx is None:
        return None

    target_idx = cur_idx + offset
    if target_idx < 0 or target_idx >= len(trade_dates):
        return None

    cur_close = close_map.get(current)
    target_close = close_map.get(trade_dates[target_idx])

    if cur_close is None or target_close is None or cur_close == 0:
        return None

    return round((target_close - cur_close) / cur_close * 100, 4)
