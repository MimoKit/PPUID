"""星球名片渲染：取数据 -> 下载素材 -> 生成 HTML -> 截图"""

import os
import base64
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional

import httpx

from gsuid_core.logger import logger

from ..ppuid_config.ppuid_config import PPUID_CONFIG
from ..utils.database.models import PPUIDAccount
from ..utils.resource.RESOURCE_PATH import AVATAR_PATH, FONT_PATH, IMAGE_PATH
from .api import HygClient, NpcItem, RoleInfo

if TYPE_CHECKING:
    from playwright.async_api import Browser, Playwright
    from playwright.async_api import Error as PlaywrightError
else:
    from playwright.async_api import Error as PlaywrightError

TEMPLATE_PATH = Path(__file__).resolve().parent / "template.html"

# 分类图标底色按 codex_type
BAR_COLORS = {
    1: "#4a9b8e",
    2: "#7cb342",
    3: "#e0a020",
    4: "#b5651d",
    5: "#e05c3a",
    6: "#4a6fa5",
}

STAR_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<path d="M12 1.5c.55 4.6 1.9 6.35 6.4 7.1 1.2.2 3.1.4 4.1.5-4.7.85-6.2 2.5-6.6 7.2'
    "-.1 1.2-.2 3.1-.3 4.2-.9-4.8-2.55-6.3-7.25-6.7-1.2-.1-3.1-.2-4.15-.3"
    '4.75-.9 6.3-2.55 6.7-7.25.1-1.2.2-3.1.3-4.15z" fill="#d2a436"/></svg>'
)


