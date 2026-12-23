#!/usr/bin/env python3
"""headline.py - title and section headings set in HS Luna Obscura (Headspace Agency, SIL OFL 1.1).
GitHub blocks custom fonts, so the letters are drawn as outlines. Run by hand, not in CI:
  uv run --with fonttools scripts/headline.py <path to HS_LunaObscura.ttf>
Writes assets/hero-luna-{theme}.svg and assets/heading-{name}-{theme}.svg."""

from __future__ import annotations

import html
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

TEXT = "RUPAL DAS: CLIENT SUCCESS & TECHNICAL OPERATIONS"
HEADINGS = {
    "about": "About Me",
    "systems": "Featured Systems",
    "college": "College Projects",
    "stack": "Technical Stack",
    "telemetry": "GitHub Activity",
}

BANDS = {  # top to bottom, (end offset %, colour)
    "dark": [(26.316, "#ECFCCB"), (36.842, "#D9F99D"), (57.895, "#A3E635"), (73.684, "#84CC16"), (100, "#4D7C0F")],
    "light": [(26.316, "#1A2E05"), (36.842, "#365314"), (57.895, "#3F6212"), (73.684, "#4D7C0F"), (100, "#65A30D")],
}
HEADING_COLOUR = {"dark": "#A3E635", "light": "#3F6212"}
W, PAD = 1600, 12  # px; the title is scaled to fill W minus padding
HEADING_CAP = 17  # px
BAND_SCROLL = 6.0  # seconds for the bands to scroll one letter height


def outline(font: TTFont, text: str, scale: float, x: float, baseline: float) -> tuple[str, float]:
    """Path data for text, and the x where it ends."""
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}")
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return pen.getCommands(), x


def svg(width: float, height: float, label: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" '
        f'height="{height:.0f}" role="img" aria-label="{html.escape(label)}">{body}</svg>\n'
    )


def headline(font: TTFont, theme: str) -> str:
    scale = (W - 2 * PAD) / outline(font, TEXT, 1, 0, 0)[1]
    cap = font["OS/2"].sCapHeight * scale
    d, _ = outline(font, TEXT, scale, PAD, PAD + cap)
    stops, prev = [], 0.0
    for end, colour in BANDS[theme]:
        stops += [f'<stop offset="{prev}%" stop-color="{colour}"/>', f'<stop offset="{end}%" stop-color="{colour}"/>']
        prev = end
    return svg(W, cap + 2 * PAD, TEXT, (
        f'<defs><linearGradient id="b" gradientUnits="userSpaceOnUse" spreadMethod="repeat" '
        f'x1="0" y1="{PAD}" x2="0" y2="{PAD + cap:.1f}">{"".join(stops)}'
        f'<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="0 {cap:.1f}" '
        f'dur="{BAND_SCROLL}s" repeatCount="indefinite"/></linearGradient></defs><path fill="url(#b)" d="{d}"/>'
    ))


def heading(font: TTFont, text: str, theme: str) -> str:
    d, end = outline(font, text, HEADING_CAP / font["OS/2"].sCapHeight, 0, HEADING_CAP + 3)
    return svg(end + 2, HEADING_CAP + 7, text, f'<path fill="{HEADING_COLOUR[theme]}" d="{d}"/>')


if __name__ == "__main__":
    font = TTFont(sys.argv[1])
    out = Path(__file__).resolve().parent.parent / "assets"
    for theme in BANDS:
        files = {f"hero-luna-{theme}.svg": headline(font, theme)}
        files |= {f"heading-{name}-{theme}.svg": heading(font, text, theme) for name, text in HEADINGS.items()}
        for name, text in files.items():
            ET.fromstring(text)  # self-check: well-formed XML
            (out / name).write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote assets/{name} ({len(text) / 1024:.1f} KB)")
