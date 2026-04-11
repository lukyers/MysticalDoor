"""
奇门遁甲格局识别模块。

接收一个 QMDJPan 对象，识别所有吉格、凶格、特殊格局以及门宫关系。
"""

from __future__ import annotations

from qmdj.constants import (
    DOOR_ORIGINAL_PALACE,
    PALACE_GUA_NAME,
    PALACE_WUXING,
)
from qmdj.models import Pattern, QMDJPan


# ---------------------------------------------------------------------------
# 辅助常量
# ---------------------------------------------------------------------------

# 吉门集合（标准化后不带"门"字的格式）
AUSPICIOUS_DOORS: set[str] = {"开", "休", "生"}

# 八门对应的门名（标准化后不带"门"字的格式）
DOOR_NAMES: set[str] = {"休", "死", "伤", "杜", "开", "惊", "生", "景"}

# 对冲宫位映射
OPPOSITE_PALACE: dict[int, int] = {
    1: 9, 9: 1,
    2: 8, 8: 2,
    3: 7, 7: 3,
    4: 6, 6: 4,
}


def _norm_door(door: str) -> str:
    """标准化门名，去掉"门"字后缀，返回不带"门"的格式。

    Parameters
    ----------
    door : str
        门名，如 "休门" 或 "休"。

    Returns
    -------
    str
        不带"门"字的门名，如 "休"。
    """
    return door.replace("门", "") if door else ""

# 五行生克关系
def _ke(attacker: str, defender: str) -> bool:
    """判断 attacker 五行是否克 defender 五行。"""
    wuxing_ke = {
        "木": "土",
        "火": "金",
        "土": "水",
        "金": "木",
        "水": "火",
    }
    return wuxing_ke.get(attacker) == defender


# 门的天干对应（每门有一个对应天干，用于判断入墓）
DOOR_STEM: dict[str, str] = {
    "休": "壬",
    "死": "己",
    "伤": "甲",
    "杜": "乙",
    "开": "庚",
    "惊": "辛",
    "生": "戊",
    "景": "丙",
}

# 天干墓库（辰为水土墓，戌为火墓，丑为金墓，未为木墓）
# 用宫位来表示：墓库宫位 → 对应五行
STEM_MU_PALACE: dict[str, int] = {
    # 水/土墓在辰（震3宫附近的丑/辰...用简化映射）
    # 传统墓库：辰为水土墓, 戌为火墓, 丑为金墓, 未为木墓
    # 宫位映射（简化）: 丑→艮8, 辰→巽4附近, 未→坤2, 戌→乾6附近
    # 更准确的映射按地支在九宫中的位置
    "壬": 4,  # 水墓在辰，辰在巽4宫方向（简化）
    "癸": 4,
    "戊": 4,  # 土墓在辰
    "己": 4,
    "丙": 6,  # 火墓在戌，戌在乾6方向
    "丁": 6,
    "庚": 8,  # 金墓在丑，丑在艮8方向
    "辛": 8,
    "甲": 2,  # 木墓在未，未在坤2方向
    "乙": 2,
}


# ---------------------------------------------------------------------------
# 核心函数
# ---------------------------------------------------------------------------

def identify_patterns(pan: QMDJPan) -> list[Pattern]:
    """识别盘面中的所有格局。

    遍历九宫，检查吉格、凶格、特殊格局以及门宫关系。

    Parameters
    ----------
    pan : QMDJPan
        完整的奇门遁甲盘面。

    Returns
    -------
    list[Pattern]
        检测到的所有格局列表。
    """
    patterns: list[Pattern] = []

    # 有效宫位（排除中5宫）
    valid_palaces = [1, 2, 3, 4, 6, 7, 8, 9]

    # 收集各宫位信息用于特殊格局判断
    for pos in valid_palaces:
        palace = pan.get_palace(pos)
        if palace is None:
            continue

        h = palace.heaven_stem  # 天盘天干
        e = palace.earth_stem   # 地盘天干
        d = _norm_door(palace.door)  # 门（标准化为不带"门"字的格式）
        s = palace.star          # 星
        deity = palace.deity     # 神

        # ===== 吉格 =====
        patterns.extend(_check_auspicious(h, e, d, s, deity, pos))

        # ===== 凶格 =====
        patterns.extend(_check_inauspicious(h, e, pos))

        # ===== 门宫关系 =====
        patterns.extend(_check_door_palace(d, pos))

    # ===== 特殊格局（需要全局信息） =====
    patterns.extend(_check_special_patterns(pan))

    # ===== 时墓 =====
    patterns.extend(_check_shi_mu(pan))

    return patterns


