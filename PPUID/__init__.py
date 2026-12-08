"""init"""

from gsuid_core.sv import Plugins

Plugins(
    name="PPUID",
    force_prefix=["pp"],
    allow_empty_prefix=False,
    alias=["星球名片", "ppuid"],
)

from gsuid_core.server import on_core_start

from .ppuid_hyg import (
    card,  # noqa: F401
    sign_cmd,  # noqa: F401
    login_cmd,  # noqa: F401
)
from .ppuid_hyg.sign_cmd import _schedule_daily_sign


@on_core_start
async def _register_sign_job() -> None:
    _schedule_daily_sign()
