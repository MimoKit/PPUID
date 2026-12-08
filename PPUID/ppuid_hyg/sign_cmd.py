"""签到命令与每日自动签到"""

from datetime import date, datetime
from typing import Optional
from zoneinfo import ZoneInfo

from gsuid_core.aps import scheduler
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..ppuid_config.ppuid_config import PPUID_CONFIG
from ..utils.database.models import PPUIDAccount
from .login import fetch_game_uid
from .sign import do_sign

sv_ppuid_sign = SV("星布谷地签到", pm=6, priority=5, area="ALL")

SIGN_CMD = ("签到",)
AUTO_SIGN_CMD = ("开启自动签到",)
CLOSE_AUTO_SIGN_CMD = ("关闭自动签到",)

AUTO_SIGN_JOB_ID = "ppuid_daily_sign"
SHANGHAI = ZoneInfo("Asia/Shanghai")

_last_sign_day: Optional[date] = None


def _sign_time() -> tuple[int, int]:
    raw = PPUID_CONFIG.get_config("PPUIDSignTime").data
    return int(raw[0]), int(raw[1])


def _format_time() -> str:
    hour, minute = _sign_time()
    return f"{hour:02d}:{minute:02d}"


def _result_text(result: dict[str, object], uid: str) -> str:
    ok = bool(result.get("ok"))
    msg = str(result.get("msg") or "")

    if not ok:
        return f"UID {uid} 签到失败：{msg}"

    if msg == "今日已签到":
        return f"UID {uid} 今日已签到，无需重复签到"

    award = str(result.get("award") or "")
    award_line = f"\n本次获得：{award}" if award else ""
    return f"UID {uid} 签到成功{award_line}"


@sv_ppuid_sign.on_command(SIGN_CMD, block=True)
async def send_sign(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    account = await PPUIDAccount.get_active(ev.user_id, ev.bot_id)
    if account is None:
        return await bot.send("请先发送「pp扫码登录」登录米游社账号")

    if not account.pp_uid:
        uids = await fetch_game_uid(account.cookie)
        if not uids:
            return await bot.send("没有查到星布谷地角色，请确认账号下已创建角色")
        await PPUIDAccount.save_account(
            ev.user_id,
            ev.bot_id,
            mys_id=account.mys_id,
            cookie=account.cookie,
            stoken=account.stoken,
            pp_uid=uids[0],
        )
        account.pp_uid = uids[0]

    result = await do_sign(account.pp_uid, account.cookie)
    logger.info(f"[PPUID] 签到 user={ev.user_id} uid={account.pp_uid} ok={result.get('ok')}")
    await bot.send(_result_text(result, account.pp_uid))


def _schedule_daily_sign() -> None:
    """注册每分钟巡检任务，到配置的时间点才真正签到

    用巡检而非固定 cron，是为了让控制台改了时间立刻生效——
    框架没有配置变更回调，固定 cron 要重启才生效。
    """
    if scheduler.get_job(AUTO_SIGN_JOB_ID) is not None:
        scheduler.remove_job(AUTO_SIGN_JOB_ID)

    scheduler.add_job(
        _tick,
        "cron",
        minute="*",
        id=AUTO_SIGN_JOB_ID,
        replace_existing=True,
    )

    hour, minute = _sign_time()
    enabled = bool(PPUID_CONFIG.get_config("PPUIDAutoSign").data)
    if enabled:
        logger.info(f"[PPUID] 自动签到已就绪 每日 {hour:02d}:{minute:02d}（Asia/Shanghai）")
    else:
        logger.info("[PPUID] 自动签到总开关关闭，仅保留手动签到")


async def _tick() -> None:
    """每分钟检查一次是否到达签到时间"""
    if not PPUID_CONFIG.get_config("PPUIDAutoSign").data:
        return

    now = datetime.now(SHANGHAI)
    hour, minute = _sign_time()
    if now.hour != hour or now.minute != minute:
        return

    # 同一分钟只跑一次，避免调度抖动导致重复签到
    global _last_sign_day
    today = now.date()
    if _last_sign_day == today:
        return
    _last_sign_day = today

    await _daily_sign_all()


async def _daily_sign_all() -> None:
    """定时任务：给所有开启自动签到的用户签到"""
    if not PPUID_CONFIG.get_config("PPUIDAutoSign").data:
        return

    accounts = await PPUIDAccount.get_auto_sign_users()
    if not accounts:
        logger.info("[PPUID] 自动签到：没有开启该功能的账号")
        return

    logger.info(f"[PPUID] 自动签到开始，共 {len(accounts)} 个账号")
    for account in accounts:
        if not account.pp_uid:
            continue
        result = await do_sign(account.pp_uid, account.cookie)
        ok = result.get("ok")
        logger.info(
            f"[PPUID] 自动签到 uid={account.pp_uid} user={account.user_id} ok={ok} msg={result.get('msg')}"
        )


@sv_ppuid_sign.on_command(AUTO_SIGN_CMD, block=True)
async def enable_auto_sign(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    if not PPUID_CONFIG.get_config("PPUIDAutoSign").data:
        return await bot.send(
            "管理员尚未开启自动签到功能，暂时无法使用\n"
            "可在网页控制台的 PPUID 配置中打开「自动签到总开关」"
        )

    count = await PPUIDAccount.set_auto_sign(ev.user_id, ev.bot_id, True)
    if count == 0:
        return await bot.send("请先发送「pp扫码登录」登录米游社账号")

    await bot.send(f"开启成功，将在每天 {_format_time()} 为您自动签到")
    logger.info(f"[PPUID] 用户开启自动签到 user={ev.user_id}")


@sv_ppuid_sign.on_command(CLOSE_AUTO_SIGN_CMD, block=True)
async def disable_auto_sign(bot: Bot, ev: Event) -> None:
    if not ev.user_id:
        return

    count = await PPUIDAccount.set_auto_sign(ev.user_id, ev.bot_id, False)
    if count == 0:
        return await bot.send("你还没有登录，无需关闭")

    await bot.send("已关闭自动签到，仍可发送「pp签到」手动签到")
    logger.info(f"[PPUID] 用户关闭自动签到 user={ev.user_id}")
