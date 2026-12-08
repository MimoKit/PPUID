"""init"""

from gsuid_core.sv import Plugins

Plugins(
    name="PPUID",
    force_prefix=["pp"],
    allow_empty_prefix=False,
    alias=["星球名片", "ppuid"],
)

from .ppuid_hyg import card  # noqa: E402, F401
from .ppuid_hyg import login_cmd  # noqa: E402, F401
from .ppuid_hyg import sign_cmd  # noqa: E402, F401
from .ppuid_hyg.sign_cmd import _schedule_daily_sign  # noqa: E402
from gsuid_core.server import on_core_start  # noqa: E402


@on_core_start
async def _register_sign_job() -> None:
    _schedule_daily_sign()
