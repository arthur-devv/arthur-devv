#!/usr/bin/env python3
"""Render the profile header with its total-stars count, dark and light.

Sums stargazers across every public, non-fork repository owned by the user
and draws it after the SOFTWARE ENGINEER subtitle of assets/ui/header-*.svg
using JetBrains Mono outlines (stored in star-glyphs.json), writing the
result to assets/stats/header-*.svg.
Uses only the standard library. Exits non-zero, leaving the SVGs untouched,
if the GitHub API cannot be read.
"""
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "arthur-devv")
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "stats"
GLYPHS = json.loads((Path(__file__).with_name("star-glyphs.json")).read_text())

THEMES = {
    "dark": {"accent": "#b4a0e0", "fg": "#e6edf3", "muted": "#9198a1"},
    "light": {"accent": "#6f58b8", "fg": "#1f2328", "muted": "#59636e"},
}
SIZE = 17  # px, same as the SOFTWARE ENGINEER subtitle
BASELINE = 156.17  # subtitle baseline in the header
SUBTITLE_END = 236.17  # right edge of the SOFTWARE ENGINEER outline
GAP = 15  # space either side of the divider, as between square and subtitle
SPACING = 2.6  # subtitle tracking
TEMPLATE_DIR = ROOT / "assets" / "ui"


def total_stars(user: str) -> int:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-star-count"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    total, page, seen = 0, 1, 0
    while True:
        url = f"https://api.github.com/users/{user}/repos?type=owner&per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            repos = json.load(r)
        if not repos:
            break
        for repo in repos:
            seen += 1
            if not repo["fork"] and not repo["private"] and repo["owner"]["login"].lower() == user.lower():
                total += int(repo["stargazers_count"])
        page += 1
    if seen == 0:
        raise RuntimeError(f"no repositories returned for {user}")
    return total


def text_path(text: str, font: str, x: float, fill: str) -> tuple[str, float]:
    data = GLYPHS[font]
    scale = SIZE / data["upm"]
    advance = data["advance"] * scale + SPACING
    parts = []
    for ch in text:
        d = data["glyphs"][ch]
        if d:
            parts.append(
                f'<path transform="translate({x:.2f} {BASELINE}) scale({scale:g} -{scale:g})" d="{d}"/>'
            )
        x += advance
    return f'<g fill="{fill}">{"".join(parts)}</g>', x - SPACING


def star(cx: float, cy: float, r_out: float, r_in: float) -> str:
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def render(count: int, name: str, theme: dict) -> str:
    """Append divider, star and count to the static header SVG."""
    template = (TEMPLATE_DIR / f"header-{name}.svg").read_text()
    divider_x = SUBTITLE_END + GAP
    star_cx = divider_x + GAP + 6.2
    count_svg, x = text_path(f"{count:,}", "bold", star_cx + 6.2 + 12, theme["fg"])
    label_svg, _ = text_path("TOTAL STARS", "medium", x + 12.8, theme["muted"])
    extra = (
        f'<title>Arthur, software engineer, {count:,} total stars</title>'
        f'<rect x="{divider_x:.2f}" y="142.5" width="1" height="15" fill="{theme["muted"]}" opacity="0.45"/>'
        f'<polygon points="{star(star_cx, 150.4, 6.4, 2.8)}" fill="{theme["accent"]}" '
        f'stroke="{theme["accent"]}" stroke-width="0.9" stroke-linejoin="round"/>'
        f"{count_svg}{label_svg}\n"
    )
    head, tail = template.rsplit("</svg>", 1)
    return head + extra + "</svg>" + tail


def main() -> int:
    count = total_stars(USER)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = OUT_DIR / f"header-{name}.svg"
        svg = render(count, name, theme)
        if not path.exists() or path.read_text() != svg:
            path.write_text(svg)
    print(f"{USER}: {count} stars across owned public non-fork repositories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
