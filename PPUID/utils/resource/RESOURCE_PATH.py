"""资源路径"""

from pathlib import Path

from gsuid_core.data_store import get_res_path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent.parent
TEXTURE_PATH = PLUGIN_ROOT / "PPUID" / "ppuid_hyg" / "texture2d"
FONT_PATH = TEXTURE_PATH / "fonts" / "hyg-default.ttf"
IMAGE_PATH = TEXTURE_PATH / "images"

MAIN_PATH = get_res_path() / "PPUID"
CONFIG_PATH = MAIN_PATH / "config.json"
CACHE_PATH = MAIN_PATH / "cache"
AVATAR_PATH = MAIN_PATH / "avatar"

for _p in (MAIN_PATH, CACHE_PATH, AVATAR_PATH):
    _p.mkdir(parents=True, exist_ok=True)
