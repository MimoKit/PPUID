"""接口数据的纯解析逻辑

这个模块不 import gsuid_core，也不 import httpx：
它是纯函数集合，可以脱离框架和网络独立测试。
api.py 与 sign.py 负责发请求，拿到的原始 JSON 交给这里收窄。
"""

from typing import TypedDict


class CodexItem(TypedDict):
    cur: str
    total: str
    codex_type: int
    id: int
    name: str


class NpcItem(TypedDict):
    id: int
    name_mi18n: str
    icon: str
    favor_level: int


class RoleInfo(TypedDict):
    avatar: str
    nickname: str
    region: str
    level: int
    galaxy_type: int
    galaxy_name: str
    main_land_name: str
    cumulative_login_days: int
    planet_tree_level: int
    avatar_id: int
    is_online: bool
    register_time: str
    last_login_time: str


class TotalProgress(TypedDict):
    cur: str
    total: str
    percent: float


class CodexInfo(TypedDict):
    most_recent_score: str
    list: list[CodexItem]
    total_progress: TotalProgress
    codex_score: str


class GameRole(TypedDict):
    game_biz: str
    region: str
    game_uid: str
    nickname: str
    level: int
    region_name: str


class SignInfo(TypedDict):
    total_sign_day: int
    today: str
    is_sign: bool
    first_bind: bool
    is_sub: bool
    month_first: bool
    sign_cnt_missed: int
    month_last_day: bool


class SignAward(TypedDict):
    icon: str
    name: str
    cnt: int


class SignList(TypedDict):
    month: int
    awards: list[SignAward]
    resign: bool


class SignResult(TypedDict):
    ok: bool
    msg: str
    award: str
    total: int
    missed: int


DEFAULT_REGION = "prod_gf_cn"


def as_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def as_int(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def as_bool(value: object) -> bool:
    return value is True


def empty_codex() -> CodexInfo:
    return {
        "most_recent_score": "0",
        "list": [],
        "total_progress": {"cur": "0", "total": "0", "percent": 0.0},
        "codex_score": "0",
    }


def parse_codex(raw: object) -> CodexInfo:
    """把 index 接口里的 codex 段收窄成 CodexInfo"""
    if not isinstance(raw, dict):
        return empty_codex()

    items: list[CodexItem] = []
    raw_list = raw.get("list")
    if isinstance(raw_list, list):
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            items.append(
                {
                    "cur": as_str(item.get("cur")),
                    "total": as_str(item.get("total")),
                    "codex_type": as_int(item.get("codex_type")),
                    "id": as_int(item.get("id")),
                    "name": as_str(item.get("name")),
                }
            )

    total: TotalProgress = {"cur": "0", "total": "0", "percent": 0.0}
    raw_total = raw.get("total_progress")
    if isinstance(raw_total, dict):
        percent_raw = raw_total.get("percent")
        percent = float(percent_raw) if isinstance(percent_raw, (int, float)) else 0.0
        total = {
            "cur": as_str(raw_total.get("cur")),
            "total": as_str(raw_total.get("total")),
            "percent": percent,
        }

    return {
        "most_recent_score": as_str(raw.get("most_recent_score")),
        "list": items,
        "total_progress": total,
        "codex_score": as_str(raw.get("codex_score")),
    }


def parse_role_info(raw: object, region: str = DEFAULT_REGION) -> RoleInfo | None:
    if not isinstance(raw, dict):
        return None
    return {
        "avatar": as_str(raw.get("avatar")),
        "nickname": as_str(raw.get("nickname")),
        "region": as_str(raw.get("region")) or region,
        "level": as_int(raw.get("level")),
        "galaxy_type": as_int(raw.get("galaxy_type")),
        "galaxy_name": as_str(raw.get("galaxy_name")),
        "main_land_name": as_str(raw.get("main_land_name")),
        "cumulative_login_days": as_int(raw.get("cumulative_login_days")),
        "planet_tree_level": as_int(raw.get("planet_tree_level")),
        "avatar_id": as_int(raw.get("avatar_id")),
        "is_online": as_bool(raw.get("is_online")),
        "register_time": as_str(raw.get("register_time")),
        "last_login_time": as_str(raw.get("last_login_time")),
    }


def parse_roles(raw_list: object) -> list[GameRole]:
    if not isinstance(raw_list, list):
        return []

    roles: list[GameRole] = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        roles.append(
            {
                "game_biz": as_str(item.get("game_biz")),
                "region": as_str(item.get("region")) or DEFAULT_REGION,
                "game_uid": as_str(item.get("game_uid")),
                "nickname": as_str(item.get("nickname")),
                "level": as_int(item.get("level")),
                "region_name": as_str(item.get("region_name")),
            }
        )
    return roles


def parse_npcs(raw_list: object) -> list[NpcItem]:
    if not isinstance(raw_list, list):
        return []

    npcs: list[NpcItem] = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        npcs.append(
            {
                "id": as_int(item.get("id")),
                "name_mi18n": as_str(item.get("name_mi18n")),
                "icon": as_str(item.get("icon")),
                "favor_level": as_int(item.get("favor_level")),
            }
        )
    return npcs


def parse_sign_info(raw: object) -> SignInfo | None:
    """外部 JSON 收窄成 SignInfo"""
    if not isinstance(raw, dict):
        return None

    def _b(key: str) -> bool:
        return raw.get(key) is True

    def _i(key: str) -> int:
        value = raw.get(key)
        return value if isinstance(value, int) else 0

    def _s(key: str) -> str:
        value = raw.get(key)
        return value if isinstance(value, str) else ""

    return {
        "total_sign_day": _i("total_sign_day"),
        "today": _s("today"),
        "is_sign": _b("is_sign"),
        "first_bind": _b("first_bind"),
        "is_sub": _b("is_sub"),
        "month_first": _b("month_first"),
        "sign_cnt_missed": _i("sign_cnt_missed"),
        "month_last_day": _b("month_last_day"),
    }


def parse_sign_list(raw: object) -> SignList | None:
    if not isinstance(raw, dict):
        return None
    awards_raw = raw.get("awards")
    if not isinstance(awards_raw, list):
        return None

    awards: list[SignAward] = []
    for item in awards_raw:
        if not isinstance(item, dict):
            continue
        awards.append(
            {
                "name": as_str(item.get("name")),
                "cnt": as_int(item.get("cnt")),
                "icon": as_str(item.get("icon")),
            }
        )

    month = raw.get("month")
    return {
        "month": month if isinstance(month, int) else 0,
        "awards": awards,
        "resign": raw.get("resign") is True,
    }


def make_sign_result(
    ok: bool,
    msg: str,
    award: str = "",
    total: int = 0,
    missed: int = 0,
) -> SignResult:
    return {"ok": ok, "msg": msg, "award": award, "total": total, "missed": missed}
