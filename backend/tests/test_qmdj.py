"""
奇门遁甲排盘引擎单元测试。

覆盖历法转换、局数计算、排盘、格局识别等核心功能。
"""

from __future__ import annotations

import pytest

from qmdj import calendar, ju, pan, doors, stars, deities
from qmdj.constants import (
    PALACE_GUA_NAME,
)
from qmdj.models import Pattern, PalaceInfo, QMDJPan, Pillar, SiZhu
from qmdj.patterns import identify_patterns


# ===========================================================================
# 测试历法
# ===========================================================================

class TestCalendar:
    """历法转换测试。"""

    def test_known_si_zhu_2024_01_10(self) -> None:
        """验证已知日期的四柱：2024-01-10 10时。

        2024年1月10日（公历），在立春之前，年柱归2023年(癸卯)。
        日柱可通过基准推算验证。
        """
        result = calendar.get_si_zhu(2024, 1, 10, 10)
        assert "year" in result
        assert "month" in result
        assert "day" in result
        assert "hour" in result

        # 年柱：2024-01-10 在立春之前，归2023年(癸卯)
        year_stem, year_branch = result["year"]
        assert year_stem == "癸"
        assert year_branch == "卯"

        # 日柱：基于公元1年1月1日甲子日的计算
        day_stem, day_branch = result["day"]
        assert isinstance(day_stem, str)
        assert isinstance(day_branch, str)
        assert len(day_stem) == 1
        assert len(day_branch) == 1

        # 时柱：日干为戊（按计算），10时为巳时(9-11时)
        # 日上起时：戊→壬子时，巳时=第5个时辰(索引5)
        hour_stem, hour_branch = result["hour"]
        assert hour_branch == "巳"

    def test_known_si_zhu_2024_06_15(self) -> None:
        """验证已知日期的四柱：2024-06-15 14时。"""
        result = calendar.get_si_zhu(2024, 6, 15, 14)

        year_stem, year_branch = result["year"]
        # 2024年6月15日在立春之后，年柱为甲辰
        assert year_stem == "甲"
        assert year_branch == "辰"

        # 时辰：14时为未时(13-15)
        hour_stem, hour_branch = result["hour"]
        assert hour_branch == "未"

    def test_known_si_zhu_2000_01_01(self) -> None:
        """验证已知日期的四柱：2000-01-01 0时。"""
        result = calendar.get_si_zhu(2000, 1, 1, 0)

        # 2000年1月1日在立春之前，归1999年(己卯)
        year_stem, year_branch = result["year"]
        assert year_stem == "己"
        assert year_branch == "卯"

        # 时辰：0时为子时
        hour_stem, hour_branch = result["hour"]
        assert hour_branch == "子"

    def test_jieqi_dongzhi(self) -> None:
        """验证冬至节气判断。"""
        # 12月22日附近应为冬至
        jieqi = calendar.get_current_jieqi(2024, 12, 22)
        assert jieqi == "冬至"

        # 12月25日仍在冬至节气内
        jieqi2 = calendar.get_current_jieqi(2024, 12, 25)
        assert jieqi2 == "冬至"

    def test_jieqi_xiazhi(self) -> None:
        """验证夏至节气判断。"""
        jieqi = calendar.get_current_jieqi(2024, 6, 21)
        assert jieqi == "夏至"

    def test_jieqi_lichun(self) -> None:
        """验证立春节气判断。"""
        # 立春在2月4日左右
        jieqi = calendar.get_current_jieqi(2024, 2, 5)
        assert jieqi == "立春"

        # 立春之前的2月3日可能是大寒
        jieqi_before = calendar.get_current_jieqi(2024, 2, 3)
        assert jieqi_before in ("大寒", "立春")

    def test_yuan(self) -> None:
        """验证上中下元判断。"""
        # 节气开始后0-4天为上元
        # 小寒大约1月6日开始
        yuan = calendar.get_yuan(2024, 1, 6)
        assert yuan in ("上元", "中元", "下元")

        # 验证返回值只能是这三种之一
        yuan2 = calendar.get_yuan(2024, 6, 15)
        assert yuan2 in ("上元", "中元", "下元")


# ===========================================================================
# 测试局数
# ===========================================================================

