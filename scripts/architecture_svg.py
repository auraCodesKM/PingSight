"""Generate docs/architecture.svg as a hand-drawn, Excalidraw-style sketch: one broadcast clip to a 3D trajectory, in three lanes.

Laid out by hand; edit the coordinates below and rerun `python3 scripts/architecture_svg.py`.
Needs fonttools (`pip install fonttools`). Text is drawn as outlines in Virgil, Excalidraw's
handwriting font (SIL OFL, scripts/fonts/), so the SVG renders the same everywhere. Seeded, so reruns match.
"""

import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

NAME = "PingSight pipeline"
STROKE, FILL = "#e03131", "#ff8787"  # Excalidraw palette: stroke and hachure fill
W, H = 920, 412
BW, BH = 176, 58

LANES = [  # (label, y of the rule above the lane)
    ("2D perception · dashed = learned model from Kienzle et al.", 0),
    ("Geometry and physics · filled = added by PingSight", 150),
    ("Analytics and output", 300),
]

# id: (x, y, title, subtitle, style)
BOXES = {
    "video": (40, 52, "Broadcast clip", "one camera · MP4", ""),
    "frames": (260, 52, "Frame triplets", "t-1 · t · t+1", ""),
    "detect": (480, 52, "Ball + table", "2 models each", "dash"),
    "filter": (700, 52, "Agreement filter", "within 20 px · DBSCAN", ""),
    "calib": (700, 202, "Camera calibration", "DLT · LM · RANSAC", ""),
    "gate": (480, 202, "Geometry gate", "reject bad cameras", "acc"),
    "contacts": (260, 202, "Contacts", "bounce vs racket hit", "acc"),
    "fit": (40, 202, "Physics fit", "gravity arc per segment", "acc"),
    "zones": (40, 352, "Zones", "18 table zones", "acc"),
    "audit": (260, 352, "Physics audit", "flags implausible arcs", ""),
    "data": (480, 352, "Data", "trajectory · events", ""),
    "viz": (700, 352, "Visualizer", "frames · MP4 · 3D plot", ""),
}

# (points, label, label x, label y, anchor, accent)
WIRES = [
    ([(216, 81), (260, 81)], "", 0, 0, "middle", False),
    ([(436, 81), (480, 81)], "", 0, 0, "middle", False),
    ([(656, 81), (700, 81)], "", 0, 0, "middle", False),
    ([(788, 110), (788, 202)], "13 table keypoints", 780, 160, "end", False),
    ([(700, 231), (656, 231)], "", 0, 0, "middle", False),
    ([(480, 231), (436, 231)], "", 0, 0, "middle", False),
    ([(260, 231), (216, 231)], "", 0, 0, "middle", False),
    ([(128, 260), (128, 352)], "metric 3D arc", 136, 286, "start", True),
    ([(216, 381), (260, 381)], "", 0, 0, "middle", False),
    ([(436, 381), (480, 381)], "", 0, 0, "middle", False),
    ([(656, 381), (700, 381)], "", 0, 0, "middle", False),
]


FONT = Path(__file__).resolve().parent / "fonts" / "Virgil.ttf"  # SIL OFL 1.1, see fonts/OFL.txt
INK, MUTED, PAPER = "#1e1e1e", "#5c5f66", "#ffffff"


class Hand:
    """Virgil text drawn as outlines, so the SVG needs no font on the reader's machine."""

    def __init__(self) -> None:
        font = TTFont(FONT)
        self.glyphs = font.getGlyphSet()
        self.cmap = font.getBestCmap()
        self.hmtx = font["hmtx"]
        self.upm = font["head"].unitsPerEm
        self.used: dict[str, str] = {}

    def width(self, text: str, size: float) -> float:
        return sum(self.hmtx[self.cmap[ord(c)]][0] for c in text) * size / self.upm

    def path(self, text: str, x: float, y: float, size: float, fill: str, anchor: str = "start") -> str:
        missing = [c for c in text if ord(c) not in self.cmap]
        assert not missing, f"Virgil has no glyph for {missing!r} in {text!r}"
        if anchor == "middle":
            x -= self.width(text, size) / 2
        elif anchor == "end":
            x -= self.width(text, size)
        s = size / self.upm
        uses, adv = [], 0
        for c in text:
            name = self.cmap[ord(c)]
            if c != " ":
                gid = self.used.setdefault(name, f"g{len(self.used)}")
                uses.append(f'<use href="#{gid}" x="{adv}"/>')
            adv += self.hmtx[name][0]
        return f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})">{"".join(uses)}</g>'

    def defs(self) -> str:
        """Each glyph once, in font units; text above reuses them."""
        out = []
        for name, gid in self.used.items():
            pen = SVGPathPen(self.glyphs, ntos=lambda v: str(round(v)))
            self.glyphs[name].draw(pen)
            out.append(f'<path id="{gid}" d="{pen.getCommands()}"/>')
        return f"<defs>{''.join(out)}</defs>"


