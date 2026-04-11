"""奇门排盘路由

提供排盘、当前时间排盘、格局列表等接口。
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException

from api.schemas import (
    APIResponse,
    PanRequest,
    PanResponse,
    PatternResponse,
    PalaceResponse,
    PillarResponse,
    SiZhuResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ── 格局定义（吉格 + 凶格） ──────────────────────────────────────────────

_AUSPICIOUS_PATTERNS: list[dict[str, str]] = [
    {"name": "青龙返首", "description": "天盘乙+地盘戊(或天盘戊+地盘乙)临吉门，百事皆吉"},
    {"name": "飞鸟跌穴", "description": "天盘丙+地盘戊+生门，百事皆宜"},
    {"name": "天遁", "description": "天盘丙+地盘戊+生门+天心星，大吉"},
    {"name": "地遁", "description": "天盘乙+地盘己+开门，吉"},
    {"name": "人遁", "description": "天盘丁+地盘乙+休门+太阴，吉"},
    {"name": "神遁", "description": "天盘丙+地盘戊+生门+九天，吉"},
    {"name": "龙遁", "description": "天盘乙+地盘辛+开门/休门+九天/九地，吉"},
    {"name": "虎遁", "description": "天盘辛+地盘乙+开门/生门/休门+白虎/勾陈，吉"},
    {"name": "风遁", "description": "天盘乙+地盘辛+吉门在巽4宫，风遁吉格"},
    {"name": "云遁", "description": "天盘乙+地盘辛+开门在坤2宫/乾6宫，云遁吉格"},
    {"name": "三奇得使", "description": "乙/丙/丁(三奇)+开门/休门/生门(吉门)，得使吉格"},
    {"name": "三奇升殿", "description": "乙在震3/巽4, 丙在离9, 丁在兑7，升殿吉格"},
]

_INAUSPICIOUS_PATTERNS: list[dict[str, str]] = [
    {"name": "青龙逃走", "description": "天盘乙+地盘庚，奴仆走失，破财伤丁"},
    {"name": "白虎猖狂", "description": "天盘庚+地盘乙，凶事临门"},
    {"name": "朱雀投江", "description": "天盘丁+地盘壬，文书口舌皆凶"},
    {"name": "腾蛇夭矫", "description": "天盘癸+地盘丁，惊恐怪异之事"},
    {"name": "太白入荧", "description": "天盘庚+地盘丙，贼必来，宜防备"},
    {"name": "荧入太白", "description": "天盘丙+地盘庚，贼必去"},
    {"name": "大格", "description": "天盘庚+地盘壬，百事凶"},
    {"name": "小格", "description": "天盘庚+地盘癸，不宜举动"},
    {"name": "悖格", "description": "天盘丙+地盘丙，行事悖乱"},
    {"name": "伏吟", "description": "天盘与地盘天干完全相同，百事不宜"},
    {"name": "反吟", "description": "天盘与地盘天干完全对冲，事反复无常"},
    {"name": "飞宫格", "description": "天盘庚+地盘庚在不同宫，飞宫格凶"},
    {"name": "伏宫格", "description": "天盘庚+地盘庚在同一宫，伏宫格凶"},
    {"name": "门迫", "description": "门克宫，门迫凶"},
    {"name": "门制", "description": "宫克门，门制凶"},
    {"name": "门墓", "description": "门入墓，门墓凶"},
    {"name": "时墓", "description": "时干入墓，凶"},
]


def _pan_to_response(pan: object, patterns: list[object]) -> PanResponse:
    """将 QMDJPan 内部对象转换为 PanResponse。

    Parameters
    ----------
    pan : QMDJPan
        内部排盘结果对象。
    patterns : list[Pattern]
        检测到的格局列表。

    Returns
    -------
    PanResponse
        API 响应模型。
    """
    # 四柱转换
    si_zhu_resp: SiZhuResponse | None = None
    if pan.si_zhu is not None:
        si_zhu_resp = SiZhuResponse(
            year=PillarResponse(
                stem=pan.si_zhu.year_pillar.stem,
                branch=pan.si_zhu.year_pillar.branch,
            ),
            month=PillarResponse(
                stem=pan.si_zhu.month_pillar.stem,
                branch=pan.si_zhu.month_pillar.branch,
            ),
            day=PillarResponse(
                stem=pan.si_zhu.day_pillar.stem,
                branch=pan.si_zhu.day_pillar.branch,
            ),
            hour=PillarResponse(
                stem=pan.si_zhu.hour_pillar.stem,
                branch=pan.si_zhu.hour_pillar.branch,
            ),
        )

    # 宫位转换: 键转为字符串以兼容 JSON
    palaces_resp: dict[str, PalaceResponse] = {}
    for pos, p in pan.palaces.items():
        palaces_resp[str(pos)] = PalaceResponse(
            position=p.position,
            heaven_stem=p.heaven_stem,
            earth_stem=p.earth_stem,
            door=p.door,
            star=p.star,
            deity=p.deity,
            gua_name=p.gua_name,
        )

    # 格局转换
    patterns_resp: list[PatternResponse] = []
    for pt in patterns:
        patterns_resp.append(
            PatternResponse(
                name=pt.name,
                pattern_type=pt.pattern_type,
                palace=pt.palace,
                description=pt.description,
                elements=pt.elements,
            )
        )

    return PanResponse(
        pan_datetime=pan.pan_datetime,
        ju_type=pan.ju_type,
        ju_number=pan.ju_number,
        zhi_fu=pan.zhi_fu,
        zhi_shi=pan.zhi_shi,
        si_zhu=si_zhu_resp,
        jieqi=pan.jieqi,
        yuan=pan.yuan,
        xun_shou=pan.xun_shou,
        palaces=palaces_resp,
        patterns=patterns_resp,
    )


@router.post("/pan", response_model=APIResponse)
def create_pan_view(request: PanRequest) -> APIResponse:
    """根据日期时间排盘。

    接收年月日时参数，生成完整的奇门遁甲盘面，包括九宫信息与格局分析。
    """
    try:
        from qmdj.engine import create_pan
        from qmdj.patterns import identify_patterns

        hour = request.hour if request.hour is not None else datetime.now().hour
        pan = create_pan(request.year, request.month, request.day, hour)
        patterns = identify_patterns(pan)
        pan_response = _pan_to_response(pan, patterns)

        return APIResponse(
            success=True,
            message="排盘成功",
            data=pan_response.model_dump(),
        )
    except ValueError as e:
        logger.warning("排盘参数错误: %s", e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error("排盘失败: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"排盘失败: {e}") from e


@router.get("/now", response_model=APIResponse)
def get_current_pan() -> APIResponse:
    """当前时间排盘。

    以服务器当前时间自动排盘，返回完整的盘面数据与格局分析。
    """
    try:
        from qmdj.engine import create_pan
        from qmdj.patterns import identify_patterns

        now = datetime.now()
        pan = create_pan(now.year, now.month, now.day, now.hour)
        patterns = identify_patterns(pan)
        pan_response = _pan_to_response(pan, patterns)

        return APIResponse(
            success=True,
            message="当前时间排盘成功",
            data=pan_response.model_dump(),
        )
    except Exception as e:
        logger.error("当前时间排盘失败: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"排盘失败: {e}") from e


@router.get("/patterns", response_model=APIResponse)
def list_patterns() -> APIResponse:
    """列出所有支持的格局。

    返回系统可识别的全部吉格和凶格列表及其描述。
    """
    all_patterns = [
        {
            "name": p["name"],
            "pattern_type": "吉",
            "description": p["description"],
        }
        for p in _AUSPICIOUS_PATTERNS
    ] + [
        {
            "name": p["name"],
            "pattern_type": "凶",
            "description": p["description"],
        }
        for p in _INAUSPICIOUS_PATTERNS
    ]

    return APIResponse(
        success=True,
        message=f"共 {len(all_patterns)} 种格局",
        data={
            "total": len(all_patterns),
            "auspicious_count": len(_AUSPICIOUS_PATTERNS),
            "inauspicious_count": len(_INAUSPICIOUS_PATTERNS),
            "patterns": all_patterns,
        },
    )
