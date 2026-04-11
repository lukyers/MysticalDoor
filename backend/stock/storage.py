"""SQLite 数据存储模块

为股票日线数据和同步状态提供持久化能力。
使用 pathlib 处理路径，所有数据库操作通过 context manager 管理连接。
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Generator, Optional

from stock.models import StockDaily, SyncStatus

logger = logging.getLogger(__name__)

# ── 建表语句 ──────────────────────────────────────────────────────────────

_CREATE_STOCK_DAILY = """
CREATE TABLE IF NOT EXISTS stock_daily (
    code       TEXT    NOT NULL,
    date       TEXT    NOT NULL,
    open       REAL,
    high       REAL,
    low        REAL,
    close      REAL,
    volume     REAL,
    amount     REAL,
    change_pct REAL,
    turnover_rate REAL,
    PRIMARY KEY (code, date)
);
"""

_CREATE_SYNC_STATUS = """
CREATE TABLE IF NOT EXISTS sync_status (
    code           TEXT PRIMARY KEY,
    last_sync_date TEXT,
    record_count   INTEGER
);
"""


class StockStorage:
    """股票数据 SQLite 存储"""

    def __init__(self, db_path: str = "data/mysticaldoor.db") -> None:
        self._db_path = Path(db_path)
        # 确保数据库目录存在
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

    # ── 连接管理 ──────────────────────────────────────────────────────

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        """提供带自动提交/回滚的数据库连接上下文管理器。"""
        conn = sqlite3.connect(str(self._db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ── 建表 ──────────────────────────────────────────────────────────

    def init_tables(self) -> None:
        """创建所有必要的数据库表。"""
        with self._connect() as conn:
            conn.execute(_CREATE_STOCK_DAILY)
            conn.execute(_CREATE_SYNC_STATUS)
        logger.info("数据库表初始化完成: %s", self._db_path)

    # ── 批量保存日线数据 ──────────────────────────────────────────────

    def save_daily_data(self, data: list[StockDaily]) -> int:
        """批量保存日线数据，跳过已存在的记录（INSERT OR IGNORE）。

        Args:
            data: StockDaily 列表。

        Returns:
            实际插入的记录数。
        """
        if not data:
            return 0

        rows = [
            (
                d.code,
                d.date.isoformat(),
                d.open,
                d.high,
                d.low,
                d.close,
                d.volume,
                d.amount,
                d.change_pct,
                d.turnover_rate,
            )
            for d in data
        ]

        sql = """
        INSERT OR IGNORE INTO stock_daily
            (code, date, open, high, low, close, volume, amount, change_pct, turnover_rate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        with self._connect() as conn:
            cursor = conn.executemany(sql, rows)
            inserted = cursor.rowcount  # type: ignore[assignment]

        logger.info("保存日线数据: 请求 %d 条, 新增 %d 条", len(data), inserted)
        return inserted

    # ── 查询日线数据 ──────────────────────────────────────────────────

    def get_daily_data(
        self,
        code: str,
        start: date,
        end: date,
    ) -> list[StockDaily]:
        """查询指定股票在日期范围内的日线数据。

        Args:
            code: 股票/指数代码。
            start: 起始日期。
            end: 截止日期。

        Returns:
            StockDaily 列表，按日期升序排列。
        """
        sql = """
        SELECT code, date, open, high, low, close, volume, amount,
               change_pct, turnover_rate
        FROM stock_daily
        WHERE code = ? AND date >= ? AND date <= ?
        ORDER BY date ASC
        """

        with self._connect() as conn:
            cursor = conn.execute(
                sql,
                (code, start.isoformat(), end.isoformat()),
            )
            rows = cursor.fetchall()

        return [_row_to_stock_daily(row) for row in rows]

    # ── 同步状态 ──────────────────────────────────────────────────────

    def get_sync_status(self, code: str) -> Optional[SyncStatus]:
        """获取指定股票的同步状态。

        Args:
            code: 股票/指数代码。

        Returns:
            SyncStatus 或 None（无记录时）。
        """
        sql = """
        SELECT code, last_sync_date, record_count
        FROM sync_status
        WHERE code = ?
        """

        with self._connect() as conn:
            row = conn.execute(sql, (code,)).fetchone()

        if row is None:
            return None

        return SyncStatus(
            code=row["code"],
            last_sync_date=date.fromisoformat(row["last_sync_date"]),
            record_count=row["record_count"],
        )

    def update_sync_status(self, code: str, last_date: date, *, count_increment: int = 0) -> None:
        """更新（或创建）同步状态。

        Args:
            code: 股票/指数代码。
            last_date: 最后同步到的日期。
            count_increment: 记录数增量（0 表示仅更新日期）。
        """
        existing = self.get_sync_status(code)

        with self._connect() as conn:
            if existing is None:
                # 新增
                # 需要先统计已有记录数
                cnt = count_increment
                if cnt == 0:
                    cnt_row = conn.execute(
                        "SELECT COUNT(*) AS c FROM stock_daily WHERE code = ?",
                        (code,),
                    ).fetchone()
                    cnt = cnt_row["c"] if cnt_row else 0

                conn.execute(
                    """
                    INSERT INTO sync_status (code, last_sync_date, record_count)
                    VALUES (?, ?, ?)
                    """,
                    (code, last_date.isoformat(), cnt),
                )
            else:
                new_count = existing.record_count + count_increment
                if count_increment == 0:
                    # 不增量时，以数据库实际数量为准
                    cnt_row = conn.execute(
                        "SELECT COUNT(*) AS c FROM stock_daily WHERE code = ?",
                        (code,),
                    ).fetchone()
                    new_count = cnt_row["c"] if cnt_row else existing.record_count

                conn.execute(
                    """
                    UPDATE sync_status
                    SET last_sync_date = ?, record_count = ?
                    WHERE code = ?
                    """,
                    (last_date.isoformat(), new_count, code),
                )

        logger.info("同步状态已更新: code=%s, last_date=%s", code, last_date)

    # ── 交易日列表 ────────────────────────────────────────────────────

    def get_trade_dates(
        self,
        code: str,
        start: date,
        end: date,
    ) -> list[date]:
        """获取指定股票在日期范围内的交易日列表。

        Args:
            code: 股票/指数代码。
            start: 起始日期。
            end: 截止日期。

        Returns:
            日期列表，升序。
        """
        sql = """
        SELECT DISTINCT date
        FROM stock_daily
        WHERE code = ? AND date >= ? AND date <= ?
        ORDER BY date ASC
        """

        with self._connect() as conn:
            rows = conn.execute(
                sql,
                (code, start.isoformat(), end.isoformat()),
            ).fetchall()

        return [date.fromisoformat(row["date"]) for row in rows]


# ── 内部工具 ──────────────────────────────────────────────────────────────


def _row_to_stock_daily(row: sqlite3.Row) -> StockDaily:
    """将数据库行转为 StockDaily dataclass。"""
    turnover = row["turnover_rate"]
    return StockDaily(
        code=row["code"],
        date=date.fromisoformat(row["date"]),
        open=row["open"],
        high=row["high"],
        low=row["low"],
        close=row["close"],
        volume=row["volume"],
        amount=row["amount"],
        change_pct=row["change_pct"],
        turnover_rate=turnover if turnover is not None else None,
    )
