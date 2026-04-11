"""API 请求/响应 Pydantic 模型定义

与内部 models 分离，专注于 HTTP 层的数据校验和序列化。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── 通用响应封装 ──────────────────────────────────────────────────────────


class APIResponse(BaseModel):
    """统一 JSON 响应格式。"""

    success: bool = Field(..., description="请求是否成功")
    message: str = Field("", description="提示信息")
    data: Any = Field(None, description="响应数据")


# ── 排盘请求/响应 ─────────────────────────────────────────────────────────


class PanRequest(BaseModel):
    """排盘请求参数。"""

    year: int = Field(..., description="公历年份", ge=1900, le=2100)
    month: int = Field(..., description="公历月份(1-12)", ge=1, le=12)
    day: int = Field(..., description="公历日期", ge=1, le=31)
    hour: Optional[int] = Field(None, description="时辰(0-23), 默认取当前小时", ge=0, le=23)


class PillarResponse(BaseModel):
    """单柱响应。"""

    stem: str = Field(..., description="天干")
    branch: str = Field(..., description="地支")


class SiZhuResponse(BaseModel):
    """四柱响应。"""

    year: PillarResponse
    month: PillarResponse
    day: PillarResponse
    hour: PillarResponse


class PalaceResponse(BaseModel):
    """单宫信息响应。"""

    position: int = Field(..., description="宫位编号(1-9)")
    heaven_stem: str = Field("", description="天盘天干")
    earth_stem: str = Field("", description="地盘天干")
    door: str = Field("", description="八门")
    star: str = Field("", description="九星")
    deity: str = Field("", description="八神")
    gua_name: str = Field("", description="八卦名")


class PatternResponse(BaseModel):
    """格局响应。"""

    name: str = Field(..., description="格局名称")
    pattern_type: str = Field(..., description="格局类型: 吉/凶")
    palace: int = Field(..., description="所在宫位(1-9)")
    description: str = Field("", description="格局描述")
    elements: dict[str, Any] = Field(
        default_factory=dict, description="组成要素"
    )


class PanResponse(BaseModel):
    """排盘完整响应。"""

    pan_datetime: datetime = Field(..., description="排盘时间")
    ju_type: str = Field(..., description="局类型: 阳遁/阴遁")
    ju_number: int = Field(..., description="局数(1-9)")
    zhi_fu: str = Field(..., description="值符")
    zhi_shi: str = Field(..., description="值使")
    si_zhu: Optional[SiZhuResponse] = Field(None, description="四柱信息")
    jieqi: str = Field("", description="当前节气")
    yuan: str = Field("", description="当前元")
    xun_shou: str = Field("", description="旬首天干")
    palaces: dict[str, PalaceResponse] = Field(
        default_factory=dict, description="九宫信息(JSON key 为字符串格式的宫位编号)"
    )
    patterns: list[PatternResponse] = Field(
        default_factory=list, description="检测到的格局列表"
    )


# ── 股票请求/响应 ─────────────────────────────────────────────────────────


class StockSyncRequest(BaseModel):
    """股票数据同步请求。"""

    code: str = Field(..., description="股票代码, 如 000001", min_length=1)


class StockDailyResponse(BaseModel):
    """股票日线数据响应。"""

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


class StockInfoResponse(BaseModel):
    """股票基本信息响应。"""

    code: str
    name: str
    market: str


class SyncStatusResponse(BaseModel):
    """数据同步状态响应。"""

    code: str
    last_sync_date: Optional[date] = None
    record_count: int = 0


# ── 回测分析请求/响应 ─────────────────────────────────────────────────────


class BacktestRequest(BaseModel):
    """回测请求参数。"""

    code: str = Field(..., description="股票代码", min_length=1)
    start_date: str = Field(..., description="起始日期, 格式 YYYY-MM-DD")
    end_date: str = Field(..., description="截止日期, 格式 YYYY-MM-DD")


class BacktestResultResponse(BaseModel):
    """回测结果摘要响应。"""

    code: str = Field(..., description="股票代码")
    start_date: str = Field(..., description="回测起始日期")
    end_date: str = Field(..., description="回测截止日期")
    total_days: int = Field(0, description="回测总交易日数")
    patterns_found: int = Field(0, description="发现的格局总数")
    summary: dict[str, Any] = Field(
        default_factory=dict, description="回测摘要数据"
    )


class PatternStatsResponse(BaseModel):
    """格局统计响应。"""

    code: str = Field(..., description="股票代码")
    total_patterns: int = Field(0, description="格局总数")
    auspicious_count: int = Field(0, description="吉格数量")
    inauspicious_count: int = Field(0, description="凶格数量")
    pattern_distribution: dict[str, int] = Field(
        default_factory=dict, description="各格局出现次数"
    )
