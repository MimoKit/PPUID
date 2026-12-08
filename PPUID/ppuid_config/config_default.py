"""PPUID 配置项"""

from typing import Dict

from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsBoolConfig,
)

CONFIG_DEFAULT: Dict[str, GSC] = {
    "PPUIDCacheAvatar": GsBoolConfig(
        title="缓存头像",
        desc="开启后头像与友邻图标下载一次即本地缓存，后续渲染不再请求网络。"
        "关闭则每次渲染由浏览器实时拉取远程图。",
        data=False,
    ),
}
