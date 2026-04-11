"""股票数据路由

提供股票日线查询、数据同步、股票列表、指数列表等接口。
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from fastapi import APIRouter, HTTPException

from api.schemas import (
    APIResponse,
    StockDailyResponse,
    StockSyncRequest,
    SyncStatusResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# 指数代码 → 名称映射
_INDICES: dict[str, str] = {
    "000001": "上证指数",
    "399001": "深证成指",
    "399006": "创业板指",
}

# 数据库默认路径
_DB_PATH = "data/mysticaldoor.db"


def _get_storage() -> object:
    """获取 StockStorage 实例（延迟初始化）。"""
    from stock.storage import StockStorage

    storage = StockStorage(db_path=_DB_PATH)
    storage.init_tables()
    return storage


@router.get("/daily", response_model=APIResponse)
def get_stock_daily(
    code: str,
    start: str = "",
    end: str = "",
) -> APIResponse:
    """获取股票日线数据。

    从本地数据库查询已同步的股票/指数日线数据。

    Parameters
    ----------
    code : str
        股票/指数代码，如 "000001"。
    start : str
        起始日期，格式 YYYY-MM-DD，默认为 30 天前。
    end : str
        截止日期，格式 YYYY-MM-DD，默认为今天。
    """
    try:
        storage = _get_storage()

        # 默认日期范围: 近 30 天
        end_date = (
            datetime.strptime(end, "%Y-%m-%d").date() if end else date.today()
        )
        start_date = (
            datetime.strptime(start, "%Y-%m-%d").date()
            if start
            else end_date - timedelta(days=30)
        )

        data = storage.get_daily_data(code, start_date, end_date)

        daily_list: list[dict] = []
        for d in data:
            daily_list.append(
                StockDailyResponse(
                    code=d.code,
                    date=d.date,
                    open=d.open,
                    high=d.high,
                    low=d.low,
                    close=d.close,
                    volume=d.volume,
                    amount=d.amount,
                    change_pct=d.change_pct,
                    turnover_rate=d.turnover_rate,
                ).model_dump()
            )

        return APIResponse(
            success=True,
            message=f"查询到 {len(daily_list)} 条日线数据",
            data={
                "code": code,
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "count": len(daily_list),
                "records": daily_list,
            },
        )
    except Exception as e:
        logger.error("查询日线数据失败: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"查询日线数据失败: {e}"
        ) from e


@router.post("/sync", response_model=APIResponse)
def sync_stock_data(request: StockSyncRequest) -> APIResponse:
    """触发数据同步。

    从 AKShare 拉取股票日线数据并存储到本地数据库。
    若代码为指数代码(000001/399001/399006)，拉取指数日线；否则拉取个股日线。
    """
    try:
        from stock.fetcher import fetch_index_daily, fetch_stock_daily

        storage = _get_storage()
        code = request.code
        today = date.today()
        # 默认同步近一年数据
        start_dt = (today - timedelta(days=365)).strftime("%Y%m%d")
        end_dt = today.strftime("%Y%m%d")

        # 判断是指数还是个股
        if code in _INDICES:
            data = fetch_index_daily(code, start_dt, end_dt)
        else:
            data = fetch_stock_daily(code, start_dt, end_dt)

        inserted = storage.save_daily_data(data)

        # 更新同步状态
        last_date = data[-1].date if data else today
        storage.update_sync_status(code, last_date, count_increment=inserted)

        return APIResponse(
            success=True,
            message=f"同步完成: 共 {len(data)} 条, 新增 {inserted} 条",
            data={
                "code": code,
                "total_fetched": len(data),
                "new_inserted": inserted,
                "last_date": last_date.isoformat(),
            },
        )
    except ValueError as e:
        logger.warning("同步参数错误: %s", e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        logger.error("数据拉取失败: %s", e)
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        logger.error("同步失败: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"同步失败: {e}") from e


@router.get("/list", response_model=APIResponse)
def list_stocks() -> APIResponse:
    """获取已同步的股票列表。

    从本地数据库读取所有存在日线数据的股票/指数及其同步状态。
    """
    try:
        storage = _get_storage()

        results: list[dict] = []
        with storage._connect() as conn:
            rows = conn.execute(
                "SELECT code, last_sync_date, record_count FROM sync_status "
                "ORDER BY code ASC"
            ).fetchall()

        for row in rows:
            code = row["code"]
            sync_resp = SyncStatusResponse(
                code=code,
                last_sync_date=date.fromisoformat(row["last_sync_date"])
                if row["last_sync_date"]
                else None,
                record_count=row["record_count"],
            )
            name = _INDICES.get(code, code)
            results.append(
                {
                    "code": code,
                    "name": name,
                    "sync_status": sync_resp.model_dump(),
                }
            )

        return APIResponse(
            success=True,
            message=f"共 {len(results)} 只已同步股票/指数",
            data={"total": len(results), "stocks": results},
        )
    except Exception as e:
        logger.error("获取股票列表失败: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"获取股票列表失败: {e}"
        ) from e


@router.get("/indices", response_model=APIResponse)
def get_available_indices() -> APIResponse:
    """获取可用的指数列表。

    返回系统支持的指数代码及名称。
    """
    indices = [
        {"code": code, "name": name} for code, name in _INDICES.items()
    ]
    return APIResponse(
        success=True,
        message=f"共 {len(indices)} 个可用指数",
        data={"total": len(indices), "indices": indices},
    )
