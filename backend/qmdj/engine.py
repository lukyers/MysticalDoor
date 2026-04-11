"""
奇门遁甲排盘总入口模块。

整合 calendar、ju、pan、doors、stars、deities 模块，
完成完整排盘流程并返回 ``QMDJPan`` 对象。
"""

from __future__ import annotations

from datetime import datetime

from qmdj import calendar, ju, pan, doors, stars, deities
from qmdj.constants import PALACE_GUA_NAME
from qmdj.models import PalaceInfo, Pillar, QMDJPan, SiZhu


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _build_palace_info(
    palace_num: int,
    earth: dict[int, str],
    heaven: dict[int, str],
    door_map: dict[int, str],
    star_map: dict[int, str],
    deity_map: dict[int, str],
) -> PalaceInfo:
    """根据排盘结果构建单个宫位的 PalaceInfo。

    Parameters
    ----------
    palace_num : int
        宫位编号（1~9，不含 5）。
    earth : dict[int, str]
        地盘。
    heaven : dict[int, str]
        天盘。
    door_map : dict[int, str]
        八门。
    star_map : dict[int, str]
        九星。
    deity_map : dict[int, str]
        八神。

    Returns
    -------
    PalaceInfo
        单宫完整数据。
    """
    return PalaceInfo(
        position=palace_num,
        earth_stem=earth.get(palace_num, ""),
        heaven_stem=heaven.get(palace_num, ""),
        door=door_map.get(palace_num, ""),
        star=star_map.get(palace_num, ""),
        deity=deity_map.get(palace_num, ""),
        gua_name=PALACE_GUA_NAME.get(palace_num, ""),
    )


# ---------------------------------------------------------------------------
# 排盘主函数
# ---------------------------------------------------------------------------

def create_pan(year: int, month: int, day: int, hour: int) -> QMDJPan:
    """完整奇门遁甲排盘。

    Parameters
    ----------
    year : int
        公历年份。
    month : int
        公历月份（1~12）。
    day : int
        公历日期。
    hour : int
        时辰（0~23 小时制，会自动转换为时辰）。

    Returns
    -------
    QMDJPan
        完整的奇门遁甲盘面数据。
    """
    # ---- 第 1 步：四柱 ----
    si_zhu_result = calendar.get_si_zhu(year, month, day, hour)
    year_gan, year_zhi = si_zhu_result["year"]
    month_gan, month_zhi = si_zhu_result["month"]
    day_gan, day_zhi = si_zhu_result["day"]
    hour_gan, hour_zhi = si_zhu_result["hour"]

    # ---- 第 2~4 步：节气、元、阴阳遁 ----
    jieqi = calendar.get_current_jieqi(year, month, day)
    yuan = calendar.get_yuan(year, month, day)
    is_yang = ju.get_dun_type(jieqi) == "阳遁"

    # ---- 第 5 步：局数 ----
    ju_number = ju.get_ju_number(jieqi, yuan)

    # ---- 第 6 步：地盘 ----
    earth = pan.earth_plate(ju_number, is_yang)

    # ---- 第 7 步：旬首 ----
    xun_shou_name, xun_shou_yi = pan.get_xun_shou(
        day_gan, day_zhi, hour_gan, hour_zhi,
    )

    # ---- 第 8 步：值符值使 ----
    zhi_fu_star, zhi_shi_door = pan.get_zhi_fu_zhi_shi(xun_shou_yi, earth)

    # ---- 第 9 步：天盘 ----
    heaven = pan.heaven_plate(hour_gan, xun_shou_yi, earth, is_yang)

    # ---- 值符/值使的落宫 ----
    zhi_fu_palace = pan.find_tiangian_palace(hour_gan, earth)
    zhi_shi_palace = zhi_fu_palace

    # ---- 第 10 步：八门 ----
    door_map = doors.arrange_doors(zhi_shi_door, zhi_shi_palace, is_yang)

    # ---- 第 11 步：九星 ----
    star_map = stars.arrange_stars(zhi_fu_star, zhi_fu_palace, is_yang)

    # ---- 第 12 步：八神 ----
    deity_map = deities.arrange_deities(zhi_fu_palace, is_yang)

    # ---- 第 13 步：组装 QMDJPan ----
    valid_palaces = [1, 2, 3, 4, 6, 7, 8, 9]

    palace_dict: dict[int, PalaceInfo] = {}
    for p in valid_palaces:
        palace_dict[p] = _build_palace_info(
            p, earth, heaven, door_map, star_map, deity_map,
        )

    # 构建四柱对象
    si_zhu_obj = SiZhu(
        year_pillar=Pillar(stem=year_gan, branch=year_zhi),
        month_pillar=Pillar(stem=month_gan, branch=month_zhi),
        day_pillar=Pillar(stem=day_gan, branch=day_zhi),
        hour_pillar=Pillar(stem=hour_gan, branch=hour_zhi),
    )

    qmdj_pan = QMDJPan(
        pan_datetime=datetime(year, month, day, hour),
        ju_type="阳遁" if is_yang else "阴遁",
        ju_number=ju_number,
        zhi_fu=zhi_fu_star,
        zhi_shi=zhi_shi_door,
        si_zhu=si_zhu_obj,
        jieqi=jieqi,
        yuan=yuan,
        xun_shou=xun_shou_yi,
        palaces=palace_dict,
    )

    return qmdj_pan
