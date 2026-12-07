"""Shared helpers for the Sol City 2.0 tiles and backgrounds (level 3's redesign): the
sign faces, neon lettering, foliage, timber, flames and wrap-around drawing. The GBA
colour snapping, pixel primitives, palette packer and stamp sheet writer are Satoshi
Canyon's daykit, imported read-only.

Used by draw-tiles.py and draw-backgrounds.py. Pillow only; nothing is random without a
seed.
"""

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "satoshi-canyon"))

from daykit import (CLEAR, COLS, T, C, Sheet, Stamp, bayer, bgr, blit, canvas, contact_sheet,  # noqa: E402,F401
                    disc, dot, get, hash01, hline, line, new, outline, oval, pack, picture_cost,
                    poly, rect, vline)

WHITE = C("#fffcf4")


# --------------------------------------------------------------------------------------
# Lettering. DECO is the sign face (9 rows, two-pixel stems), BIG the poster face of the
# great gates (13 rows, three-pixel stems), TINY the small print (3x5).

def _glyphs(spec):
    return {k: v.split() for k, v in spec.items()}


DECO = _glyphs({
    "A": ".####. ##..## ##..## ##..## ###### ##..## ##..## ##..## ##..##",
    "B": "#####. ##..## ##..## ##..## #####. ##..## ##..## ##..## #####.",
    "C": ".####. ##..## ##.... ##.... ##.... ##.... ##.... ##..## .####.",
    "D": "####.. ##.##. ##..## ##..## ##..## ##..## ##..## ##.##. ####..",
    "E": "###### ##.... ##.... ##.... #####. ##.... ##.... ##.... ######",
    "F": "###### ##.... ##.... ##.... #####. ##.... ##.... ##.... ##....",
    "G": ".####. ##..## ##.... ##.... ##.### ##..## ##..## ##..## .#####",
    "H": "##..## ##..## ##..## ##..## ###### ##..## ##..## ##..## ##..##",
    "I": "#### .##. .##. .##. .##. .##. .##. .##. ####",
    "J": "..#### ....## ....## ....## ....## ....## ##..## ##..## .####.",
    "K": "##..## ##..## ##.##. ####.. ###... ####.. ##.##. ##..## ##..##",
    "L": "##... ##... ##... ##... ##... ##... ##... ##... #####",
    "M": "##....## ###..### ######## ##.##.## ##.##.## ##....## ##....## ##....## ##....##",
    "N": "##...## ###..## ###..## ####.## ##.#### ##..### ##..### ##...## ##...##",
    "O": ".####. ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.",
    "P": "#####. ##..## ##..## ##..## #####. ##.... ##.... ##.... ##....",
    "Q": ".####. ##..## ##..## ##..## ##..## ##..## ##.### ##.##. .###.#",
    "R": "#####. ##..## ##..## ##..## #####. ####.. ##.##. ##..## ##..##",
    "S": ".##### ##.... ##.... ##.... .####. ....## ....## ....## #####.",
    "T": "###### ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##..",
    "U": "##..## ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.",
    "V": "##..## ##..## ##..## ##..## ##..## ##..## .####. .####. ..##..",
    "W": "##....## ##....## ##....## ##....## ##.##.## ##.##.## ######## ###..### ##....##",
    "X": "##..## ##..## .####. ..##.. ..##.. ..##.. .####. ##..## ##..##",
    "Y": "##..## ##..## ##..## .####. ..##.. ..##.. ..##.. ..##.. ..##..",
    "Z": "###### ....## ....## ...##. ..##.. .##... ##.... ##.... ######",
    "0": ".####. ##..## ##..## ##.### ###.## ##..## ##..## ##..## .####.",
    "1": "..##.. .###.. ####.. ..##.. ..##.. ..##.. ..##.. ..##.. ######",
    "2": ".####. ##..## ....## ....## ...##. ..##.. .##... ##.... ######",
    "3": ".####. ##..## ....## ....## ..###. ....## ....## ##..## .####.",
    "4": "...##. ..###. .####. ##.##. ##.##. ###### ...##. ...##. ...##.",
    "5": "###### ##.... ##.... #####. ....## ....## ....## ##..## .####.",
    "7": "###### ....## ....## ...##. ...##. ..##.. ..##.. ..##.. ..##..",
    "!": "## ## ## ## ## ## .. ## ##",
    "-": "..... ..... ..... ..... ##### ..... ..... ..... .....",
    ".": ".. .. .. .. .. .. .. ## ##",
    "'": "## ## #. .. .. .. .. .. ..",
    "+": "...... ...... ..##.. ..##.. ###### ..##.. ..##.. ...... ......",
    "<": "....... ...#... ..##... .###### ####### .###### ..##... ...#... .......",
    ">": "....... ...#... ...##.. ######. ####### ######. ...##.. ...#... .......",
    "^": "...#... ..###.. .#####. ####### ..###.. ..###.. ..###.. ..###.. ..###..",
    "v": "..###.. ..###.. ..###.. ..###.. ..###.. ####### .#####. ..###.. ...#...",
    " ": "... ... ... ... ... ... ... ... ...",
})

