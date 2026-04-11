"""股票数据模型定义"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from pydantic import BaseModel


# ── Pydantic 模型（用于 API 序列化 / 校验） ──────────────────────────────


class StockDailyModel(BaseModel):
    """股票/指数日线行情 — Pydantic 版本"""

    code: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    change_pct: float
    turnover_rate: Optional[float] = None


class StockInfoModel(BaseModel):
    """股票基本信息"""

    code: str
    name: str
    market: str  # "SH" | "SZ"


class SyncStatusModel(BaseModel):
    """数据同步状态"""

    code: str
    last_sync_date: date
    record_count: int


# ── dataclass 模型（用于内部数据流转） ────────────────────────────────────


@dataclass(frozen=True)
class StockDaily:
    """股票/指数日线行情"""

    code: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    change_pct: float
    turnover_rate: Optional[float] = None

    def to_pydantic(self) -> StockDailyModel:
        """转换为 Pydantic 模型"""
        return StockDailyModel(
            code=self.code,
            date=self.date,
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
            amount=self.amount,
            change_pct=self.change_pct,
            turnover_rate=self.turnover_rate,
        )


@dataclass(frozen=True)
class StockInfo:
    """股票基本信息"""

    code: str
    name: str
    market: str  # "SH" | "SZ"

    def to_pydantic(self) -> StockInfoModel:
        """转换为 Pydantic 模型"""
        return StockInfoModel(code=self.code, name=self.name, market=self.market)


@dataclass
class SyncStatus:
    """数据同步状态"""

    code: str
    last_sync_date: date
    record_count: int

    def to_pydantic(self) -> SyncStatusModel:
        """转换为 Pydantic 模型"""
        return SyncStatusModel(
            code=self.code,
            last_sync_date=self.last_sync_date,
            record_count=self.record_count,
        )
