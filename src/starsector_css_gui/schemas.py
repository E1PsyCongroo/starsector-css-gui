import json
from typing import Any, Sequence, Callable, Optional, Union
from enum import Enum, auto, unique
from dataclasses import dataclass


@unique
class FieldKind(Enum):
    VAL = auto()
    MULTI_VAL = auto()

    TEXT = auto()
    LONGTEXT = auto()

    OPTION = auto()

    CHOICE = auto()
    MULTI_CHOICE = auto()


@dataclass(frozen=True)
class FieldSpec:
    label: str
    kind: FieldKind
    hint: Optional[str] = None
    options: Optional[Sequence[tuple[str, Optional["FieldSpec"]]]] = None
    choices: Optional[Sequence[Union[str, tuple[str, str]]]] = None
    allow_custom: Optional[bool] = None
    multi: Optional[Sequence["FieldSpec"]] = None
    default: Optional[str] = None
    legal: Callable[[Any], bool] = lambda _value: True
    parse: Callable[[Any], Any] = lambda value: value


def judge_optional_val(cond: Callable[[str], bool]):
    def legal(value: str):
        value = value.strip()
        try:
            return cond(value)
        except Exception:
            return False

    return legal


def parse_optional_val(to: Callable[[str], Any]):
    def parse(val: str):
        val = val.strip()
        return None if val == "" else to(val)

    return parse


def judge_json(s: str) -> bool:
    try:
        json.loads(s)
        return True
    except json.JSONDecodeError:
        return False


def bool_field(
    label: str,
    hint: Optional[str] = None,
    default: Optional[bool] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.CHOICE,
        default=str(default).lower(),
        choices=["true", "false"],
        hint=hint,
        parse=lambda value: value == "true",
    )


def int_field(
    label: str,
    allow_empty: bool,
    hint: Optional[str] = None,
    default: Optional[int] = None,
    minimum: Optional[int] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.VAL,
        default=None if default is None else str(default),
        hint=hint,
        legal=judge_optional_val(
            lambda value: (allow_empty and value == "")
            or (
                value != ""
                and int(value) == int(value)
                and (minimum is None or int(value) >= minimum)
            )
        ),
        parse=parse_optional_val(int),
    )


def float_field(
    label: str,
    allow_empty: bool,
    hint: Optional[str] = None,
    default: Optional[float] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.VAL,
        default=None if default is None else str(default),
        hint=hint,
        legal=judge_optional_val(
            lambda value: (allow_empty and value == "")
            or (value != "" and float(value) == float(value))
        ),
        parse=parse_optional_val(float),
    )


def text_field(
    label: str,
    hint: Optional[str] = None,
    default: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.TEXT,
        default=default,
        hint=hint,
        parse=parse_optional_val(lambda val: val or None),
    )


def longtext_field(
    label: str,
    hint: Optional[str] = None,
    default: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.LONGTEXT,
        default=default,
        hint=hint,
        parse=parse_optional_val(lambda val: val or None),
    )


def choice_field(
    label: str,
    hint: Optional[str] = None,
    choices: Optional[Sequence[Union[str, tuple[str, str]]]] = None,
    default: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.CHOICE,
        default=default,
        hint=hint,
        choices=choices,
        parse=parse_optional_val(lambda val: val or None),
    )


def multichoice_field(
    label: str,
    allow_custom: bool,
    hint: Optional[str] = None,
    choices: Optional[Sequence[Union[str, tuple[str, str]]]] = None,
    default: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.MULTI_CHOICE,
        default=default,
        hint=hint,
        choices=choices,
        allow_custom=allow_custom,
        parse=lambda values: values or None,
    )


def rgba_field(
    label: str,
    hint: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.MULTI_VAL,
        hint=hint,
        multi=[
            FieldSpec(
                label=name,
                kind=FieldKind.VAL,
                legal=judge_optional_val(
                    lambda value: value == "" or 0 <= int(value) <= 255
                ),
                parse=parse_optional_val(int),
            )
            for name in ("R", "G", "B", "A")
        ],
        legal=lambda vals: all(v == "" for v in vals) or all(v != "" for v in vals),
        parse=lambda vals: None if all(value is None for value in vals) else vals,
    )


