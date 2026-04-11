"""回测分析路由

提供回测执行、报告查询、统计信息等接口。

注意: analysis.backtest / analysis.correlator / analysis.reporter 模块
正在由其他 Agent 开发中。本路由通过 import 时 try/except 处理模块缺失的情况，
返回"模块开发中"的提示信息。
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException

from api.schemas import (
    APIResponse,
    BacktestRequest,
    BacktestResultResponse,
    PatternStatsResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# 数据库默认路径
_DB_PATH = "data/mysticaldoor.db"


def _check_analysis_modules() -> str | None:
    """检查分析模块是否可用。

    Returns
    -------
    str | None
        如果模块缺失返回缺失的模块名；全部可用返回 None。
    """
    try:
        import analysis.backtest  # noqa: F401
        import analysis.correlator  # noqa: F401
        import analysis.reporter  # noqa: F401

        return None
    except ImportError as e:
        return str(e)


def _get_storage() -> object:
    """获取 StockStorage 实例（延迟初始化）。"""
    from stock.storage import StockStorage

    storage = StockStorage(db_path=_DB_PATH)
    storage.init_tables()
    return storage


@router.post("/backtest", response_model=APIResponse)
def run_backtest(request: BacktestRequest) -> APIResponse:
    """执行回测。

    对指定股票在给定日期范围内执行奇门遁甲格局与股票走势的回测分析。

    流程:
    1. 检查分析模块是否就绪
    2. 确保股票日线数据已同步
    3. 运行回测引擎
    4. 运行关联分析
    5. 生成报告
    6. 返回结果

    由于回测可能耗时较长，当前版本采用同步执行。
    如需异步执行，后续可引入后台任务机制。
    """
    # 检查模块可用性
    missing = _check_analysis_modules()
    if missing is not None:
        return APIResponse(
            success=False,
            message=f"分析模块尚未就绪({missing})，请等待开发完成后重试",
            data=None,
        )

    try:
        from datetime import date as date_type

        start_date = datetime.strptime(request.start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(request.end_date, "%Y-%m-%d").date()
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"日期格式错误，请使用 YYYY-MM-DD: {e}",
        ) from e

    try:
        storage = _get_storage()

        # 确保数据已同步
        daily_data = storage.get_daily_data(request.code, start_date, end_date)
        if not daily_data:
            return APIResponse(
                success=False,
                message=f"股票 {request.code} 在 {request.start_date} ~ {request.end_date} 无数据，"
                "请先调用 /api/stock/sync 同步数据",
                data=None,
            )

        # 运行回测引擎
        from analysis.backtest import BacktestEngine

        engine = BacktestEngine()
        backtest_result = engine.run(
            code=request.code,
            start_date=start_date,
            end_date=end_date,
            daily_data=daily_data,
        )

        # 运行关联分析
        from analysis.correlator import Correlator

        correlator = Correlator()
        correlation_result = correlator.analyze(backtest_result)

        # 生成报告
        from analysis.reporter import Reporter

        reporter = Reporter()
        report = reporter.generate(backtest_result, correlation_result)

        result = BacktestResultResponse(
            code=request.code,
            start_date=request.start_date,
            end_date=request.end_date,
            total_days=len(daily_data),
            patterns_found=(
                backtest_result.get("patterns_found", 0)
                if isinstance(backtest_result, dict)
                else 0
            ),
            summary=(
                backtest_result
                if isinstance(backtest_result, dict)
                else {"raw": str(backtest_result)}
            ),
        )

        return APIResponse(
            success=True,
            message="回测完成",
            data={
                "backtest": result.model_dump(),
                "report": report if isinstance(report, dict) else str(report),
            },
        )
    except Exception as e:
        logger.error("回测执行失败: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"回测执行失败: {e}"
        ) from e


@router.get("/report", response_model=APIResponse)
def get_report(code: str) -> APIResponse:
    """获取最近一次回测报告。

    Parameters
    ----------
    code : str
        股票代码。
    """
    # 检查模块可用性
    missing = _check_analysis_modules()
    if missing is not None:
        return APIResponse(
            success=False,
            message=f"分析模块尚未就绪({missing})，请等待开发完成后重试",
            data=None,
        )

    try:
        from analysis.reporter import Reporter

        reporter = Reporter()
        report = reporter.get_latest(code)

        if report is None:
            return APIResponse(
                success=False,
                message=f"未找到股票 {code} 的回测报告，请先执行回测",
                data=None,
            )

        return APIResponse(
            success=True,
            message="获取报告成功",
            data=report if isinstance(report, dict) else {"raw": str(report)},
        )
    except Exception as e:
        logger.error("获取报告失败: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"获取报告失败: {e}"
        ) from e


@router.get("/stats", response_model=APIResponse)
def get_stats(code: str) -> APIResponse:
    """获取统计数据。

    对指定股票已同步的日线数据，逐日排盘统计格局出现情况。

    Parameters
    ----------
    code : str
        股票代码。
    """
    try:
        storage = _get_storage()

        # 获取同步状态以确定数据范围
        sync_status = storage.get_sync_status(code)
        if sync_status is None:
            return APIResponse(
                success=False,
                message=f"股票 {code} 尚未同步数据，请先调用 /api/stock/sync",
                data=None,
            )

        # 获取全部日线数据
        from datetime import date as date_type

        all_data = storage.get_daily_data(
            code,
            date_type(2000, 1, 1),  # 足够早的起始日期
            date_type.today(),
        )

        if not all_data:
            return APIResponse(
                success=False,
                message=f"股票 {code} 无可用数据",
                data=None,
            )

        # 逐日排盘统计格局
        from qmdj.engine import create_pan
        from qmdj.patterns import identify_patterns

        pattern_counts: dict[str, int] = {}
        auspicious_total = 0
        inauspicious_total = 0
        total_patterns = 0

        # 限制统计范围避免耗时过长，取最近 60 个交易日
        recent_data = all_data[-60:]
        for d in recent_data:
            try:
                pan = create_pan(d.date.year, d.date.month, d.date.day, 10)
                patterns = identify_patterns(pan)
                for pt in patterns:
                    pattern_counts[pt.name] = pattern_counts.get(pt.name, 0) + 1
                    total_patterns += 1
                    if pt.pattern_type == "吉":
                        auspicious_total += 1
                    else:
                        inauspicious_total += 1
            except Exception:
                # 单日排盘失败不影响整体统计
                continue

        stats = PatternStatsResponse(
            code=code,
            total_patterns=total_patterns,
            auspicious_count=auspicious_total,
            inauspicious_count=inauspicious_total,
            pattern_distribution=pattern_counts,
        )

        return APIResponse(
            success=True,
            message=f"统计完成(最近 {len(recent_data)} 个交易日)",
            data=stats.model_dump(),
        )
    except Exception as e:
        logger.error("获取统计数据失败: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"获取统计数据失败: {e}"
        ) from e
