"""AKShare 数据拉取模块

封装对 AKShare 库的调用，提供指数日线、个股日线、A股列表的拉取能力。
所有函数均返回 stock.models 中定义的 dataclass 实例列表。
"""

from __future__ import annotations

import logging
import time
from datetime import date, datetime

import akshare as ak
import pandas as pd

from stock.models import StockDaily, StockInfo

logger = logging.getLogger(__name__)

# 请求间隔（秒），避免触发限流
_REQUEST_INTERVAL = 0.5

# 指数代码 → stock_zh_index_daily_em 所需的 symbol 前缀映射
_INDEX_SYMBOL_MAP: dict[str, str] = {
    "000001": "sh000001",   # 上证指数
    "399001": "sz399001",   # 深证成指
    "399006": "sz399006",   # 创业板指
}


def _sleep() -> None:
    """请求间隔暂停"""
    time.sleep(_REQUEST_INTERVAL)


def _parse_date(val: object) -> date:
    """将 pandas 中的日期值转为 date"""
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        return datetime.strptime(val, "%Y-%m-%d").date()
    # pandas Timestamp
    return pd.Timestamp(val).date()


# ── 指数日线 ──────────────────────────────────────────────────────────────


def fetch_index_daily(
    symbol: str,
    start_date: str,
    end_date: str,
) -> list[StockDaily]:
    """拉取指数日线数据。

    Args:
        symbol: 指数代码，如 "000001"(上证指数)、"399001"(深证成指)、"399006"(创业板指)。
        start_date: 起始日期，格式 YYYYMMDD。
        end_date: 截止日期，格式 YYYYMMDD。

    Returns:
        StockDaily 列表。

    Raises:
        ValueError: 不支持的指数代码。
        RuntimeError: API 返回空数据。
    """
    ak_symbol = _INDEX_SYMBOL_MAP.get(symbol)
    if ak_symbol is None:
        raise ValueError(
            f"不支持的指数代码: {symbol}，"
            f"可选: {', '.join(_INDEX_SYMBOL_MAP.keys())}"
        )

    try:
        _sleep()
        logger.info("拉取指数日线: symbol=%s, %s ~ %s", ak_symbol, start_date, end_date)
        df: pd.DataFrame = ak.stock_zh_index_daily_em(
            symbol=ak_symbol,
            start_date=start_date,
            end_date=end_date,
        )
    except Exception as exc:
        logger.error("AKShare stock_zh_index_daily_em 调用失败: %s", exc)
        raise RuntimeError(f"拉取指数日线失败: {exc}") from exc

    if df is None or df.empty:
        raise RuntimeError(f"指数 {symbol} 日线数据为空 ({start_date}~{end_date})")

    # stock_zh_index_daily_em 返回列名: date, open, close, high, low, volume, amount
    results: list[StockDaily] = []
    for _, row in df.iterrows():
        results.append(
            StockDaily(
                code=symbol,
                date=_parse_date(row["date"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
                amount=float(row["amount"]),
                change_pct=0.0,  # 指数接口不直接返回涨跌幅，后续可计算
                turnover_rate=None,
            )
        )

    # 补算涨跌幅
    _fill_change_pct(results)

    logger.info("拉取指数日线完成: %d 条记录", len(results))
    return results


# ── 个股日线 ──────────────────────────────────────────────────────────────


def fetch_stock_daily(
    code: str,
    start_date: str,
    end_date: str,
) -> list[StockDaily]:
    """拉取个股日线数据。

    Args:
        code: 股票代码，如 "000001"。
        start_date: 起始日期，格式 YYYYMMDD。
        end_date: 截止日期，格式 YYYYMMDD。

    Returns:
        StockDaily 列表。

    Raises:
        RuntimeError: API 返回空数据。
    """
    try:
        _sleep()
        logger.info("拉取个股日线: code=%s, %s ~ %s", code, start_date, end_date)
        df: pd.DataFrame = ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust="qfq",  # 前复权
        )
    except Exception as exc:
        logger.error("AKShare stock_zh_a_hist 调用失败: %s", exc)
        raise RuntimeError(f"拉取个股日线失败: {exc}") from exc

    if df is None or df.empty:
        raise RuntimeError(f"股票 {code} 日线数据为空 ({start_date}~{end_date})")

    # stock_zh_a_hist 返回中文列名:
    # 日期, 开盘, 收盘, 最高, 最低, 成交量, 成交额, 振幅, 涨跌幅, 涨跌额, 换手率
    col_map = {
        "日期": "date",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume",
        "成交额": "amount",
        "涨跌幅": "change_pct",
        "换手率": "turnover_rate",
    }

    results: list[StockDaily] = []
    for _, row in df.iterrows():
        turnover = row.get("换手率")
        results.append(
            StockDaily(
                code=code,
                date=_parse_date(row["日期"]),
                open=float(row["开盘"]),
                high=float(row["最高"]),
                low=float(row["最低"]),
                close=float(row["收盘"]),
                volume=float(row["成交量"]),
                amount=float(row["成交额"]),
                change_pct=float(row["涨跌幅"]),
                turnover_rate=float(turnover) if pd.notna(turnover) else None,
            )
        )

    logger.info("拉取个股日线完成: %d 条记录", len(results))
    return results


# ── A 股股票列表 ──────────────────────────────────────────────────────────


def fetch_stock_list() -> list[StockInfo]:
    """获取 A 股股票列表。

    Returns:
        StockInfo 列表。

    Raises:
        RuntimeError: API 调用失败或数据为空。
    """
    try:
        _sleep()
        logger.info("拉取 A 股股票列表")
        df: pd.DataFrame = ak.stock_zh_a_spot_em()
    except Exception as exc:
        logger.error("AKShare stock_zh_a_spot_em 调用失败: %s", exc)
        raise RuntimeError(f"拉取股票列表失败: {exc}") from exc

    if df is None or df.empty:
        raise RuntimeError("A 股股票列表数据为空")

    # stock_zh_a_spot_em 返回列包含: 代码, 名称
    results: list[StockInfo] = []
    for _, row in df.iterrows():
        code = str(row["代码"]).strip()
        name = str(row["名称"]).strip()
        # 根据代码判断市场: 6 开头 → SH，其余 → SZ
        market = "SH" if code.startswith("6") else "SZ"
        results.append(StockInfo(code=code, name=name, market=market))

    logger.info("拉取股票列表完成: %d 只股票", len(results))
    return results


# ── 辅助函数 ──────────────────────────────────────────────────────────────


def _fill_change_pct(data: list[StockDaily]) -> None:
    """为缺失涨跌幅的记录补算（基于前一日收盘价）。

    对 in-place 修改 data 中元素。因 StockDaily 是 frozen=True 的 dataclass，
    这里需要重建对象。此函数仅在 fetch_index_daily 中使用，此时 data 尚未被外部持有。
    """
    if not data:
        return

    # 按日期排序确保顺序正确
    data.sort(key=lambda d: d.date)

    for i in range(len(data)):
        if i == 0:
            continue
        prev_close = data[i - 1].close
        if prev_close != 0:
            pct = (data[i].close - prev_close) / prev_close * 100
            # frozen dataclass 不能修改，所以替换为新对象
            data[i] = StockDaily(
                code=data[i].code,
                date=data[i].date,
                open=data[i].open,
                high=data[i].high,
                low=data[i].low,
                close=data[i].close,
                volume=data[i].volume,
                amount=data[i].amount,
                change_pct=round(pct, 4),
                turnover_rate=data[i].turnover_rate,
            )