def json_field(
    label: str,
    hint: Optional[str] = None,
):
    return FieldSpec(
        label=label,
        kind=FieldKind.LONGTEXT,
        hint=hint,
        default="{\n\n}",
        legal=judge_json,
        parse=lambda value: (
            None if (parsed := json.loads(value)) in ({}, []) else parsed
        ),
    )


SYSTEM_TAG_OPTIONS: list[tuple[str, str]] = [
    ("system_cut_off_from_hyper", "标记星系分离于超空间，例如 Alpha Site"),
    ("system_abyssal", "标记星系属于深渊"),
    ("system_can_spawn_threat", "标记星系允许生成威胁单位"),
    ("theme_hidden", "标记星系为隐藏，大多数任务不会以带有该标签的星系为目标"),
    ("theme_core", "标记星系属于核心世界，需要此标签以避免探索任务指向该星系"),
    (
        "theme_core_unpopulated",
        "标记星系为无人居住的核心世界星系，例如 Penelope's Star",
    ),
    ("theme_core_populated", "标记星系为已有人口的核心世界星系，例如 Corvus"),
    (
        "theme_interesting",
        "标记玩家感兴趣的星系，因为这些星系可能存在遗迹、废弃物、特殊之处等等",
    ),
    (
        "theme_interesting_minor",
        "标记玩家感兴趣的星系，因为这些星系可能存在遗迹、废弃物、特殊之处等等",
    ),
    ("theme_misc", "标记星系属于其他类型"),
    ("theme_misc_skip", ""),
    ("theme_ruins", "标记星系为废墟"),
    ("theme_ruins_main", ""),
    ("theme_ruins_secondary", ""),
    ("theme_special", '标记不应再次选择该星系执行特殊任务，例如"红色星球"任务。'),
    ("theme_derelict", "标记星系属于人之领势力"),
    ("theme_derelict_mothership", "标记星系存在人之领废弃母舰"),
    ("theme_derelict_cryosleeper", "标记星系存在人之领低温休眠舱"),
    ("theme_derelict_survey_ship", "标记星系存在人之领勘探舰"),
    ("theme_derelict_probes", "标记星系存在人之领探测器"),
    ("has_coronal_tap", "标记该星系存在星冕分流器"),
    ("theme_unsafe", "标记该星系具有威胁单位"),
    ("theme_remnant", "标记该星系属于余晖势力"),
    ("theme_remnant_main", "标记该星系为余辉主要势力"),
    ("theme_remnant_secondary", "标记该星系为余辉次要势力"),
    ("theme_remnant_no_fleets", "标记该星系余辉势力已被肃清"),
    ("theme_remnant_destroyed", "标记该星系余辉势力已被摧毁，生成低级超空间警告信标"),
    ("theme_remnant_suppressed", "标记该星系余辉势力已被压制，生成中级超空间警告信标"),
    ("theme_remnant_resurgent", "标记该星系余辉势力正在复苏，生成高级超空间警告信标"),
]