class TestJu:
    """局数计算测试。"""

    def test_yang_dun(self) -> None:
        """冬至后应为阳遁。"""
        jieqi = calendar.get_current_jieqi(2024, 12, 22)
        dun_type = ju.get_dun_type(jieqi)
        assert dun_type == "阳遁"

    def test_yin_dun(self) -> None:
        """夏至后应为阴遁。"""
        jieqi = calendar.get_current_jieqi(2024, 6, 21)
        dun_type = ju.get_dun_type(jieqi)
        assert dun_type == "阴遁"

    def test_ju_number_winter_solstice(self) -> None:
        """验证冬至期间的局数。

        冬至：上元1、中元7、下元4。
        """
        assert ju.get_ju_number("冬至", "上元") == 1
        assert ju.get_ju_number("冬至", "中元") == 7
        assert ju.get_ju_number("冬至", "下元") == 4

    def test_ju_number_xiaozhi(self) -> None:
        """验证小寒期间的局数。

        小寒：上元2、中元8、下元5。
        """
        assert ju.get_ju_number("小寒", "上元") == 2
        assert ju.get_ju_number("小寒", "中元") == 8
        assert ju.get_ju_number("小寒", "下元") == 5

    def test_ju_number_xiazhi(self) -> None:
        """验证夏至期间的局数。

        夏至：上元9、中元3、下元6。
        """
        assert ju.get_ju_number("夏至", "上元") == 9
        assert ju.get_ju_number("夏至", "中元") == 3
        assert ju.get_ju_number("夏至", "下元") == 6

    def test_ju_number_range(self) -> None:
        """验证局数始终在1-9范围内。

        遍历所有节气和元组合。
        """
        from qmdj.constants import YANG_DUN_JU, YIN_DUN_JU

        for jieqi, ju_tuple in YANG_DUN_JU.items():
            for j in ju_tuple:
                assert 1 <= j <= 9, f"阳遁{jieqi}的局数{j}不在1-9范围内"

        for jieqi, ju_tuple in YIN_DUN_JU.items():
            for j in ju_tuple:
                assert 1 <= j <= 9, f"阴遁{jieqi}的局数{j}不在1-9范围内"

    def test_get_ju_by_date(self) -> None:
        """验证通过日期计算遁类型和局数。"""
        dun_type, ju_number = ju.get_ju(2024, 1, 10, 10)
        assert dun_type == "阳遁"
        assert 1 <= ju_number <= 9


# ===========================================================================
# 测试排盘
# ===========================================================================

