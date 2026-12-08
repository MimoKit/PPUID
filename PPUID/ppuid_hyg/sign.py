"""星布谷地签到：直接用自己的 Cookie 请求签到接口

不走框架的 sign_in()，因为它内部通过 GsUser 表取 Cookie，
与插件的 PPUIDAccount 表不兼容。
"""

from typing import TypedDict

from gsuid_core.logger import logger
from gsuid_core.utils.api.mys.api import GS_BASE, SIGN_PP, SIGN_INFO_PP, SIGN_LIST_PP
from gsuid_core.utils.api.mys_api import mys_api
from gsuid_core.utils.api.mys.tools import get_web_ds_token
from gsuid_core.utils.api.mys.models.sign import SignInfo, SignList

REGION = "prod_gf_cn"
ACT_ID = "e202611241658231"

_SIGN_HEADERS = {
    "x-rpc-signgame": "hyg",
    "Origin": "https://act.mihoyo.com",
    "Referer": "https://act.mihoyo.com/",
    "X-Requested-With": "com.mihoyo.hyperion",
    "x-rpc-client_type": "5",
    "x-rpc-platform": "2",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
}


class SignResult(TypedDict):
    ok: bool
    msg: str
    award: str
    total: int
    missed: int


def _result(
    ok: bool,
    msg: str,
    award: str = "",
    total: int = 0,
    missed: int = 0,
) -> SignResult:
    return {"ok": ok, "msg": msg, "award": award, "total": total, "missed": missed}


def _headers(cookie: str) -> dict[str, str]:
    headers = dict(_SIGN_HEADERS)
    headers["Cookie"] = cookie
    headers["DS"] = get_web_ds_token(True)
    return headers


def _parse_sign_info(raw: object) -> SignInfo | None:
    """外部 JSON 收窄成 SignInfo"""
    if not isinstance(raw, dict):
        return None

    def _b(key: str) -> bool:
        value = raw.get(key)
        return value is True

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


def _parse_sign_list(raw: object) -> SignList | None:
    if not isinstance(raw, dict):
        return None
    awards_raw = raw.get("awards")
    if not isinstance(awards_raw, list):
        return None

    awards: list[dict[str, object]] = []
    for item in awards_raw:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        cnt = item.get("cnt")
        icon = item.get("icon")
        awards.append(
            {
                "name": name if isinstance(name, str) else "",
                "cnt": cnt if isinstance(cnt, int) else 0,
                "icon": icon if isinstance(icon, str) else "",
            }
        )

    month = raw.get("month")
    resign = raw.get("resign")
    return {
        "month": month if isinstance(month, int) else 0,
        "awards": awards,
        "resign": resign is True,
    }


async def get_sign_info(uid: str, cookie: str) -> SignInfo | None:
    data = await mys_api._mys_request(
        SIGN_INFO_PP.get(),
        "GET",
        _headers(cookie),
        {"act_id": ACT_ID, "lang": "zh-cn", "region": REGION, "uid": uid},
        base_url=GS_BASE,
        game_name="pp",
    )
    if isinstance(data, int):
        logger.warning(f"[PPUID] 签到信息查询失败 retcode={data}")
        return None
    return _parse_sign_info(data.get("data"))


async def get_sign_list(cookie: str) -> SignList | None:
    data = await mys_api._mys_request(
        SIGN_LIST_PP.get(),
        "GET",
        _headers(cookie),
        {"act_id": ACT_ID, "lang": "zh-cn"},
        base_url=GS_BASE,
        game_name="pp",
    )
    if isinstance(data, int):
        logger.warning(f"[PPUID] 签到奖励列表查询失败 retcode={data}")
        return None
    return _parse_sign_list(data.get("data"))


async def do_sign(uid: str, cookie: str) -> SignResult:
    """执行一次签到，返回可直接展示的结果"""
    info = await get_sign_info(uid, cookie)
    if info is None:
        return _result(False, "签到信息获取失败，Cookie 可能已失效")

    if info["is_sign"]:
        return _result(
            True,
            "今日已签到",
            total=info["total_sign_day"],
            missed=info["sign_cnt_missed"],
        )

    awards = await get_sign_list(cookie)
    data = await mys_api._mys_request(
        SIGN_PP.get(),
        "POST",
        _headers(cookie),
        None,
        {"act_id": ACT_ID, "lang": "zh-cn", "uid": uid, "region": REGION},
        base_url=GS_BASE,
        game_name="pp",
    )
    if isinstance(data, int):
        return _result(False, f"签到请求失败（retcode={data}）")

    result = data.get("data")
    if not isinstance(result, dict):
        return _result(False, "签到返回格式异常")

    risk = result.get("risk_code")
    if isinstance(risk, int) and risk != 0:
        return _result(False, "签到触发风控校验，请在米游社 App 手动签到一次")

    new_info = await get_sign_info(uid, cookie)
    if new_info is None:
        return _result(False, "签到后状态查询失败")

    award_text = ""
    if awards is not None:
        index = info["total_sign_day"]
        award_list = awards["awards"]
        if 0 <= index < len(award_list):
            item = award_list[index]
            award_text = f"{item['name']}x{item['cnt']}"

    if not new_info["is_sign"]:
        return _result(False, "签到失败，请稍后重试")

    return _result(
        True,
        "签到成功",
        award=award_text,
        total=new_info["total_sign_day"],
        missed=new_info["sign_cnt_missed"],
    )