def _b64_file(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _img_uri(name: str) -> str:
    return _b64_file(IMAGE_PATH / name, "image/png")


def _svg_uri(svg: str) -> str:
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"


def _cache_enabled() -> bool:
    return bool(PPUID_CONFIG.get_config("PPUIDCacheAvatar").data)


async def _resolve_image(url: str, cache_key: str, fallback: str) -> str:
    """按配置返回图片地址：开缓存则下载并内嵌，否则原样返回远程 URL"""
    if not url:
        return fallback
    if not _cache_enabled():
        return url

    cached = AVATAR_PATH / f"{cache_key}.png"
    if not cached.exists():
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code != 200:
                logger.warning(f"[PPUID] 图片缓存失败 {cache_key} status={resp.status_code}")
                return fallback
            cached.write_bytes(resp.content)
    return _b64_file(cached, "image/png")


async def _render_neighbors(npcs: List[NpcItem]) -> str:
    if not npcs:
        return ""
    placeholder = _img_uri("neighbor-avatar.png")
    items = []
    for npc in npcs:
        icon = await _resolve_image(npc["icon"], f"npc_{npc['id']}", placeholder)
        items.append(
            f'<div class="neighbor">'
            f'<div class="neighbor-avatar"><img src="{icon}" alt=""></div>'
            f'<div class="neighbor-name">{npc["name_mi18n"]}</div>'
            f"</div>"
        )
    return (
        '<div class="block">'
        '<div class="section-title">'
        f'<img class="star" src="{_svg_uri(STAR_SVG)}" alt="">'
        '<span class="section-name">入住友邻</span>'
        "</div>"
        f'<div class="neighbors">{"".join(items)}</div>'
        "</div>"
    )


def _render_codex(codex: Dict[str, object]) -> str:
    rows_raw = codex.get("list")
    if not isinstance(rows_raw, list) or not rows_raw:
        return ""

    total = codex.get("total_progress")
    percent: Optional[float] = None
    cur_s, tot_s = "", ""
    if isinstance(total, dict):
        p = total.get("percent")
        if isinstance(p, (int, float)):
            percent = float(p)
        cur_s = str(total.get("cur") or "")
        tot_s = str(total.get("total") or "")

    score = str(codex.get("codex_score") or "")
    star_uri = _svg_uri(STAR_SVG)

    # 环形进度
    p_val = percent if percent is not None else 0.0
    radius = 76
    circ = 2 * 3.141592653589793 * radius
    dash = circ * p_val / 100
    ring_svg = (
        '<svg class="ring-chart" viewBox="0 0 230 231" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="115" cy="115.5" r="76" fill="none" stroke="#f6efd8" stroke-width="48"/>'
        f'<circle cx="115" cy="115.5" r="76" fill="none" stroke="#d9a93a" stroke-width="48" '
        f'stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="butt" '
        'transform="rotate(-90 115 115.5)"/>'
        "</svg>"
    )

    percent_text = f"{p_val}%" if percent is not None else ""

    rows = []
    for item in rows_raw:
        if not isinstance(item, dict):
            continue
        c = int(item.get("cur") or 0)
        t = int(item.get("total") or 1)
        rows.append(
            f'<div class="codex-row">'
            f'<span>{item.get("name") or ""}</span>'
            f"<em>{c} / {t}</em>"
            f"</div>"
        )

    cats = []
    for item in rows_raw:
        if not isinstance(item, dict):
            continue
        c = int(item.get("cur") or 0)
        t = int(item.get("total") or 1)
        ctype = int(item.get("codex_type") or 0)
        pct = (c / t * 100) if t else 0
        color = BAR_COLORS.get(ctype, "#d2a436")
        icon_file = IMAGE_PATH / f"codex_{ctype}.png"
        icon_uri = _b64_file(icon_file, "image/png") if icon_file.exists() else star_uri
        cats.append(
            f'<div class="category">'
            f'<div class="category-main">'
            f'<img class="category-icon" src="{icon_uri}" alt="">'
            f'<div class="category-copy">'
            f'<div class="category-name">{item.get("name") or ""}</div>'
            f'<span class="category-count">{c} / {t}</span>'
            f"</div></div>"
            f'<div class="bar"><i style="width:{pct:.1f}%;background:{color}"></i></div>'
            f"</div>"
        )

    count_line = ""
    if cur_s and tot_s:
        count_line = f'<div class="codex-row"><span>已收集</span><em>{int(cur_s):,} / {int(tot_s):,}</em></div>'
    score_line = (
        f'<div class="codex-row"><span>万象收藏值</span><em>{score}</em></div>' if score else ""
    )

    return (
        '<div class="codex">'
        '<div class="section-title">'
        f'<img class="star" src="{star_uri}" alt="">'
        '<span class="section-name">万象收藏</span>'
        "</div>"
        '<div class="codex-summary">'
        f'<div class="ring">{ring_svg}'
        f'<div class="ring-hole"><span class="ring-percent">{percent_text}</span>'
        f'<span class="ring-caption">收集度</span></div></div>'
        f'<div class="codex-rows">{count_line}{score_line}'
        '<div class="codex-tip">*继续探索星海，解锁更多万象收藏吧~</div>'
        "</div></div>"
        '<div class="split"></div>'
        f'<div class="categories">{"".join(cats)}</div>'
        '<div class="updated">图鉴数据可能存在更新延迟，请以游戏内实际显示为准哦~</div>'
        "</div>"
    )


async def build_html(
    role: RoleInfo,
    uid: str,
    codex: Dict[str, object],
    npcs: List[NpcItem],
) -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    avatar_uri = await _resolve_image(
        role["avatar"], f"role_{uid}", _img_uri("neighbor-avatar.png")
    )

    html = template
    html = html.replace("__FONT__", _b64_file(FONT_PATH, "font/ttf"))
    html = html.replace("__PAGE_TOP__", _img_uri("page-top.png"))
    html = html.replace("__PAGE_REPEAT__", _img_uri("page-repeat.png"))
    html = html.replace("__CARD_BG__", _img_uri("card-bg.png"))
    html = html.replace("__BG_PLANET__", _img_uri("planet.png"))
    html = html.replace("__BG_STATS__", _img_uri("stats.png"))
    html = html.replace("__BG_SECTION__", _img_uri("section.png"))
    html = html.replace("__BG_CODEXROW__", _img_uri("codexrow.png"))
    html = html.replace("__BG_CATEGORY__", _img_uri("category.png"))
    html = html.replace("__GALAXY_ICON__", _img_uri("galaxy.png"))
    html = html.replace("__AVATAR__", avatar_uri)
    html = html.replace("__NICKNAME__", role["nickname"])
    html = html.replace("__UID__", f"UID：{uid}")
    html = html.replace("__GALAXY__", f"{role['galaxy_name']}星系")
    html = html.replace("__PLANET__", f"{role['main_land_name']}星")
    html = html.replace("__DAYS__", str(role["cumulative_login_days"]))
    html = html.replace("__TREE__", str(role["planet_tree_level"]))
    html = html.replace("__SCORE__", "-")
    html = html.replace("__NEIGHBORS__", await _render_neighbors(npcs))
    html = html.replace("__CODEX__", _render_codex(codex))
    return html


CHROME_ENV = "PPUID_CHROMIUM_PATH"

LAUNCH_ARGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--font-render-hinting=none",
    "--disable-lcd-text",
    "--force-color-profile=srgb",
]