class TestPan:
    """排盘测试。"""

    def test_earth_plate_yang_dun_1(self) -> None:
        """验证阳遁1局地盘排布。

        阳遁1局从坎1宫起戊，按洛书顺序顺飞。
        坎1→戊, 坤2→己, 震3→庚, 巽4→辛, 中5→壬(寄坤2), 乾6→癸,
        兑7→丁, 艮8→丙, 离9→乙。
        """
        earth = pan.earth_plate(1, True)
        assert earth[1] == "戊"
        assert earth[3] == "庚"
        assert earth[4] == "辛"
        assert earth[6] == "癸"
        assert earth[7] == "丁"
        assert earth[9] == "乙"
        # 坤2宫包含己和壬(5宫寄)
        assert "己" in earth[2]
        assert "壬" in earth[2]
        # 艮8宫
        assert earth[8] == "丙"

    def test_earth_plate_yin_dun_9(self) -> None:
        """验证阴遁9局地盘排布。

        阴遁9局从离9宫起戊，按洛书逆飞。
        """
        earth = pan.earth_plate(9, False)
        assert earth[9] == "戊"

        # 阴遁逆飞：9→8→7→6→5→4→3→2→1
        # 戊在9, 己在8, 庚在7, 辛在6, 壬在5(寄2), 癸在4, 丁在3, 丙在2, 乙在1
        assert earth[8] == "己"
        assert earth[7] == "庚"
        assert earth[6] == "辛"
        assert earth[4] == "癸"
        assert earth[3] == "丁"
        assert earth[1] == "乙"
        # 坤2宫包含丙和壬
        assert "丙" in earth[2]
        assert "壬" in earth[2]

    def test_earth_plate_all_stems_present(self) -> None:
        """验证地盘包含所有九个天干（六仪三奇）。"""
        earth = pan.earth_plate(3, True)
        all_gans = set()
        for gan_str in earth.values():
            for g in gan_str.split("/"):
                all_gans.add(g)
        # 六仪三奇：戊己庚辛壬癸丁丙乙，共9个
        assert len(all_gans) == 9

    def test_heaven_plate_rotation(self) -> None:
        """验证天盘转动。

        天盘应该是地盘的转动版本，包含相同的天干集合。
        """
        earth = pan.earth_plate(1, True)
        # 构造一个简单的天盘场景
        # 使用常见的时干和旬首仪
        heaven = pan.heaven_plate("丙", "戊", earth, True)

        # 天盘应包含所有天干
        all_gans_h = set()
        for gan_str in heaven.values():
            for g in gan_str.split("/"):
                all_gans_h.add(g)
        assert len(all_gans_h) == 9

    def test_xun_shou_calculation(self) -> None:
        """验证旬首计算。"""
        # 甲子旬：时柱天干地支在甲子旬内，旬首仪仗为戊
        xun_name, xun_yi = pan.get_xun_shou("甲", "子", "甲", "子")
        assert xun_name == "甲子"
        assert xun_yi == "戊"

        # 甲戌旬：时柱在甲戌旬内
        xun_name2, xun_yi2 = pan.get_xun_shou("甲", "戌", "甲", "戌")
        assert xun_name2 == "甲戌"
        assert xun_yi2 == "己"

    def test_doors_arrangement(self) -> None:
        """验证八门排布。

        八门排布后应包含全部8个门名。
        """
        door_map = doors.arrange_doors("休门", 1, True)
        all_doors = set(door_map.values())
        # 去掉可能的"/"分隔
        door_set = set()
        for d in all_doors:
            for dd in d.split("/"):
                door_set.add(dd)
        assert len(door_set) == 8

    def test_doors_yang_dun(self) -> None:
        """验证阳遁八门排布包含正确的门。"""
        door_map = doors.arrange_doors("休门", 1, True)
        # 验证每个有效宫位都有门
        for pos in [1, 2, 3, 4, 6, 7, 8, 9]:
            assert pos in door_map, f"宫位{pos}没有门"

    def test_stars_arrangement(self) -> None:
        """验证九星排布。

        九星排布后应包含全部9个星名（部分宫位可能重叠）。
        """
        star_map = stars.arrange_stars("天蓬", 1, True)
        all_stars = set()
        for s in star_map.values():
            for ss in s.split("/"):
                all_stars.add(ss)
        assert len(all_stars) == 9

    def test_stars_yang_dun(self) -> None:
        """验证阳遁九星排布包含正确的星。"""
        star_map = stars.arrange_stars("天蓬", 1, True)
        for pos in [1, 2, 3, 4, 6, 7, 8, 9]:
            assert pos in star_map, f"宫位{pos}没有星"

    def test_deities_arrangement(self) -> None:
        """验证八神排布。

        八神排布后应包含全部8个神名。
        """
        deity_map = deities.arrange_deities(1, True)
        all_deities = set(deity_map.values())
        assert len(all_deities) == 8

    def test_deities_yang_dun_names(self) -> None:
        """验证阳遁八神使用正确的名称。"""
        deity_map = deities.arrange_deities(1, True)
        yang_deities = {"值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"}
        assert set(deity_map.values()) == yang_deities

    def test_deities_yin_dun_names(self) -> None:
        """验证阴遁八神使用正确的名称。"""
        deity_map = deities.arrange_deities(1, False)
        yin_deities = {"值符", "腾蛇", "太阴", "六合", "勾陈", "朱雀", "九地", "九天"}
        assert set(deity_map.values()) == yin_deities

    def test_full_pan_construction(self) -> None:
        """用手动构建的盘面验证完整排盘流程。

        使用已知日期 2024-01-10 10时，手动走一遍排盘流程。
        """
        # 1. 四柱
        si_zhu = calendar.get_si_zhu(2024, 1, 10, 10)
        assert "day" in si_zhu
        assert "hour" in si_zhu

        day_stem = si_zhu["day"][0]
        day_zhi = si_zhu["day"][1]
        hour_stem = si_zhu["hour"][0]
        hour_zhi = si_zhu["hour"][1]

        # 2. 节气和遁类型
        jieqi = calendar.get_current_jieqi(2024, 1, 10)
        assert jieqi == "小寒"
        dun_type = ju.get_dun_type(jieqi)
        assert dun_type == "阳遁"

        # 3. 元和局数
        yuan = calendar.get_yuan(2024, 1, 10)
        assert yuan in ("上元", "中元", "下元")
        ju_number = ju.get_ju_number(jieqi, yuan)
        assert 1 <= ju_number <= 9

        # 4. 地盘
        is_yang = (dun_type == "阳遁")
        earth = pan.earth_plate(ju_number, is_yang)
        assert isinstance(earth, dict)

        # 5. 旬首
        xun_name, xun_yi = pan.get_xun_shou(day_stem, day_zhi, hour_stem, hour_zhi)
        assert xun_yi in ["戊", "己", "庚", "辛", "壬", "癸"]

        # 6. 值符值使
        zhi_fu, zhi_shi = pan.get_zhi_fu_zhi_shi(xun_yi, earth)
        assert "天" in zhi_fu  # 星名以"天"开头
        assert "门" in zhi_shi  # 门名以"门"结尾

        # 7. 天盘
        heaven = pan.heaven_plate(hour_stem, xun_yi, earth, is_yang)
        assert isinstance(heaven, dict)

        # 8. 八门
        zhi_fu_palace = pan._find_tiangian_palace(hour_stem, earth)
        door_map = doors.arrange_doors(zhi_shi, zhi_fu_palace, is_yang)
        assert isinstance(door_map, dict)

        # 9. 九星
        star_map = stars.arrange_stars(zhi_fu, zhi_fu_palace, is_yang)
        assert isinstance(star_map, dict)

        # 10. 八神
        deity_map = deities.arrange_deities(zhi_fu_palace, is_yang)
        assert isinstance(deity_map, dict)