# ---------------------------------------------------------------------------
# 吉格检测
# ---------------------------------------------------------------------------

def _check_auspicious(
    h: str, e: str, door: str, star: str, deity: str, pos: int
) -> list[Pattern]:
    """检测单个宫位的吉格。"""
    results: list[Pattern] = []

    # 青龙返首：天盘乙+地盘戊(或天盘戊+地盘乙) + 临吉门
    if ((h == "乙" and e == "戊") or (h == "戊" and e == "乙")) and door in AUSPICIOUS_DOORS:
        results.append(Pattern(
            name="青龙返首",
            pattern_type="吉",
            palace=pos,
            description=f"天盘{h}+地盘{e}临{door}门，百事皆吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door},
        ))

    # 飞鸟跌穴：天盘丙+地盘戊+生门所在宫
    if h == "丙" and e == "戊" and door == "生":
        results.append(Pattern(
            name="飞鸟跌穴",
            pattern_type="吉",
            palace=pos,
            description="天盘丙+地盘戊+生门，百事皆宜",
            elements={"heaven_stem": h, "earth_stem": e, "door": door},
        ))

    # 天遁：天盘丙+地盘戊+生门+天心星
    if h == "丙" and e == "戊" and door == "生" and star == "天心":
        results.append(Pattern(
            name="天遁",
            pattern_type="吉",
            palace=pos,
            description="天盘丙+地盘戊+生门+天心星，大吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "star": star},
        ))

    # 地遁：天盘乙+地盘己+开门
    if h == "乙" and e == "己" and door == "开":
        results.append(Pattern(
            name="地遁",
            pattern_type="吉",
            palace=pos,
            description="天盘乙+地盘己+开门，吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door},
        ))

    # 人遁：天盘丁+地盘乙+休门+太阴
    if h == "丁" and e == "乙" and door == "休" and deity == "太阴":
        results.append(Pattern(
            name="人遁",
            pattern_type="吉",
            palace=pos,
            description="天盘丁+地盘乙+休门+太阴，吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "deity": deity},
        ))

    # 神遁：天盘丙+地盘戊+生门+九天
    if h == "丙" and e == "戊" and door == "生" and deity == "九天":
        results.append(Pattern(
            name="神遁",
            pattern_type="吉",
            palace=pos,
            description="天盘丙+地盘戊+生门+九天，吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "deity": deity},
        ))

    # 龙遁：天盘乙+地盘辛+开门/休门+九天/九地
    if (h == "乙" and e == "辛"
            and door in ("开", "休")
            and deity in ("九天", "九地")):
        results.append(Pattern(
            name="龙遁",
            pattern_type="吉",
            palace=pos,
            description=f"天盘乙+地盘辛+{door}门+{deity}，吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "deity": deity},
        ))

    # 虎遁：天盘辛+地盘乙+开门/生门/休门+白虎/勾陈
    if (h == "辛" and e == "乙"
            and door in ("开", "生", "休")
            and deity in ("白虎", "勾陈")):
        results.append(Pattern(
            name="虎遁",
            pattern_type="吉",
            palace=pos,
            description=f"天盘辛+地盘乙+{door}门+{deity}，吉",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "deity": deity},
        ))

    # 风遁：天盘乙+地盘辛+休门/生门/开门 在巽4宫
    if h == "乙" and e == "辛" and door in ("休", "生", "开") and pos == 4:
        results.append(Pattern(
            name="风遁",
            pattern_type="吉",
            palace=pos,
            description="天盘乙+地盘辛+吉门在巽4宫，风遁吉格",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "palace": pos},
        ))

    # 云遁：天盘乙+地盘辛+开门 在坤2宫/乾6宫
    if h == "乙" and e == "辛" and door == "开" and pos in (2, 6):
        results.append(Pattern(
            name="云遁",
            pattern_type="吉",
            palace=pos,
            description=f"天盘乙+地盘辛+开门在{PALACE_GUA_NAME.get(pos, '')}宫，云遁吉格",
            elements={"heaven_stem": h, "earth_stem": e, "door": door, "palace": pos},
        ))

    # 三奇得使：乙/丙/丁 + 开门/休门/生门
    if h in ("乙", "丙", "丁") and door in AUSPICIOUS_DOORS:
        results.append(Pattern(
            name="三奇得使",
            pattern_type="吉",
            palace=pos,
            description=f"天盘{h}(三奇)+{door}门(吉门)，得使吉格",
            elements={"heaven_stem": h, "door": door},
        ))

    # 三奇升殿：乙在震3/巽4, 丙在离9, 丁在兑7
    if h == "乙" and pos in (3, 4):
        results.append(Pattern(
            name="三奇升殿",
            pattern_type="吉",
            palace=pos,
            description=f"日奇(乙)在{PALACE_GUA_NAME.get(pos, '')}宫，升殿吉格",
            elements={"heaven_stem": h, "palace": pos},
        ))
    elif h == "丙" and pos == 9:
        results.append(Pattern(
            name="三奇升殿",
            pattern_type="吉",
            palace=pos,
            description="月奇(丙)在离9宫，升殿吉格",
            elements={"heaven_stem": h, "palace": pos},
        ))
    elif h == "丁" and pos == 7:
        results.append(Pattern(
            name="三奇升殿",
            pattern_type="吉",
            palace=pos,
            description="星奇(丁)在兑7宫，升殿吉格",
            elements={"heaven_stem": h, "palace": pos},
        ))

    return results