BIG = _glyphs({
    "J": "..##### ..##### ....##. ....##. ....##. ....##. ....##. ....##. ....##. ##..##. ##..##. ######. .####..",
    "U": "##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ####### .#####.",
    "R": "######. ####### ##...## ##...## ##...## ####### ######. ##.##.. ##.##.. ##..##. ##..##. ##...## ##...##",
    "A": ".#####. ####### ##...## ##...## ##...## ##...## ####### ####### ##...## ##...## ##...## ##...## ##...##",
    "S": ".###### ####### ##..... ##..... ##..... ######. .###### .....## .....## .....## .....## ####### ######.",
    "I": "#### #### .##. .##. .##. .##. .##. .##. .##. .##. .##. #### ####",
    "C": ".#####. ####### ##...## ##..... ##..... ##..... ##..... ##..... ##..... ##..... ##...## ####### .#####.",
    "Z": "####### ####### .....## .....## ....##. ...##.. ...##.. ..##... .##.... ##..... ##..... ####### #######",
    "O": ".#####. ####### ##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ##...## ####### .#####.",
    "E": "####### ####### ##..... ##..... ##..... ######. ######. ##..... ##..... ##..... ##..... ####### #######",
    "X": "##...## ##...## ##...## .##.##. .##.##. ..###.. ..###.. ..###.. .##.##. .##.##. ##...## ##...## ##...##",
    "T": "###### ###### ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##..",
    " ": "... ... ... ... ... ... ... ... ... ... ... ... ...",
})

TINY = _glyphs({
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.",
    "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#",
    "I": "### .#. .#. .#. ###", "J": "..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###",
    "M": "#.# ### ### #.# #.#", "N": "##. #.# #.# #.# #.#", "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..",
    "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.", "U": "#.# #.# #.# #.# ###",
    "V": "#.# #.# #.# #.# .#.", "W": "#.# #.# ### ### #.#", "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.",
    "Z": "### ..# .#. #.. ###", "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###",
    "3": "##. ..# .#. ..# ##.", "5": "### #.. ##. ..# ##.", "!": ".#. .#. .#. ... .#.", "-": "... ... ### ... ...",
    "$": ".## ##. .#. .## ##.", " ": ".. .. .. .. ..",
})


def text_width(s, font=DECO, gap=1):
    return sum(len(font[ch][0]) + gap for ch in s) - gap


def text_mask(s, font=DECO, gap=1):
    """The set of pixels of a line of text, with its top-left at (0, 0)."""
    cells, x = set(), 0
    for ch in s:
        glyph = font[ch]
        for gy, row in enumerate(glyph):
            for gx, v in enumerate(row):
                if v == "#":
                    cells.add((x + gx, gy))
        x += len(glyph[0]) + gap
    return cells


def text(img, x, y, s, c, font=DECO, shadow=None, gap=1):
    cells = text_mask(s, font, gap)
    if shadow:
        for cx, cy in cells:
            dot(img, x + cx + 1, y + cy + 1, shadow)
    for cx, cy in cells:
        dot(img, x + cx, y + cy, c)
    return text_width(s, font, gap)


