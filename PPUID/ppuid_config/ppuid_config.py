"""PPUID 配置实例"""

from gsuid_core.utils.plugins_config.gs_config import StringConfig

from .config_default import CONFIG_DEFAULT
from ..utils.resource.RESOURCE_PATH import CONFIG_PATH

PPUID_CONFIG = StringConfig(
    "PPUID",
    CONFIG_PATH,
    CONFIG_DEFAULT,
)