SYSTEM_FIELD_SPECS = {
    "isEnabled": bool_field(
        label="启用星系",
        hint="启用该星系的生成",
        default=True,
    ),
    "numberOfSystems": int_field(
        label="生成数量",
        hint="配置生成多少个该星系实例; 如果省略此项，则默认为 1",
        allow_empty=True,
        minimum=1,
    ),
    "hasSystemwideNebula": bool_field(
        label="星系星云",
        hint="根据星系年龄添加星云云团",
        default=False,
    ),
    "addCoronalHypershunt": bool_field(
        label="添加星冕分流器",
        hint="在星系中心添加未激活的星冕分流器",
        default=False,
    ),
    "addDomainCryosleeper": bool_field(
        label="添加低温休眠舱",
        hint="在星系外缘添加未启动的人之领低温休眠舱",
        default=False,
    ),
    "memoryKeys": json_field(
        label="Memory Keys",
        hint="仅供高级用户使用。填写 JSON 对象，值目前仅支持 Boolean 和 String",
    ),
    "setLocation": FieldSpec(
        label="星系位置",
        kind=FieldKind.OPTION,
        hint="支持随机星座；距核心世界第 n 近的星座；坐标模式",
        options=[
            ("随机星座", None),
            (
                "第 n 近星座",
                int_field(label="星座序号 n", allow_empty=False, default=1, minimum=1),
            ),
            (
                "指定坐标",
                FieldSpec(
                    label="坐标",
                    kind=FieldKind.MULTI_VAL,
                    hint="填写 X,Y 坐标",
                    default=None,
                    multi=[
                        int_field(label="X", allow_empty=False, default=0),
                        int_field(label="Y", allow_empty=False, default=0),
                    ],
                    parse=lambda vals: [parse_optional_val(int)(val) for val in vals],
                ),
            ),
        ],
        default="随机星座",
        parse=lambda val: 0 if val[0] == "随机星座" else val[1],
    ),
    "systemAge": choice_field(
        label="星系年龄",
        hint="如果省略此项或填写无效，则自动决定年龄",
        choices=[("", ""), ("old", "古老"), ("average", "平均"), ("young", "年轻")],
        default="",
    ),
    "systemBackground": text_field(
        label="星系背景",
        hint="星系背景可在 starsector-core/graphics/backgrounds 文件夹中找到，例如 background6.jpg; 如果省略此项，则会使用默认星系背景",
    ),
    "systemMusic": text_field(
        label="星系音乐",
        hint="音乐列表可在 starsector-core/data/config/sounds.json 中找到，例如 music_campaign; 如果省略此项，则使用默认音乐",
    ),
    "systemLightColor": rgba_field(
        label="光照颜色 RGBA",
        hint="影响星系内所有实体的颜色; 如果省略此项，则默认使用程序生成的设置",
    ),
    "systemTags": multichoice_field(
        label="星系标签",
        hint="从允许的星系标签中选择，可多选; 留空时默认只应用 theme_misc",
        choices=SYSTEM_TAG_OPTIONS,
        allow_custom=True,
    ),
    "teleportUponGeneration": bool_field(
        label="生成后传送玩家",
        hint="星系生成后将玩家传送到这里; 如果有多个自定义星系启用了此选项，玩家会被传送到最后一个生成的星系",
        default=False,
    ),
}

SUPPORTED_SYSTEM_FIELDS: list[str] = [
    "isEnabled",
    "numberOfSystems",
    "hasSystemwideNebula",
    "addCoronalHypershunt",
    "addDomainCryosleeper",
    "setLocation",
    "systemAge",
    "systemBackground",
    "systemMusic",
    "systemLightColor",
    "systemTags",
    "teleportUponGeneration",
]

ENTITY_TYPES: list[tuple[str, str]] = [
    ("empty_location", "空位置"),
    ("star", "恒星"),
    ("planet", "行星"),
    ("jump_point", "跳跃点"),
    ("station", "空间站"),
    ("remnant_station", "余晖空间站"),
    ("asteroid_belt", "小行星带"),
    ("ring", "环带"),
    ("asteroid_field", "小行星场"),
    ("debris_field", "残骸场"),
    ("wreck", "船只残骸"),
    ("magnetic_field", "磁场"),
    ("accretion_disk", "吸积盘"),
    ("custom", "自定义实体"),
]

STAR_TYPES: list[tuple[str, str]] = [
    ("star_orange_giant", "橙巨星"),
    ("star_red_giant", "红巨星"),
    ("star_red_supergiant", "红超巨星"),
    ("star_red_dwarf", "红矮星"),
    ("star_orange", "橙矮星"),
    ("star_yellow", "黄矮星"),
    ("star_browndwarf", "褐矮星"),
    ("star_white", "白矮星"),
    ("star_blue_giant", "蓝巨星"),
    ("star_blue_supergiant", "蓝超巨星"),
    ("black_hole", "黑洞"),
]

ORBIT_FIELDS: list[str] = [
    "focus",
    "orbitRadius",
    "orbitAngle",
    "orbitDays",
    "orbitClockwise",
]
COMMON_META_FIELDS: list[str] = [
    # "memoryKeys",
    # "tags"
]