BROWSER_ROOT_ENV = "PLAYWRIGHT_BROWSERS_PATH"
_DEFAULT_BROWSER_ROOT = "/ms-playwright"


def _scan_installed_chromium() -> Optional[str]:
    """扫描已安装的 chromium，返回可执行文件路径。

    playwright 把浏览器 revision 绑死在自身版本上，容器里常见「包装好了、
    浏览器还是旧 revision」的错配。此时默认 launch 会直接报 Executable
    doesn't exist，因此这里退一步复用已有的那个版本。
    """
    root = Path(os.environ.get(BROWSER_ROOT_ENV, _DEFAULT_BROWSER_ROOT))
    if not root.is_dir():
        return None

    candidates: List[Path] = []
    patterns = (
        "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
        "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell.exe",
        "chromium-*/chrome-*/chrome",
        "chromium-*/chrome-*/chrome.exe",
    )
    for pattern in patterns:
        candidates.extend(p for p in root.glob(pattern) if p.is_file())

    if not candidates:
        return None

    def _revision(path: Path) -> int:
        for part in path.parts:
            _, _, rev = part.rpartition("-")
            if rev.isdigit():
                return int(rev)
        return 0

    candidates.sort(key=_revision, reverse=True)
    return str(candidates[0])


async def _launch_browser(p: "Playwright") -> "Browser":
    override = os.environ.get(CHROME_ENV, "").strip()
    if override:
        return await p.chromium.launch(headless=True, args=LAUNCH_ARGS, executable_path=override)

    try:
        return await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
    except PlaywrightError as e:
        fallback = _scan_installed_chromium()
        if fallback is None:
            raise RuntimeError(
                "无法启动浏览器，且没有找到任何已安装的 chromium。"
                "请在运行环境执行：playwright install chromium"
            ) from e
        logger.warning(f"[PPUID] 默认浏览器不可用，改用 {fallback}")
        return await p.chromium.launch(headless=True, args=LAUNCH_ARGS, executable_path=fallback)


async def render_html(html: str) -> bytes:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await _launch_browser(p)
        page = await browser.new_page(
            viewport={"width": 750, "height": 1200},
            device_scale_factor=2,
        )
        await page.set_content(html, wait_until="load")
        await page.evaluate("() => document.fonts.ready")
        await page.wait_for_timeout(400)
        png = await page.screenshot(type="png", full_page=True)
        await browser.close()
        return png


async def render_card_from_cookie(user_id: str, bot_id: str) -> Optional[bytes]:
    account = await PPUIDAccount.get_active(user_id, bot_id)
    if account is None or not account.cookie:
        return None

    cookie = account.cookie
    client = HygClient(cookie)
    roles = await client.get_roles()
    if not roles:
        return None

    # 优先用绑定时记下的 UID，账号下有多个角色时避免取错
    role_meta = next(
        (r for r in roles if r["game_uid"] == account.pp_uid),
        roles[0],
    )
    uid = role_meta["game_uid"]
    region = role_meta["region"]
    logger.info(f"[PPUID] 角色 uid={uid} region={region}")

    role = await client.get_role_info(uid, region)
    if role is None:
        return None

    index = await client.get_index(uid, region) or {}
    npcs = await client.get_npc_list(uid, region)
    codex = index.get("codex") if isinstance(index.get("codex"), dict) else {}

    html = await build_html(role, uid, codex, npcs)
    return await render_html(html)
