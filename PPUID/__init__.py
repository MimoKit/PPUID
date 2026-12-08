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
