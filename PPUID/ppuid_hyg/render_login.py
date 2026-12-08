"""登录卡片渲染：二维码 -> 模板 -> 截图"""

import base64
from pathlib import Path

from ..utils.resource.RESOURCE_PATH import FONT_PATH, IMAGE_PATH
from .login import qr_svg_data_uri
from .render import render_html

TEMPLATE_PATH = Path(__file__).resolve().parent / "template_login.html"

STAR_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<path d="M12 1.5c.55 4.6 1.9 6.35 6.4 7.1 1.2.2 3.1.4 4.1.5-4.7.85-6.2 2.5-6.6 7.2'
    "-.1 1.2-.2 3.1-.3 4.2-.9-4.8-2.55-6.3-7.25-6.7-1.2-.1-3.1-.2-4.15-.3"
    '4.75-.9 6.3-2.55 6.7-7.25.1-1.2.2-3.1.3-4.15z" fill="#d2a436"/></svg>'
)


def _b64_file(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _svg_uri(svg: str) -> str:
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"


def build_login_html(qr_uri: str) -> str:
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    html = html.replace("__FONT__", _b64_file(FONT_PATH, "font/ttf"))
    html = html.replace("__PAGE_TOP__", _b64_file(IMAGE_PATH / "page-top.png", "image/png"))
    html = html.replace(
        "__PAGE_REPEAT__", _b64_file(IMAGE_PATH / "page-repeat.png", "image/png")
    )
    html = html.replace("__STAR__", _svg_uri(STAR_SVG))
    html = html.replace("__QR__", qr_uri)
    return html


async def render_login_card(url: str) -> bytes:
    return await render_html(build_login_html(qr_svg_data_uri(url)))