ENTITY_FIELD_DEFS = {
    "focus": int_field(
        label="轨道焦点",
        hint="实体围绕哪个已添加实体运行; 如果省略此项，则默认为 0; 填写拉格朗日点位置时导出为 [实体索引, 位置]; 拉格朗日点位置有效值为0-5",
        allow_empty=True,
    ),
    "orbitRadius": int_field(
        label="轨道半径",
        hint="实体绕焦点运行的距离；留空或 0 使用程序生成值",
        allow_empty=True,
        minimum=0,
    ),
    "orbitAngle": int_field(
        label="初始角度",
        hint="设置实体放置时的初始角度；负数表示随机角度",
        allow_empty=True,
    ),
    "orbitDays": int_field(
        label="轨道周期",
        hint="完成轨道所需天数；留空或 0 使用程序生成值",
        allow_empty=True,
        minimum=0,
    ),
    "orbitClockwise": bool_field(
        label="顺时针运行",
        hint="true 为顺时针, false 为逆时针",
        default=True,
    ),
    "name": text_field(
        label="名称",
        hint="实体名称；如果该实体是列表中的第一颗恒星，它还会改变星系名称",
    ),
    "customEntityId": text_field(
        label="自定义实体 ID",
        hint="导出到 entity 字段的自定义实体 ID",
    ),
    "type": multichoice_field(
        label="类型 ID",
        hint="类型 ID; 多选时生成会随机选择一种类型",
        choices=STAR_TYPES,
        allow_custom=True,
    ),
    "radius": int_field(
        label="半径",
        hint="实体尺寸; 如果省略此项或设置为 0, 则为程序生成设置",
        allow_empty=True,
        minimum=0,
    ),
    "coronaRadius": int_field(
        label="日冕半径",
        hint="恒星日冕尺寸; 如果省略此项或设置为 0; 则为程序生成设置",
        allow_empty=True,
        minimum=0,
    ),
    "flareChance": float_field(
        label="耀斑概率",
        hint="太阳耀斑出现在日冕中的概率; 如果省略此项或设置为负数，则为程序生成设置",
        allow_empty=True,
    ),
    "specChanges": json_field(
        label="外观覆写",
        hint="JSON 对象，用于修改贴图、颜色、旋转等外观字段",
    ),
    "customDescriptionId": text_field(
        label="描述 ID",
        hint="自定义描述 ID; 可在 starsector-core/data/strings/descriptions.csv 中查找; 如果省略此项，则使用默认描述",
    ),
    "conditions": longtext_field(
        label="行星条件",
        hint="每行一个 condition ID",
    ),
    "marketSize": int_field(
        label="市场规模",
        hint=" 如果省略此项，则默认为 0, 即无人居住",
        allow_empty=True,
        minimum=0,
    ),
    "marketMemoryKeys": json_field(
        label="市场 Memory Keys",
        hint="JSON 对象，向市场 memory 添加或替换 key",
    ),
    "factionId": text_field(
        label="阵营 ID",
        hint='拥有该实体的阵营 ID, 阵营 ID 可在 starsector-core/data/world/factions 文件夹中的 .faction 文件里找到; 如果 "marketSize" 至少为 1, 则此选项必填',
    ),
    "freePort": bool_field(
        label="自由港",
        hint="行星市场是否启用自由港",
        default=False,
    ),
    "aiCoreAdmin": bool_field(
        label="AI 核心管理员",
        hint="是否添加 Alpha Core 管理员",
        default=False,
    ),
    "industries": json_field(
        label="产业列表",
        hint="JSON 数组。元素可以是产业 ID 字符串，或 [industryId, aiCoreId, specItemId, improve]",
    ),
    "memoryKeys": json_field(
        label="Memory Keys",
        hint="JSON 对象，值建议只使用 Boolean 或 String",
    ),
    "tags": longtext_field(
        label="实体标签",
        default="",
        hint="每行一个实体标签；留空表示不添加额外标签",
    ),
    "numOfCenterStars": int_field(
        label="中心恒星数量",
        hint="empty_location 作为首个实体时必填，表示多少颗恒星属于星系中心",
        allow_empty=True,
        default=1,
        minimum=1,
    ),
    "isDamaged": bool_field(
        label="损坏",
        hint="实体是否处于损坏状态",
        default=False,
    ),
    "size": int_field(
        label="大小",
        hint="实体的大小",
        allow_empty=True,
    ),
    "numAsteroids": int_field(
        label="小行星数量",
        hint="可交互的小行星数量; 如果省略此项或设置为负数, 则为程序生成设置",
        allow_empty=True,
    ),
    "variantId": text_field(
        label="船体 ID",
        hint='残骸船体 ID; 填写后会覆盖 "factionId", 始终生成为指定的船体; 如果省略此项，生成 "factionId" 的势力船只',
    ),
    "middleRadius": int_field(
        label="中间半径",
        hint="磁场地形效果的中间半径; 如果省略此项，则默认为 orbitRadius + size / 2",
        allow_empty=True,
    ),
    "outerRadius": int_field(
        label="外半径",
        hint="磁场视觉带的外半径; 如果省略此项，则默认为 orbitRadius + size",
        allow_empty=True,
    ),
    "baseColor": rgba_field(
        label="基础颜色 RGBA",
        hint="磁场基础颜色; 如果省略此项，则默认为 [50,20,100,40]",
    ),
    "auroraFrequency": float_field(
        label="极光出现频率",
        hint="当前无极光时，每天检查一次; 如果省略此项，则默认为随机频率",
        allow_empty=True,
    ),
    "auroraColors": json_field(
        label="极光颜色列表",
        hint="JSON 数组，每项为 [R,G,B,A]。留空或 [] 使用默认颜色",
    ),
    "bandIndex": int_field(
        label="环带贴图索引",
        hint="对于 rings_ice0 / rings_dust0 / rings_asteroids0 有效值为 0-3; 对于 rings_special0, 必须为 1; 如果省略此项，则默认为 1",
        allow_empty=True,
        minimum=0,
    ),
    "innerBandIndex": int_field(
        label="内环贴图索引",
        hint="小行星带内环贴图索引，有效值为 0-3; 如果省略此项，则默认为 0",
        allow_empty=True,
    ),
    "outerBandIndex": int_field(
        label="外环贴图索引",
        hint="小行星带外环贴图索引，通常为 0-3; 如果省略此项，则默认为 0",
        allow_empty=True,
    ),
}

