# Requires: npm install @fontsource/bricolage-grotesque (font path below), pip install fonttools brotli

import math, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

FONT = "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-800-normal.woff2"
f = TTFont(FONT)
gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f["head"].unitsPerEm
hmtx = f["hmtx"]

BLUE, CREAM, ORANGE, LEMON, RED, BLACK = "#2457E6", "#FFF5DF", "#FF8733", "#FFD84D", "#E63946", "#211A18"

def glyph(ch):
    name = cmap[ord(ch)]
    pen = SVGPathPen(gs); gs[name].draw(pen)
    return pen.getCommands(), hmtx[name][0]

def cap_path(cx, cy, r_out, r_in, teeth=21):
    pts = []
    for i in range(teeth * 2):
        a = math.pi * i / teeth - math.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append(f"{cx + r*math.cos(a):.1f},{cy + r*math.sin(a):.1f}")
    return "M" + " L".join(pts) + " Z"

cap_h = 0.70 * upm  # approx cap height region in font units
def wordmark(color, cap_fill, cap_ring, chart, bubble_cols, tracking=-30, mono=False):
    x, parts = 0, []
    text = "FIZZONOMICS"
    used_cap = False
    for ch in text:
        if ch == "O" and not used_cap:
            used_cap = True
            w = 760
            cx, cy = x + w/2, cap_h/2
            ro, ri = 360, 318
            if mono:
                parts.append(f'<path d="{cap_path(cx, cy, ro-14, ri-14)}" fill="none" stroke="{cap_ring}" stroke-width="44" stroke-linejoin="round"/>')
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="246" fill="none" stroke="{cap_ring}" stroke-width="34"/>')
            else:
                parts.append(f'<path d="{cap_path(cx, cy, ro, ri)}" fill="{cap_ring}"/>')
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="268" fill="{cap_fill}"/>')
            # small rising chart inside the cap
            pts = [(-170, -90), (-70, -20), (10, -60), (150, 110)]
            d = "M" + " L".join(f"{cx+a},{cy+b}" for a, b in pts)
            parts.append(f'<path d="{d}" fill="none" stroke="{chart}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>')
            parts.append(f'<path d="M{cx+60},{cy+120} L{cx+165},{cy+125} L{cx+160},{cy+20}" fill="none" stroke="{chart}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>')
            # bubbles rising above the cap
            for (bx, by, br), col in zip([(cx-120, cy+470, 60), (cx+40, cy+610, 42), (cx+170, cy+480, 30)], bubble_cols):
                parts.append(f'<circle cx="{bx}" cy="{by}" r="{br}" fill="none" stroke="{col}" stroke-width="22"/>')
            x += w + tracking
            continue
        d, adv = glyph(ch)
        parts.append(f'<path transform="translate({x},0)" d="{d}" fill="{color}"/>')
        x += adv + tracking
    # full stop as a bubble
    parts.append(f'<circle cx="{x+110}" cy="{90}" r="90" fill="{bubble_cols[0] if not mono else color}"/>')
    width = x + 240
    return parts, width

def svg(parts, width, bg=None, pad=80, top=1120):
    h = top + 300  # glyphs sit on baseline 0 with y-up; we flip
    body = "\n  ".join(parts)
    bgr = f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ""
    W = width + 2*pad; H = top + 150
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Fizzonomics">'
            f'<title>Fizzonomics</title>{bgr}<g transform="translate({pad},{top}) scale(1,-1)">\n  {body}\n</g></svg>')

# colour version: Electric Blue letters, orange/lemon cap
p, w = wordmark(BLUE, LEMON, ORANGE, BLUE, [ORANGE, BLUE, RED])
open("out/fizzonomics-wordmark.svg", "w", encoding="utf-8").write(svg(p, w))
p, w = wordmark(BLACK, "none", BLACK, BLACK, [BLACK]*3, mono=True)
open("out/fizzonomics-wordmark-mono.svg", "w", encoding="utf-8").write(svg(p, w))
p, w = wordmark(CREAM, BLUE, LEMON, CREAM, [LEMON, CREAM, ORANGE])
open("out/fizzonomics-wordmark-reverse.svg", "w", encoding="utf-8").write(svg(p, w, bg=BLUE))
print("ok", w)
