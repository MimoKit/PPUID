"""星球名片命令"""

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from .render import render_card_from_cookie

sv_ppuid_card = SV("星球名片", pm=6, priority=5, area="ALL")

CMD = ("卡片", "名片")


@sv_ppuid_card.on_command(CMD, block=True)
async def send_planet_card(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    await bot.send("正在获取星球名片…")

    img = await render_card_from_cookie(ev.user_id, ev.bot_id)
    if img is None:
        return await bot.send(
            "获取失败，请确认：\n1. 已绑定米游社Cookie（发送「扫码登陆」）\n"
            "2. 账号下已创建星布谷地角色"
        )

    await bot.send(img)
    logger.info(f"[PPUID] 名片渲染完成 user={ev.user_id}")
