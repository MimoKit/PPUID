"""PPUID 配置项"""

from typing import Dict

from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsBoolConfig,
    GsTimeRConfig,
)

CONFIG_DEFAULT: Dict[str, GSC] = {
    "PPUIDCacheAvatar": GsBoolConfig(
        title="缓存头像",
        desc="开启后头像与友邻图标下载一次即本地缓存，后续渲染不再请求网络。"
        "关闭则每次渲染由浏览器实时拉取远程图。",
        data=False,
    ),
    "PPUIDAutoSendCard": GsBoolConfig(
        title="登录后自动发送名片",
        desc="开启后扫码登录完成即自动推送星球名片，无需再手动发「pp卡片」。",
        data=True,
    ),
    "PPUIDAutoSign": GsBoolConfig(
        title="自动签到总开关",
        desc="开启后到点自动为所有已登录用户签到。关闭则只保留手动签到。",
        data=False,
    ),
    "PPUIDSignTime": GsTimeRConfig(
        title="每日自动签到时间",
        desc="北京时间（UTC+8）。仅在自动签到总开关开启时生效。",
        data=(8, 0),
    ),
}