# ---------------------------------------------------------------------------
# 凶格检测
# ---------------------------------------------------------------------------

def _check_inauspicious(h: str, e: str, pos: int) -> list[Pattern]:
    """检测单个宫位的凶格。"""
    results: list[Pattern] = []

    # 青龙逃走：天盘乙+地盘庚
    if h == "乙" and e == "庚":
        results.append(Pattern(
            name="青龙逃走",
            pattern_type="凶",
            palace=pos,
            description="天盘乙+地盘庚，奴仆走失，破财伤丁",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 白虎猖狂：天盘庚+地盘乙
    if h == "庚" and e == "乙":
        results.append(Pattern(
            name="白虎猖狂",
            pattern_type="凶",
            palace=pos,
            description="天盘庚+地盘乙，凶事临门",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 朱雀投江：天盘丁+地盘壬
    if h == "丁" and e == "壬":
        results.append(Pattern(
            name="朱雀投江",
            pattern_type="凶",
            palace=pos,
            description="天盘丁+地盘壬，文书口舌皆凶",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 腾蛇夭矫：天盘癸+地盘丁
    if h == "癸" and e == "丁":
        results.append(Pattern(
            name="腾蛇夭矫",
            pattern_type="凶",
            palace=pos,
            description="天盘癸+地盘丁，惊恐怪异之事",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 太白入荧（贼必来）：天盘庚+地盘丙
    if h == "庚" and e == "丙":
        results.append(Pattern(
            name="太白入荧",
            pattern_type="凶",
            palace=pos,
            description="天盘庚+地盘丙，贼必来，宜防备",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 荧入太白（贼必去）：天盘丙+地盘庚
    if h == "丙" and e == "庚":
        results.append(Pattern(
            name="荧入太白",
            pattern_type="凶",
            palace=pos,
            description="天盘丙+地盘庚，贼必去",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 飞宫格：天盘庚+地盘庚在不同宫
    # 这里先标记，在 _check_special_patterns 中做全局判断
    # 此处不单独添加

    # 大格：天盘庚+地盘壬
    if h == "庚" and e == "壬":
        results.append(Pattern(
            name="大格",
            pattern_type="凶",
            palace=pos,
            description="天盘庚+地盘壬，百事凶",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 小格：天盘庚+地盘癸
    if h == "庚" and e == "癸":
        results.append(Pattern(
            name="小格",
            pattern_type="凶",
            palace=pos,
            description="天盘庚+地盘癸，不宜举动",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    # 悖格：天盘丙+地盘丙
    if h == "丙" and e == "丙":
        results.append(Pattern(
            name="悖格",
            pattern_type="凶",
            palace=pos,
            description="天盘丙+地盘丙，行事悖乱",
            elements={"heaven_stem": h, "earth_stem": e},
        ))

    return results


# ---------------------------------------------------------------------------
# 特殊格局检测（需要全局信息）
# ---------------------------------------------------------------------------

def _check_special_patterns(pan: QMDJPan) -> list[Pattern]:
    """检测伏吟、反吟、飞宫格、伏宫格等需要全局信息的格局。"""
    results: list[Pattern] = []

    valid_palaces = [1, 2, 3, 4, 6, 7, 8, 9]

    # 收集天盘和地盘天干
    heaven_stems: dict[int, str] = {}
    earth_stems: dict[int, str] = {}
    for pos in valid_palaces:
        palace = pan.get_palace(pos)
        if palace is None:
            continue
        heaven_stems[pos] = palace.heaven_stem
        earth_stems[pos] = palace.earth_stem

    # 如果没有宫位数据，跳过特殊格局检测
    if not heaven_stems:
        return results

    # 伏吟：天盘与地盘所有天干完全相同（未转动）
    all_same = True
    for pos in valid_palaces:
        if heaven_stems.get(pos, "") != earth_stems.get(pos, ""):
            all_same = False
            break
    if all_same:
        results.append(Pattern(
            name="伏吟",
            pattern_type="凶",
            palace=5,  # 全局格局，用中宫表示
            description="天盘与地盘天干完全相同，百事不宜，宜守不宜攻",
            elements={"type": "全局格局"},
        ))

    # 反吟：天盘与地盘天干完全对冲
    # 对冲关系：1↔9, 2↔8, 3↔7, 4↔6
    all_opposite = True
    for pos in valid_palaces:
        opposite = OPPOSITE_PALACE.get(pos)
        if opposite is None:
            all_opposite = False
            break
        if heaven_stems.get(pos, "") != earth_stems.get(opposite, ""):
            all_opposite = False
            break
    if all_opposite:
        results.append(Pattern(
            name="反吟",
            pattern_type="凶",
            palace=5,  # 全局格局，用中宫表示
            description="天盘与地盘天干完全对冲，事反复无常",
            elements={"type": "全局格局"},
        ))

    # 飞宫格：天盘庚+地盘庚在不同宫
    geng_heaven_palaces = []
    geng_earth_palaces = []
    for pos in valid_palaces:
        if heaven_stems.get(pos) == "庚":
            geng_heaven_palaces.append(pos)
        if earth_stems.get(pos) == "庚":
            geng_earth_palaces.append(pos)

    for hp in geng_heaven_palaces:
        for ep in geng_earth_palaces:
            if hp != ep:
                results.append(Pattern(
                    name="飞宫格",
                    pattern_type="凶",
                    palace=hp,
                    description=f"天盘庚在{hp}宫+地盘庚在{ep}宫，飞宫格凶",
                    elements={"heaven_palace": hp, "earth_palace": ep},
                ))
                break  # 只报告一次
        else:
            continue
        break

    # 伏宫格：天盘庚+地盘庚在同一宫
    for pos in valid_palaces:
        if heaven_stems.get(pos) == "庚" and earth_stems.get(pos) == "庚":
            results.append(Pattern(
                name="伏宫格",
                pattern_type="凶",
                palace=pos,
                description=f"天盘庚+地盘庚同在{pos}宫，伏宫格凶",
                elements={"palace": pos},
            ))

    return results


# ---------------------------------------------------------------------------
# 时墓检测
# ---------------------------------------------------------------------------

def _check_shi_mu(pan: QMDJPan) -> list[Pattern]:
    """检测时墓（时干入墓）。

    简化处理：如果时柱天干落入其墓库宫位，则为时墓。
    此处需要时柱信息。
    """
    results: list[Pattern] = []

    # 尝试获取时柱天干
    hour_stem = ""
    if pan.si_zhu is not None:
        hour_stem = pan.si_zhu.hour_pillar.stem

    if not hour_stem:
        return results

    # 检查时干是否在其墓库宫位
    mu_palace = STEM_MU_PALACE.get(hour_stem)
    if mu_palace is None:
        return results

    palace = pan.get_palace(mu_palace)
    if palace is not None and palace.earth_stem == hour_stem:
        results.append(Pattern(
            name="时墓",
            pattern_type="凶",
            palace=mu_palace,
            description=f"时干{hour_stem}入墓于{PALACE_GUA_NAME.get(mu_palace, '')}宫",
            elements={"hour_stem": hour_stem, "mu_palace": mu_palace},
        ))

    return results


# ---------------------------------------------------------------------------
# 门宫关系检测
# ---------------------------------------------------------------------------

def _check_door_palace(door: str, pos: int) -> list[Pattern]:
    """检测门迫、门墓、门制等门宫关系。"""
    results: list[Pattern] = []

    if not door or door not in DOOR_NAMES:
        return results

    # 获取门五行和宫五行
    door_wuxing = _door_wuxing(door)
    palace_wuxing = PALACE_WUXING.get(pos, "")

    if not door_wuxing or not palace_wuxing:
        return results

    # 显示用的门名（标准化后加"门"字）
    door_display = door + "门"

    # 门迫：门克宫
    if _ke(door_wuxing, palace_wuxing):
        results.append(Pattern(
            name="门迫",
            pattern_type="凶",
            palace=pos,
            description=f"{door_display}({door_wuxing})克{PALACE_GUA_NAME.get(pos, '')}宫({palace_wuxing})，门迫凶",
            elements={"door": door, "door_wuxing": door_wuxing, "palace_wuxing": palace_wuxing},
        ))

    # 门制：宫克门
    if _ke(palace_wuxing, door_wuxing):
        results.append(Pattern(
            name="门制",
            pattern_type="凶",
            palace=pos,
            description=f"{PALACE_GUA_NAME.get(pos, '')}宫({palace_wuxing})克{door_display}({door_wuxing})，门制凶",
            elements={"door": door, "door_wuxing": door_wuxing, "palace_wuxing": palace_wuxing},
        ))

    # 门墓：门入墓
    door_stem = DOOR_STEM.get(door)
    if door_stem:
        mu_palace = STEM_MU_PALACE.get(door_stem)
        if mu_palace is not None and pos == mu_palace:
            results.append(Pattern(
                name="门墓",
                pattern_type="凶",
                palace=pos,
                description=f"{door_display}(对应{door_stem})入墓于{PALACE_GUA_NAME.get(pos, '')}宫",
                elements={"door": door, "door_stem": door_stem, "mu_palace": mu_palace},
            ))

    return results


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _door_wuxing(door: str) -> str:
    """获取门对应的五行。

    根据门的原始宫位来确定五行。输入为标准化后的门名（不带"门"字）。

    Parameters
    ----------
    door : str
        门名（如 "休"、"开"等，不带"门"字）。

    Returns
    -------
    str
        五行属性。
    """
    origin_palace = DOOR_ORIGINAL_PALACE.get(door, 0)
    return PALACE_WUXING.get(origin_palace, "")
