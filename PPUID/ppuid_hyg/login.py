"""米游社扫码登录：创建二维码 -> 轮询状态 -> 换取 Cookie"""

import io
import base64
import asyncio
from typing import Literal
from collections.abc import Callable, Awaitable

import qrcode
from qrcode.constants import ERROR_CORRECT_M
from qrcode.image.svg import SvgPathImage

from gsuid_core.logger import logger
from gsuid_core.utils.api.mys_api import mys_api
from gsuid_core.utils.api.mys.models.account import HypQrCodeStatus

POLL_INTERVAL: float = 2.0
POLL_TIMEOUT: float = 300.0
MAX_POLL_ERRORS: int = 3

LoginStatus = Literal["waiting", "scanned", "confirmed", "expired", "error"]


class QrLoginSession:
    """一次扫码登录的会话状态"""

    def __init__(self, ticket: str, url: str, device_id: str) -> None:
        self.ticket = ticket
        self.url = url
        self.device_id = device_id
        self.scanned = False
        self.confirmed: HypQrCodeStatus | None = None

    async def poll(self) -> LoginStatus:
        # ticket 一经 Confirmed 即被消费，二次查询会直接失败，
        # 所以这里必须把 tokens 一起留下，不能让调用方再查一遍。
        data = await mys_api.check_hyp_qrcode(self.ticket, self.device_id)
        if isinstance(data, int):
            logger.warning(f"[PPUID] 扫码状态查询失败 retcode={data}")
            return "error"

        if data["status"] == "Created":
            return "waiting"
        if data["status"] == "Scanned":
            self.scanned = True
            return "scanned"

        self.confirmed = data
        return "confirmed"


async def create_session() -> QrLoginSession | None:
    data = await mys_api.create_hyp_qrcode_url()
    if isinstance(data, int):
        logger.warning(f"[PPUID] 二维码创建失败 retcode={data}")
        return None
    return QrLoginSession(
        ticket=str(data["ticket"]),
        url=str(data["url"]),
        device_id=str(data["device_id"]),
    )


def qr_svg_data_uri(url: str) -> str:
    """把登录 URL 画成深褐色二维码，配色贴合卡片"""
    qr = qrcode.QRCode(
        box_size=10,
        border=1,
        error_correction=ERROR_CORRECT_M,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(image_factory=SvgPathImage, fill_color="#5a4632")
    buf = io.BytesIO()
    img.save(buf)
    return f"data:image/svg+xml;base64,{base64.b64encode(buf.getvalue()).decode()}"


async def wait_confirm(
    session: QrLoginSession,
    on_scanned: Callable[[], Awaitable[None]] | None = None,
) -> tuple[LoginStatus, HypQrCodeStatus | None]:
    """轮询到扫码确认或超时"""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + POLL_TIMEOUT
    notified = False
    errors = 0

    while loop.time() < deadline:
        await asyncio.sleep(POLL_INTERVAL)
        status = await session.poll()

        if status == "error":
            errors += 1
            if errors >= MAX_POLL_ERRORS:
                logger.warning(f"[PPUID] 连续 {errors} 次查询失败，判定二维码失效")
                return "expired", None
            continue

        errors = 0

        if status == "scanned" and not notified:
            notified = True
            if on_scanned is not None:
                await on_scanned()

        if status == "confirmed":
            if session.confirmed is None:
                return "expired", None
            return "confirmed", session.confirmed

    return "expired", None


def build_cookie(data: HypQrCodeStatus) -> str | None:
    """把登录返回的 tokens 拼成 stuid/stoken/mid 形式的 Cookie 串"""
    tokens = data.get("tokens")
    user_info = data.get("user_info")
    if not tokens or user_info is None:
        return None

    account_id = user_info["aid"]
    mid = user_info["mid"]
    if not account_id or not mid:
        return None

    stoken = ""
    for token in tokens:
        if token.get("name") in {"stoken", "stoken_v2"}:
            stoken = token["token"]
            break
    if not stoken:
        stoken = tokens[0]["token"]
    if not stoken:
        return None

    return f"stuid={account_id};stoken={stoken};mid={mid}"


async def exchange_to_full_cookie(cookie: str, device_id: str) -> str | None:
    """把 stoken 换成带 cookie_token 的完整 Cookie"""
    fields: dict[str, str] = {}
    for part in cookie.split(";"):
        if "=" in part:
            key, _, value = part.partition("=")
            fields[key.strip()] = value.strip()

    stoken = fields.get("stoken", "")
    stuid = fields.get("stuid", "")
    mid = fields.get("mid", "")
    if not stoken or not stuid or not mid:
        return None

    app_cookie = f"stuid={stuid};stoken={stoken};mid={mid}"
    upgraded = await mys_api.exchange_hyp_stoken_to_bbs_stoken(stoken, stuid, app_cookie, device_id=device_id)
    if isinstance(upgraded, dict):
        stoken = upgraded["stoken"]
        stuid = upgraded["uid"]
        mid = upgraded["mid"]
        app_cookie = upgraded["app_cookie"]
    else:
        logger.warning(f"[PPUID] stoken 升级失败 retcode={upgraded}")

    token_info = await mys_api.get_cookie_token_by_stoken(stoken, stuid, app_cookie)
    if isinstance(token_info, int):
        logger.warning(f"[PPUID] 换取 cookie_token 失败 retcode={token_info}")
        return None

    merged: dict[str, str] = {
        "stoken_v2": stoken,
        "stuid": stuid,
        "mid": mid,
        "cookie_token": token_info["cookie_token"],
    }
    extra = token_info.get("cookies")
    if extra is not None:
        merged.update(extra)

    return ";".join(f"{k}={v}" for k, v in merged.items() if v)


async def fetch_game_uid(cookie: str) -> list[str]:
    """用 Cookie 查账号下星布谷地的游戏 UID"""
    from .api import HygClient

    client = HygClient(cookie)
    roles = await client.get_roles()
    return [role["game_uid"] for role in roles if role["game_uid"]]