def banded(img, x, y, s, bands, font=BIG, edge=None, gap=2, drop=None):
    """Letters filled with horizontal colour bands (bands[row]), ringed with `edge` and
    dropped `drop` pixels down in the same colour (a thick painted shadow)."""
    cells = text_mask(s, font, gap)
    if edge:
        ring = {(cx + dx, cy + dy) for cx, cy in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if drop:
            ring |= {(cx, cy + drop) for cx, cy in ring}
        for cx, cy in ring:
            dot(img, x + cx, y + cy, edge)
    for cx, cy in cells:
        dot(img, x + cx, y + cy, bands[min(cy, len(bands) - 1)])
    return text_width(s, font, gap)


def neon(img, x, y, s, core, tube, halo=None, font=DECO, gap=3):
    """Glass tube lettering: a pale core, a saturated edge and (over a dark board) a dim
    halo one pixel further out."""
    cells = text_mask(s, font, gap)
    ring = {(cx + dx, cy + dy) for cx, cy in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - cells
    if halo:
        outer = {(cx + dx, cy + dy) for cx, cy in ring for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - ring - cells
        for cx, cy in outer:
            if (cx + cy) % 2 == 0:
                dot(img, x + cx, y + cy, halo)
    for cx, cy in ring:
        dot(img, x + cx, y + cy, tube)
    for cx, cy in cells:
        dot(img, x + cx, y + cy, core)
    return text_width(s, font, gap)


# --------------------------------------------------------------------------------------
# Boards and small parts.

def board(img, x0, y0, x1, y1, face, light, dark, o, notch=True, rivet=None):
    """A painted signboard: outline, a lit top, a shaded bottom, notched corners."""
    rect(img, x0, y0, x1, y1, o)
    rect(img, x0 + 1, y0 + 1, x1 - 1, y1 - 1, face)
    hline(img, x0 + 1, x1 - 1, y0 + 1, light)
    vline(img, x0 + 1, y0 + 1, y1 - 1, light)
    hline(img, x0 + 2, x1 - 1, y1 - 1, dark)
    vline(img, x1 - 1, y0 + 2, y1 - 1, dark)
    if notch:
        for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                dot(img, x + sx * dx, y + sy * dy, CLEAR)
            dot(img, x + sx, y + sy, o)
            dot(img, x + sx * 2, y, o)
            dot(img, x, y + sy * 2, o)
    if rivet:
        for x, y in ((x0 + 3, y0 + 3), (x1 - 3, y0 + 3), (x0 + 3, y1 - 3), (x1 - 3, y1 - 3)):
            dot(img, x, y, rivet)


def frame(img, x0, y0, x1, y1, c):
    hline(img, x0, x1, y0, c)
    hline(img, x0, x1, y1, c)
    vline(img, x0, y0, y1, c)
    vline(img, x1, y0, y1, c)


def tube(img, x0, y0, x1, y1, ramp, vertical=True):
    """A round bar (pole, log, pipe) of a (dark, mid, light) ramp, lit just off one side."""
    dark, mid, light = ramp
    if vertical:
        w = x1 - x0 + 1
        for x in range(x0, x1 + 1):
            k = (x - x0 + 0.5) / w
            c = mid
            if 0.15 <= k < 0.4:
                c = light
            elif k >= 0.68:
                c = dark
            vline(img, x, y0, y1, c)
    else:
        h = y1 - y0 + 1
        for y in range(y0, y1 + 1):
            k = (y - y0 + 0.5) / h
            c = mid
            if 0.15 <= k < 0.4:
                c = light
            elif k >= 0.68:
                c = dark
            hline(img, x0, x1, y, c)


def bezier(p0, p1, p2, n=64):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def frond(img, p0, p1, p2, width, upper, lower, rib=None, notch=5, edge=None):
    """A feathered leaf along a curve: `upper` above the midrib, `lower` below, with slits
    cut every `notch` pixels. Drawn on its own layer so it can carry its outline."""
    layer = new(img.width, img.height)
    pts = bezier(p0, p1, p2, 96)
    length = 0.0
    prev = pts[0]
    marks = []
    for i, p in enumerate(pts):
        length += math.hypot(p[0] - prev[0], p[1] - prev[1])
        prev = p
        q = pts[min(i + 1, len(pts) - 1)]
        r = pts[max(i - 1, 0)]
        dx, dy = q[0] - r[0], q[1] - r[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        if ny > 0 or (ny == 0 and nx > 0):
            nx, ny = -nx, -ny
        marks.append((p, (nx, ny), (dx / d, dy / d), i / (len(pts) - 1), length))
    for p, n, tg, t, ln in marks:
        half = width * math.sin(math.pi * min(1.0, 0.12 + t * 0.88)) ** 0.8
        cut = notch and (int(ln) % notch) >= notch - 1
        for side, col in ((1, upper), (-1, lower)):
            reach = half * (0.45 if cut else 1.0)
            k = 0.0
            while k <= reach:
                # The leaflets sweep towards the tip.
                x = p[0] + n[0] * side * k + tg[0] * k * 0.7
                y = p[1] + n[1] * side * k + tg[1] * k * 0.7
                dot(layer, int(round(x)), int(round(y)), col)
                dot(layer, int(x), int(y), col)
                k += 0.5
    if rib:
        for p, *_ in marks[:-10]:
            dot(layer, int(round(p[0])), int(round(p[1])), rib)
    if edge:
        outline(layer, edge)
    blit(img, layer, 0, 0)


def leaf(img, base, tip, width, light, dark, rib, edge):
    """A broad pointed leaf from base to tip, two-tone about its midrib."""
    layer = new(img.width, img.height)
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    if ny > 0:
        nx, ny = -nx, -ny
    left, right = [], []
    for i in range(13):
        t = i / 12
        half = width * math.sin(math.pi * min(1, t * 0.9 + 0.05)) * (1 - 0.25 * t)
        cx, cy = bx + dx * t, by + dy * t
        left.append((cx + nx * half, cy + ny * half))
        right.append((cx - nx * half, cy - ny * half))
    poly(layer, left + [(tx, ty), (bx, by)], light)
    poly(layer, right + [(tx, ty), (bx, by)], dark)
    line(layer, bx, by, bx + dx * 0.85, by + dy * 0.85, rib)
    for i in (3, 6, 8):
        t = i / 12
        cx, cy = bx + dx * t, by + dy * t
        line(layer, cx, cy, cx + dx * 0.16 + nx * width * 0.6, cy + dy * 0.16 + ny * width * 0.6, rib)
    outline(layer, edge)
    blit(img, layer, 0, 0)


def flame(img, cx, base, w, h, cols, lean=0, edge=None):
    """A flame standing on `base`: cols = (outer, mid, inner, core)."""
    layer = new(img.width, img.height)
    shapes = ((1.0, 1.0, cols[0]), (0.74, 0.8, cols[1]), (0.48, 0.6, cols[2]), (0.24, 0.36, cols[3]))
    for sw, sh, c in shapes:
        ww, hh = w * sw / 2, h * sh
        pts = [(cx - ww * 0.6, base), (cx - ww, base - hh * 0.28), (cx - ww * 0.7, base - hh * 0.55),
               (cx - ww * 0.75, base - hh * 0.74), (cx - ww * 0.25, base - hh * 0.6), (cx + lean * sw, base - hh),
               (cx + ww * 0.3, base - hh * 0.62), (cx + ww * 0.85, base - hh * 0.7), (cx + ww * 0.75, base - hh * 0.45),
               (cx + ww, base - hh * 0.26), (cx + ww * 0.6, base)]
        poly(layer, pts, c)
    if edge:
        outline(layer, edge)
    blit(img, layer, 0, 0)


def wrap_dot(img, x, y, c, wrap_y=False):
    if wrap_y:
        y %= img.height
    if 0 <= y < img.height:
        img.putpixel((int(x) % img.width, int(y)), c)


def wrap_rect(img, x0, y0, x1, y1, c, wrap_y=False):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            wrap_dot(img, x, y, c, wrap_y)


def wrap_blit(img, src, x, y, wrap_y=False):
    for yy in range(src.height):
        for xx in range(src.width):
            p = src.getpixel((xx, yy))
            if p[3]:
                wrap_dot(img, x + xx, y + yy, p, wrap_y)
