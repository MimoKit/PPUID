"""测试环境：直接按文件加载 parser.py

parser.py 刻意不依赖 gsuid_core 与包内其它模块，所以这里绕过包根
（PPUID/__init__.py 需要 Core 才能导入），用 importlib 按路径加载。
CI 因此不需要安装 GsCore。
"""

import sys
import importlib.util
from types import ModuleType
from pathlib import Path

PARSER_PATH = Path(__file__).resolve().parents[1] / "PPUID" / "ppuid_hyg" / "parser.py"


def load_parser() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ppuid_parser", PARSER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {PARSER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parser = load_parser()
sys.modules["ppuid_parser"] = parser