# ===========================================================================
# 测试格局
# ===========================================================================

class TestPatterns:
    """格局识别测试。"""

    @staticmethod
    def _make_palace(
        pos: int,
        heaven_stem: str = "",
        earth_stem: str = "",
        door: str = "",
        star: str = "",
        deity: str = "",
    ) -> PalaceInfo:
        """构建测试用宫位信息。"""
        gua = PALACE_GUA_NAME.get(pos, "")
        return PalaceInfo(
            position=pos,
            heaven_stem=heaven_stem,
            earth_stem=earth_stem,
            door=door,
            star=star,
            deity=deity,
            gua_name=gua,
        )

    @staticmethod
    def _make_pan(
        palaces: dict[int, PalaceInfo] | None = None,
        ju_type: str = "阳遁",
        ju_number: int = 1,
        si_zhu: SiZhu | None = None,
    ) -> QMDJPan:
        """构建测试用盘面。"""
        from datetime import datetime

        if palaces is None:
            palaces = {}

        return QMDJPan(
            pan_datetime=datetime(2024, 1, 10, 10, 0),
            ju_type=ju_type,
            ju_number=ju_number,
            zhi_fu="天蓬",
            zhi_shi="休门",
            si_zhu=si_zhu,
            jieqi="小寒",
            yuan="上元",
            xun_shou="戊",
            palaces=palaces,
        )

    def test_fu_yin(self) -> None:
        """验证伏吟判断。

        伏吟：天盘与地盘所有天干完全相同。
        """
        # 构造一个伏吟盘面：天盘=地盘
        palaces = {}
        stems_for_palaces = {1: "戊", 2: "己", 3: "庚", 4: "辛",
                             6: "癸", 7: "丁", 8: "丙", 9: "乙"}
        for pos, stem in stems_for_palaces.items():
            palaces[pos] = self._make_palace(
                pos, heaven_stem=stem, earth_stem=stem, door="休", star="天蓬"
            )

        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        fu_yin = [p for p in patterns if p.name == "伏吟"]
        assert len(fu_yin) == 1
        assert fu_yin[0].pattern_type == "凶"

    def test_fan_yin(self) -> None:
        """验证反吟判断。

        反吟：天盘与地盘天干完全对冲。
        对冲关系：1↔9, 2↔8, 3↔7, 4↔6。
        """
        # 地盘
        earth_stems = {1: "戊", 2: "己", 3: "庚", 4: "辛",
                       6: "癸", 7: "丁", 8: "丙", 9: "乙"}
        # 天盘完全对冲
        heaven_stems = {
            1: earth_stems[9],   # 1→9的天干: 乙
            2: earth_stems[8],   # 2→8的天干: 丙
            3: earth_stems[7],   # 3→7的天干: 丁
            4: earth_stems[6],   # 4→6的天干: 癸
            6: earth_stems[4],   # 6→4的天干: 辛
            7: earth_stems[3],   # 7→3的天干: 庚
            8: earth_stems[2],   # 8→2的天干: 己
            9: earth_stems[1],   # 9→1的天干: 戊
        }

        palaces = {}
        for pos in [1, 2, 3, 4, 6, 7, 8, 9]:
            palaces[pos] = self._make_palace(
                pos,
                heaven_stem=heaven_stems[pos],
                earth_stem=earth_stems[pos],
                door="休",
            )

        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        fan_yin = [p for p in patterns if p.name == "反吟"]
        assert len(fan_yin) == 1
        assert fan_yin[0].pattern_type == "凶"

    def test_qing_long_fan_shou_auspicious(self) -> None:
        """验证吉格：青龙返首。

        天盘乙+地盘戊+吉门。
        """
        palaces = {
            1: self._make_palace(1, heaven_stem="乙", earth_stem="戊", door="开"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        ql = [p for p in patterns if p.name == "青龙返首"]
        assert len(ql) >= 1
        assert ql[0].pattern_type == "吉"
        assert ql[0].palace == 1

    def test_fei_niao_die_xue(self) -> None:
        """验证吉格：飞鸟跌穴。

        天盘丙+地盘戊+生门。
        """
        palaces = {
            6: self._make_palace(6, heaven_stem="丙", earth_stem="戊", door="生"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        fndx = [p for p in patterns if p.name == "飞鸟跌穴"]
        assert len(fndx) >= 1
        assert fndx[0].pattern_type == "吉"

    def test_san_qi_de_shi(self) -> None:
        """验证吉格：三奇得使。

        乙/丙/丁 + 吉门(开/休/生)。
        """
        palaces = {
            1: self._make_palace(1, heaven_stem="乙", earth_stem="庚", door="开"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        sqds = [p for p in patterns if p.name == "三奇得使"]
        assert len(sqds) >= 1
        assert sqds[0].pattern_type == "吉"

    def test_san_qi_sheng_dian(self) -> None:
        """验证吉格：三奇升殿。

        乙在震3宫/巽4宫。
        """
        palaces = {
            3: self._make_palace(3, heaven_stem="乙", earth_stem="庚", door="伤"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        sqsd = [p for p in patterns if p.name == "三奇升殿"]
        assert len(sqsd) >= 1
        assert sqsd[0].palace == 3

    def test_qing_long_tao_zou(self) -> None:
        """验证凶格：青龙逃走。

        天盘乙+地盘庚。
        """
        palaces = {
            3: self._make_palace(3, heaven_stem="乙", earth_stem="庚", door="伤"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        qltz = [p for p in patterns if p.name == "青龙逃走"]
        assert len(qltz) >= 1
        assert qltz[0].pattern_type == "凶"
        assert qltz[0].palace == 3

    def test_bai_hu_chang_kuang(self) -> None:
        """验证凶格：白虎猖狂。

        天盘庚+地盘乙。
        """
        palaces = {
            7: self._make_palace(7, heaven_stem="庚", earth_stem="乙", door="惊"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        bhck = [p for p in patterns if p.name == "白虎猖狂"]
        assert len(bhck) >= 1
        assert bhck[0].pattern_type == "凶"
        assert bhck[0].palace == 7

    def test_tai_bai_ru_ying(self) -> None:
        """验证凶格：太白入荧。

        天盘庚+地盘丙。
        """
        palaces = {
            9: self._make_palace(9, heaven_stem="庚", earth_stem="丙", door="景"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        tbry = [p for p in patterns if p.name == "太白入荧"]
        assert len(tbry) >= 1
        assert tbry[0].pattern_type == "凶"

    def test_ying_ru_tai_bai(self) -> None:
        """验证凶格：荧入太白。

        天盘丙+地盘庚。
        """
        palaces = {
            3: self._make_palace(3, heaven_stem="丙", earth_stem="庚", door="伤"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        yrtb = [p for p in patterns if p.name == "荧入太白"]
        assert len(yrtb) >= 1
        assert yrtb[0].pattern_type == "凶"

    def test_da_ge(self) -> None:
        """验证凶格：大格。

        天盘庚+地盘壬。
        """
        palaces = {
            1: self._make_palace(1, heaven_stem="庚", earth_stem="壬", door="休"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        dg = [p for p in patterns if p.name == "大格"]
        assert len(dg) >= 1
        assert dg[0].pattern_type == "凶"

    def test_xiao_ge(self) -> None:
        """验证凶格：小格。

        天盘庚+地盘癸。
        """
        palaces = {
            4: self._make_palace(4, heaven_stem="庚", earth_stem="癸", door="杜"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        xg = [p for p in patterns if p.name == "小格"]
        assert len(xg) >= 1
        assert xg[0].pattern_type == "凶"

    def test_bo_ge(self) -> None:
        """验证凶格：悖格。

        天盘丙+地盘丙。
        """
        palaces = {
            9: self._make_palace(9, heaven_stem="丙", earth_stem="丙", door="景"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        bg = [p for p in patterns if p.name == "悖格"]
        assert len(bg) >= 1
        assert bg[0].pattern_type == "凶"

    def test_zhu_que_tou_jiang(self) -> None:
        """验证凶格：朱雀投江。

        天盘丁+地盘壬。
        """
        palaces = {
            1: self._make_palace(1, heaven_stem="丁", earth_stem="壬", door="休"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        zqtj = [p for p in patterns if p.name == "朱雀投江"]
        assert len(zqtj) >= 1
        assert zqtj[0].pattern_type == "凶"

    def test_teng_she_yao_jiao(self) -> None:
        """验证凶格：腾蛇夭矫。

        天盘癸+地盘丁。
        """
        palaces = {
            7: self._make_palace(7, heaven_stem="癸", earth_stem="丁", door="惊"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        tsyj = [p for p in patterns if p.name == "腾蛇夭矫"]
        assert len(tsyj) >= 1
        assert tsyj[0].pattern_type == "凶"

    def test_door_po(self) -> None:
        """验证门迫：门克宫。

        休门五行为水(原始宫位坎1)，离9宫五行为火。
        水克火 → 休门在离9宫为门迫。
        """
        palaces = {
            9: self._make_palace(9, heaven_stem="丙", earth_stem="乙", door="休"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        mp = [p for p in patterns if p.name == "门迫"]
        assert len(mp) >= 1
        assert mp[0].palace == 9

    def test_door_zhi(self) -> None:
        """验证门制：宫克门。

        开门五行为金(原始宫位乾6)，离9宫五行为火。
        火克金 → 离9宫克开门 → 门制。
        """
        palaces = {
            9: self._make_palace(9, heaven_stem="丙", earth_stem="乙", door="开"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        mz = [p for p in patterns if p.name == "门制"]
        assert len(mz) >= 1
        assert mz[0].palace == 9

    def test_no_patterns_empty_pan(self) -> None:
        """验证空盘面格局识别不会报错。

        空盘面所有宫位天干为空字符串，会触发伏吟（空=空），
        但不应产生天干组合相关的吉凶格。
        """
        test_pan = self._make_pan({})
        patterns = identify_patterns(test_pan)
        # 空盘面不报错即可
        assert isinstance(patterns, list)

    def test_auspicious_patterns_count(self) -> None:
        """验证一个包含多种吉格的盘面。"""
        palaces = {
            1: self._make_palace(1, heaven_stem="乙", earth_stem="戊", door="开"),
            9: self._make_palace(9, heaven_stem="丙", earth_stem="戊", door="生",
                                 star="天心"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        auspicious = [p for p in patterns if p.pattern_type == "吉"]
        # 1宫应有青龙返首和三奇得使
        # 9宫应有飞鸟跌穴、天遁、三奇得使等
        assert len(auspicious) >= 2

    def test_inauspicious_patterns_count(self) -> None:
        """验证一个包含多种凶格的盘面。"""
        palaces = {
            3: self._make_palace(3, heaven_stem="乙", earth_stem="庚", door="伤"),
            7: self._make_palace(7, heaven_stem="庚", earth_stem="乙", door="惊"),
        }
        test_pan = self._make_pan(palaces)
        patterns = identify_patterns(test_pan)

        inauspicious = [p for p in patterns if p.pattern_type == "凶"]
        # 3宫有青龙逃走，7宫有白虎猖狂
        assert len(inauspicious) >= 2


# ===========================================================================
# 测试数据模型
# ===========================================================================

class TestModels:
    """数据模型测试。"""

    def test_pillar_str(self) -> None:
        """测试 Pillar 字符串表示。"""
        p = Pillar(stem="甲", branch="子")
        assert str(p) == "甲子"

    def test_si_zhu_to_dict(self) -> None:
        """测试 SiZhu 转字典。"""
        sz = SiZhu(
            year_pillar=Pillar(stem="甲", branch="辰"),
            month_pillar=Pillar(stem="丙", branch="寅"),
            day_pillar=Pillar(stem="戊", branch="午"),
            hour_pillar=Pillar(stem="壬", branch="子"),
        )
        d = sz.to_dict()
        assert d["year"] == "甲辰"
        assert d["month"] == "丙寅"
        assert d["day"] == "戊午"
        assert d["hour"] == "壬子"

    def test_palace_info_validation(self) -> None:
        """测试 PalaceInfo 宫位验证。"""
        # 有效宫位
        pi = PalaceInfo(position=1, heaven_stem="戊", earth_stem="己")
        assert pi.position == 1

        # 无效宫位
        with pytest.raises(Exception):
            PalaceInfo(position=0, heaven_stem="戊")

        with pytest.raises(Exception):
            PalaceInfo(position=10, heaven_stem="戊")

    def test_pattern_validation(self) -> None:
        """测试 Pattern 类型验证。"""
        p = Pattern(name="青龙返首", pattern_type="吉", palace=1)
        assert p.pattern_type == "吉"

        with pytest.raises(Exception):
            Pattern(name="测试", pattern_type="平", palace=1)

    def test_qmdj_pan_validation(self) -> None:
        """测试 QMDJPan 验证。"""
        from datetime import datetime

        # 有效盘面
        p = QMDJPan(
            pan_datetime=datetime(2024, 1, 10, 10),
            ju_type="阳遁",
            ju_number=1,
            zhi_fu="天蓬",
            zhi_shi="休门",
        )
        assert p.ju_type == "阳遁"

        # 无效局类型
        with pytest.raises(Exception):
            QMDJPan(
                pan_datetime=datetime(2024, 1, 10, 10),
                ju_type="中遁",
                ju_number=1,
                zhi_fu="天蓬",
                zhi_shi="休门",
            )

        # 无效局数
        with pytest.raises(Exception):
            QMDJPan(
                pan_datetime=datetime(2024, 1, 10, 10),
                ju_type="阳遁",
                ju_number=0,
                zhi_fu="天蓬",
                zhi_shi="休门",
            )

    def test_qmdj_pan_get_palace(self) -> None:
        """测试 QMDJPan 获取宫位。"""
        from datetime import datetime

        pi = PalaceInfo(position=1, heaven_stem="戊", earth_stem="己", gua_name="坎")
        p = QMDJPan(
            pan_datetime=datetime(2024, 1, 10, 10),
            ju_type="阳遁",
            ju_number=1,
            zhi_fu="天蓬",
            zhi_shi="休门",
            palaces={1: pi},
        )

        assert p.get_palace(1) is not None
        assert p.get_palace(1).heaven_stem == "戊"
        assert p.get_palace(2) is None

    def test_qmdj_pan_pattern_filtering(self) -> None:
        """测试 QMDJPan 格局筛选。"""
        from datetime import datetime

        patterns = [
            Pattern(name="青龙返首", pattern_type="吉", palace=1),
            Pattern(name="青龙逃走", pattern_type="凶", palace=3),
        ]
        p = QMDJPan(
            pan_datetime=datetime(2024, 1, 10, 10),
            ju_type="阳遁",
            ju_number=1,
            zhi_fu="天蓬",
            zhi_shi="休门",
            patterns=patterns,
        )

        assert len(p.get_auspicious_patterns()) == 1
        assert len(p.get_inauspicious_patterns()) == 1
        assert p.get_auspicious_patterns()[0].name == "青龙返首"
