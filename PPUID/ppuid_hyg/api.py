"""星布谷地(hyg) 接口客户端"""

from typing import Any, Dict, List, Optional, TypedDict

import httpx

BASE_URL = "https://api-takumi.mihoyo.com/event/game_record_hyg"
ROLE_URL = "https://api-takumi.mihoyo.com/binding/api/getUserGameRolesByCookieToken"
GAME_BIZ = "hyg_cn"
DEFAULT_REGION = "prod_gf_cn"

# 对齐官方页面的请求头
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


class CodexInfo(TypedDict):
    most_recent_score: str
    list: List[CodexItem]
    total_progress: "TotalProgress"
    codex_score: str


class TotalProgress(TypedDict):
    cur: str
    total: str
    percent: float


class GameRole(TypedDict):
    game_biz: str
    region: str
    game_uid: str
    nickname: str
    level: int
    region_name: str


class HygClient:
    """星布谷地名片数据客户端"""

    def __init__(self, cookie: str, timeout: float = 20.0) -> None:
        self._cookie = cookie
        self._timeout = timeout

    def _headers(self) -> Dict[str, str]:
        headers = dict(BASE_HEADERS)
        headers["Cookie"] = self._cookie
        return headers

    async def _request(
        self,
        path: str,
        uid: str,
        region: str,
        method: str = "GET",
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        params: Dict[str, Any] = {"uid": uid, "region": region, "t": 0}
        url = f"{BASE_URL}{path}"
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            if method == "POST":
                resp = await client.post(
                    url, params=params, headers=self._headers(), json=json_body or {}
                )
            else:
                resp = await client.get(url, params=params, headers=self._headers())
            if resp.status_code != 200:
                return None
            data: Dict[str, Any] = resp.json()
            if data.get("retcode") != 0:
                return None
            result = data.get("data")
            if not isinstance(result, dict):
                return None
            return result

    async def get_roles(self) -> List[GameRole]:
        """获取账号下星布谷地的游戏角色列表"""
        params = {"game_biz": GAME_BIZ}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(ROLE_URL, params=params, headers=self._headers())
            if resp.status_code != 200:
                return []
            payload: Dict[str, Any] = resp.json()
            if payload.get("retcode") != 0:
                return []
            data = payload.get("data")
            if not isinstance(data, dict):
                return []
            raw_list = data.get("list")
            if not isinstance(raw_list, list):
                return []
            roles: List[GameRole] = []
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                roles.append(
                    {
                        "game_biz": str(item.get("game_biz") or ""),
                        "region": str(item.get("region") or DEFAULT_REGION),
                        "game_uid": str(item.get("game_uid") or ""),
                        "nickname": str(item.get("nickname") or ""),
                        "level": int(item.get("level") or 0),
                        "region_name": str(item.get("region_name") or ""),
                    }
                )
            return roles

    async def get_role_info(self, uid: str, region: str = DEFAULT_REGION) -> Optional[RoleInfo]:
        data = await self._request("/api/hyg/role/basicInfo", uid, region)
        if data is None:
            return None
        return {
            "avatar": str(data.get("avatar") or ""),
            "nickname": str(data.get("nickname") or ""),
            "region": str(data.get("region") or region),
            "level": int(data.get("level") or 0),
            "galaxy_type": int(data.get("galaxy_type") or 0),
            "galaxy_name": str(data.get("galaxy_name") or ""),
            "main_land_name": str(data.get("main_land_name") or ""),
            "cumulative_login_days": int(data.get("cumulative_login_days") or 0),
            "planet_tree_level": int(data.get("planet_tree_level") or 0),
            "avatar_id": int(data.get("avatar_id") or 0),
            "is_online": bool(data.get("is_online")),
            "register_time": str(data.get("register_time") or ""),
            "last_login_time": str(data.get("last_login_time") or ""),
        }

    async def get_index(self, uid: str, region: str = DEFAULT_REGION) -> Optional[Dict[str, Any]]:
        return await self._request("/api/hyg/index", uid, region)

    async def get_npc_list(self, uid: str, region: str = DEFAULT_REGION) -> List[NpcItem]:
        data = await self._request("/api/hyg/npc/basic", uid, region)
        if data is None:
            return []
        raw = data.get("nap_list")
        if not isinstance(raw, list):
            return []
        npcs: List[NpcItem] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            npcs.append(
                {
                    "id": int(item.get("id") or 0),
                    "name_mi18n": str(item.get("name_mi18n") or ""),
                    "icon": str(item.get("icon") or ""),
                    "favor_level": int(item.get("favor_level") or 0),
                }
            )
        return npcs

    async def set_background(
        self, uid: str, background_id: int, region: str = DEFAULT_REGION
    ) -> bool:
        data = await self._request(
            "/api/hyg/background", uid, region, method="POST", json_body={"background_id": background_id}
        )
        return data is not None
