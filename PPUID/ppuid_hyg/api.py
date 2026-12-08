"""星布谷地(hyg) 接口客户端

这里是唯一允许松散解析的地方：米游社返回的 JSON 结构不可信且会变动，
逐字段 isinstance 收窄后立刻转成 TypedDict，出这个文件就是强类型。
"""

from typing import TypedDict

import httpx

BASE_URL = "https://api-takumi.mihoyo.com/event/game_record_hyg"
ROLE_URL = "https://api-takumi.mihoyo.com/binding/api/getUserGameRolesByCookieToken"
GAME_BIZ = "hyg_cn"
DEFAULT_REGION = "prod_gf_cn"

BASE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": "https://act.mihoyo.com/",
    "Origin": "https://act.mihoyo.com",
    "Accept": "application/json, text/plain, */*",
}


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


def _as_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def _as_bool(value: object) -> bool:
    return value is True


def _parse_codex(raw: object) -> CodexInfo:
    """把 index 接口里的 codex 段收窄成 CodexInfo"""
    if not isinstance(raw, dict):
        return {
            "most_recent_score": "0",
            "list": [],
            "total_progress": {"cur": "0", "total": "0", "percent": 0.0},
            "codex_score": "0",
        }

    items: list[CodexItem] = []
    raw_list = raw.get("list")
    if isinstance(raw_list, list):
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            items.append(
                {
                    "cur": _as_str(item.get("cur")),
                    "total": _as_str(item.get("total")),
                    "codex_type": _as_int(item.get("codex_type")),
                    "id": _as_int(item.get("id")),
                    "name": _as_str(item.get("name")),
                }
            )

    total: TotalProgress = {"cur": "0", "total": "0", "percent": 0.0}
    raw_total = raw.get("total_progress")
    if isinstance(raw_total, dict):
        percent_raw = raw_total.get("percent")
        percent = float(percent_raw) if isinstance(percent_raw, (int, float)) else 0.0
        total = {
            "cur": _as_str(raw_total.get("cur")),
            "total": _as_str(raw_total.get("total")),
            "percent": percent,
        }

    return {
        "most_recent_score": _as_str(raw.get("most_recent_score")),
        "list": items,
        "total_progress": total,
        "codex_score": _as_str(raw.get("codex_score")),
    }


class HygClient:
    """星布谷地名片数据客户端"""

    def __init__(self, cookie: str, timeout: float = 20.0) -> None:
        self._cookie = cookie
        self._timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = dict(BASE_HEADERS)
        headers["Cookie"] = self._cookie
        return headers

    async def _request(
        self,
        path: str,
        uid: str,
        region: str,
        method: str = "GET",
        json_body: dict[str, object] | None = None,
    ) -> dict[str, object] | None:
        params: dict[str, object] = {"uid": uid, "region": region, "t": 0}
        url = f"{BASE_URL}{path}"
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            if method == "POST":
                resp = await client.post(url, params=params, headers=self._headers(), json=json_body or {})
            else:
                resp = await client.get(url, params=params, headers=self._headers())
            if resp.status_code != 200:
                return None
            payload: object = resp.json()
            if not isinstance(payload, dict):
                return None
            if payload.get("retcode") != 0:
                return None
            result = payload.get("data")
            if not isinstance(result, dict):
                return None
            return result

    async def get_roles(self) -> list[GameRole]:
        """获取账号下星布谷地的游戏角色列表"""
        params = {"game_biz": GAME_BIZ}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(ROLE_URL, params=params, headers=self._headers())
            if resp.status_code != 200:
                return []
            payload: object = resp.json()
            if not isinstance(payload, dict) or payload.get("retcode") != 0:
                return []
            data = payload.get("data")
            if not isinstance(data, dict):
                return []
            raw_list = data.get("list")
            if not isinstance(raw_list, list):
                return []

            roles: list[GameRole] = []
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                region = _as_str(item.get("region")) or DEFAULT_REGION
                roles.append(
                    {
                        "game_biz": _as_str(item.get("game_biz")),
                        "region": region,
                        "game_uid": _as_str(item.get("game_uid")),
                        "nickname": _as_str(item.get("nickname")),
                        "level": _as_int(item.get("level")),
                        "region_name": _as_str(item.get("region_name")),
                    }
                )
            return roles

    async def get_role_info(self, uid: str, region: str = DEFAULT_REGION) -> RoleInfo | None:
        data = await self._request("/api/hyg/role/basicInfo", uid, region)
        if data is None:
            return None
        return {
            "avatar": _as_str(data.get("avatar")),
            "nickname": _as_str(data.get("nickname")),
            "region": _as_str(data.get("region")) or region,
            "level": _as_int(data.get("level")),
            "galaxy_type": _as_int(data.get("galaxy_type")),
            "galaxy_name": _as_str(data.get("galaxy_name")),
            "main_land_name": _as_str(data.get("main_land_name")),
            "cumulative_login_days": _as_int(data.get("cumulative_login_days")),
            "planet_tree_level": _as_int(data.get("planet_tree_level")),
            "avatar_id": _as_int(data.get("avatar_id")),
            "is_online": _as_bool(data.get("is_online")),
            "register_time": _as_str(data.get("register_time")),
            "last_login_time": _as_str(data.get("last_login_time")),
        }

    async def get_index(self, uid: str, region: str = DEFAULT_REGION) -> dict[str, object] | None:
        return await self._request("/api/hyg/index", uid, region)

    async def get_codex(self, uid: str, region: str = DEFAULT_REGION) -> CodexInfo:
        """取万象收藏数据，字段缺失时返回空结构而不是 None"""
        data = await self.get_index(uid, region)
        if data is None:
            return _parse_codex(None)
        return _parse_codex(data.get("codex"))

    async def get_npc_list(self, uid: str, region: str = DEFAULT_REGION) -> list[NpcItem]:
        data = await self._request("/api/hyg/npc/basic", uid, region)
        if data is None:
            return []
        raw = data.get("nap_list")
        if not isinstance(raw, list):
            return []

        npcs: list[NpcItem] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            npcs.append(
                {
                    "id": _as_int(item.get("id")),
                    "name_mi18n": _as_str(item.get("name_mi18n")),
                    "icon": _as_str(item.get("icon")),
                    "favor_level": _as_int(item.get("favor_level")),
                }
            )
        return npcs

    async def set_background(self, uid: str, background_id: int, region: str = DEFAULT_REGION) -> bool:
        data = await self._request(
            "/api/hyg/background",
            uid,
            region,
            method="POST",
            json_body={"background_id": background_id},
        )
        return data is not None
