"""星布谷地(hyg) 接口客户端

这里只负责发请求，JSON 收窄交给 parser.py 的纯函数。
"""

import httpx

from .parser import (
    DEFAULT_REGION,
    NpcItem,
    GameRole,
    RoleInfo,
    CodexInfo,
    parse_npcs,
    empty_codex,
    parse_codex,
    parse_roles,
    parse_role_info,
)

BASE_URL = "https://api-takumi.mihoyo.com/event/game_record_hyg"
ROLE_URL = "https://api-takumi.mihoyo.com/binding/api/getUserGameRolesByCookieToken"
GAME_BIZ = "hyg_cn"

BASE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": "https://act.mihoyo.com/",
    "Origin": "https://act.mihoyo.com",
    "Accept": "application/json, text/plain, */*",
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
            return parse_roles(data.get("list"))

    async def get_role_info(self, uid: str, region: str = DEFAULT_REGION) -> RoleInfo | None:
        data = await self._request("/api/hyg/role/basicInfo", uid, region)
        return parse_role_info(data, region)

    async def get_index(self, uid: str, region: str = DEFAULT_REGION) -> dict[str, object] | None:
        return await self._request("/api/hyg/index", uid, region)

    async def get_codex(self, uid: str, region: str = DEFAULT_REGION) -> CodexInfo:
        """取万象收藏数据，字段缺失时返回空结构而不是 None"""
        data = await self.get_index(uid, region)
        if data is None:
            return empty_codex()
        return parse_codex(data.get("codex"))

    async def get_npc_list(self, uid: str, region: str = DEFAULT_REGION) -> list[NpcItem]:
        data = await self._request("/api/hyg/npc/basic", uid, region)
        if data is None:
            return []
        return parse_npcs(data.get("nap_list"))

    async def set_background(self, uid: str, background_id: int, region: str = DEFAULT_REGION) -> bool:
        data = await self._request(
            "/api/hyg/background",
            uid,
            region,
            method="POST",
            json_body={"background_id": background_id},
        )
        return data is not None
