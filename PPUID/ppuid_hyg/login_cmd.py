"""扫码登录 / 退出登录命令"""

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..ppuid_config.ppuid_config import PPUID_CONFIG
from ..utils.database.models import PPUIDAccount
from .card import send_card
from .login import (
    build_cookie,
    create_session,
    exchange_to_full_cookie,
    fetch_game_uid,
    wait_confirm,
)
from .render_login import render_login_card

sv_ppuid_login = SV("扫码登录", pm=6, priority=5, area="DIRECT")

LOGIN_CMD = ("登录", "登陆", "扫码登录", "扫码登陆")
LOGOUT_CMD = ("退出登录", "退出登陆", "登出")


def _auto_send_enabled() -> bool:
    return bool(PPUID_CONFIG.get_config("PPUIDAutoSendCard").data)


def _split_cookie(cookie: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for part in cookie.split(";"):
        if "=" in part:
            key, _, value = part.partition("=")
            fields[key.strip()] = value.strip()
    return fields


@sv_ppuid_login.on_command(LOGIN_CMD, block=True)
async def send_login_qrcode(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    session = await create_session()
    if session is None:
        return await bot.send("二维码创建失败，请稍后再试")

    card = await render_login_card(session.url)
    await bot.send(card)

    async def _on_scanned() -> None:
        await bot.send("已扫描，请在手机上确认登录")

    status, login_data = await wait_confirm(session, on_scanned=_on_scanned)
    if status == "expired" or login_data is None:
        return await bot.send("二维码已失效，请重新发送「pp扫码登录」")

    raw_cookie = build_cookie(login_data)
    if raw_cookie is None:
        return await bot.send("登录信息解析失败，请重试")

    full_cookie = await exchange_to_full_cookie(raw_cookie, session.device_id)
    if full_cookie is None:
        return await bot.send("Cookie 换取失败，请重试")

    uids = await fetch_game_uid(full_cookie)
    if not uids:
        return await bot.send(
            "登录成功，但账号下没有星布谷地角色。\n请先进入游戏创建角色后再试"
        )

    fields = _split_cookie(full_cookie)
    account_id = fields.get("stuid", "")
    stoken = fields.get("stoken_v2", "")
    app_cookie = f"stuid={account_id};stoken={stoken};mid={fields.get('mid', '')}"

    await PPUIDAccount.save_account(
        ev.user_id,
        ev.bot_id,
        mys_id=account_id,
        cookie=full_cookie,
        stoken=app_cookie,
        pp_uid=uids[0],
    )
    logger.info(f"[PPUID] 登录完成 user={ev.user_id} pp_uid={uids[0]}")

    if _auto_send_enabled():
        await bot.send(f"已绑定 UID：{uids[0]}，将自动发送名片，请勿重复刷新")
        await send_card(bot, ev, "")
    else:
        await bot.send(f"已绑定 UID：{uids[0]}\n发送「pp卡片」即可查看星球名片")


@sv_ppuid_login.on_command(LOGOUT_CMD, block=True)
async def send_logout(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    removed = await PPUIDAccount.remove_account(ev.user_id, ev.bot_id)
    if removed == 0:
        return await bot.send("你还没有登录，无需退出")

    logger.info(f"[PPUID] 退出登录 user={ev.user_id} 清理={removed}")
    await bot.send("已退出登录，账号信息已从本地删除\n发送「pp扫码登录」可重新登录")
