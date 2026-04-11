"""
奇门遁甲数据模型模块。

定义排盘所需的所有数据结构，使用 Pydantic BaseModel 确保类型安全和数据校验。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# 四柱模型
# ---------------------------------------------------------------------------

class Pillar(BaseModel):
    """单柱（天干 + 地支）。"""

    stem: str = Field(..., description="天干", min_length=1, max_length=1)
    branch: str = Field(..., description="地支", min_length=1, max_length=1)

    def __str__(self) -> str:
        """返回 '天干+地支' 的字符串表示，如 '甲子'。"""
        return f"{self.stem}{self.branch}"


class SiZhu(BaseModel):
    """四柱（年柱、月柱、日柱、时柱）。"""

    year_pillar: Pillar = Field(..., description="年柱")
    month_pillar: Pillar = Field(..., description="月柱")
    day_pillar: Pillar = Field(..., description="日柱")
    hour_pillar: Pillar = Field(..., description="时柱")

    def to_dict(self) -> dict[str, str]:
        """将四柱转为字典，键为柱名，值为干支字符串。"""
        return {
            "year": str(self.year_pillar),
            "month": str(self.month_pillar),
            "day": str(self.day_pillar),
            "hour": str(self.hour_pillar),
        }


# ---------------------------------------------------------------------------
# 天干关系模型
# ---------------------------------------------------------------------------

class StemRelation(BaseModel):
    """天盘地盘天干组合关系。

    描述天盘天干与地盘天干之间的生克关系、十干克应等。
    """

    heaven_stem: str = Field(..., description="天盘天干")
    earth_stem: str = Field(..., description="地盘天干")
    palace: int = Field(..., description="所在宫位(1-9)", ge=1, le=9)
    relation_type: str = Field("", description="关系类型：生/克/比和/冲等")
    description: str = Field("", description="关系描述")


# ---------------------------------------------------------------------------
# 宫位模型
# ---------------------------------------------------------------------------

class PalaceInfo(BaseModel):
    """单个宫位的完整信息。

    包含该宫位上的天盘天干、地盘天干、八门、九星、八神及八卦名。
    """

    position: int = Field(..., description="宫位编号(1-9)", ge=1, le=9)
    heaven_stem: str = Field("", description="天盘天干")
    earth_stem: str = Field("", description="地盘天干")
    door: str = Field("", description="八门")
    star: str = Field("", description="九星")
    deity: str = Field("", description="八神")
    gua_name: str = Field("", description="八卦名")

    @field_validator("position")
    @classmethod
    def validate_position(cls, v: int) -> int:
        """验证宫位编号在1-9范围内。"""
        if v < 1 or v > 9:
            raise ValueError(f"宫位编号必须在1-9之间，当前值: {v}")
        return v


# ---------------------------------------------------------------------------
# 格局模型
# ---------------------------------------------------------------------------

class Pattern(BaseModel):
    """奇门格局。

    描述排盘中出现的特定格局（吉格或凶格），如吉格：丙奇得使、青龙返首等；
    凶格：大格、小格、刑格等。
    """

    name: str = Field(..., description="格局名称")
    pattern_type: str = Field(..., description="格局类型：吉/凶")
    palace: int = Field(..., description="所在宫位(1-9)", ge=1, le=9)
    description: str = Field("", description="格局描述")
    elements: dict[str, Any] = Field(
        default_factory=dict, description="组成要素，包含构成该格局的关键元素"
    )

    @field_validator("pattern_type")
    @classmethod
    def validate_pattern_type(cls, v: str) -> str:
        """验证格局类型只能是吉或凶。"""
        if v not in ("吉", "凶"):
            raise ValueError(f"格局类型必须为'吉'或'凶'，当前值: {v}")
        return v


# ---------------------------------------------------------------------------
# 奇门遁甲盘面模型
# ---------------------------------------------------------------------------

class QMDJPan(BaseModel):
    """奇门遁甲完整盘面。

    包含排盘时间、局数信息、值符值使、九宫详情以及检测到的格局。
    """

    pan_datetime: datetime = Field(..., description="排盘时间")
    ju_type: str = Field(..., description="局类型：阳遁/阴遁")
    ju_number: int = Field(..., description="局数(1-9)", ge=1, le=9)
    zhi_fu: str = Field(..., description="值符（本位星名）")
    zhi_shi: str = Field(..., description="值使（本位门名）")
    si_zhu: SiZhu | None = Field(None, description="四柱信息")
    jieqi: str = Field("", description="当前节气")
    yuan: str = Field("", description="当前元（上元/中元/下元）")
    xun_shou: str = Field("", description="旬首天干")
    palaces: dict[int, PalaceInfo] = Field(
        default_factory=dict, description="九宫信息，键为宫位编号(1-9)"
    )
    patterns: list[Pattern] = Field(
        default_factory=list, description="检测到的格局列表"
    )
    stem_relations: list[StemRelation] = Field(
        default_factory=list, description="天干关系列表"
    )

    @field_validator("ju_type")
    @classmethod
    def validate_ju_type(cls, v: str) -> str:
        """验证局类型只能是阳遁或阴遁。"""
        if v not in ("阳遁", "阴遁"):
            raise ValueError(f"局类型必须为'阳遁'或'阴遁'，当前值: {v}")
        return v

    @field_validator("ju_number")
    @classmethod
    def validate_ju_number(cls, v: int) -> int:
        """验证局数在1-9范围内。"""
        if v < 1 or v > 9:
            raise ValueError(f"局数必须在1-9之间，当前值: {v}")
        return v

    @field_validator("palaces")
    @classmethod
    def validate_palaces(cls, v: dict[int, PalaceInfo]) -> dict[int, PalaceInfo]:
        """验证宫位字典的键都在1-9范围内。"""
        for key in v:
            if key < 1 or key > 9:
                raise ValueError(f"宫位键必须在1-9之间，当前键: {key}")
        return v

    def get_palace(self, position: int) -> PalaceInfo | None:
        """获取指定宫位的信息。

        Args:
            position: 宫位编号(1-9)。

        Returns:
            宫位信息，如果不存在则返回None。
        """
        return self.palaces.get(position)

    def get_patterns_by_type(self, pattern_type: str) -> list[Pattern]:
        """按类型筛选格局。

        Args:
            pattern_type: 格局类型，"吉" 或 "凶"。

        Returns:
            符合条件的格局列表。
        """
        return [p for p in self.patterns if p.pattern_type == pattern_type]

    def get_auspicious_patterns(self) -> list[Pattern]:
        """获取所有吉格。"""
        return self.get_patterns_by_type("吉")

    def get_inauspicious_patterns(self) -> list[Pattern]:
        """获取所有凶格。"""
        return self.get_patterns_by_type("凶")

    class Config:
        """Pydantic 模型配置。"""

        json_schema_extra = {
            "example": {
                "pan_datetime": "2024-01-15T10:00:00",
                "ju_type": "阳遁",
                "ju_number": 2,
                "zhi_fu": "天芮",
                "zhi_shi": "死门",
                "jieqi": "小寒",
                "yuan": "上元",
                "xun_shou": "戊",
                "palaces": {
                    1: {
                        "position": 1,
                        "heaven_stem": "丙",
                        "earth_stem": "戊",
                        "door": "休",
                        "star": "天蓬",
                        "deity": "值符",
                        "gua_name": "坎",
                    }
                },
                "patterns": [],
            }
        }