def stroke(x1: float, y1: float, x2: float, y2: float, rnd: random.Random, rough: float = 1.0) -> str:
    """One rough.js-style stroke: a cubic that bows a little off the straight line."""
    length = math.hypot(x2 - x1, y2 - y1)
    off = min(1.6, length / 40) * rough
    bow = rough * min(length, 300) / 200

    def j() -> float:
        return rnd.uniform(-off, off)

    mx, my = bow * (y2 - y1) / max(length, 1), bow * (x1 - x2) / max(length, 1)
    d = rnd.uniform(0.2, 0.4)
    c1 = (x1 + (x2 - x1) * d + mx * 3 + j(), y1 + (y2 - y1) * d + my * 3 + j())
    c2 = (x1 + (x2 - x1) * 2 * d + mx * 3 + j(), y1 + (y2 - y1) * 2 * d + my * 3 + j())
    return (f"M{x1 + j():.1f} {y1 + j():.1f}C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} "
            f"{x2 + j():.1f} {y2 + j():.1f}")


def line(x1: float, y1: float, x2: float, y2: float, rnd: random.Random, color: str, width: float = 1.6,
         dash: str = "") -> str:
    """Two passes, like Excalidraw's default "artist" sloppiness."""
    d = stroke(x1, y1, x2, y2, rnd) + stroke(x1, y1, x2, y2, rnd, 0.6)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"{da}/>'


def box(x: float, y: float, w: float, h: float, rnd: random.Random, color: str, fill: str, dash: str,
        clip: str) -> list[str]:
    out = []
    if fill:  # hachure at -41 degrees, Excalidraw's default fill
        out.append(f'<clipPath id="{clip}"><rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 4}"/></clipPath>')
        hatch = "".join(stroke(x + i, y + h + 4, x + i + h * 1.15, y - 4, rnd, 0.5) for i in range(-int(h * 1.15), int(w), 13))
        out.append(f'<path d="{hatch}" clip-path="url(#{clip})" fill="none" stroke="{fill}" stroke-width="1.2" stroke-opacity="0.75"/>')
    o = 3  # corners overshoot, as a hand-drawn rectangle does
    for a, b in [((x - o, y), (x + w + o, y)), ((x + w, y - o), (x + w, y + h + o)),
                 ((x + w + o, y + h), (x - o, y + h)), ((x, y + h + o), (x, y - o))]:
        out.append(line(*a, *b, rnd, color, 1.8, dash))
    return out


def svg() -> str:
    rnd = random.Random(7)
    hand = Hand()
    h = max([H] + [y + BH + 26 for _, y, *_ in BOXES.values()] + [y + 22 for pts, *_ in WIRES for _, y in pts])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
           f'aria-label="{NAME}">', f'<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>']
    for _, y in LANES:
        if y:
            out.append(line(24, y, W - 24, y, rnd, "#c9ccd1", 1.2, "5 7"))
    for i, (x, y, title, sub, style) in enumerate(BOXES.values()):
        accent = style == "acc"
        out += box(x, y, BW, BH, rnd, STROKE if accent else INK, FILL if accent else "", "7 6" if style == "dash" else "",
                   f"h{i}")
    for pts, label, lx, ly, anchor, acc in WIRES:
        color = STROKE if acc else "#495057"
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out.append(line(ax, ay, bx, by, rnd, color, 1.6))
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        ang = math.atan2(by - ay, bx - ax)
        for turn in (2.65, -2.65):  # arrowhead: two short strokes
            out.append(line(bx, by, bx + 11 * math.cos(ang + turn), by + 11 * math.sin(ang + turn), rnd, color, 1.6))
        if label:
            w = hand.width(label, 14)
            left = {"start": lx, "middle": lx - w / 2, "end": lx - w}[anchor]
            out.append(f'<rect x="{left - 3:.1f}" y="{ly - 12}" width="{w + 6:.1f}" height="17" fill="{PAPER}"/>')
            out.append(hand.path(label, lx, ly, 14, MUTED, anchor))
    for label, y in LANES:
        w = hand.width(label, 15)
        out.append(f'<rect x="36" y="{y + 16}" width="{w + 8:.1f}" height="19" fill="{PAPER}"/>')
        out.append(hand.path(label, 40, y + 30, 15, MUTED))
    for x, y, title, sub, _ in BOXES.values():
        ts = min(19.0, (BW - 22) / max(hand.width(title, 1), 1))
        ss = min(14.5, (BW - 22) / max(hand.width(sub, 1), 1))
        assert ts >= 14 and ss >= 11, f"text too long for its box: {title!r} / {sub!r}"
        out.append(hand.path(title, x + 12, y + 25, ts, INK))
        out.append(hand.path(sub, x + 12, y + 45, ss, MUTED))
    out.append(hand.defs())
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    Path(__file__).resolve().parent.parent.joinpath("docs/architecture.svg").write_text(svg())