ENTITY_TYPE_FIELDS: dict[str, list[str]] = {
    "empty_location": [
        "numOfCenterStars",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "star": [
        "type",
        "name",
        "radius",
        "coronaRadius",
        "flareChance",
        # "specChanges",
        "customDescriptionId",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "planet": [
        "type",
        "name",
        "radius",
        # "specChanges",
        "customDescriptionId",
        "conditions",
        # "factionId",
        # "marketSize",
        # "marketMemoryKeys",
        # "freePort",
        # "aiCoreAdmin",
        # "industries",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "jump_point": [
        "name",
        "customDescriptionId",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "station": [
        "type",
        "name",
        "customDescriptionId",
        "conditions",
        # "factionId",
        # "marketSize",
        # "marketMemoryKeys",
        # "freePort",
        # "aiCoreAdmin",
        # "industries",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "remnant_station": [
        "isDamaged",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "asteroid_field": [
        "name",
        "size",
        "numAsteroids",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "debris_field": [
        "size",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "wreck": [
        "factionId",
        "variantId",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
    "accretion_disk": [
        "focus",
        "orbitRadius",
        *COMMON_META_FIELDS,
    ],
    "magnetic_field": [
        "focus",
        "orbitRadius",
        "size",
        "middleRadius",
        "outerRadius",
        "baseColor",
        "auroraFrequency",
        "auroraColors",
        *COMMON_META_FIELDS,
    ],
    "ring": [
        "focus",
        "orbitRadius",
        "orbitDays",
        "orbitClockwise",
        "name",
        "type",
        "bandIndex",
        *COMMON_META_FIELDS,
    ],
    "asteroid_belt": [
        "focus",
        "orbitRadius",
        "orbitDays",
        "orbitClockwise",
        "name",
        "innerBandIndex",
        "outerBandIndex",
        "size",
        "numAsteroids",
        *COMMON_META_FIELDS,
    ],
    "custom": [
        "name",
        "customEntityId",
        "customDescriptionId",
        "factionId",
        *ORBIT_FIELDS,
        *COMMON_META_FIELDS,
    ],
}
