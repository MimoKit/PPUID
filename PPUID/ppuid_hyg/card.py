"""星球名片命令"""

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from .render import render_card_from_cookie

sv_ppuid_card = SV("星球名片", pm=6, priority=5, area="ALL")

CMD = ("卡片", "名片")
REFRESH_CMD = ("刷新卡片", "刷新名片", "刷新星球名片")

FAIL_HINT = "获取失败，请确认：\n1. 已扫码登录（发送「pp扫码登录」）\n2. 账号下已创建星布谷地角色"


async def send_card(bot: Bot, ev: Event, notice: str) -> bool:
    """渲染并发送名片，返回是否成功"""
    if notice:
        await bot.send(notice)

    img = await render_card_from_cookie(ev.user_id, ev.bot_id)
    if img is None:
        await bot.send(FAIL_HINT)
        return False

    await bot.send(img)
    logger.info(f"[PPUID] 名片渲染完成 user={ev.user_id}")
    return True


@sv_ppuid_card.on_command(CMD, block=True)
async def send_planet_card(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return
    await send_card(bot, ev, "正在获取星球名片…")


@sv_ppuid_card.on_command(REFRESH_CMD, block=True)
async def refresh_planet_card(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return
    await send_card(bot, ev, "正在刷新星球名片…")
