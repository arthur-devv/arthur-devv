#!/usr/bin/env python3
"""Render the profile's total-stars line as dark and light SVGs.

Sums stargazers across every public, non-fork repository owned by the user
and draws the result with JetBrains Mono outlines (stored in
star-glyphs.json) so it matches the other outlined-text assets in the README.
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
SIZE = 14  # px, same as the section labels
BASELINE = 16.2
COUNT_SPACING = 0.6  # extra px between digits
LABEL_SPACING = 2.2  # same tracking as the section labels
WIDTH, HEIGHT = 200, 22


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


def text_path(text: str, font: str, x: float, fill: str, spacing: float) -> tuple[str, float]:
    data = GLYPHS[font]
    scale = SIZE / data["upm"]
    advance = data["advance"] * scale + spacing
    parts = []
    for ch in text:
        d = data["glyphs"][ch]
        if d:
            parts.append(
                f'<path transform="translate({x:.2f} {BASELINE}) scale({scale:g} -{scale:g})" d="{d}"/>'
            )
        x += advance
    return f'<g fill="{fill}">{"".join(parts)}</g>', x - spacing


def star(cx: float, cy: float, r_out: float, r_in: float) -> str:
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def render(count: int, theme: dict) -> str:
    label = f"{count:,}"
    count_svg, x = text_path(label, "bold", 17.6, theme["fg"], COUNT_SPACING)
    label_svg, _ = text_path("TOTAL STARS", "medium", x + 8.4, theme["muted"], LABEL_SPACING)
    title = f"{label} total stars"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f'<polygon points="{star(5.5, 11.4, 5.6, 2.45)}" fill="{theme["accent"]}" stroke="{theme["accent"]}" '
        f'stroke-width="0.8" stroke-linejoin="round"/>'
        f"{count_svg}{label_svg}</svg>\n"
    )


def main() -> int:
    count = total_stars(USER)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = OUT_DIR / f"stars-{name}.svg"
        svg = render(count, theme)
        if not path.exists() or path.read_text() != svg:
            path.write_text(svg)
    print(f"{USER}: {count} stars across owned public non-fork repositories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
