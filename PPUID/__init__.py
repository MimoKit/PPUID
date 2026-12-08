"""init"""

from gsuid_core.sv import Plugins

Plugins(
    name="PPUID",
    force_prefix=["pp"],
    allow_empty_prefix=False,
    alias=["星球名片", "ppuid"],
)
