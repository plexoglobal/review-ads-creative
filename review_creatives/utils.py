from __future__ import annotations

import html
import re
from urllib.parse import urljoin


SPACE_RE = re.compile(r"\s+")
HEX_COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}\b")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return SPACE_RE.sub(" ", html.unescape(value)).strip()


def absolute_url(base_url: str, maybe_url: str | None) -> str | None:
    if not maybe_url:
        return None
    maybe_url = maybe_url.strip()
    if maybe_url.startswith("//"):
        return "https:" + maybe_url
    return urljoin(base_url, maybe_url)


def clamp_text(value: str, max_chars: int) -> str:
    value = clean_text(value)
    if len(value) <= max_chars:
        return value
    return value[: max_chars - 1].rsplit(" ", 1)[0] + "..."


def extract_hex_colors(raw: str, limit: int = 12) -> list[str]:
    seen: set[str] = set()
    colors: list[str] = []
    for match in HEX_COLOR_RE.finditer(raw):
        color = normalize_hex(match.group(0))
        if color not in seen and not is_near_white_or_black(color):
            seen.add(color)
            colors.append(color)
            if len(colors) >= limit:
                break
    return colors


def normalize_hex(color: str) -> str:
    color = color.lower()
    if len(color) == 4:
        color = "#" + "".join(ch * 2 for ch in color[1:])
    return color


def is_near_white_or_black(color: str) -> bool:
    r, g, b = hex_to_rgb(color)
    return max(r, g, b) > 242 or max(r, g, b) < 24


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = normalize_hex(color).lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def readable_text_color(background: str) -> str:
    r, g, b = hex_to_rgb(background)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "#111827" if luminance > 0.62 else "#ffffff"
