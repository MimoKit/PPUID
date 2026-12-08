"""星布谷地签到：直接用自己的 Cookie 请求签到接口

不走框架的 sign_in()，因为它内部通过 GsUser 表取 Cookie，
与插件的 PPUIDAccount 表不兼容。JSON 收窄交给 parser.py。
"""

from gsuid_core.logger import logger
from gsuid_core.utils.api.mys.api import GS_BASE, SIGN_PP, SIGN_INFO_PP, SIGN_LIST_PP
from gsuid_core.utils.api.mys_api import mys_api
from gsuid_core.utils.api.mys.tools import get_web_ds_token

from .parser import (
    SignInfo,
    SignList,
    SignResult,
    parse_sign_info,
    parse_sign_list,
    make_sign_result,
)

REGION = "prod_gf_cn"
ACT_ID = "e202611241658231"

_SIGN_HEADERS: dict[str, str] = {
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


def _headers(cookie: str) -> dict[str, str]:
    headers = dict(_SIGN_HEADERS)
    headers["Cookie"] = cookie
    headers["DS"] = get_web_ds_token(True)
    return headers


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
    return parse_sign_info(data.get("data"))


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
    return parse_sign_list(data.get("data"))


async def do_sign(uid: str, cookie: str) -> SignResult:
    """执行一次签到，返回可直接展示的结果"""
    info = await get_sign_info(uid, cookie)
    if info is None:
        return make_sign_result(False, "签到信息获取失败，Cookie 可能已失效")

    if info["is_sign"]:
        return make_sign_result(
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
        return make_sign_result(False, f"签到请求失败（retcode={data}）")

    result = data.get("data")
    if not isinstance(result, dict):
        return make_sign_result(False, "签到返回格式异常")

    risk = result.get("risk_code")
    if isinstance(risk, int) and risk != 0:
        return make_sign_result(False, "签到触发风控校验，请在米游社 App 手动签到一次")

    new_info = await get_sign_info(uid, cookie)
    if new_info is None:
        return make_sign_result(False, "签到后状态查询失败")

    award_text = ""
    if awards is not None:
        index = info["total_sign_day"]
        award_list = awards["awards"]
        if 0 <= index < len(award_list):
            item = award_list[index]
            award_text = f"{item['name']}x{item['cnt']}"

    if not new_info["is_sign"]:
        return make_sign_result(False, "签到失败，请稍后重试")

    return make_sign_result(
        True,
        "签到成功",
        award=award_text,
        total=new_info["total_sign_day"],
        missed=new_info["sign_cnt_missed"],
    )
