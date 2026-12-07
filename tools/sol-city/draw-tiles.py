#!/usr/bin/env python3
"""The tilesets of Sol City 2.0 (level 3's redesign): a day-bright Miami (sol-day), a
lush dinosaur park with towering timber gates (sol-jungle) and the bright interiors, from
aquarium tunnels to the Wormhole lab (sol-interior). First-pass art by script, as the
author asked; the author may repaint any file.

Writes (Pillow only, deterministic):
  project/generated/tilesets/sol-day.png
  project/generated/tilesets/sol-jungle.png
  project/generated/tilesets/sol-interior.png
  project/generated/tilesets/sol-city-manifest.json   every decor stamp of the three
  (with --docs DIR) DIR/<id>.json   the tileset documents (image + collision), to hand
                                    to the studio's write_document

Tiles 0-159 keep the tilegen block layout (8x5 blocks of 16 px, see the manifest), so a
block autotiler works unchanged. Decor stamps are appended below, packed 16 tiles wide.

    python3 tools/sol-city/draw-tiles.py [--force] [--docs DIR]
    python3 tools/sol-city/draw-tiles.py --contact DIR   # preview, writes nothing else

Files already there are left alone unless --force.
"""

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tilekit import (BIG, CLEAR, COLS, DECO, T, TINY, WHITE, C, Sheet, banded, bayer, bezier, blit, board,  # noqa: E402
                     canvas, contact_sheet, disc, dot, flame, frame, frond, get, hline, leaf, line, neon, new, outline,
                     oval, pack, poly, rect, text, text_mask, text_width, tube, vline)

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
GEN_TS = PROJECT / "generated" / "tilesets"


def ramp(*hexes):
    return [C(h) for h in hexes]


def solid(img, top=0, rows=None, cls="solid"):
    """A collision map marking every non-blank tile of the stamp's rows [top, top+rows)."""
    h, w = img.height // T, img.width // T
    rows = h - top if rows is None else rows
    out = {}
    for r in range(top, top + rows):
        for c in range(w):
            cell = img.crop((c * T, r * T, c * T + T, r * T + T))
            if any(p[3] for p in cell.get_flattened_data()):
                out[(r, c)] = cls
    return out


def oneway(img, row=0, cols=None):
    cols = range(img.width // T) if cols is None else cols
    return {(row, c): "oneway" for c in cols}


def hazard(w, h):
    return {(r, c): "hazard" for r in range(h) for c in range(w)}


# ======================================================================================
# Colours.

# -- sol-day ---------------------------------------------------------------------------
OUT = C("#381848")                                       # coloured outline, a deep plum
STONE = ramp("#903868", "#c45c6c", "#e48870", "#f8ac80")  # coral stone, darkest..light
PAVE = ramp("#e4a488", "#fcd4a4", "#fff0d4")             # sidewalk lo, mid, hi
TEAL = ramp("#087480", "#18b8b0", "#90f4dc")
PINK = ramp("#b01c70", "#f84c98", "#ffa8cc")
YEL = ramp("#d87c10", "#ffc428", "#fff080")
GRN = ramp("#146048", "#20a04c", "#68d840", "#c8f868")
WOOD = ramp("#602840", "#984830", "#cc7438", "#f0a850", "#ffd890")
CREAM = C("#ffecc0")
RED = ramp("#a01c40", "#ec3c54")
STEEL = ramp("#585488", "#908cb8", "#ccccec")
SAND = ramp("#c87860", "#eca870", "#fcd088", "#ffecb4")
SANDOUT = C("#883c54")
ORANGE = ramp("#d85028", "#ff9038")
SEA = ramp("#1058ac", "#188cd4", "#30c8dc", "#94f4e8")
TRUNK = ramp("#5c2840", "#944838", "#c87c40", "#f0b468")
LEAF = ramp("#0c5448", "#14904c", "#40cc40", "#b8f458")
FPINK = ramp("#b4608c", "#e088a8", "#f8acc0", "#ffd4dc")
FMINT = ramp("#4c9c90", "#78c4b0", "#a0e4c8", "#d4fce4")
FLAV = ramp("#8470bc", "#a894dc", "#c4b4f4", "#e4dcff")
FPEACH = ramp("#cc7c70", "#eca884", "#fcc89c", "#ffe8c8")
TRIM = ramp("#d8c0e0", "#fff8f0")
GLASS = ramp("#4880d0", "#6cc0f4", "#bcecff")
FGOLD = C("#f0ac40")
ND = ramp("#241050", "#44206c")                          # neon sign board
NPINK = ramp("#f8308c", "#ffbce4")
NCYAN = ramp("#10c8e0", "#c8fcff")
NYEL = ramp("#f8a810", "#fff8a8")
NMAG = C("#9c1c94")
NPUR = C("#8448e4")
NORG = C("#ff7028")
NGRN = C("#58f058")
BRICK = ramp("#783c60", "#a45868", "#c47470", "#dc9880")
WNAVY = ramp("#1c1050", "#302478", "#4c38a4", "#7458d0")
WCYAN = ramp("#0c88b4", "#28dce4", "#b4fcff")
WMAG = ramp("#9c1ca0", "#f440d4", "#ffacf4")

# -- sol-jungle ------------------------------------------------------------------------
JOUT = C("#14201c")
EARTH = ramp("#44242c", "#6c3c30", "#985834", "#c48448")
MOSS = ramp("#0c5434", "#20903c", "#64cc38", "#c8f460")
JLEAF = ramp("#0c4034", "#10704c", "#24a84c", "#68d040", "#c4f058")
JBACK = ramp("#183c40", "#205450", "#2c6c58", "#408868", "#5ca474")
BARK = ramp("#44202c", "#6c342c", "#a05430", "#d08038", "#f4b858")
IRON = ramp("#302840", "#585078", "#9490b0")
ROCKJ = ramp("#443850", "#6c6474", "#989098", "#c8beb0", "#ece4cc")
FIRE = ramp("#901828", "#e43418", "#ff800c", "#ffc41c", "#fff498")
SIGNY = ramp("#d89010", "#ffd820")
BLACK = C("#181020")
AMBER = ramp("#903800", "#d46800", "#fca010", "#ffd448", "#fff4ac")
BONE = ramp("#a08474", "#d8c098", "#f8ecc8")
JEEP = ramp("#245438", "#40844c", "#78bc58")
SKYG = C("#80d4f4")

# -- sol-interior ----------------------------------------------------------------------
IOUT = C("#1c1040")
TILE_ = ramp("#381c60", "#542c80", "#74409c", "#985cb8", "#c490d8")
MARBLE = ramp("#dcac98", "#fcdcb8", "#fff8e8")
GOLD = ramp("#b86c18", "#f4ac20", "#ffe468")
ALIL = ramp("#b4a0d4", "#ccb8e4", "#e0d0f4", "#f4ecff")
APNK = ramp("#dc98b4", "#f4b8c8", "#ffd8e0")
ATEAL = ramp("#7cb4c0", "#a0d4d8", "#ccf0ec")
CLUB = ramp("#1c0c40", "#2c185c", "#40247c", "#58349c")
AQST = ramp("#48587c", "#789cbc", "#b8d8e8", "#f0fcff")
AQUA = ramp("#0c88a8", "#24c8cc", "#a0f8ec")
CORAL = ramp("#a41c64", "#f04488", "#ff9cbc")
CORG = ramp("#c4441c", "#ff7c28", "#ffc058")
CGRN = ramp("#0c6c54", "#24b468", "#94f47c")
CPUR = ramp("#6c2ca4", "#b060e4")
HWOOD = ramp("#4c1c34", "#843430", "#bc5c34", "#e8984c")
HRED = ramp("#8c1840", "#dc2c54", "#ff7484")
IRED = C("#f04458")
IYEL = ramp("#d88c10", "#ffc830", "#fff488")
IPOOL = ramp("#1468bc", "#24ace0", "#6ce4ec", "#ccfcf8")

# ======================================================================================
# Tiles 0-159: the terrain blocks.

BLOCK_LAYOUT = [
    ["tl", "t", "tr", "pillar-top", "inner-tl", "inner-tr", "single", "t-alt"],
    ["l", "c", "r", "pillar", "inner-bl", "inner-br", "c-alt", "c-alt2"],
    ["bl", "b", "br", "pillar-bottom", "platform-l", "platform", "platform-r", "spikes"],
    ["tuft", "flower", "rock", "torch", "back", "back-alt", "window", "back-shadow"],
    ["slope-up", "slope-down", "gentle-up-1", "gentle-up-2", "gentle-down-1", "gentle-down-2", "stalactite", "vine"],
]

# The ground blocks' open sides.
OPEN = {
    "tl": "tl", "t": "t", "tr": "tr", "pillar-top": "tlr", "single": "tblr", "t-alt": "t",
    "l": "l", "c": "", "r": "r", "pillar": "lr", "c-alt": "", "c-alt2": "",
    "bl": "bl", "b": "b", "br": "br", "pillar-bottom": "blr",
    "inner-tl": "", "inner-tr": "", "inner-bl": "", "inner-br": "",
}


class Theme:
    """What the generic block painter needs: an outline, the interior's ramp (dark to
    light), the 8-row cap and the interiors."""

    def __init__(self, tid, out, body, cap_cols, interior, cap):
        self.id, self.out, self.body, self.capc = tid, out, body, cap_cols
        self.interior = interior  # fn(variant) -> 16x16
        self.cap = cap            # fn(alt) -> 16x8


def day_interior(variant=""):
    """Coral stone: two courses of big blocks, the joints half a block apart."""
    s0, s1, s2, s3 = STONE
    img = new(16, 16, s2)
    for y0, joint in ((0, 15), (8, 7)):
        hline(img, 0, 15, y0 + 7, s1)
        hline(img, 0, 15, y0, s3)
        vline(img, joint, y0, y0 + 7, s1)
        vline(img, (joint + 1) % 16, y0 + 1, y0 + 6, s3)
        dot(img, joint, y0 + 7, s0)
        dot(img, joint, y0, s2)
    # Pores of the stone.
    for x, y, c in ((3, 3, s1), (4, 3, s1), (3, 4, s3), (11, 2, s1), (12, 5, s1), (12, 6, s3), (2, 11, s1), (11, 12, s1), (12, 12, s1),
                    (11, 13, s3), (4, 13, s1)):
        dot(img, x, y, c)
    if variant == "alt":
        # A fossil shell pressed into a block.
        for x, y in ((11, 2), (12, 5), (12, 6)):
            dot(img, x, y, s2)
        for x, y in ((11, 2), (10, 3), (10, 4), (11, 5), (12, 5), (13, 4), (13, 3), (12, 3), (11, 4)):
            dot(img, x, y, s1)
        for x, y in ((11, 1), (12, 1), (9, 3), (10, 2)):
            dot(img, x, y, s3)
    if variant == "alt2":
        # A little art-deco inlay: a teal diamond.
        for x, y in ((11, 12), (12, 12), (11, 13)):
            dot(img, x, y, s2)
        for i, (a, b) in enumerate(((3, 4), (2, 5), (1, 6), (2, 5), (3, 4))):
            hline(img, a, b, 9 + i, TEAL[1])
        hline(img, 3, 4, 8, s1)
        dot(img, 3, 10, TEAL[2])
        dot(img, 2, 11, TEAL[2])
        hline(img, 3, 4, 14, TEAL[0])
    return img


def day_cap(alt=False):
    """A pale pavement slab over an art-deco tile band."""
    img = new(16, 8, PAVE[1])
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, PAVE[2])
    for x in (7, 15):
        vline(img, x, 1, 2, PAVE[0])
    for x in (2, 3, 11):
        dot(img, x, 2, PAVE[2])
    dot(img, 5, 3, PAVE[0])
    dot(img, 13, 2, PAVE[0])
    hline(img, 0, 15, 3, PAVE[0])
    hline(img, 0, 15, 4, TEAL[1])
    hline(img, 0, 15, 5, TEAL[1])
    for x in range(0, 16, 4):
        dot(img, x + 1, 4, TEAL[2])
        dot(img, x + 2, 5, WHITE)
        dot(img, x + 1, 5, TEAL[2])
        dot(img, x + 2, 4, TEAL[2])
    hline(img, 0, 15, 6, TEAL[0])
    hline(img, 0, 15, 7, OUT)
    if alt:
        # A pink terrazzo star set in the paving.
        for x, y in ((10, 1), (9, 2), (10, 2), (11, 2), (10, 3)):
            dot(img, x, y, PINK[1])
        dot(img, 10, 2, WHITE)
    return img


def torus_cells(seeds, size=16, sx_w=0.9, sy_w=1.1):
    def owner(x, y):
        best = None
        for i, (sx, sy) in enumerate(seeds):
            dx = min((x - sx) % size, (sx - x) % size)
            dy = min((y - sy) % size, (sy - y) % size)
            d = dx * dx * sx_w + dy * dy * sy_w
            if best is None or d < best[0]:
                best = (d, i)
        return best[1]

    return owner


def jungle_interior(variant=""):
    """Packed earth full of round stones."""
    e0, e1, e2, e3 = EARTH
    owner = torus_cells([(3, 3), (11, 2), (7, 9), (15, 8), (2, 13), (11, 13)])
    img = new(16, 16)
    for y in range(16):
        for x in range(16):
            i = owner(x, y)
            c = e2 if i in (0, 2, 5) else e1
            if owner((x + 1) % 16, y) != i or owner(x, (y + 1) % 16) != i:
                c = e0
            elif owner(x, (y - 1) % 16) != i or owner((x - 1) % 16, y) != i:
                c = e3 if i in (0, 2, 5) else e2
            img.putpixel((x, y), c)
    if variant == "alt":
        for x, y, c in ((2, 3, MOSS[1]), (3, 2, MOSS[2]), (3, 3, MOSS[1]), (4, 3, MOSS[1]), (4, 4, MOSS[0]), (11, 12, ROCKJ[2]),
                        (12, 12, ROCKJ[3]), (11, 13, ROCKJ[2]), (12, 13, ROCKJ[2]), (10, 13, ROCKJ[2])):
            dot(img, x, y, c)
    if variant == "alt2":
        # A little white bone in the soil.
        for x, y in ((10, 3), (11, 3), (12, 3), (13, 3), (9, 2), (9, 4), (14, 2), (14, 4)):
            dot(img, x, y, ROCKJ[3])
        dot(img, 10, 3, WHITE)
        dot(img, 11, 3, WHITE)
    return img


def jungle_cap(alt=False):
    """Thick grass with a ragged fringe hanging over the soil."""
    g0, g1, g2, g3 = MOSS
    img = new(16, 8, CLEAR)
    soil = jungle_interior("")
    img.paste(soil.crop((0, 0, 16, 8)), (0, 0))
    deep = [6, 5, 4, 5, 7, 6, 4, 5, 5, 6, 7, 4, 5, 6, 4, 5]
    for x in range(16):
        d = deep[x]
        for y in range(0, d):
            c = g1
            if y == 0:
                c = JOUT
            elif y == 1:
                c = g3
            elif y in (2, 3):
                c = g2
            dot(img, x, y, c)
        dot(img, x, d - 1, g0)
        if d < 8:
            dot(img, x, d, JOUT)
    for x, y in ((1, 2), (5, 3), (9, 2), (13, 3)):
        dot(img, x, y, g3)
    for x, y in ((3, 3), (7, 2), (11, 4), (15, 2)):
        dot(img, x, y, g1)
    if alt:
        for x, y in ((9, 1), (10, 0), (11, 1), (10, 2)):
            dot(img, x, y, WHITE)
        dot(img, 10, 1, FIRE[3])
    return img


def int_interior(variant=""):
    """Glazed ceramic tiles, four to a block."""
    t0, t1, t2, t3, t4 = TILE_
    img = new(16, 16, t2)
    for oy in (0, 8):
        for ox in (0, 8):
            hline(img, ox, ox + 7, oy, t3)
            vline(img, ox, oy, oy + 7, t3)
            hline(img, ox, ox + 7, oy + 6, t1)
            vline(img, ox + 6, oy + 1, oy + 6, t1)
            hline(img, ox, ox + 7, oy + 7, t0)
            vline(img, ox + 7, oy, oy + 7, t0)
            dot(img, ox + 2, oy + 2, t3)
            dot(img, ox + 3, oy + 2, t3)
            dot(img, ox + 2, oy + 3, t3)
    if variant == "alt":
        for y, (a, b) in enumerate(((3, 3), (2, 4), (1, 5), (2, 4), (3, 3))):
            hline(img, a, b, 1 + y, t3)
        dot(img, 3, 3, t4)
        dot(img, 2, 3, t4)
        dot(img, 3, 2, t4)
    if variant == "alt2":
        for y, (a, b) in enumerate(((2, 3), (1, 4), (1, 4), (2, 3))):
            hline(img, 8 + a, 8 + b, 9 + y, GOLD[1])
        dot(img, 10, 10, GOLD[2])
        dot(img, 11, 12, GOLD[0])
        dot(img, 12, 11, GOLD[0])
    return img


def int_cap(alt=False):
    """Polished cream marble with a brass nosing."""
    m0, m1, m2 = MARBLE
    img = new(16, 8, m1)
    hline(img, 0, 15, 0, IOUT)
    hline(img, 0, 15, 1, m2)
    for x, y in ((1, 3), (2, 2), (3, 2), (9, 3), (10, 3), (11, 2), (6, 2), (14, 3)):
        dot(img, x, y, m0 if y == 3 else m2)
    vline(img, 15, 1, 3, m0)
    hline(img, 0, 15, 4, GOLD[2])
    hline(img, 0, 15, 5, GOLD[1])
    hline(img, 0, 15, 6, GOLD[0])
    hline(img, 0, 15, 7, IOUT)
    for x in (3, 11):
        dot(img, x, 5, GOLD[2])
        dot(img, x + 1, 5, GOLD[0])
    if alt:
        hline(img, 5, 10, 2, WHITE)
        hline(img, 6, 9, 1, WHITE)
    return img


THEMES = {
    "sol-day": Theme("sol-day", OUT, STONE, PAVE, day_interior, day_cap),
    "sol-jungle": Theme("sol-jungle", JOUT, EARTH, [MOSS[1], MOSS[2], MOSS[3]], jungle_interior, jungle_cap),
    "sol-interior": Theme("sol-interior", IOUT, TILE_[:4], MARBLE, int_interior, int_cap),
}


def ground(th, name):
    """One 16x16 ground block: interior, then the cap and edges of its open sides."""
    sides = OPEN[name]
    variant = {"c-alt": "alt", "c-alt2": "alt2", "single": "alt"}.get(name, "")
    img = th.interior(variant)
    r = th.body
    capl, capm, caph = th.capc
    if "t" in sides:
        img.paste(th.cap(name == "t-alt"), (0, 0))
        # The shadow the cap throws on the face below.
        if th.id != "sol-jungle":
            hline(img, 0, 15, 8, r[0])
    if "b" in sides:
        for x in range(16):
            ragged = th.id == "sol-jungle" and x in (3, 4, 11)
            dot(img, x, 13, r[1] if x % 5 else r[2])
            dot(img, x, 14, th.out if ragged else r[0])
            dot(img, x, 15, CLEAR if ragged else th.out)
    if "l" in sides:
        for y in range(16):
            under_cap = "t" in sides and y < 4
            dot(img, 0, y, th.out)
            dot(img, 1, y, caph if under_cap else r[3])
            if "t" in sides and y in (4, 5) and th.id != "sol-jungle":
                dot(img, 1, y, TEAL[2] if th.id == "sol-day" else GOLD[2])
    if "r" in sides:
        for y in range(16):
            under_cap = "t" in sides and y < 4
            dot(img, 15, y, th.out)
            dot(img, 14, y, capl if under_cap else r[0])
            if "t" in sides and y in (4, 5, 6) and th.id != "sol-jungle":
                dot(img, 14, y, TEAL[0] if th.id == "sol-day" else GOLD[0])
            if not under_cap and y >= 8:
                dot(img, 13, y, r[1])
    # Rounded corners.
    for v, h, x, y, sx, sy in (("t", "l", 0, 0, 1, 1), ("t", "r", 15, 0, -1, 1), ("b", "l", 0, 15, 1, -1), ("b", "r", 15, 15, -1, -1)):
        if v in sides and h in sides:
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                dot(img, x + sx * dx, y + sy * dy, CLEAR)
            for dx, dy in ((2, 0), (1, 1), (0, 2)):
                dot(img, x + sx * dx, y + sy * dy, th.out)
    # Inner corners: the neighbouring cap or underside turns into this cell.
    if name.startswith("inner-"):
        key = {"o": th.out, "H": caph, "M": capm, "L": capl, "3": r[3], "2": r[2], "1": r[1], "0": r[0],
               "T": TEAL[1] if th.id == "sol-day" else GOLD[1] if th.id == "sol-interior" else MOSS[2]}
        if name in ("inner-tl", "inner-tr"):
            rows = ["oHMTo", "HHMTo", "MMLTo", "TTTo0", "ooo00"]
        else:
            rows = ["33...", "223..", "1123.", "00123", "o0123"]
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                xx = x if name in ("inner-tl", "inner-bl") else 15 - x
                yy = y if name in ("inner-tl", "inner-tr") else 11 + y
                dot(img, xx, yy, key[ch])
    return img


def spikes(th):
    img = new(16, 16)
    for oy in (0, 8):
        for ox in (0, 8):
            cell = new(8, 8)
            if th.id == "sol-day":
                # Sea urchins.
                for a, b in (((3, 5), (0, 2)), ((3, 5), (2, 0)), ((4, 5), (5, 0)), ((4, 5), (7, 2)), ((3, 6), (0, 5)), ((4, 6), (7, 5))):
                    line(cell, a[0], a[1], b[0], b[1], OUT)
                disc(cell, 4, 6, 2.6, OUT)
                for p in ((0, 2), (2, 0), (5, 0), (7, 2)):
                    dot(cell, *p, PINK[1])
                dot(cell, 3, 5, STONE[0])
                dot(cell, 3, 4, PINK[1])
                dot(cell, 2, 6, STONE[0])
            elif th.id == "sol-jungle":
                for x, h in ((1, 6), (4, 8), (6, 5)):
                    for i in range(h):
                        y = 7 - i
                        dot(cell, x, y, ROCKJ[3] if i < h - 1 else WHITE)
                        if i < h // 2:
                            dot(cell, x + 1, y, ROCKJ[2])
                            dot(cell, x - 1, y, ROCKJ[3])
                outline(cell, JOUT)
            else:
                # Steel spikes with red tips.
                key = {"r": IRED, "w": AQST[3], "l": AQST[1]}
                for x0 in (0, 4):
                    for yy, row in enumerate(("..r.", ".rr.", ".wl.", ".wl.", ".wl.", "wwll", "wwll")):
                        for xx, ch in enumerate(row):
                            if ch != ".":
                                dot(cell, x0 + xx, 1 + yy, key[ch])
                for y in range(8):
                    for x in (0, 3, 4, 7):
                        if y < 5 and not cell.getpixel((x, y))[3] and any(cell.getpixel((i, y))[3] for i in (x - 1, x + 1) if 0 <= i < 8):
                            dot(cell, x, y, IOUT)
                dot(cell, 2, 0, IOUT)
                dot(cell, 6, 0, IOUT)
            blit(img, cell, ox, oy)
    return img


def deco(th, name):
    img = new(16, 16)
    o = th.out
    day, jungle = th.id == "sol-day", th.id == "sol-jungle"
    if name == "tuft":
        if day or jungle:
            g = (LEAF[1], LEAF[2], LEAF[3]) if day else (JLEAF[2], JLEAF[3], JLEAF[4])
            for x0, x1, y1, k in ((4, 1, 8, 1), (5, 4, 5, 2), (7, 8, 3, 1), (9, 12, 6, 2), (11, 14, 9, 1), (6, 6, 10, 0), (10, 10, 9, 0)):
                line(img, x0, 15, x1, y1, g[k], 1)
                line(img, x0 + 1, 15, x1 + 1, y1 + 2, g[0])
                dot(img, x1, y1, g[2])
            hline(img, 3, 12, 15, g[0])
            outline(img, o)
        else:
            # A potted sprig.
            rect(img, 5, 11, 10, 15, HRED[1])
            hline(img, 4, 11, 10, HRED[2])
            vline(img, 10, 11, 15, HRED[0])
            for tip in ((2, 4), (5, 2), (8, 1), (12, 4), (13, 8), (2, 8)):
                leaf(img, (7, 10), tip, 2.2, CGRN[1], CGRN[0], CGRN[0], IOUT)
            outline(img, o)
    elif name == "flower":
        if day:
            leaf(img, (7, 15), (1, 10), 2.6, LEAF[2], LEAF[1], LEAF[0], OUT)
            leaf(img, (8, 15), (15, 10), 2.6, LEAF[2], LEAF[1], LEAF[0], OUT)
            vline(img, 7, 9, 15, LEAF[1])
            vline(img, 8, 9, 15, LEAF[0])
            for cx, cy in ((7.5, 3.5), (4.4, 5.6), (10.6, 5.6), (5.6, 8.6), (9.4, 8.6)):
                disc(img, cx, cy, 2.5, PINK[1])
            for p in ((7, 2), (6, 3), (3, 5), (10, 4), (4, 4)):
                dot(img, *p, PINK[2])
            disc(img, 7.5, 6.5, 1.6, PINK[0])
            line(img, 8, 6, 12, 2, YEL[1])
            dot(img, 12, 2, YEL[2])
            dot(img, 13, 1, YEL[2])
            outline(img, OUT)
        elif jungle:
            # A bird-of-paradise bloom.
            leaf(img, (7, 15), (1, 7), 2.4, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
            leaf(img, (8, 15), (14, 8), 2.4, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
            vline(img, 7, 7, 15, JLEAF[2])
            poly(img, [(6, 8), (13, 5), (9, 8)], C("#f03c58"))
            for tip, c in (((5, 2), C("#ff9420")), ((8, 1), C("#ffdc40")), ((11, 2), C("#ff9420"))):
                poly(img, [(7, 7), tip, (9, 7)], c)
            outline(img, JOUT)
        else:
            # A brass stanchion with a velvet rope end.
            tube(img, 6, 4, 9, 14, (GOLD[0], GOLD[1], GOLD[2]))
            disc(img, 8, 3.5, 2.8, GOLD[1])
            dot(img, 6, 2, WHITE)
            rect(img, 4, 14, 11, 15, GOLD[0])
            outline(img, o)
    elif name == "rock":
        if day:
            # Two coconuts.
            for cx, cy, r in ((5.5, 12, 3.8), (11, 12.5, 3.3)):
                disc(img, cx, cy, r + 0.3, TRUNK[1])
                disc(img, cx - 0.7, cy - 0.7, r - 1.2, TRUNK[2])
                dot(img, int(cx - 2), int(cy - 2), TRUNK[3])
                dot(img, int(cx), int(cy), TRUNK[0])
                dot(img, int(cx + 1), int(cy - 1), TRUNK[0])
            outline(img, o)
        elif jungle:
            poly(img, [(1, 15), (1, 12), (4, 8), (8, 7), (12, 9), (14, 13), (14, 15)], ROCKJ[2])
            poly(img, [(3, 11), (5, 9), (9, 8), (8, 11), (4, 13)], ROCKJ[3])
            poly(img, [(10, 12), (13, 12), (14, 15), (8, 15)], ROCKJ[1])
            hline(img, 5, 8, 7, MOSS[2])
            hline(img, 4, 6, 8, MOSS[1])
            dot(img, 10, 8, MOSS[1])
            outline(img, o)
        else:
            rect(img, 3, 8, 12, 15, AQST[1])
            hline(img, 3, 12, 8, AQST[3])
            vline(img, 3, 9, 15, AQST[2])
            vline(img, 12, 9, 15, AQST[0])
            for y in (11, 13):
                hline(img, 5, 10, y, AQST[0])
            dot(img, 5, 9, IRED)
            outline(img, o)
    elif name == "torch":
        if day:
            tube(img, 7, 7, 8, 15, (TEAL[0], TEAL[1], TEAL[2]))
            rect(img, 5, 14, 10, 15, TEAL[0])
            disc(img, 8, 4.5, 3.6, PAVE[2])
            disc(img, 7, 3.5, 1.6, WHITE)
            hline(img, 5, 10, 8, TEAL[1])
            hline(img, 6, 9, 0, TEAL[1])
            outline(img, o)
        elif jungle:
            tube(img, 7, 9, 9, 15, (BARK[1], BARK[2], BARK[3]))
            hline(img, 6, 10, 10, BARK[0])
            poly(img, [(5, 7), (11, 7), (10, 10), (6, 10)], BARK[3])
            flame(img, 8, 7, 8, 8, FIRE[1:5], lean=1)
            outline(img, o)
        else:
            rect(img, 6, 9, 9, 12, GOLD[1])
            poly(img, [(4, 3), (11, 3), (9, 9), (6, 9)], MARBLE[2])
            hline(img, 4, 11, 3, GOLD[2])
            vline(img, 7, 4, 8, GOLD[2])
            hline(img, 5, 10, 13, GOLD[0])
            dot(img, 6, 5, WHITE)
            outline(img, o)
    elif name == "stalactite":
        if day:
            # A string of party pennants.
            hline(img, 0, 15, 1, OUT)
            for x0, c, d in ((0, PINK[1], PINK[2]), (5, YEL[1], YEL[2]), (10, LEAF[2], LEAF[3])):
                poly(img, [(x0, 2), (x0 + 5, 2), (x0 + 2, 9)], c)
                line(img, x0 + 1, 3, x0 + 2, 6, d)
            outline(img, OUT)
        elif jungle:
            for x0, h in ((2, 9), (7, 15), (12, 6)):
                for y in range(h):
                    x = x0 + [0, 0, 1, 1, 0, 0, -1, -1][(y + x0) % 8]
                    dot(img, x, y, BARK[2] if y % 3 else BARK[3])
                    dot(img, x + 1, y, BARK[1])
            outline(img, o)
        else:
            vline(img, 7, 0, 5, GOLD[0])
            vline(img, 8, 0, 5, GOLD[1])
            poly(img, [(5, 6), (10, 6), (14, 11), (1, 11)], HRED[1])
            line(img, 5, 6, 2, 10, HRED[2])
            rect(img, 4, 12, 11, 13, MARBLE[2])
            hline(img, 6, 9, 14, GOLD[2])
            outline(img, o)
    elif name == "vine":
        if th.id == "sol-interior":
            for y in range(0, 16, 4):
                frame(img, 6, y, 9, y + 2, AQST[2])
                dot(img, 6, y, AQST[3])
                vline(img, 7, y + 3, y + 3, AQST[1])
                vline(img, 8, y + 3, y + 3, AQST[1])
        else:
            g = LEAF if day else JLEAF[1:]
            for x0, h, phase in ((3, 16, 0), (11, 12, 2)):
                for y in range(h):
                    x = x0 + [0, 0, 1, 1, 1, 0, 0, -1, -1, -1][(y + phase) % 10]
                    dot(img, x, y, g[1])
                    if y % 4 == 1:
                        rect(img, x + 1, y, x + 2, y + 1, g[2])
                        dot(img, x + 3, y + 1, g[1])
                    if y % 4 == 3:
                        rect(img, x - 2, y - 1, x - 1, y, g[2])
                        dot(img, x - 3, y, g[1])
                if day:
                    for y in (5 + phase, h - 3):
                        disc(img, x0 + 1.5, y, 2, PINK[1])
                        dot(img, x0 + 1, y - 1, PINK[2])
    return img


def day_back(name):
    """Pale peach stucco; the quiet wall of sol-day."""
    face, light, shade, line_ = FPEACH[2], FPEACH[3], FPEACH[1], FPEACH[0]
    img = new(16, 16, face)
    for x, y in ((2, 3), (3, 3), (10, 5), (13, 11), (6, 12), (7, 12), (1, 9)):
        dot(img, x, y, light)
    for x, y in ((2, 4), (10, 6), (6, 13), (13, 12), (9, 1)):
        dot(img, x, y, shade)
    if name == "back-alt":
        hline(img, 0, 15, 6, light)
        hline(img, 0, 15, 7, FLAV[2])
        hline(img, 0, 15, 8, FLAV[2])
        hline(img, 0, 15, 9, shade)
        for x in (3, 11):
            dot(img, x, 7, TRIM[1])
            dot(img, x, 8, TRIM[1])
    if name == "window":
        disc(img, 8, 8, 7.2, line_)
        disc(img, 8, 8, 6.2, TRIM[1])
        disc(img, 8, 8, 4.6, GLASS[1])
        for x, y in ((5, 7), (6, 6), (7, 5), (6, 8), (7, 7), (8, 6), (9, 5)):
            dot(img, x, y, GLASS[2])
        vline(img, 8, 4, 11, TRIM[0])
        hline(img, 4, 11, 8, TRIM[0])
    if name == "back-shadow":
        for y in range(16):
            for x in range(16):
                c = img.getpixel((x, y))
                if y < 4 or (y < 6 and bayer(x, y) < 8):
                    img.putpixel((x, y), line_ if c in (shade, face) else shade)
                elif y < 9 or (y < 12 and bayer(x, y) < (12 - y) * 5):
                    img.putpixel((x, y), shade if c in (face, light) else line_)
        hline(img, 0, 15, 0, FLAV[0])
    return img


def jungle_back(name):
    """A wall of leaves in shade (it repeats every 16 px)."""
    b0, b1, b2, b3, b4 = JBACK
    img = new(16, 16, b0)
    layer = new(48, 48)
    rng = random.Random(7)
    spots = [(rng.randrange(16), rng.randrange(16), rng.randrange(4)) for _ in range(13)]
    for x, y, k in spots:
        tipx, tipy = ((6, 3), (-6, 3), (5, -4), (-4, 5))[k]
        for ox in (0, 16, 32):
            for oy in (0, 16, 32):
                leaf(layer, (x + ox, y + oy), (x + ox + tipx, y + oy + tipy), 2.8, b2 if k % 2 else b1, b1, b2 if k % 2 == 0 else b3, b0)
    blit(img, layer.crop((16, 16, 32, 32)), 0, 0)
    if name == "back-alt":
        for cx, cy in ((4, 4), (11, 11)):
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                dot(img, cx + dx, cy + dy, C("#c0507c"))
            dot(img, cx, cy, b4)
    if name == "window":
        # A carved stone mask half hidden in the leaves.
        grey0, grey1, grey2 = C("#343c40"), C("#4c5048"), C("#686454")
        rect(img, 3, 2, 12, 13, grey1)
        hline(img, 3, 12, 2, grey2)
        vline(img, 3, 3, 13, grey2)
        vline(img, 12, 3, 13, grey0)
        hline(img, 3, 12, 13, grey0)
        rect(img, 5, 5, 6, 6, b0)
        rect(img, 9, 5, 10, 6, b0)
        dot(img, 5, 5, b4)
        dot(img, 9, 5, b4)
        vline(img, 7, 5, 9, grey2)
        rect(img, 5, 10, 10, 11, b0)
        for x in (6, 8):
            dot(img, x, 10, grey2)
    if name == "back-shadow":
        for y in range(16):
            for x in range(16):
                c = img.getpixel((x, y))
                img.putpixel((x, y), {b4: b2, b3: b1, b2: b1, b1: b0}.get(c, c))
    return img


def int_back(name):
    """Pale lilac panelling."""
    a0, a1, a2, a3 = ALIL
    img = new(16, 16, a2)
    hline(img, 0, 15, 0, a3)
    vline(img, 0, 0, 15, a3)
    vline(img, 15, 0, 15, a1)
    hline(img, 0, 15, 15, a1)
    frame(img, 3, 3, 12, 12, a1)
    hline(img, 4, 12, 12, a3)
    vline(img, 12, 4, 12, a3)
    if name == "back-alt":
        for y, (a, b) in enumerate(((7, 8), (6, 9), (5, 10), (5, 10), (6, 9), (7, 8))):
            hline(img, a, b, 5 + y, APNK[1])
        dot(img, 7, 6, APNK[2])
        dot(img, 6, 7, APNK[2])
    if name == "window":
        disc(img, 8, 8, 7.2, C("#8c74b4"))
        disc(img, 8, 8, 6.2, WHITE)
        disc(img, 8, 8, 4.6, ATEAL[0])
        disc(img, 8, 7, 3.4, ATEAL[1])
        for x, y in ((5, 6), (6, 5), (7, 4)):
            dot(img, x, y, ATEAL[2])
        dot(img, 10, 10, ATEAL[2])
    if name == "back-shadow":
        for y in range(16):
            for x in range(16):
                c = img.getpixel((x, y))
                if y < 10 or (y < 13 and bayer(x, y) < (13 - y) * 5):
                    img.putpixel((x, y), {a3: a1, a2: a1, a1: a0}.get(c, c) if y >= 4 else {a3: a0, a2: a0, a1: C("#8c74b4")}.get(c, c))
        hline(img, 0, 15, 0, C("#8c74b4"))
    return img


def slope(th, kind):
    """A slope block: the cap along the face, the interior below. Heights over the block's
    bottom edge from `a` at the left to `b` at the right."""
    a, b = {"slope-up": (0, 16), "slope-down": (16, 0), "gentle-up-1": (0, 8), "gentle-up-2": (8, 16),
            "gentle-down-1": (16, 8), "gentle-down-2": (8, 0)}[kind]
    body = th.interior("")
    capl, capm, caph = th.capc
    if th.id == "sol-day":
        bands = [OUT, caph, capm, capm, TEAL[1], TEAL[2], TEAL[0], OUT]
    elif th.id == "sol-jungle":
        bands = [JOUT, MOSS[3], MOSS[2], MOSS[2], MOSS[1], MOSS[1], MOSS[0], JOUT]
    else:
        bands = [IOUT, caph, capm, capm, GOLD[2], GOLD[1], GOLD[0], IOUT]
    img = new(16, 16)
    for x in range(16):
        h = a + (b - a) * (x + 0.5) / 16
        top = max(0, min(15, int(math.floor(16 - h + 0.001))))
        for y in range(top, 16):
            d = y - top
            if d < len(bands):
                c = bands[d]
                if th.id == "sol-jungle" and d >= 6 and x % 5 in (1, 2):
                    c = body.getpixel((x, y)) if d == 7 else MOSS[1]
            else:
                c = body.getpixel((x, y))
            img.putpixel((x, y), c)
    return img


def base_collision():
    coll = {t: "solid" for t in [*range(0, 72), *range(80, 88), 145, 146, 150, 151, 152, 153]}
    coll.update({t: "oneway" for t in range(72, 78)})
    coll.update({t: "hazard" for t in (78, 79, 94, 95)})
    for cls, tiles in (("slope-up", (129, 144)), ("slope-down", (130, 147)), ("slope-up-low", (134, 148)),
                       ("slope-up-high", (135, 149)), ("slope-down-high", (136, 154)), ("slope-down-low", (137, 155))):
        coll.update({t: cls for t in tiles})
    return coll


# ======================================================================================
# Master palettes. Every 8x8 tile of a sheet keeps to one of these: each stamp (and
# each terrain block) is snapped to its master, and a swatch tile per master (row 10)
# makes the build's greedy packer arrive at exactly these palettes.

DAY = {
    "stone": [OUT, *STONE, *PAVE, *TEAL, WHITE, PINK[1], GRN[1], GRN[3]],
    "stucco": [OUT, *FPEACH, *FLAV, *TRIM, *GLASS, FGOLD],
    "facade": [OUT, *FPINK, *FMINT, *TRIM, *GLASS, FGOLD],
    "wood": [OUT, *WOOD, CREAM, WHITE, *RED, TEAL[0], TEAL[1], YEL[1], STEEL[0], STEEL[2]],
    "sand": [OUT, SANDOUT, *SAND, WHITE, PINK[1], PINK[2], ORANGE[1], GRN[1], *SEA],
    "plant": [OUT, *TRUNK, *LEAF, *PINK, YEL[1], YEL[2], WHITE],
    "neon": [OUT, *ND, *NPINK, *NCYAN, *NYEL, WHITE, NMAG, NPUR, NORG, NGRN],
    "metal": [OUT, *STEEL, WHITE, *RED, TEAL[0], TEAL[1], TEAL[2], *YEL, PINK[1], GLASS[1]],
    "alley": [OUT, *BRICK, *STEEL, WHITE, TEAL[1], TEAL[0], RED[1], YEL[1], GRN[2], GRN[0]],
    "worm": [OUT, *WNAVY, *WCYAN, *WMAG, WHITE, YEL[1], STEEL[1]],
}

JUNGLE = {
    "earth": [JOUT, *EARTH, *MOSS, ROCKJ[2], ROCKJ[3], WHITE, FIRE[3], BARK[1], BARK[3]],
    "back": [JOUT, *JBACK, C("#343c40"), C("#4c5048"), C("#686454"), C("#c0507c")],
    "leaf": [JOUT, *JLEAF, BARK[0], BARK[1], BARK[2], BARK[3], C("#f03c58"), C("#ff84b4"), C("#ff9420"), C("#ffdc40"), WHITE],
    "wood": [JOUT, *BARK, *IRON, MOSS[1], MOSS[2], FIRE[3], CREAM, ROCKJ[2], ROCKJ[0]],
    "stone": [JOUT, *ROCKJ, MOSS[0], MOSS[1], MOSS[2], IRON[1], IRON[2], FIRE[2], FIRE[3], FIRE[1], FIRE[4]],
    "fire": [JOUT, *FIRE, WHITE, *IRON, *BARK[:4], ROCKJ[2]],
    "sign": [JOUT, BLACK, *SIGNY, FIRE[1], FIRE[0], WHITE, *BARK, CREAM, MOSS[2], IRON[2]],
    "amber": [JOUT, *AMBER, *BONE, WHITE, *EARTH],
    "jeep": [JOUT, *JEEP, *IRON, WHITE, FIRE[1], FIRE[0], SIGNY[1], SIGNY[0], SKYG, BONE[1]],
    "water": [JOUT, C("#0c5c70"), C("#14948c"), C("#34ccb0"), C("#a0f4d4"), WHITE],
}

INTERIOR = {
    "tile": [IOUT, *TILE_, *MARBLE, *GOLD, WHITE, IRED, CGRN[1]],
    "panel": [IOUT, *ALIL, *APNK, *ATEAL, WHITE, C("#8c74b4")],
    "aqua": [IOUT, *AQST, *AQUA, CORAL[1], IYEL[0], IYEL[1], IRED, WHITE, AQST[0]],
    "coral": [IOUT, *CORAL, *CORG, *CGRN, *CPUR, IYEL[2], WHITE],
    "hotel": [IOUT, *HWOOD, *GOLD, *HRED, CREAM, WHITE, CGRN[0], CGRN[1]],
    "neon": [IOUT, CLUB[0], CLUB[1], *NPINK, *NCYAN, *NYEL, NPUR, WHITE, AQST[0], AQST[2], NGRN],
    "clubwall": [IOUT, *CLUB, NPINK[0], NPINK[1], NCYAN[0], NCYAN[1], NYEL[0], NPUR],
    "tech": [IOUT, *WNAVY, *WCYAN, *WMAG, WHITE, AQST[1], AQST[2], GOLD[1]],
    "pool": [IOUT, *IPOOL, WHITE, AQST[1], AQST[2], AQST[3]],
    "warn": [IOUT, *IYEL, IRED, HRED[0], *AQST, WHITE, CGRN[1], CGRN[2], NCYAN[0]],
}
for _name, _set in (("sol-day", DAY), ("sol-jungle", JUNGLE), ("sol-interior", INTERIOR)):
    for _k in list(_set):
        _set[_k] = list(dict.fromkeys(_set[_k]))
        assert len(_set[_k]) <= 15, (_name, _k, len(_set[_k]))

# Which masters the terrain blocks use: (everything, the back wall).
TERRAIN = {"sol-day": (DAY["stone"], DAY["stucco"]), "sol-jungle": (JUNGLE["earth"], JUNGLE["back"]),
           "sol-interior": (INTERIOR["tile"], INTERIOR["panel"])}

_near = {}


def fit(img, colours):
    """The picture with every colour moved to the nearest one of a master palette."""
    out = img.copy()
    px = out.load()
    allowed = set(colours)
    key = tuple(colours)
    for y in range(out.height):
        for x in range(out.width):
            p = px[x, y]
            if not p[3]:
                px[x, y] = CLEAR
                continue
            if p in allowed:
                continue
            hit = _near.get((key, p))
            if hit is None:
                def far(c):
                    dr, dg, db = c[0] - p[0], c[1] - p[1], c[2] - p[2]
                    return 3 * dr * dr + 5 * dg * dg + 2 * db * db

                hit = _near[(key, p)] = min(colours, key=far)
            px[x, y] = hit
    return out


# The stamps that are surfaces and structures: painted on the Back wall layer, where the
# others (signs, furniture, plants, anything see-through that stands in front of them)
# default to Ground.
SURFACES = {
    "sol-day": {*(f"wall-{c}{k}" for c in ("pink", "mint", "lav", "peach") for k in ("", "-window", "-band", "-crown", "-porthole", "-pilaster")),
                "wormhole-wall", "wormhole-window", "wormhole-stripe", "wormhole-crown", "brick-wall", "brick-window", "graffiti-gm",
                "pier-post", "lifeguard-legs", "crane-lattice", "buoy", "sailboat"},
    "sol-jungle": {"gate-cap", "gate-shaft", "gate-shaft-torch", "gate-base", "palisade-back", "palisade-top", "beam-back", "canopy",
                   "tree-trunk", "walk-post", "watch-legs", "waterfall", "fossil-wall"},
    "sol-interior": {*(f"{k}-{c}" for c in ("lilac", "pink", "teal") for k in ("panel", "dado")), "panel-pink-fan", "clubwall",
                     "clubwall-diamond", "clubwall-dots", "tech-wall", "tech-wall-circuit", "curtain", "speaker-wall", "arcade-carpet",
                     "tank-frame-v", "tank-frame-h", "tank-arch", "pipe-v", "pipe-h", "drain-grate", "pool-surface", "pool-tiles",
                     "breaker-alcove"},
}


class Tileset(Sheet):
    """daykit's sheet with a row of palette swatches under the terrain, and stamps
    snapped to their master palette."""

    def add(self, name, img, pal, notes="", **kw):
        assert img.width <= COLS * T, f"{name}: wider than the sheet"
        layer = "Back wall" if name in SURFACES[self.id] else "Ground"
        super().add(name, fit(img, self.palettes[pal]), pal, notes, layer=layer, **kw)

    def lay_out(self):
        self.grow(11)
        for i, (key, colours) in enumerate(self.palettes.items()):
            tile = new(8, 8, colours[0])
            for n in range(64):
                tile.putpixel((n % 8, n // 8), colours[(n % 8 + n // 8) % len(colours)])
            self.img.paste(tile, (i * T, 10 * T))
        self.swatches = [10 * COLS + i for i in range(len(self.palettes))]
        self.layout(first_row=11)


def platform(th, name):
    """The one-way ledge: a deco balcony slab, a lashed log deck or a brass-nosed shelf."""
    img = new(16, 16)
    left, right = name == "platform-l", name == "platform-r"
    if th.id == "sol-day":
        o = OUT
        hline(img, 0, 15, 0, o)
        hline(img, 0, 15, 1, WHITE)
        hline(img, 0, 15, 2, PAVE[2])
        hline(img, 0, 15, 3, TEAL[1])
        hline(img, 0, 15, 4, TEAL[0])
        hline(img, 0, 15, 5, o)
        for x in (3, 11):
            dot(img, x, 3, TEAL[2])
            dot(img, x + 1, 3, WHITE)
            dot(img, x, 4, TEAL[1])
        vline(img, 15, 1, 2, PAVE[0])
        post, post_hi = STONE[2], STONE[3]
    elif th.id == "sol-jungle":
        o = JOUT
        hline(img, 0, 15, 0, o)
        for x0 in (0, 8):
            tube(img, x0, 1, x0 + 7, 5, (BARK[1], BARK[3], ROCKJ[3]), vertical=False)
            vline(img, x0 + 7, 1, 5, o)
            hline(img, x0 + 2, x0 + 4, 4, BARK[1])
        hline(img, 0, 15, 6, o)
        for x in (1, 9):
            vline(img, x, 1, 5, MOSS[2])
        post, post_hi = BARK[1], BARK[3]
    else:
        o = IOUT
        hline(img, 0, 15, 0, o)
        hline(img, 0, 15, 1, MARBLE[2])
        hline(img, 0, 15, 2, MARBLE[1])
        hline(img, 0, 15, 3, GOLD[2])
        hline(img, 0, 15, 4, GOLD[1])
        hline(img, 0, 15, 5, GOLD[0])
        hline(img, 0, 15, 6, o)
        for x in (7, 15):
            vline(img, x, 1, 2, MARBLE[0])
        post, post_hi = GOLD[1], GOLD[2]
    if left or right:
        x = 0 if left else 15
        vline(img, x, 0, 6 if th.id != "sol-day" else 5, o)
        dot(img, x, 0, CLEAR)
        strut = new(16, 16)
        for i in range(6):
            xx, yy = 8 - i, 7 + i
            rect(strut, xx - 1, yy, xx + 1, yy, post)
            dot(strut, xx - 1, yy, post_hi)
        rect(strut, 2, 7, 4, 12, post)
        vline(strut, 2, 7, 12, post_hi)
        outline(strut, o)
        top = 6 if th.id == "sol-day" else 7
        for xx in range(16):
            for yy in range(top):
                strut.putpixel((xx, yy), CLEAR)
        if right:
            strut = strut.transpose(Image.FLIP_LEFT_RIGHT)
        blit(img, strut, 0, 0)
    return img


def terrain(tid):
    th = THEMES[tid]
    front, wall = TERRAIN[tid]
    img = new(8 * 16, 5 * 16)
    backs = {"sol-day": day_back, "sol-jungle": jungle_back, "sol-interior": int_back}[tid]
    for r, row in enumerate(BLOCK_LAYOUT):
        for c, name in enumerate(row):
            pal = front
            if name in OPEN:
                block = ground(th, name)
            elif name.startswith("platform"):
                block = platform(th, name)
            elif name == "spikes":
                block = spikes(th)
            elif name.startswith("slope") or name.startswith("gentle"):
                block = slope(th, name)
            elif name.startswith("back") or name == "window":
                block, pal = backs(name), wall
            else:
                block = deco(th, name)
            img.paste(fit(block, pal), (c * 16, r * 16))
    return img


# ======================================================================================
# Parts shared by the sheets.

def water_stamp(cols, deep_row=False):
    """A 16 px square of water that repeats sideways: `cols` = deep, mid, light, foam."""
    d, m, l, f = cols
    img = new(16, 16, m)
    if not deep_row:
        for x in range(16):
            wave = round(1.6 * math.sin((x + 0.5) * math.pi / 8) + 1.8)
            for y in range(16):
                if y < wave:
                    c = CLEAR
                elif y == wave:
                    c = WHITE
                elif y == wave + 1:
                    c = f
                elif y < wave + 4:
                    c = l
                elif y < 9 + (1 if x < 8 else 0):
                    c = m
                else:
                    c = d if y > 12 or bayer(x, y) < (y - 9) * 4 else m
                img.putpixel((x, y), c)
        for x0, x1, y in ((3, 8, 8), (11, 13, 12)):
            hline(img, x0, x1, y, l)
    else:
        img = new(16, 16, d)
        for x0, x1, y in ((2, 8, 3), (4, 6, 4), (10, 14, 11), (11, 12, 12)):
            hline(img, x0, x1, y, m)
        dot(img, 7, 2, l)
        dot(img, 13, 10, l)
    return img


def arrow(img, x, y, direction, c, shadow=None):
    """A chunky arrow in a 9x7 (sideways) or 7x9 (up/down) box."""
    if direction in ("left", "right"):
        rows = ["...#.....", "..##.....", ".########", "#########", ".########", "..##.....", "...#....."]
        if direction == "right":
            rows = [r[::-1] for r in rows]
    else:
        rows = ["...#...", "..###..", ".#####.", "#######", "..###..", "..###..", "..###..", "..###..", "..###.."]
        if direction == "down":
            rows = rows[::-1]
    for pass_c, d in ([(shadow, 1)] if shadow else []) + [(c, 0)]:
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    dot(img, x + xx + d, y + yy + d, pass_c)


def sign(label, direction, face, light, dark, ink, o, shadow=None, w=None):
    """A painted board two tiles high with a word and perhaps an arrow."""
    tw = text_width(label, DECO)
    aw = 0 if direction is None else (9 if direction in ("left", "right") else 7)
    total = tw + (aw + 3 if aw else 0)
    w = w or (total + 8 + 7) // 8
    img = canvas(w, 2)
    px = w * 8
    board(img, 0, 1, px - 1, 14, face, light, dark, o)
    x = (px - total) // 2
    if direction == "left":
        arrow(img, x, 4, "left", ink, shadow)
        x += aw + 3
    text(img, x, 3, label, ink, DECO, shadow=shadow)
    if direction in ("right", "up", "down"):
        arrow(img, x + tw + 3, 4 if direction == "right" else 3, direction, ink, shadow)
    return img


def neon_board(label, core, edge, border, dark, mid, o, gap=3, icon=None):
    """A marquee two tiles high: glass-tube lettering on a dark board."""
    tw = text_width(label, DECO, gap)
    iw = 14 if icon else 0
    w = (tw + iw + 7 + 7) // 8
    px = w * 8
    img = canvas(w, 2)
    board(img, 0, 0, px - 1, 15, dark, mid, dark, o)
    hline(img, 3, px - 4, 1, border)
    hline(img, 3, px - 4, 14, border)
    x = (px - tw - iw) // 2
    if icon:
        icon(img, x, 0)
        x += iw
    neon(img, x, 3, label, core, edge, None, DECO, gap)
    return img


def sun_icon(img, x, y):
    for a, b in ((5, 1), (1, 3), (9, 3)):
        rect(img, x + a, y + b, x + a + 1, y + b + 1, NYEL[0])
    for yy in range(5, 11):
        half = round(math.sqrt(max(0, 30 - (10 - yy) ** 2)))
        hline(img, x + 6 - half, x + 5 + half, y + yy, NYEL[0] if yy < 7 else NYEL[1])
    hline(img, x, x + 11, y + 11, NPINK[0])
    hline(img, x + 2, x + 9, y + 12, NPINK[0])


# ======================================================================================
# sol-day stamps.

def sand_stamp(kind):
    d, s, m, l = SAND
    o = SANDOUT

    def fill():
        img = new(16, 16, m)
        for x, y, c in ((3, 3, s), (4, 3, s), (11, 12, s), (12, 12, s), (12, 5, s), (3, 2, l), (12, 4, l), (11, 11, l),
                        (7, 8, l), (6, 14, l)):
            dot(img, x, y, c)
        return img

    img = fill()
    if kind == "top":
        for x in range(16):
            ripple = 1 if x in (5, 6, 7, 8, 9) else 0
            dot(img, x, 0, o)
            dot(img, x, 1, l)
            dot(img, x, 2 + ripple, l)
            dot(img, x, 3, l if ripple == 0 else m)
        for x in (2, 3, 4, 12):
            dot(img, x, 5, s)
        dot(img, 13, 4, WHITE)
    elif kind in ("left", "right"):
        img = img.crop((0, 0, 8, 16))
        for y in range(16):
            bulge = (3, 2, 1, 1)[y] if y < 4 else 0
            for x in range(bulge):
                dot(img, x, y, CLEAR)
            dot(img, bulge, y, o)
            dot(img, bulge + 1, y, l)
        for x in range(4, 8):
            dot(img, x, 0, o)
            dot(img, x, 1, l)
            dot(img, x, 2, l)
        if kind == "right":
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


def sand_slope(a, b):
    img = canvas(2, 2)
    fill = sand_stamp("fill")
    for x in range(16):
        h = a + (b - a) * (x + 0.5) / 16
        top = max(0, min(15, int(math.floor(16 - h + 0.001))))
        for y in range(top, 16):
            dd = y - top
            img.putpixel((x, y), SANDOUT if dd == 0 else SAND[3] if dd <= 2 else fill.getpixel((x, y)))
    return img


def sandcastle():
    img = canvas(3, 2)
    d, s, m, l = SAND
    for x0, x1, y in ((2, 21, 10), (3, 7, 5), (16, 20, 6), (9, 14, 3)):
        rect(img, x0, y, x1, 15, m)
        vline(img, x0, y, 15, l)
        vline(img, x1, y, 15, s)
        for x in range(x0, x1 + 1, 3):
            rect(img, x, y - 2, x + 1, y - 1, m)
            dot(img, x, y - 2, l)
    for x, y in ((5, 8), (18, 9), (11, 6), (12, 6)):
        rect(img, x, y, x, y + 1, SANDOUT)
    disc(img, 12, 15.5, 3, SANDOUT)
    for x, y in ((4, 13), (19, 13)):
        dot(img, x, y, PINK[1])
    outline(img, SANDOUT)
    poly(img, [(13, 0), (18, 1), (13, 2)], PINK[1])
    return img


def starfish():
    img = canvas(1, 1)
    for a, b in ((0, 4), (2, 7), (5, 7), (7, 4), (4, 1)):
        line(img, 4, 5, a, b, ORANGE[1], 1)
        line(img, 3, 5, a, b, ORANGE[1])
    rect(img, 3, 4, 4, 5, SANDOUT)
    outline(img, SANDOUT)
    return img


def shell():
    img = canvas(1, 1)
    disc(img, 4, 5, 3.2, PINK[2])
    rect(img, 0, 7, 7, 7, CLEAR)
    for x in (2, 4, 6):
        line(img, 4, 7, x, 3, PINK[1])
    dot(img, 2, 3, WHITE)
    outline(img, SANDOUT)
    return img


def boardwalk():
    img = canvas(2, 1)
    w = WOOD
    rect(img, 0, 0, 15, 5, w[3])
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, w[4])
    hline(img, 0, 15, 4, w[1])
    hline(img, 0, 15, 5, OUT)
    for x in (7, 15):
        vline(img, x, 1, 4, w[1])
    for x0, x1, y in ((2, 4, 3), (10, 12, 2)):
        hline(img, x0, x1, y, w[2])
    for x in (1, 9, 5, 13):
        dot(img, x, 2, w[0])
    return img


def pier_post():
    img = canvas(2, 2)
    tube(img, 4, 0, 11, 15, (WOOD[0], WOOD[1], WOOD[2]))
    vline(img, 3, 0, 15, OUT)
    vline(img, 12, 0, 15, OUT)
    for y in (5, 6):
        hline(img, 4, 11, y, STEEL[0])
        dot(img, 6, y, STEEL[2])
    for x, y in ((5, 12), (9, 14), (6, 1)):
        dot(img, x, y, WOOD[3])
        dot(img, x, y + 1, WOOD[0])
    return img


def pier_rope():
    img = canvas(2, 2)
    for x in range(16):
        y = 4 + round(5 * math.sin(math.pi * (((x - 4) % 16) / 16)))
        dot(img, x, y, CREAM)
        dot(img, x, y + 1, WOOD[3])
        dot(img, x, y + 2, OUT)
        dot(img, x, y - 1, OUT)
    frame(img, 1, 1, 6, 16, OUT)
    tube(img, 2, 2, 5, 15, (WOOD[1], WOOD[2], WOOD[3]))
    hline(img, 2, 5, 5, CREAM)
    hline(img, 2, 5, 6, WOOD[1])
    return img


def buoy():
    img = canvas(2, 2)
    poly(img, [(4, 13), (2, 10), (6, 5), (10, 5), (13, 10), (11, 13)], RED[1])
    rect(img, 4, 9, 11, 10, WHITE)
    vline(img, 5, 6, 12, WHITE)
    rect(img, 6, 2, 9, 4, YEL[1])
    dot(img, 6, 2, WHITE)
    outline(img, OUT)
    hline(img, 0, 15, 14, TEAL[1])
    hline(img, 2, 13, 15, TEAL[2])
    return img


def life_ring():
    img = canvas(2, 2)
    disc(img, 8, 8, 7.4, OUT)
    disc(img, 8, 8, 6.4, WHITE)
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        disc(img, 8 + math.cos(ang) * 4.6, 8 + math.sin(ang) * 4.6, 2.0, RED[1])
    disc(img, 8, 8, 3.4, OUT)
    disc(img, 8, 8, 2.4, CLEAR)
    return img


def sailboat():
    img = canvas(4, 4)
    layer = new(32, 32)
    poly(layer, [(14, 1), (14, 22), (2, 22)], WHITE)
    poly(layer, [(14, 1), (14, 22), (10, 22)], STEEL[2])
    poly(layer, [(18, 5), (29, 22), (18, 22)], RED[1])
    poly(layer, [(18, 13), (25, 22), (18, 22)], YEL[1])
    line(layer, 6, 17, 13, 17, TEAL[1], 2)
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    tube(img, 15, 0, 16, 25, (WOOD[0], WOOD[2], WOOD[3]))
    hull = new(32, 32)
    poly(hull, [(1, 24), (30, 24), (26, 31), (6, 31)], WHITE)
    hline(hull, 3, 28, 27, TEAL[1])
    poly(hull, [(5, 29), (27, 29), (26, 31), (6, 31)], RED[0])
    for x in (9, 16, 23):
        dot(hull, x, 25, GLASS[1])
    outline(hull, OUT)
    blit(img, hull, 0, 0)
    return img


def facade_wall(ramp_):
    line_, shade, face, light = ramp_
    img = new(16, 16, face)
    for x, y in ((2, 2), (3, 2), (11, 9), (12, 9), (6, 13)):
        dot(img, x, y, light)
    for x, y in ((2, 3), (11, 10), (13, 4), (6, 14)):
        dot(img, x, y, shade)
    return img


def facade_window(ramp_):
    """A deco window: an eyebrow ledge, a stepped white frame, two panes of sky."""
    line_, shade, face, light = ramp_
    img = facade_wall(ramp_)
    hline(img, 1, 14, 1, TRIM[1])
    hline(img, 1, 14, 2, TRIM[0])
    hline(img, 2, 13, 3, shade)
    hline(img, 3, 12, 4, line_)
    rect(img, 3, 4, 12, 13, TRIM[1])
    rect(img, 4, 5, 11, 12, GLASS[1])
    rect(img, 4, 10, 11, 12, GLASS[0])
    for x, y in ((4, 8), (5, 7), (6, 6), (7, 5), (9, 9), (10, 8), (11, 7)):
        dot(img, x, y, GLASS[2])
    vline(img, 7, 5, 12, TRIM[1])
    vline(img, 8, 5, 12, TRIM[0])
    hline(img, 2, 13, 14, TRIM[1])
    hline(img, 3, 13, 15, line_)
    return img


def facade_band(ramp_):
    """Three speed stripes between floors."""
    line_, shade, face, light = ramp_
    img = new(16, 8, face)
    for y, c in ((0, TRIM[1]), (1, line_), (3, TRIM[1]), (4, line_), (6, TRIM[1]), (7, line_)):
        hline(img, 0, 15, y, c)
    return img


def facade_pilaster(ramp_):
    line_, shade, face, light = ramp_
    img = new(8, 16, face)
    for x, c in enumerate((line_, TRIM[1], light, shade, TRIM[1], light, shade, line_)):
        vline(img, x, 0, 15, c)
    return img


def facade_porthole(ramp_):
    line_, shade, face, light = ramp_
    img = facade_wall(ramp_)
    disc(img, 8, 8, 7.4, line_)
    disc(img, 7.5, 7.5, 6.6, TRIM[1])
    disc(img, 8, 8, 4.8, GLASS[0])
    disc(img, 7.4, 7.4, 3.8, GLASS[1])
    for x, y in ((5, 7), (6, 6), (7, 5), (8, 4), (10, 9), (9, 10)):
        dot(img, x, y, GLASS[2])
    for x, y in ((8, 1), (8, 14), (1, 8), (14, 8)):
        dot(img, x, y, FGOLD)
    return img


def facade_crown(ramp_):
    """A deco parapet, 16 px wide so it repeats: stepped points with gold caps."""
    line_, shade, face, light = ramp_
    img = canvas(2, 2)
    for x0, x1, y in ((0, 15, 9), (3, 12, 5), (6, 9, 2)):
        rect(img, x0, y, x1, 15, face)
        hline(img, x0, x1, y, TRIM[1])
        hline(img, x0, x1, y + 1, TRIM[0])
        if x0:
            vline(img, x0, y + 2, 8 if x0 == 3 else 4, light)
            vline(img, x1, y + 2, 8 if x1 == 12 else 4, shade)
    vline(img, 7, 4, 12, TRIM[1])
    vline(img, 8, 4, 12, shade)
    hline(img, 0, 15, 13, line_)
    hline(img, 0, 15, 14, TRIM[1])
    hline(img, 0, 15, 15, line_)
    rect(img, 7, 0, 8, 1, FGOLD)
    return img


def roof_ledge(ramp_):
    line_, shade, face, light = ramp_
    img = canvas(2, 1)
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, TRIM[1])
    hline(img, 0, 15, 2, light)
    hline(img, 0, 15, 3, face)
    hline(img, 0, 15, 4, shade)
    hline(img, 0, 15, 5, OUT)
    for x in (2, 10):
        rect(img, x, 5, x + 3, 6, line_)
        hline(img, x, x + 3, 7, OUT)
        vline(img, x - 1, 6, 6, OUT)
        vline(img, x + 4, 6, 6, OUT)
    return img


def parapet(ramp_):
    line_, shade, face, light = ramp_
    img = canvas(2, 1)
    rect(img, 0, 0, 15, 7, face)
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, TRIM[1])
    hline(img, 0, 15, 2, TRIM[0])
    hline(img, 0, 15, 3, OUT)
    for x in (0, 8):
        rect(img, x + 2, 4, x + 5, 5, light)
        vline(img, x + 7, 4, 6, line_)
    hline(img, 0, 15, 7, OUT)
    return img


def balcony():
    img = canvas(2, 2)
    rect(img, 0, 0, 15, 6, TRIM[1])
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 3, FPINK[1])
    hline(img, 0, 15, 4, FPINK[1])
    hline(img, 0, 15, 6, TRIM[0])
    hline(img, 0, 15, 7, OUT)
    for x in (3, 11):
        dot(img, x, 3, FPINK[2])
        dot(img, x + 1, 3, FPINK[2])
    poly(img, [(4, 8), (11, 8), (9, 11), (7, 11), (6, 14), (4, 14)], TRIM[0])
    vline(img, 4, 8, 13, TRIM[1])
    line(img, 11, 8, 9, 11, OUT)
    vline(img, 3, 8, 14, OUT)
    hline(img, 4, 5, 15, OUT)
    hline(img, 7, 9, 12, OUT)
    vline(img, 7, 12, 14, OUT)
    return img


def railing():
    img = canvas(2, 2)
    for y, c in ((2, OUT), (3, TRIM[1]), (4, TRIM[0]), (5, OUT)):
        hline(img, 0, 15, y, c)
    rect(img, 1, 5, 2, 15, TRIM[1])
    vline(img, 3, 6, 15, OUT)
    vline(img, 0, 6, 15, OUT)
    disc(img, 10, 10, 4.6, OUT)
    disc(img, 10, 10, 3.6, TRIM[1])
    disc(img, 10, 10, 2.2, OUT)
    disc(img, 10, 10, 1.2, CLEAR)
    return img


def awning(c, d, light):
    """A striped shop awning that repeats every 16 px; stand on its top (one-way)."""
    img = canvas(2, 2)
    for x in range(16):
        stripe = (x // 4) % 2 == 0
        face = c if stripe else WHITE
        dot(img, x, 0, OUT)
        dot(img, x, 1, WHITE if not stripe else light)
        for y in range(2, 8):
            dot(img, x, y, face)
        if x % 4 == 0:
            vline(img, x, 2, 7, d if stripe else light)
        for y in (8, 9):
            dot(img, x, y, d if stripe else light)
        scal = [0, 2, 3, 3, 3, 3, 2, 0][x % 8]
        for y in range(10, 10 + scal):
            dot(img, x, y, face)
        dot(img, x, 10 + scal, OUT)
    return img


def neon_trim(core, edge):
    img = canvas(2, 1)
    for y, c in ((1, OUT), (2, edge), (3, core), (4, WHITE), (5, edge), (6, OUT)):
        hline(img, 0, 15, y, c)
    for x in (0, 1):
        vline(img, x, 1, 6, OUT)
        dot(img, x, 3, STEEL[1])
    return img


def doorway_day(style):
    """The crown over a day door (4x2): the 16x32 door sprite stands in columns 1-2
    directly under it."""
    img = canvas(4, 2)
    if style == "deco":
        disc(img, 16, 12, 11.4, OUT)
        disc(img, 16, 12, 10.4, YEL[1])
        for ang in range(0, 181, 30):
            r = math.radians(ang)
            line(img, 16, 12, 16 + math.cos(r) * 10, 12 - math.sin(r) * 10, YEL[2])
        disc(img, 16, 12, 3.6, PINK[1])
        rect(img, 0, 10, 31, 15, PINK[1])
        frame(img, 0, 10, 31, 15, OUT)
        hline(img, 1, 30, 11, WHITE)
        for x in range(3, 30, 5):
            rect(img, x, 13, x + 1, 13, YEL[2])
    elif style == "glass":
        poly(img, [(0, 10), (4, 2), (27, 2), (31, 10)], TEAL[1])
        hline(img, 4, 27, 3, TEAL[2])
        for x in range(6, 28, 8):
            poly(img, [(x, 3), (x + 3, 3), (x + 3, 10), (x - 1, 10)], WHITE)
        outline(img, OUT)
        for x in range(0, 32, 4):
            hline(img, x, x + 3, 11, TEAL[1])
            hline(img, x + 1, x + 2, 12, TEAL[0])
        for x in (1, 29):
            rect(img, x, 11, x + 1, 15, STEEL[2])
    elif style == "club":
        disc(img, 16, 15, 14.6, OUT)
        for rr, c in ((13.4, NPINK[0]), (12.2, NPINK[1]), (11, ND[0]), (9, NCYAN[0]), (7.8, NCYAN[1]), (6.6, ND[0])):
            disc(img, 16, 15, rr, c)
        for x, y in ((2, 3), (29, 4), (5, 1), (26, 1)):
            dot(img, x, y, NYEL[1])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dot(img, x + dx, y + dy, NYEL[0])
    elif style == "metal":
        rect(img, 2, 8, 29, 15, BRICK[2])
        for y in (8, 12):
            hline(img, 2, 29, y, BRICK[0])
        for x in range(5, 29, 6):
            vline(img, x, 8, 15, BRICK[0])
        frame(img, 2, 7, 29, 16, OUT)
        rect(img, 11, 1, 20, 6, YEL[1])
        vline(img, 15, 2, 6, BRICK[0])
        dot(img, 12, 2, WHITE)
        frame(img, 10, 0, 21, 7, OUT)
        for x in (4, 26):
            dot(img, x, 10, STEEL[2])
    return img


def palm(w, h, base_x, top, bend, spread):
    """A leaning palm in w x h tiles; its foot at base_x on the bottom row, crown `top`."""
    img = canvas(w, h)
    foot = (base_x, h * 8 - 1)
    mid = (base_x + bend, (h * 8 + top[1]) // 2)
    pts = bezier(foot, mid, top, 80)
    layer = new(w * 8, h * 8)
    for i, (x, y) in enumerate(pts):
        half = 3.0 - 1.4 * i / 80
        for xx in range(int(x - half), int(x + half + 1)):
            k = (xx - (x - half)) / (2 * half)
            dot(layer, xx, int(y), TRUNK[3] if k < 0.28 else TRUNK[2] if k < 0.65 else TRUNK[1])
    for x, y in pts[2::7]:
        for xx in range(int(x - 4), int(x + 5)):
            if get(layer, xx, int(y))[3]:
                dot(layer, xx, int(y), TRUNK[0] if xx > x else TRUNK[1])
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    tx, ty = top
    s = spread
    for ex, ey, mx, my, wd, back in (
            (-0.82, -0.5, -0.45, -0.75, 0.17, True), (0.8, -0.55, 0.45, -0.8, 0.17, True), (0.1, -0.85, -0.1, -0.7, 0.15, True),
            (-1.0, 0.22, -0.65, -0.42, 0.22, False), (1.0, 0.18, 0.65, -0.46, 0.22, False),
            (-0.62, 0.68, -0.62, -0.1, 0.18, False), (0.66, 0.64, 0.6, -0.1, 0.18, False)):
        end = (tx + ex * s, ty + ey * s * 0.8)
        mdl = (tx + mx * s, ty + my * s * 0.8)
        upper, lower = (LEAF[1], LEAF[0]) if back else (LEAF[2], LEAF[1])
        frond(img, (tx, ty), mdl, end, wd * s, upper, lower, rib=LEAF[3] if not back else LEAF[2], notch=4, edge=OUT)
    for cx, cy in ((tx - 3, ty + 3), (tx + 3, ty + 2), (tx, ty + 5)):
        disc(img, cx, cy, 2.8, OUT)
        disc(img, cx, cy, 2.0, TRUNK[1])
        dot(img, cx - 1, cy - 1, TRUNK[3])
    return img


def umbrella(c, d, l, pole=(None,), o=None):
    o = o or OUT
    img = canvas(3, 3)
    tube(img, 11, 8, 12, 23, (STEEL[0], STEEL[2], WHITE))
    vline(img, 10, 10, 23, o)
    vline(img, 13, 10, 23, o)
    layer = new(24, 24)
    for x in range(1, 23):
        t = (x - 11.5) / 11.0
        top = int(11 - 9 * math.sqrt(max(0, 1 - t * t)))
        seg = int((math.asin(max(-1, min(1, t))) / math.pi + 0.5) * 5)
        bottom = 11 + (1 if x % 5 in (0, 4) else 2)
        for y in range(top, bottom):
            if seg % 2 == 0:
                col = c if x < 15 else d
                if y <= top + 1:
                    col = l
            else:
                col = WHITE
            dot(layer, x, y, col)
    outline(layer, o)
    blit(img, layer, 0, 0)
    rect(img, 10, 0, 13, 1, c)
    hline(img, 10, 13, 23, o)
    return img


def lounger(c, d, o, wood, stripe):
    img = canvas(3, 2)
    poly(img, [(2, 2), (5, 1), (10, 9), (7, 11)], c)
    rect(img, 7, 8, 21, 11, c)
    for x in range(8, 21, 4):
        rect(img, x, 8, x + 1, 11, stripe)
    line(img, 3, 4, 7, 9, stripe)
    hline(img, 7, 21, 11, d)
    outline(img, o)
    for x in (8, 19):
        line(img, x, 12, x - 2, 15, wood)
        line(img, x + 1, 12, x + 3, 15, wood)
    hline(img, 6, 21, 12, o)
    return img


def surfboard(c, d, stripe):
    img = canvas(2, 3)
    oval(img, 8, 12, 5.4, 11.6, c)
    for y in range(24):
        for x in range(9, 16):
            if img.getpixel((x, y))[3]:
                img.putpixel((x, y), d)
    vline(img, 7, 2, 21, stripe)
    vline(img, 8, 2, 21, stripe)
    for y in range(24):
        for x in range(16):
            if img.getpixel((x, y))[3] and 7 <= y <= 10:
                img.putpixel((x, y), WHITE if y not in (8, 9) else stripe)
    vline(img, 4, 12, 18, WHITE)
    outline(img, OUT)
    return img


def cabana(c, d):
    """A striped beach tent with its flaps tied back (4x4)."""
    img = canvas(4, 4)
    rect(img, 4, 12, 27, 31, WOOD[0])
    for y in range(12, 17):
        for x in range(4, 28):
            if bayer(x, y) < (17 - y) * 4:
                dot(img, x, y, OUT)
    hline(img, 5, 26, 27, WOOD[1])
    for side in (0, 1):
        layer = new(32, 32)
        poly(layer, [(1, 12), (10, 12), (5, 21), (7, 31), (1, 31)], c)
        for x in (3,):
            for y in range(12, 32):
                for xx in range(x, x + 2):
                    if layer.getpixel((xx, y))[3]:
                        layer.putpixel((xx, y), WHITE)
        rect(layer, 2, 20, 6, 21, YEL[1])
        outline(layer, OUT)
        if side:
            layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        blit(img, layer, 0, 0)
    layer = new(32, 32)
    poly(layer, [(1, 10), (15, 3), (16, 3), (30, 10)], c)
    for i in (-2, 0, 2):
        poly(layer, [(15, 3), (16 + i * 6 - 3, 10), (16 + i * 6 + 2, 10)], WHITE)
    for x in range(1, 31):
        scal = [1, 2, 2, 2, 1, 0][(x - 1) % 6]
        for y in range(11, 11 + scal + 1):
            dot(layer, x, y, c if ((x - 1) // 6) % 2 == 0 else WHITE)
    outline(layer, OUT)
    hline(layer, 2, 29, 10, d)
    blit(img, layer, 0, 0)
    vline(img, 15, 0, 2, OUT)
    poly(img, [(16, 0), (22, 1), (16, 2)], YEL[1])
    return img


def lifeguard_hut():
    """The lifeguard's painted hut: its bottom row sits just above the deck (5x4)."""
    img = canvas(5, 4)
    layer = new(40, 32)
    for x in range(1, 39):
        t = (x - 19.5) / 18.5
        top = int(11 - 7 * (1 - abs(t) ** 2.4))
        for y in range(top, 13):
            c = TEAL[1]
            if y <= top + 1:
                c = TEAL[2]
            elif y >= 10:
                c = YEL[1] if y < 12 else TEAL[0]
            dot(layer, x, y, c)
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    rect(img, 4, 14, 35, 28, RED[1])
    for x in range(4, 36, 5):
        vline(img, x, 14, 28, RED[0])
    hline(img, 4, 35, 14, RED[0])
    frame(img, 3, 13, 36, 29, OUT)
    rect(img, 6, 17, 21, 25, OUT)
    rect(img, 8, 18, 19, 24, TEAL[0])
    for x, y in ((10, 22), (11, 21), (12, 20), (15, 23), (16, 22)):
        dot(img, x, y, TEAL[2])
    rect(img, 6, 15, 21, 16, WHITE)
    for x in range(7, 22, 4):
        vline(img, x, 15, 16, TEAL[1])
    disc(img, 28.5, 21, 5.4, OUT)
    disc(img, 28.5, 21, 4.4, WHITE)
    for a, b in ((-4, -1), (0, -4), (1, 1), (-2, 1)):
        rect(img, 27 + a, 20 + b, 29 + a, 21 + b, RED[1])
    disc(img, 28.5, 21, 1.9, OUT)
    hline(img, 0, 39, 26, OUT)
    hline(img, 0, 39, 27, WHITE)
    hline(img, 0, 39, 28, OUT)
    for x in range(1, 39, 6):
        rect(img, x, 28, x + 1, 31, WHITE)
        vline(img, x + 2, 29, 31, OUT)
    vline(img, 31, 0, 6, OUT)
    poly(img, [(32, 0), (39, 1), (37, 2), (39, 4), (32, 4)], RED[1])
    return img


def lifeguard_legs():
    """The tower's stilts and ladder: repeat downwards (5x2, back wall)."""
    img = canvas(5, 2)
    for a, b in (((5, 0), (34, 15)), ((34, 0), (5, 15))):
        line(img, a[0], a[1], b[0], b[1], WOOD[2], 2)
    outline(img, OUT)
    for x0 in (3, 33):
        tube(img, x0, 0, x0 + 3, 15, (WOOD[1], WOOD[2], WOOD[3]))
        vline(img, x0 - 1, 0, 15, OUT)
        vline(img, x0 + 4, 0, 15, OUT)
    for x0 in (13, 25):
        tube(img, x0, 0, x0 + 1, 15, (WOOD[2], WOOD[3], CREAM))
        vline(img, x0 - 1, 0, 15, OUT)
        vline(img, x0 + 2, 0, 15, OUT)
    for y in (2, 10):
        rect(img, 15, y, 24, y + 1, WOOD[3])
        hline(img, 15, 24, y + 2, OUT)
        hline(img, 15, 24, y - 1, OUT)
    return img


def car(body, shade, light, seat):
    """A little parked convertible (6x2)."""
    img = canvas(6, 2)
    layer = new(48, 16)
    poly(layer, [(2, 3), (5, 2), (8, 5), (18, 5), (20, 5), (33, 5), (38, 6), (45, 7), (46, 9), (46, 12), (2, 12)], body)
    hline(layer, 3, 45, 12, shade)
    line(layer, 8, 5, 33, 5, light)
    line(layer, 33, 5, 44, 7, light)
    hline(layer, 3, 45, 9, WHITE)
    rect(layer, 15, 2, 17, 4, seat)
    rect(layer, 21, 2, 23, 4, seat)
    poly(layer, [(27, 5), (30, 1), (32, 1), (33, 5)], GLASS[1])
    line(layer, 29, 4, 31, 2, WHITE)
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    for cx in (11, 37):
        disc(img, cx, 11.5, 4.4, OUT)
        disc(img, cx, 11.5, 3.2, WHITE)
        disc(img, cx, 11.5, 1.8, OUT)
        dot(img, cx - 1, 11, STEEL[2])
    rect(img, 44, 7, 46, 8, YEL[2])
    rect(img, 2, 4, 3, 6, RED[1])
    rect(img, 0, 10, 2, 12, STEEL[2])
    rect(img, 45, 10, 47, 12, STEEL[2])
    return img


def bench():
    img = canvas(3, 2)
    for y in (2, 6):
        rect(img, 2, y, 21, y + 2, WOOD[3])
        hline(img, 2, 21, y, WOOD[4])
        hline(img, 2, 21, y + 2, WOOD[1])
    rect(img, 1, 10, 22, 11, WOOD[2])
    hline(img, 1, 22, 10, WOOD[4])
    outline(img, OUT)
    for x in (4, 18):
        rect(img, x, 2, x + 1, 15, TEAL[0])
        vline(img, x, 3, 14, TEAL[1])
        vline(img, x - 1, 12, 15, OUT)
        vline(img, x + 2, 12, 15, OUT)
        hline(img, x - 2, x + 3, 15, OUT)
    return img


def lamp_post():
    """A slim teal deco lamp with a glowing globe (2x5)."""
    img = canvas(2, 5)
    tube(img, 7, 11, 9, 39, (TEAL[0], TEAL[1], TEAL[2]))
    vline(img, 6, 11, 39, OUT)
    vline(img, 10, 11, 39, OUT)
    for y, x0, x1 in ((37, 4, 12), (35, 5, 11), (18, 5, 11), (11, 4, 12)):
        frame(img, x0 - 1, y - 1, x1 + 1, y + 3, OUT)
        rect(img, x0, y, x1, y + 2 if y < 37 else y + 2, TEAL[1])
        hline(img, x0, x1, y, TEAL[2])
    disc(img, 8.5, 5.5, 5.6, OUT)
    disc(img, 8.5, 5.5, 4.6, YEL[2])
    disc(img, 7.5, 4.5, 2.2, WHITE)
    rect(img, 6, 0, 11, 1, PINK[1])
    return img


def planter():
    img = canvas(3, 2)
    for tip in ((1, 4), (5, 0), (12, 0), (18, 0), (22, 4), (2, 8), (21, 8)):
        leaf(img, (12, 10), tip, 3, LEAF[2], LEAF[1], LEAF[0], OUT)
    for cx, cy in ((6, 5), (12, 3), (17, 6)):
        disc(img, cx, cy, 2.4, PINK[1])
        dot(img, cx - 1, cy - 1, PINK[2])
        dot(img, cx, cy, YEL[1])
    rect(img, 2, 9, 21, 15, TRUNK[2])
    hline(img, 1, 22, 9, TRUNK[3])
    hline(img, 1, 22, 10, TRUNK[3])
    hline(img, 2, 21, 11, TRUNK[0])
    for x in range(5, 20, 5):
        vline(img, x, 12, 14, TRUNK[1])
    frame(img, 1, 8, 22, 16, OUT)
    return img


def hedge():
    img = canvas(2, 2)
    for cx, cy, r in ((4, 10, 6), (12, 8, 6.6), (-4, 8, 6.6), (20, 10, 6)):
        disc(img, cx, cy, r, LEAF[1])
    rect(img, 0, 10, 15, 15, LEAF[1])
    for cx, cy in ((3, 7), (11, 4)):
        disc(img, cx, cy + 1, 2.8, LEAF[2])
        dot(img, cx - 1, cy, LEAF[3])
    for x, y in ((6, 11), (14, 12), (2, 13), (9, 14)):
        dot(img, x, y, LEAF[0])
        dot(img, x + 1, y, LEAF[0])
    for x, y in ((8, 9), (14, 6), (3, 12)):
        rect(img, x, y, x + 1, y + 1, PINK[1])
        dot(img, x, y, PINK[2])
    outline(img, OUT)
    hline(img, 0, 15, 15, OUT)
    return img


def cafe_table():
    """A parasol over a little round table with two chairs (4x3)."""
    img = canvas(4, 3)
    tube(img, 15, 5, 16, 20, (STEEL[0], STEEL[2], WHITE))
    layer = new(32, 24)
    for x in range(3, 29):
        t = (x - 15.5) / 13
        top = int(8 - 7 * math.sqrt(max(0, 1 - t * t)))
        for y in range(top, 8 + (1 if x % 6 in (2, 3) else 0)):
            c = YEL[1] if ((x - 3) // 5) % 2 == 0 else WHITE
            if y <= top + 1 and c == YEL[1]:
                c = YEL[2]
            dot(layer, x, y, c)
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    rect(img, 9, 15, 22, 16, WHITE)
    frame(img, 8, 14, 23, 17, OUT)
    tube(img, 14, 18, 17, 22, (STEEL[0], STEEL[1], STEEL[2]))
    rect(img, 11, 23, 20, 23, STEEL[0])
    for x in (11, 19):
        rect(img, x, 12, x + 1, 13, RED[1])
        dot(img, x, 11, WHITE)
    for x0, flip in ((0, False), (23, True)):
        ch = new(9, 14)
        rect(ch, 1, 0, 2, 12, TEAL[1])
        rect(ch, 1, 6, 7, 8, TEAL[1])
        hline(ch, 1, 7, 6, TEAL[2])
        rect(ch, 6, 9, 7, 12, TEAL[0])
        outline(ch, OUT)
        if flip:
            ch = ch.transpose(Image.FLIP_LEFT_RIGHT)
        blit(img, ch, x0, 10)
    return img


def taco_stand():
    """A street stand: striped canopy, a counter with a painted taco (4x4)."""
    img = canvas(4, 4)
    rect(img, 3, 8, 28, 18, WOOD[0])
    for x, c in ((6, RED[1]), (10, YEL[1]), (20, TEAL[1]), (24, RED[1])):
        rect(img, x, 13, x + 1, 17, c)
        dot(img, x, 12, c)
    for x0 in (2, 27):
        tube(img, x0, 7, x0 + 2, 30, (WOOD[1], WOOD[3], WOOD[4]))
        vline(img, x0 - 1, 8, 30, OUT)
        vline(img, x0 + 3, 8, 30, OUT)
    layer = new(32, 12)
    poly(layer, [(2, 1), (29, 1), (31, 6), (0, 6)], RED[1])
    for i in range(1, 6, 2):
        poly(layer, [(2 + i * 5, 1), (2 + i * 5 + 4, 1), (i * 5 + 6, 6), (i * 5, 6)], YEL[1])
    for x in range(0, 32):
        scal = [1, 2, 2, 1, 0][x % 5]
        for y in range(7, 7 + scal):
            dot(layer, x, y, RED[1] if (x // 5) % 2 == 0 else YEL[1])
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    rect(img, 1, 19, 30, 30, WOOD[3])
    hline(img, 0, 31, 18, WOOD[4])
    hline(img, 0, 31, 19, WOOD[4])
    hline(img, 1, 30, 20, WOOD[1])
    frame(img, 0, 17, 31, 31, OUT)
    for x in (5, 26):
        vline(img, x, 21, 30, WOOD[2])
    disc(img, 16, 28, 7.2, OUT)
    disc(img, 16, 28, 6.2, YEL[1])
    rect(img, 8, 29, 24, 30, WOOD[3])
    hline(img, 10, 22, 28, WOOD[1])
    for x in range(11, 22, 3):
        disc(img, x, 22 + abs(x - 16) // 3, 1.6, TEAL[1])
    for x in (13, 17, 19):
        dot(img, x, 23, RED[1])
    hline(img, 0, 31, 31, OUT)
    return img


def fountain():
    """The plaza fountain: a bowl and jets over a tiled basin (5x3)."""
    img = canvas(5, 3)
    for x0, x1, top in ((20, 5, 0), (20, 35, 0), (20, 12, 3), (20, 28, 3)):
        for p in bezier((x0, 5), ((x0 + x1) / 2, top - 4), (x1, 15), 30):
            dot(img, int(p[0]), int(p[1]), GLASS[1])
            dot(img, int(p[0]), int(p[1]) + 1, WHITE)
    vline(img, 19, 0, 5, WHITE)
    vline(img, 20, 1, 5, GLASS[1])
    layer = new(40, 24)
    tube(layer, 18, 8, 21, 15, (STEEL[1], STEEL[2], WHITE))
    poly(layer, [(12, 5), (27, 5), (23, 9), (16, 9)], STEEL[2])
    hline(layer, 13, 26, 5, GLASS[1])
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    rect(img, 2, 16, 37, 23, STEEL[2])
    hline(img, 3, 36, 13, TEAL[2])
    hline(img, 2, 37, 14, TEAL[1])
    for x in range(5, 36, 7):
        rect(img, x, 19, x + 2, 21, PINK[1])
        dot(img, x, 19, WHITE)
    frame(img, 0, 15, 39, 18, OUT)
    rect(img, 1, 16, 38, 17, WHITE)
    vline(img, 1, 19, 23, OUT)
    vline(img, 38, 19, 23, OUT)
    hline(img, 1, 38, 23, OUT)
    return img


def container(face, shade, light, label, ink):
    """A shipping container (4x3): solid, to be climbed."""
    img = canvas(4, 3)
    rect(img, 0, 0, 31, 23, face)
    for x in (3, 9, 15, 21, 27):
        vline(img, x, 3, 20, light)
        vline(img, x + 2, 3, 20, shade)
        vline(img, x + 3, 3, 20, shade)
    for y0, y1 in ((0, 2), (21, 23)):
        rect(img, 0, y0, 31, y1, shade)
        hline(img, 0, 31, y0 + 1, light)
    tw = text_width(label, DECO, 1)
    x = (32 - tw) // 2
    rect(img, x - 2, 6, x + tw + 1, 17, shade)
    hline(img, x - 2, x + tw + 1, 5, light)
    text(img, x, 7, label, ink, DECO, shadow=OUT, gap=1)
    frame(img, 0, 0, 31, 23, OUT)
    return img


def crane_lattice():
    img = canvas(2, 2)
    for a, b in (((3, 0), (12, 15)), ((12, 0), (3, 15))):
        line(img, a[0], a[1], b[0], b[1], YEL[1], 1)
        line(img, a[0] + 1, a[1], b[0] + 1, b[1], YEL[0], 1)
    rect(img, 2, 14, 13, 15, YEL[0])
    outline(img, OUT)
    for x0 in (1, 12):
        tube(img, x0, 0, x0 + 2, 15, (YEL[0], YEL[1], YEL[2]))
        vline(img, x0 - 1, 0, 15, OUT)
        vline(img, x0 + 3, 0, 15, OUT)
    return img


def crane_arm():
    img = canvas(2, 2)
    for a, b in (((0, 5), (8, 12)), ((8, 12), (15, 6))):
        line(img, a[0], a[1], b[0], b[1], YEL[1], 2)
    outline(img, OUT)
    rect(img, 0, 0, 15, 5, YEL[1])
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, YEL[2])
    hline(img, 0, 15, 4, YEL[0])
    hline(img, 0, 15, 5, OUT)
    for x in (2, 10):
        poly(img, [(x, 2), (x + 2, 2), (x + 4, 3), (x + 2, 3)], OUT)
    rect(img, 0, 12, 15, 13, YEL[0])
    hline(img, 0, 15, 11, OUT)
    hline(img, 0, 15, 14, OUT)
    return img


def crane_cab():
    """The crane's cabin (3x2)."""
    img = canvas(3, 2)
    rect(img, 1, 3, 22, 14, YEL[1])
    hline(img, 1, 22, 4, YEL[2])
    rect(img, 11, 5, 20, 11, OUT)
    rect(img, 13, 6, 19, 10, GLASS[1])
    line(img, 14, 10, 17, 7, WHITE)
    for x in (3, 6):
        vline(img, x, 6, 11, YEL[0])
        vline(img, x + 1, 6, 11, OUT)
    for x in range(2, 22, 6):
        hline(img, x, x + 2, 13, OUT)
    frame(img, 0, 2, 23, 15, OUT)
    rect(img, 0, 0, 23, 2, STEEL[1])
    hline(img, 0, 23, 0, OUT)
    hline(img, 0, 23, 1, STEEL[2])
    return img


def crane_hook():
    img = canvas(2, 2)
    vline(img, 7, 0, 4, OUT)
    vline(img, 8, 0, 4, STEEL[2])
    rect(img, 5, 4, 10, 7, YEL[1])
    hline(img, 5, 10, 4, YEL[2])
    frame(img, 4, 3, 11, 8, OUT)
    for p in ((7, 9), (8, 10), (8, 11), (9, 12), (8, 13), (7, 14), (5, 14), (4, 13), (4, 11)):
        rect(img, p[0], p[1], p[0] + 1, p[1], STEEL[2])
    outline(img, OUT)
    return img


def wormhole_wall(window=False):
    n0, n1, n2, n3 = WNAVY
    img = new(16, 16, n1)
    hline(img, 0, 15, 0, n2)
    vline(img, 0, 0, 15, n2)
    hline(img, 0, 15, 15, n0)
    vline(img, 15, 0, 15, n0)
    dot(img, 2, 2, n3)
    dot(img, 3, 2, n2)
    dot(img, 2, 3, n2)
    if window:
        rect(img, 3, 3, 12, 12, n0)
        rect(img, 4, 4, 11, 11, WCYAN[0])
        rect(img, 4, 4, 11, 6, WCYAN[1])
        for x, y in ((4, 9), (5, 8), (6, 7), (7, 6), (8, 5), (9, 4)):
            dot(img, x, y, WCYAN[2])
        hline(img, 3, 12, 13, n3)
    return img


def wormhole_stripe():
    img = canvas(2, 1)
    rect(img, 0, 0, 15, 7, WNAVY[0])
    hline(img, 0, 15, 1, WMAG[1])
    hline(img, 0, 15, 2, WMAG[2])
    hline(img, 0, 15, 3, WMAG[1])
    hline(img, 0, 15, 5, WCYAN[1])
    hline(img, 0, 15, 6, WCYAN[0])
    for x in (2, 10):
        hline(img, x, x + 2, 5, WCYAN[2])
    return img


def wormhole_ledge():
    img = canvas(2, 1)
    hline(img, 0, 15, 0, OUT)
    hline(img, 0, 15, 1, WCYAN[2])
    hline(img, 0, 15, 2, WCYAN[1])
    hline(img, 0, 15, 3, WNAVY[3])
    hline(img, 0, 15, 4, WNAVY[2])
    hline(img, 0, 15, 5, OUT)
    for x in (3, 11):
        rect(img, x, 5, x + 2, 6, WMAG[1])
        hline(img, x, x + 2, 7, OUT)
    return img


def wormhole_ring():
    """The tower's great neon emblem: a ring swirling into a wormhole (4x4)."""
    img = canvas(4, 4)
    wall = wormhole_wall()
    for y in (0, 16):
        for x in (0, 16):
            blit(img, wall, x, y)
    for r, c in ((15.4, WNAVY[0]), (14.4, WMAG[1]), (13, WMAG[2]), (11.8, WMAG[0]), (10.6, WNAVY[0])):
        disc(img, 16, 16, r, c)
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - 16, y + 0.5 - 16
            r = math.hypot(dx, dy)
            if r >= 10:
                continue
            k = (math.atan2(dy, dx) * 2 / (2 * math.pi) + r / 6.5) % 1.0
            if r < 2:
                c = WHITE
            elif k < 0.25:
                c = WCYAN[2] if r < 6 else WCYAN[1]
            elif k < 0.5:
                c = WCYAN[0] if r > 4 else WCYAN[1]
            elif k < 0.75:
                c = WNAVY[2]
            else:
                c = WNAVY[1] if r > 5 else WNAVY[3]
            img.putpixel((x, y), c)
    return img


def wormhole_crown():
    """The tower's top: stepped fins and a glowing orb (6x2)."""
    img = canvas(6, 2)
    n0, n1, n2, n3 = WNAVY
    for x0, x1, y in ((0, 47, 11), (8, 39, 7)):
        rect(img, x0, y, x1, 15, n1)
        hline(img, x0, x1, y, WCYAN[1])
        hline(img, x0, x1, y + 1, n3)
        vline(img, x0, y, 15, OUT)
        vline(img, x1, y, 15, OUT)
    disc(img, 24, 4.5, 4.4, WMAG[1])
    disc(img, 23, 3.5, 2.2, WMAG[2])
    dot(img, 22, 2, WHITE)
    for x in range(13, 36, 5):
        vline(img, x, 10, 14, WMAG[1])
    outline(img, OUT)
    return img


def brick_wall(variant=0):
    b0, b1, b2, b3 = BRICK
    img = new(16, 16, b2)
    for row, y in enumerate(range(0, 16, 4)):
        hline(img, 0, 15, y + 3, b1)
        off = 0 if row % 2 == 0 else 4
        for x in range(off, 16, 8):
            vline(img, (x + 7) % 16, y, y + 2, b1)
        hline(img, off + 1, off + 3, y, b3)
    if variant:
        rect(img, 0, 4, 6, 6, b1)
        rect(img, 8, 12, 14, 14, b3)
        for x, y in ((3, 5), (4, 6), (9, 8)):
            dot(img, x, y, b0)
    return img


def brick_window():
    img = brick_wall()
    rect(img, 2, 1, 13, 14, OUT)
    rect(img, 3, 2, 12, 12, STEEL[0])
    for x in (4, 7, 10):
        rect(img, x, 3, x + 1, 11, TEAL[0])
        dot(img, x, 3, TEAL[1])
    vline(img, 3, 2, 12, STEEL[2])
    hline(img, 3, 12, 7, STEEL[1])
    rect(img, 1, 13, 14, 14, STEEL[2])
    hline(img, 2, 14, 15, BRICK[0])
    return img


def ac_unit():
    img = canvas(3, 2)
    rect(img, 0, 0, 23, 15, STEEL[1])
    hline(img, 0, 23, 1, STEEL[2])
    hline(img, 0, 23, 2, WHITE)
    hline(img, 0, 23, 3, STEEL[0])
    disc(img, 8, 9.5, 5.2, STEEL[0])
    disc(img, 8, 9.5, 4, OUT)
    for dx, dy in ((0, -3), (3, 0), (0, 3), (-3, 0)):
        line(img, 8, 9, 8 + dx, 9 + dy, STEEL[2])
    dot(img, 8, 9, TEAL[1])
    for y in (6, 8, 10, 12):
        hline(img, 15, 21, y, STEEL[0])
        hline(img, 15, 21, y + 1, STEEL[2])
    dot(img, 21, 4, RED[1])
    frame(img, 0, 0, 23, 15, OUT)
    return img


def water_tank():
    img = canvas(3, 3)
    for a, b in (((5, 16), (18, 23)), ((18, 16), (5, 23))):
        line(img, a[0], a[1], b[0], b[1], STEEL[1], 1)
    for x in (3, 18):
        tube(img, x, 15, x + 2, 23, (STEEL[0], STEEL[1], STEEL[2]))
    outline(img, OUT)
    layer = new(24, 24)
    tube(layer, 2, 5, 21, 16, (RED[0], RED[1], PINK[1]))
    for y in (7, 13):
        hline(layer, 2, 21, y, YEL[1])
        hline(layer, 2, 21, y + 1, YEL[0])
    poly(layer, [(1, 6), (11, 0), (12, 0), (22, 6)], STEEL[2])
    poly(layer, [(12, 0), (22, 6), (14, 6)], STEEL[1])
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    return img


def skylight():
    img = canvas(4, 2)
    poly(img, [(1, 12), (6, 3), (25, 3), (30, 12)], GLASS[1])
    for x in (9, 16, 23):
        line(img, x, 3, x + (x - 16) // 3, 12, WHITE)
        line(img, x + 1, 3, x + 1 + (x - 16) // 3, 12, STEEL[1])
    for x, y in ((10, 9), (11, 8), (12, 7), (19, 10), (20, 9)):
        dot(img, x, y, WHITE)
    hline(img, 6, 25, 4, WHITE)
    outline(img, OUT)
    rect(img, 0, 12, 31, 15, STEEL[2])
    hline(img, 0, 31, 15, STEEL[0])
    hline(img, 0, 31, 11, OUT)
    return img


def pipe_v():
    img = canvas(1, 2)
    tube(img, 2, 0, 5, 15, (TEAL[0], TEAL[1], TEAL[1]))
    vline(img, 3, 0, 15, STEEL[2])
    vline(img, 1, 0, 15, OUT)
    vline(img, 6, 0, 15, OUT)
    rect(img, 0, 6, 7, 8, STEEL[1])
    hline(img, 0, 7, 5, OUT)
    hline(img, 0, 7, 9, OUT)
    hline(img, 0, 7, 6, STEEL[2])
    return img


def laundry():
    """A washing line strung across the alley (6x2, back wall)."""
    img = canvas(6, 2)

    def at(x):
        return 1 + round(2.5 * math.sin(math.pi * x / 47))

    for x in range(48):
        dot(img, x, at(x), OUT)
    y = at(8) + 1
    poly(img, [(4, y), (12, y), (15, y + 3), (12, y + 5), (12, y + 4), (12, y + 10), (4, y + 10), (4, y + 4), (4, y + 5), (1, y + 3)], TEAL[1])
    hline(img, 5, 11, y + 5, WHITE)
    hline(img, 5, 11, y + 6, WHITE)
    y = at(22) + 1
    poly(img, [(18, y), (26, y), (27, y + 9), (23, y + 9), (22, y + 5), (21, y + 9), (17, y + 9)], RED[1])
    for x, yy in ((20, 2), (24, 4), (19, 7)):
        rect(img, x, y + yy, x + 1, y + yy, YEL[1])
    y = at(32) + 1
    for x in (29, 33):
        rect(img, x, y, x + 1, y + 6, YEL[1])
        rect(img, x + 1, y + 5, x + 2, y + 6, YEL[1])
        hline(img, x, x + 1, y + 1, WHITE)
    y = at(42) + 1
    rect(img, 39, y, 45, y + 10, WHITE)
    for yy in (2, 8):
        hline(img, 39, 45, y + yy, GRN[2])
    outline(img, OUT)
    for x in (5, 11, 19, 25, 30, 34, 40, 44):
        rect(img, x, at(x) - 1, x, at(x) + 1, STEEL[2])
    return img


def dumpster():
    """A big bin (4x2): solid, to climb on."""
    img = canvas(4, 2)
    rect(img, 1, 4, 30, 13, GRN[0])
    for x in (4, 13, 22):
        rect(img, x, 6, x + 5, 11, TEAL[0])
        vline(img, x, 6, 11, GRN[2])
    rect(img, 0, 0, 31, 3, STEEL[1])
    hline(img, 0, 31, 1, STEEL[2])
    frame(img, 0, 0, 31, 3, OUT)
    vline(img, 15, 0, 3, OUT)
    vline(img, 16, 1, 2, STEEL[2])
    hline(img, 1, 30, 4, GRN[2])
    frame(img, 0, 4, 31, 13, OUT)
    for x in (3, 25):
        disc(img, x + 2, 14, 2.2, OUT)
        dot(img, x + 2, 14, STEEL[2])
    return img


def fire_escape():
    """An iron landing with its rail (4x2): the bottom row is the one-way floor."""
    img = canvas(4, 2)
    for x in range(2, 31, 6):
        vline(img, x, 1, 7, STEEL[2])
        vline(img, x + 1, 1, 7, STEEL[0])
    hline(img, 0, 31, 0, OUT)
    hline(img, 0, 31, 1, STEEL[2])
    hline(img, 0, 31, 2, OUT)
    outline(img, OUT)
    rect(img, 0, 8, 31, 12, STEEL[1])
    hline(img, 0, 31, 8, OUT)
    hline(img, 0, 31, 9, STEEL[2])
    hline(img, 0, 31, 12, OUT)
    for x in range(2, 31, 4):
        rect(img, x, 10, x + 1, 11, OUT)
    for x0 in (3, 24):
        line(img, x0, 13, x0 + 4, 15, STEEL[0])
        line(img, x0 + 4, 13, x0, 15, STEEL[0])
    return img


def fire_ladder():
    img = canvas(2, 2)
    for x0 in (2, 12):
        tube(img, x0, 0, x0 + 1, 15, (STEEL[0], STEEL[2], STEEL[2]))
        vline(img, x0 - 1, 0, 15, OUT)
        vline(img, x0 + 2, 0, 15, OUT)
    for y in (2, 10):
        hline(img, 4, 11, y, STEEL[2])
        hline(img, 4, 11, y + 1, STEEL[0])
        hline(img, 4, 11, y + 2, OUT)
    return img


def graffiti(label, c1, c2):
    """Spray paint on the brickwork (2 rows, opaque)."""
    tw = text_width(label, DECO, 2)
    w = (tw + 6 + 7) // 8
    img = canvas(w, 2)
    wall = brick_wall()
    for x in range(0, w * 8, 16):
        blit(img, wall, x, 0)
    layer = new(w * 8, 16)
    x0 = (w * 8 - tw) // 2
    for cx, cy in text_mask(label, DECO, 2):
        skew = cy // 4
        for i in (0, 1):
            dot(layer, x0 + cx - skew + 1 + i, 3 + cy, c1 if cy < 5 else c2)
    outline(layer, WHITE)
    outline(layer, OUT)
    blit(img, layer, 0, 0)
    for x in (x0 + 2, x0 + tw - 4):
        vline(img, x, 13, 15, c2)
    return img


def day_sheet():
    sh = Tileset("sol-day", "Sol City by day", terrain("sol-day"), base_collision(), DAY)
    add = sh.add
    # Beach.
    for name, img, note, rep in (
            ("sand-top", sand_stamp("top"), "beach surface: row 0 is the walkable top", "x"),
            ("sand-fill", sand_stamp("fill"), "sand under the surface", "xy"),
            ("sand-left", sand_stamp("left"), "west end of a sand bank", "y"),
            ("sand-right", sand_stamp("right"), "east end of a sand bank", "y")):
        add(name, img, "sand", note, coll=solid(img), repeat=rep)
    for name, a, b, classes in (("sand-slope-up", 0, 16, {(0, 1): "slope-up", (1, 0): "slope-up", (1, 1): "solid"}),
                                ("sand-slope-down", 16, 0, {(0, 0): "slope-down", (1, 1): "slope-down", (1, 0): "solid"})):
        add(name, sand_slope(a, b), "sand", "dune slope (2x2) rising from the floor line of its bottom row", coll=classes)
    add("sandcastle", sandcastle(), "sand", "sandcastle, bottom on the floor")
    add("starfish", starfish(), "sand", "starfish lying on the floor")
    add("shell", shell(), "sand", "shell lying on the floor")
    # Water and pier.
    add("water", water_stamp(SEA), "sand", "sea surface: hazard (deadly), repeats sideways", coll=hazard(2, 2), repeat="x")
    add("water-deep", water_stamp(SEA, True), "sand", "water under the surface: hazard, repeats both ways", coll=hazard(2, 2), repeat="xy")
    img = boardwalk()
    add("boardwalk", img, "wood", "plank deck one tile thick (one-way), repeats sideways", coll=oneway(img), repeat="x")
    add("pier-post", pier_post(), "wood", "barnacled pile under decks and in water; stack downwards", repeat="y")
    add("pier-rope", pier_rope(), "wood", "post and rope rail, bottom on the deck", repeat="x")
    add("buoy", buoy(), "metal", "buoy: its bottom row on the water's surface row")
    add("life-ring", life_ring(), "metal", "life ring on a wall or rail")
    add("sailboat", sailboat(), "wood", "moored yacht, hull on the water's surface row")
    # Facades.
    for name, rmp, pal in (("pink", FPINK, "facade"), ("mint", FMINT, "facade"), ("lav", FLAV, "stucco"), ("peach", FPEACH, "stucco")):
        add(f"wall-{name}", facade_wall(rmp), pal, f"{name} stucco, plain", repeat="xy")
        add(f"wall-{name}-window", facade_window(rmp), pal, f"deco window in the {name} facade", repeat="x")
        add(f"wall-{name}-band", facade_band(rmp), pal, "speed stripes between floors", repeat="x")
        add(f"wall-{name}-crown", facade_crown(rmp), pal, "stepped deco parapet capping a facade (bottom row = top floor line)", repeat="x")
    add("wall-pink-porthole", facade_porthole(FPINK), "facade", "porthole window")
    add("wall-pink-pilaster", facade_pilaster(FPINK), "facade", "fluted pilaster: a facade's edge", repeat="y")
    add("wall-lav-pilaster", facade_pilaster(FLAV), "stucco", "fluted pilaster: a facade's edge", repeat="y")
    for name, rmp, pal in (("pink", FPINK, "facade"), ("mint", FMINT, "facade")):
        img = roof_ledge(rmp)
        add(f"ledge-{name}", img, pal, "cornice ledge: one-way, repeats sideways", coll=oneway(img), repeat="x")
        img = parapet(rmp)
        add(f"parapet-{name}", img, pal, "solid roof edge one tile thick, repeats sideways", coll=solid(img), repeat="x")
    img = balcony()
    add("balcony", img, "facade", "balcony slab: one-way top row, bracket below", coll=oneway(img), repeat="x")
    add("railing", railing(), "facade", "white porthole rail: bottom on a balcony or roof", repeat="x")
    for name, cols, pal in (("pink", (PINK[1], PINK[0], PINK[2]), "plant"), ("teal", (TEAL[1], TEAL[0], TEAL[2]), "metal"),
                            ("yellow", (YEL[1], YEL[0], YEL[2]), "metal")):
        img = awning(*cols)
        add(f"awning-{name}", img, pal, "striped awning: one-way top row, scalloped fringe below", coll=oneway(img), repeat="x")
    add("neon-trim-pink", neon_trim(NPINK[1], NPINK[0]), "neon", "neon tube along a facade", repeat="x")
    for style, pal in (("deco", "metal"), ("glass", "metal"), ("club", "neon"), ("metal", "alley")):
        add(f"doorway-{style}", doorway_day(style), pal,
            "crown over a door (4x2): the 16x32 door sprite stands in columns 1-2 right below it (door entity x = stamp x*8+16, "
            "feet y = (stamp y+6)*8)")
    # Neon.
    for name, label, cols, border, gap, icon in (
            ("sign-hotel", "HOTEL", (NPINK[1], NPINK[0]), NCYAN[0], 3, None),
            ("sign-solana-sands", "SOLANA SANDS", (NYEL[1], NORG), NPINK[0], 2, None),
            ("sign-cafe", "CAFE", (NCYAN[1], NCYAN[0]), NPINK[0], 3, None),
            ("sign-tacos", "TACOS", (NYEL[1], NORG), NGRN, 3, None),
            ("sign-arcade", "ARCADE", (NCYAN[1], NPUR), NYEL[0], 3, None),
            ("sign-club", "CLUB", (NPINK[1], NMAG), NCYAN[0], 3, None),
            ("sign-wagmi", "WAGMI", (WHITE, NGRN), NPUR, 3, None),
            ("sign-gm", "GM", (NYEL[1], NORG), NCYAN[0], 3, sun_icon)):
        add(name, neon_board(label, cols[0], cols[1], border, ND[0], ND[1], OUT, gap, icon), "neon", f"{label} neon marquee")
    for name, label, d, cols in (
            ("sign-beach", "BEACH", "left", (TEAL[1], TEAL[2], TEAL[0], WHITE, OUT)),
            ("sign-zoo", "ZOO", "right", (YEL[1], YEL[2], YEL[0], OUT, None)),
            ("sign-marina", "MARINA", "right", (TEAL[1], TEAL[2], TEAL[0], WHITE, OUT))):
        face, light, dark, ink, shd = cols
        add(name, sign(label, d, face, light, dark, ink, OUT, shd), "metal", f"'{label}' arrow board (hang it, or put sign-post under it)")
    img = canvas(2, 1)
    tube(img, 6, 0, 9, 7, (STEEL[0], STEEL[1], STEEL[2]))
    vline(img, 5, 0, 7, OUT)
    vline(img, 10, 0, 7, OUT)
    add("sign-post", img, "metal", "short post under a board; stack downwards", repeat="y")
    # Plants and beach furniture.
    add("palm-tall", palm(6, 9, 18, (26, 24), -4, 22), "plant", "tall leaning palm, foot at pixel x 18 of its bottom row")
    add("palm-short", palm(5, 5, 22, (19, 17), 4, 17), "plant", "short palm, foot at pixel x 22 of its bottom row")
    add("hedge", hedge(), "plant", "flowering hedge, bottom on the floor", repeat="x")
    add("planter", planter(), "plant", "street planter with hibiscus, bottom on the floor")
    add("umbrella-pink", umbrella(PINK[1], PINK[0], PINK[2]), "plant", "beach umbrella, bottom on the floor")
    add("lounger", lounger(TEAL[1], TEAL[0], OUT, WOOD[2], WHITE), "wood", "sun lounger, bottom on the floor")
    add("surfboard", surfboard(PINK[1], PINK[0], YEL[1]), "plant", "surfboard stuck upright, bottom on the floor")
    add("cabana", cabana(TEAL[1], TEAL[0]), "wood", "striped beach tent with an open front (the chrome safe goes inside), bottom on the floor")
    add("lifeguard-hut", lifeguard_hut(), "metal", "lifeguard tower's hut: bottom row just above its boardwalk deck")
    add("lifeguard-legs", lifeguard_legs(), "wood", "tower stilts and ladder under the deck: stack downwards", repeat="y")
    # Street.
    add("bench", bench(), "wood", "bench, bottom on the floor")
    add("lamp-post", lamp_post(), "metal", "deco lamp post, bottom on the floor")
    add("cafe-table", cafe_table(), "metal", "parasol table with two chairs, bottom on the floor")
    add("taco-stand", taco_stand(), "wood", "taco stand, bottom on the floor")
    add("fountain", fountain(), "metal", "plaza fountain, bottom on the floor")
    add("car-pink", car(PINK[1], PINK[0], PINK[2], TEAL[1]), "metal", "parked convertible, wheels on the floor")
    add("car-teal", car(TEAL[1], TEAL[0], TEAL[2], PINK[1]), "metal", "parked convertible, wheels on the floor")
    # Marina.
    img = container(RED[1], RED[0], PINK[1], "SOL", WHITE)
    add("container", img, "metal", "red shipping container 'SOL': solid, climbable", coll=solid(img))
    add("crane-lattice", crane_lattice(), "metal", "crane mast, stack downwards", repeat="y")
    img = crane_arm()
    add("crane-arm", img, "metal", "crane jib: one-way top, repeats sideways", coll=oneway(img), repeat="x")
    add("crane-cab", crane_cab(), "metal", "crane cabin on the mast")
    add("crane-hook", crane_hook(), "metal", "hook hanging under the jib")
    # Wormhole tower.
    add("wormhole-wall", wormhole_wall(), "worm", "Wormhole tower cladding", repeat="xy")
    add("wormhole-window", wormhole_wall(True), "worm", "Wormhole tower window", repeat="xy")
    add("wormhole-stripe", wormhole_stripe(), "worm", "neon band across the tower", repeat="x")
    img = wormhole_ledge()
    add("wormhole-ledge", img, "worm", "neon ledge: one-way", coll=oneway(img), repeat="x")
    add("wormhole-ring", wormhole_ring(), "worm", "the great neon ring emblem (opaque, among wormhole-wall)")
    add("sign-wormhole", neon_board("WORMHOLE", WHITE, WMAG[1], WCYAN[1], WNAVY[0], WNAVY[2], OUT, 2), "worm", "WORMHOLE neon")
    add("wormhole-crown", wormhole_crown(), "worm", "tower-top fins and orb: bottom on the roof line")
    # Back alley and rooftops.
    add("brick-wall", brick_wall(), "alley", "alley brickwork", repeat="xy")
    add("brick-window", brick_window(), "alley", "barred window in the brick")
    img = ac_unit()
    add("ac-unit", img, "alley", "air conditioner: one-way lid (a step)", coll=oneway(img))
    add("pipe-v", pipe_v(), "alley", "drain pipe, stack downwards", repeat="y")
    add("laundry", laundry(), "alley", "washing line across the alley")
    img = dumpster()
    add("dumpster", img, "alley", "dumpster: solid, a step up", coll=solid(img))
    img = fire_escape()
    add("fire-escape", img, "alley", "iron landing: row 1 is the one-way floor, the rail above it", coll=oneway(img, row=1), repeat="x")
    add("fire-ladder", fire_ladder(), "alley", "fire ladder (decor only), stack downwards", repeat="y")
    add("graffiti-gm", graffiti("GM", YEL[1], RED[1]), "alley", "sprayed GM (opaque, on brick-wall)")
    add("water-tank", water_tank(), "metal", "rooftop water tank, bottom on the roof")
    add("skylight", skylight(), "metal", "glass skylight, bottom on the roof")
    return sh


# ======================================================================================
# sol-jungle stamps.

def fire(img, cx, base, w, h, lean=0):
    flame(img, cx, base, w, h, (FIRE[1], FIRE[2], FIRE[3], FIRE[4]), lean=lean, edge=FIRE[0])


def log_post(img, x0, x1, y0, y1, seed=0):
    """A great upright log: round shading and bark grooves (period 16 downwards)."""
    b0, b1, b2, b3, b4 = BARK
    w = x1 - x0 + 1
    for x in range(x0, x1 + 1):
        k = (x - x0 + 0.5) / w
        c = b1 if k < 0.1 else b3 if k < 0.2 else b4 if k < 0.34 else b3 if k < 0.52 else b2 if k < 0.76 else b1
        vline(img, x, y0, y1, c)
    for y in range(y0, y1 + 1):
        ph = (y + seed * 5) % 16
        for x, a, n, c in ((x0 + 2, 1, 6, b2), (x0 + w // 2 + 1, 8, 7, b1), (x1 - 2, 4, 5, b0), (x0 + w // 2 - 3, 12, 3, b2)):
            if w > 5 and a <= ph < a + n:
                dot(img, x, y, c)
    vline(img, x0 - 1, y0, y1, JOUT)
    vline(img, x1 + 1, y0, y1, JOUT)


def iron_band(img, x0, x1, y):
    rect(img, x0, y, x1, y + 4, IRON[1])
    hline(img, x0, x1, y, JOUT)
    hline(img, x0 + 1, x1 - 1, y + 1, IRON[2])
    hline(img, x0, x1, y + 4, JOUT)
    for x in range(x0 + 3, x1 - 1, 6):
        dot(img, x, y + 2, CREAM)
        dot(img, x + 1, y + 3, IRON[0])
    vline(img, x0, y, y + 4, JOUT)
    vline(img, x1, y, y + 4, JOUT)


def stone_block(img, x0, y0, x1, y1, moss=True):
    s0, s1, s2, s3, s4 = ROCKJ
    rect(img, x0, y0, x1, y1, s2)
    row = 0
    for y in range(y0, y1 + 1, 8):
        hline(img, x0, x1, y, s3)
        hline(img, x0, x1, min(y1, y + 7), s0)
        hline(img, x0 + 1, x1 - 1, min(y1, y + 6), s1)
        for x in range(x0 + (6 if row % 2 else 14), x1 - 2, 14):
            vline(img, x, y, min(y1, y + 7), s0)
            vline(img, x + 1, y + 1, min(y1, y + 6), s3)
        row += 1
    for x, y in ((x0 + 3, y0 + 2), (x0 + 4, y0 + 2), (x1 - 5, y0 + 10)):
        if y <= y1:
            dot(img, x, y, s4)
    if moss:
        for x in range(x0, x1 + 1):
            d = (0, 1, 2, 3, 2, 1, 0, 0, 0, 1, 1, 0, 0, 2, 4, 2)[(x - x0) % 16]
            for k in range(d):
                dot(img, x, y0 + k, MOSS[2] if k == 0 else MOSS[1] if k < 3 else MOSS[0])
    frame(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, JOUT)


def fire_bowl_part(img, cx, base):
    """A wide iron brazier with a tall fire; `base` is the bowl's lowest row."""
    fire(img, cx - 5, base - 6, 7, 11, lean=-3)
    fire(img, cx + 5, base - 6, 7, 10, lean=3)
    fire(img, cx, base - 5, 12, base - 5, lean=1)
    layer = new(img.width, img.height)
    poly(layer, [(cx - 11, base - 6), (cx + 10, base - 6), (cx + 6, base - 1), (cx - 7, base - 1)], IRON[1])
    hline(layer, cx - 10, cx + 9, base - 5, IRON[2])
    for x in range(cx - 8, cx + 9, 4):
        dot(layer, x, base - 3, FIRE[3])
    rect(layer, cx - 4, base - 1, cx + 3, base, IRON[0])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)


def gate_cap():
    """The head of a gate pillar (4x5): a blazing brazier on a carved stone capital."""
    img = canvas(4, 5)
    log_post(img, 3, 14, 36, 39, seed=0)
    log_post(img, 17, 28, 36, 39, seed=2)
    vline(img, 16, 36, 39, JOUT)
    stone_block(img, 1, 25, 30, 34, moss=False)
    hline(img, 1, 30, 25, ROCKJ[4])
    for x in range(4, 28, 6):
        poly(img, [(x, 28), (x + 3, 32), (x + 5, 28)], ROCKJ[0])
        dot(img, x + 2, 28, FIRE[3])
    hline(img, 0, 31, 35, JOUT)
    fire_bowl_part(img, 16, 24)
    return img


def gate_shaft():
    """Two lashed logs (4x1): stack downwards."""
    img = canvas(4, 1)
    log_post(img, 3, 14, 0, 7, seed=0)
    log_post(img, 17, 28, 0, 7, seed=2)
    vline(img, 16, 0, 7, JOUT)
    return img


def gate_shaft_torch():
    """The shaft where it carries an iron band and a flaming sconce (4x4)."""
    img = canvas(4, 4)
    log_post(img, 3, 14, 0, 31, seed=0)
    log_post(img, 17, 28, 0, 31, seed=2)
    vline(img, 16, 0, 31, JOUT)
    iron_band(img, 1, 30, 22)
    sconce_part(img, 16, 2)
    return img


def gate_base():
    """The mossy stone plinth (4x2): bottom on the floor."""
    img = canvas(4, 2)
    stone_block(img, 1, 1, 30, 15)
    return img


def sconce_part(img, cx, y):
    """A wall torch: its flame from y to y+13, the iron holder below."""
    fire(img, cx, y + 12, 10, 13, lean=1)
    layer = new(img.width, img.height)
    poly(layer, [(cx - 5, y + 11), (cx + 4, y + 11), (cx + 2, y + 15), (cx - 3, y + 15)], IRON[1])
    hline(layer, cx - 4, cx + 3, y + 12, IRON[2])
    rect(layer, cx - 2, y + 16, cx + 1, y + 19, BARK[1])
    vline(layer, cx - 2, y + 16, y + 19, BARK[3])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)


def torch_sconce():
    img = canvas(2, 3)
    sconce_part(img, 8, 2)
    return img


def fire_bowl():
    img = canvas(3, 3)
    fire_bowl_part(img, 12, 18)
    tube(img, 10, 19, 13, 22, (IRON[0], IRON[1], IRON[2]))
    vline(img, 9, 19, 22, JOUT)
    vline(img, 14, 19, 22, JOUT)
    rect(img, 6, 22, 17, 23, IRON[1])
    frame(img, 5, 21, 18, 24, JOUT)
    return img


def sign_board_wood(img, x0, y0, x1, y1):
    rect(img, x0, y0, x1, y1, BARK[1])
    for y in range(y0 + 7, y1 - 2, 7):
        hline(img, x0 + 3, x1 - 3, y, BARK[0])
    frame(img, x0, y0, x1, y1, JOUT)
    frame(img, x0 + 1, y0 + 1, x1 - 1, y1 - 1, FIRE[3])
    frame(img, x0 + 2, y0 + 2, x1 - 2, y1 - 2, JOUT)
    for x, y in ((x0 + 1, y0 + 1), (x1 - 1, y0 + 1), (x0 + 1, y1 - 1), (x1 - 1, y1 - 1)):
        dot(img, x, y, CREAM)


POSTER = [FIRE[4]] * 3 + [FIRE[3]] * 4 + [FIRE[2]] * 3 + [FIRE[1]] * 3


def poster_sign(w, label, rows=3):
    img = canvas(w, rows)
    px = w * 8
    sign_board_wood(img, 0, 1, px - 1, rows * 8 - 2)
    tw = text_width(label, BIG, 1)
    banded(img, (px - tw) // 2, (rows * 8 - 13) // 2, label, POSTER, BIG, edge=JOUT, gap=1)
    return img


def palisade():
    """A wall of upright logs lashed with iron (2x2)."""
    img = new(16, 16)
    rect(img, 0, 0, 15, 15, JOUT)
    for i, x0 in enumerate((0, 8)):
        b0, b1, b2, b3, b4 = BARK
        for x, c in zip(range(x0, x0 + 8), (JOUT, b3, b4, b3, b2, b2, b1, b0)):
            vline(img, x, 0, 15, c)
        for y in range(16):
            if (y + i * 7) % 16 in (11, 12, 13):
                dot(img, x0 + 4, y, b2)
    rect(img, 0, 3, 15, 7, IRON[1])
    hline(img, 0, 15, 3, JOUT)
    hline(img, 0, 15, 4, IRON[2])
    hline(img, 0, 15, 7, JOUT)
    for x in (3, 11):
        dot(img, x, 5, CREAM)
        dot(img, x + 1, 6, IRON[0])
    return img


def palisade_top():
    img = canvas(2, 2)
    for i, x0 in enumerate((0, 8)):
        b0, b1, b2, b3, b4 = BARK
        tip = 1 + i * 3
        for y in range(tip, 16):
            half = min(3.5, (y - tip) * 0.55 + 0.5)
            for x in range(x0, x0 + 8):
                off = abs(x + 0.5 - (x0 + 4))
                if off <= half:
                    c = (JOUT, b3, b4, b3, b2, b2, b1, b0)[x - x0]
                    if off > half - 1:
                        c = JOUT
                    elif y < tip + 5:
                        c = CREAM if x < x0 + 4 else b4
                    dot(img, x, y, c)
    return img


def beam_stamp():
    """A squared lintel beam with an iron strap (2x2)."""
    img = canvas(2, 2)
    b0, b1, b2, b3, b4 = BARK
    rect(img, 0, 0, 15, 15, b2)
    for y, c in ((0, JOUT), (1, b4), (2, b3), (12, b1), (13, b1), (14, b0), (15, JOUT)):
        hline(img, 0, 15, y, c)
    hline(img, 2, 6, 6, b1)
    hline(img, 9, 12, 10, b1)
    hline(img, 9, 12, 9, b3)
    rect(img, 6, 0, 9, 15, IRON[1])
    vline(img, 7, 0, 15, IRON[2])
    vline(img, 5, 0, 15, JOUT)
    vline(img, 10, 0, 15, JOUT)
    for y in (3, 11):
        dot(img, 8, y, CREAM)
    return img


def bolt(img, x, y, c, edge=None):
    layer = new(img.width, img.height)
    poly(layer, [(x + 4, y), (x, y + 6), (x + 2, y + 6), (x + 1, y + 10), (x + 6, y + 4), (x + 4, y + 4), (x + 6, y)], c)
    if edge:
        outline(layer, edge)
    blit(img, layer, 0, 0)


def danger_sign():
    """DANGER / 10000 VOLTS on a yellow plate (11x3)."""
    img = canvas(11, 3)
    board(img, 0, 0, 87, 23, SIGNY[1], SIGNY[1], SIGNY[0], BLACK)
    rect(img, 2, 2, 85, 11, FIRE[1])
    tw = text_width("DANGER", DECO, 2)
    text(img, (88 - tw) // 2, 2, "DANGER", WHITE, DECO, shadow=BLACK, gap=2)
    for x in (8, 73):
        bolt(img, x, 1, SIGNY[1], BLACK)
    tw = text_width("10000 VOLTS", DECO, 1)
    text(img, (88 - tw) // 2 + 1, 13, "10000 VOLTS", BLACK, DECO, gap=1)
    return img


def volts_sign():
    img = canvas(2, 2)
    poly(img, [(7, 0), (8, 0), (15, 14), (0, 14)], BLACK)
    poly(img, [(7, 3), (8, 3), (12, 12), (3, 12)], SIGNY[1])
    for p in ((8, 4), (7, 5), (7, 6), (6, 7), (7, 7), (8, 7), (9, 7), (8, 8), (8, 9), (7, 10), (6, 11)):
        dot(img, *p, BLACK)
    return img


def park_board(label, direction=None, warn=False):
    if warn:
        return sign(label, direction, SIGNY[1], WHITE, SIGNY[0], BLACK, JOUT, None)
    return sign(label, direction, BARK[1], BARK[3], BARK[0], CREAM, JOUT, JOUT)


def magic_eden_sign():
    tw = text_width("MAGIC EDEN", DECO, 1)
    w = (tw + 8 + 7) // 8
    img = canvas(w, 2)
    px = w * 8
    board(img, 0, 0, px - 1, 15, MOSS[0], MOSS[1], JOUT, JOUT)
    hline(img, 3, px - 4, 13, FIRE[3])
    text(img, (px - tw) // 2, 3, "MAGIC EDEN", FIRE[4], DECO, shadow=JOUT, gap=1)
    return img


def info_board():
    img = canvas(4, 3)
    for x in (4, 25):
        log_post(img, x, x + 2, 15, 23)
    board(img, 0, 0, 31, 17, BARK[2], BARK[3], BARK[1], JOUT)
    rect(img, 3, 3, 28, 14, CREAM)
    frame(img, 2, 2, 29, 15, JOUT)
    poly(img, [(5, 6), (11, 4), (16, 7), (22, 5), (26, 7), (24, 12), (17, 13), (12, 11), (6, 12)], MOSS[2])
    for a, b in (((6, 11), (13, 7)), ((13, 7), (19, 10)), ((19, 10), (25, 8))):
        line(img, a[0], a[1], b[0], b[1], BARK[1])
    for x, y in ((9, 7), (17, 6), (22, 10)):
        rect(img, x, y, x + 1, y + 1, FIRE[1])
    return img


def fence_pylon():
    """A striped steel pylon with insulators (2x6, back wall)."""
    img = canvas(2, 6)
    tube(img, 5, 6, 10, 47, (IRON[0], IRON[1], IRON[2]))
    vline(img, 4, 6, 47, JOUT)
    vline(img, 11, 6, 47, JOUT)
    for y in range(34, 47):
        for x in range(5, 11):
            dot(img, x, y, (SIGNY[1] if x < 9 else SIGNY[0]) if (x + y) % 8 < 4 else BLACK)
    for y in (10, 18, 26):
        rect(img, 1, y, 14, y + 2, CREAM)
        hline(img, 1, 14, y + 2, BARK[3])
        frame(img, 0, y - 1, 15, y + 3, JOUT)
        rect(img, 6, y - 1, 9, y + 3, IRON[2])
    disc(img, 8, 4, 4.4, JOUT)
    disc(img, 8, 4, 3.4, FIRE[1])
    dot(img, 7, 2, WHITE)
    dot(img, 6, 3, FIRE[4])
    return img


def fence_wire():
    """Three live wires between pylons (2x3, back wall), a spark on one."""
    img = canvas(2, 3)
    for y in (3, 11, 19):
        hline(img, 0, 15, y, IRON[2])
        hline(img, 0, 15, y + 1, JOUT)
    for x, y in ((5, 3), (12, 19)):
        for dx, dy, c in ((0, -2, FIRE[4]), (1, -1, FIRE[3]), (0, 0, WHITE), (-1, 1, FIRE[4]), (0, 2, FIRE[3]), (-3, 0, FIRE[3]), (3, 0, FIRE[4])):
            dot(img, x + dx, y + dy, c)
    return img


def stripes(a, b):
    img = canvas(2, 1)
    for y in range(8):
        for x in range(16):
            dot(img, x, y, a if (x + y) % 8 < 4 else b)
    hline(img, 0, 15, 0, b)
    hline(img, 0, 15, 7, b)
    return img


def fern(w, h, spread):
    img = canvas(w, h)
    cx, base = w * 4, h * 8 - 1
    sx, sy = spread
    for ex, ey, mx, my, wd, k in ((-0.55, -0.95, -0.15, -0.9, 3.4, 1), (0.6, -0.92, 0.2, -0.95, 3.4, 1), (0.02, -1.0, -0.05, -0.6, 3.0, 1),
                                  (-1.0, -0.25, -0.6, -1.0, 4.2, 0), (1.0, -0.3, 0.55, -1.05, 4.2, 0),
                                  (-0.72, -0.05, -0.35, -0.6, 3.2, 0), (0.75, -0.04, 0.4, -0.55, 3.2, 0)):
        upper, lower = (JLEAF[2], JLEAF[1]) if k else (JLEAF[3], JLEAF[2])
        frond(img, (cx, base), (cx + mx * sx, base + my * sy), (cx + ex * sx, base + ey * sy), wd * sx / 27, upper, lower,
              rib=JLEAF[4], notch=3, edge=JOUT)
    return img


def broadleaf():
    img = canvas(5, 4)
    for base, tip, wd, a, b in (((18, 31), (3, 5), 7, JLEAF[2], JLEAF[1]), ((22, 31), (37, 6), 7, JLEAF[2], JLEAF[1]),
                                ((19, 31), (20, 1), 6.6, JLEAF[3], JLEAF[2]), ((16, 31), (1, 20), 6, JLEAF[3], JLEAF[2]),
                                ((24, 31), (38, 22), 6, JLEAF[3], JLEAF[2])):
        leaf(img, base, tip, wd, a, b, JLEAF[4], JOUT)
    return img


def monstera():
    img = canvas(3, 3)
    for base, tip, wd, a, b in (((11, 23), (1, 6), 5.4, JLEAF[2], JLEAF[1]), ((12, 23), (21, 3), 6, JLEAF[3], JLEAF[2]),
                                ((11, 23), (22, 16), 4.6, JLEAF[2], JLEAF[1]), ((11, 23), (2, 18), 4, JLEAF[3], JLEAF[2])):
        leaf(img, base, tip, wd, a, b, JLEAF[4], JOUT)
    for x, y in ((6, 11), (16, 9), (18, 13), (6, 15)):
        rect(img, x, y, x + 1, y + 1, JOUT)
    return img


def heliconia():
    img = canvas(3, 4)
    leaf(img, (11, 31), (1, 11), 4.4, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
    leaf(img, (13, 31), (23, 14), 4.4, JLEAF[2], JLEAF[1], JLEAF[3], JOUT)
    layer = new(24, 32)
    vline(layer, 11, 4, 31, JLEAF[2])
    vline(layer, 12, 4, 31, JLEAF[1])
    red, orange, gold = C("#f03c58"), C("#ff9420"), C("#ffdc40")
    for i, y in enumerate((6, 12, 18)):
        s = -1 if i % 2 == 0 else 1
        poly(layer, [(11, y + 5), (11 + s * 10, y - 3), (11 + s * 3, y + 1), (12, y)], red)
        line(layer, 11 + s * 2, y + 2, 11 + s * 8, y - 2, orange)
        dot(layer, 11 + s * 10, y - 3, gold)
    poly(layer, [(10, 5), (12, 0), (14, 5)], gold)
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    return img


def cycad():
    img = canvas(5, 4)
    rect(img, 15, 18, 25, 31, BARK[2])
    for y in range(19, 31, 4):
        for x in range(16, 25, 4):
            off = 2 if (y // 4) % 2 else 0
            poly(img, [(x + off, y), (x + off + 2, y + 2), (x + off, y + 3), (x + off - 2, y + 2)], BARK[3])
            dot(img, x + off, y + 3, BARK[0])
    vline(img, 14, 18, 31, JOUT)
    vline(img, 26, 18, 31, JOUT)
    c = (20, 17)
    for ex, ey, mx, my, wd, k in ((-12, -11, -4, -13, 3, 1), (12, -12, 4, -13, 3, 1), (0, -16, -1, -8, 2.6, 1), (-19, 3, -13, -11, 3.8, 0),
                                  (19, 2, 12, -11, 3.8, 0), (-13, 10, -11, -1, 3, 0), (14, 9, 12, -2, 3, 0)):
        upper, lower = (JLEAF[2], JLEAF[1]) if k else (JLEAF[3], JLEAF[2])
        frond(img, c, (c[0] + mx, c[1] + my), (c[0] + ex, c[1] + ey), wd, upper, lower, rib=JLEAF[4], notch=3, edge=JOUT)
    disc(img, 20, 17, 3.6, JOUT)
    disc(img, 20, 17, 2.6, C("#ff9420"))
    dot(img, 19, 16, C("#ffdc40"))
    return img


def jungle_palm():
    img = canvas(6, 9)
    layer = new(48, 72)
    pts = bezier((28, 71), (14, 46), (22, 22), 90)
    for i, (x, y) in enumerate(pts):
        half = 3.4 - 1.5 * i / 90
        for xx in range(int(x - half), int(x + half + 1)):
            k = (xx - (x - half)) / (2 * half)
            dot(layer, xx, int(y), BARK[3] if k < 0.3 else BARK[2] if k < 0.65 else BARK[1])
    for x, y in pts[2::7]:
        for xx in range(int(x - 5), int(x + 6)):
            if get(layer, xx, int(y))[3]:
                dot(layer, xx, int(y), BARK[1] if xx <= x else BARK[0])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    tx, ty = 23, 20
    for ex, ey, mx, my, wd, back in ((-18, -11, -9, -18, 3.6, True), (18, -13, 9, -20, 3.6, True), (3, -19, -2, -15, 3, True),
                                     (-22, 6, -15, -10, 4.6, False), (23, 4, 15, -11, 4.6, False), (-13, 17, -14, -2, 3.8, False),
                                     (15, 16, 14, -3, 3.8, False)):
        upper, lower = (JLEAF[1], JLEAF[0]) if back else (JLEAF[3], JLEAF[2])
        frond(img, (tx, ty), (tx + mx, ty + my), (tx + ex, ty + ey), wd, upper, lower, rib=JLEAF[4] if not back else JLEAF[2], notch=4, edge=JOUT)
    return img


def tree_trunk():
    img = canvas(4, 2)
    log_post(img, 7, 24, 0, 15, seed=3)
    for y in range(16):
        x = 9 + int(5.5 * (1 + math.sin(2 * math.pi * y / 16)))
        rect(img, x, y, x + 2, y, JLEAF[2])
        dot(img, x, y, JLEAF[3])
    for x, y in ((4, 2), (25, 9)):
        leaf(img, (x + 3 if x < 10 else x, y + 2), (x - 3 if x < 10 else x + 6, y + 5), 2.6, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
    return img


def canopy():
    """A rolling mass of treetops (6x3, back wall)."""
    img = new(48, 24)
    rng = random.Random(11)
    spots = sorted((rng.randrange(3, 20), rng.randrange(0, 48), rng.randrange(6)) for _ in range(44))
    for ox in (-48, 0, 48):
        for x0 in (4, 20, 34):
            disc(img, x0 + ox, 9 + (x0 % 3) * 2, 9, JBACK[1])
    rect(img, 0, 7, 47, 14, JBACK[1])
    for y, x, k in spots:
        dx, dy = ((7, 3), (-7, 3), (6, -3), (-6, -3), (3, 6), (-4, 5))[k]
        cols = (JBACK[4], JBACK[3]) if y < 8 else (JBACK[3], JBACK[2]) if y < 14 else (JBACK[2], JBACK[1])
        for ox in (-48, 0, 48):
            leaf(img, (x + ox, y), (x + ox + dx, y + dy), 3.2, cols[0], cols[1], cols[0], JBACK[0])
    return img


def canopy_fringe():
    img = canvas(4, 2)
    for ox in (-32, 0, 32):
        for x, tx, ty, w_ in ((3, -2, 11, 3.4), (8, 10, 14, 3.8), (14, 13, 8, 3), (20, 25, 12, 3.6), (27, 24, 15, 3.2), (30, 34, 9, 3)):
            leaf(img, (x + ox, 1), (tx + ox, ty), w_, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
    rect(img, 0, 0, 31, 1, JLEAF[1])
    return img


def vine_hang():
    img = canvas(2, 4)
    for x0, h, ph in ((3, 31, 0), (11, 21, 4)):
        for y in range(h):
            x = x0 + round(1.5 * math.sin(2 * math.pi * (y + ph) / 16))
            dot(img, x, y, JLEAF[2])
            dot(img, x + 1, y, JLEAF[1])
            if y % 6 == 2:
                leaf(img, (x + 1, y), (x + 5, y + 3), 2, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
            if y % 6 == 5:
                leaf(img, (x, y), (x - 4, y + 3), 2, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
    return img


def liana():
    img = canvas(4, 2)
    for x in range(32):
        y = 1 + round(7 * math.sin(math.pi * x / 31))
        rect(img, x, y, x, y + 1, JLEAF[2])
        dot(img, x, y + 2, JOUT)
        dot(img, x, y - 1, JOUT)
    for x in (5, 13, 24):
        y = 2 + round(7 * math.sin(math.pi * x / 31))
        leaf(img, (x, y), (x + 3, y + 6), 2.4, JLEAF[3], JLEAF[2], JLEAF[1], JOUT)
    disc(img, 19, 8, 2, C("#ff84b4"))
    dot(img, 19, 8, C("#ffdc40"))
    return img


def bush():
    img = canvas(2, 2)
    for ox in (-16, 0, 16):
        for base, tip in (((6, 15), (0, 7)), ((8, 15), (7, 1)), ((10, 15), (15, 5)), ((10, 15), (2, 12)), ((8, 15), (13, 12))):
            leaf(img, (base[0] + ox, base[1]), (tip[0] + ox, tip[1]), 3.6, JLEAF[3], JLEAF[2], JLEAF[4], JOUT)
    return img


def canopy_deck():
    """The walkway through the trees (2x2): log deck on top (one-way), leaves below."""
    img = canvas(2, 2)
    for x0 in (-16, 0, 16):
        for base, tip in (((x0 + 3, 6), (x0 - 2, 15)), ((x0 + 8, 6), (x0 + 11, 14)), ((x0 + 13, 6), (x0 + 8, 11))):
            leaf(img, base, tip, 3, JBACK[4], JBACK[2], JBACK[1], JOUT)
    blit(img, platform(THEMES["sol-jungle"], "platform").crop((0, 0, 16, 8)), 0, 0)
    return img


def log_walkway():
    img = canvas(2, 1)
    blit(img, platform(THEMES["sol-jungle"], "platform").crop((0, 0, 16, 8)), 0, 0)
    return img


def rope_rail():
    img = canvas(2, 2)
    for x in range(16):
        y = 3 + round(3 * math.sin(math.pi * (x / 16)))
        for dy, c in ((-1, JOUT), (0, CREAM), (1, BARK[3]), (2, JOUT), (7, BARK[4]), (8, JOUT)):
            dot(img, x, y + dy, c)
    log_post(img, 1, 3, 1, 15)
    hline(img, 0, 4, 0, JOUT)
    return img


def walk_post():
    img = canvas(2, 2)
    line(img, 3, 0, 12, 15, BARK[1], 2)
    log_post(img, 5, 10, 0, 15, seed=1)
    rect(img, 4, 6, 11, 8, CREAM)
    hline(img, 4, 11, 7, BARK[3])
    hline(img, 4, 11, 9, JOUT)
    return img


def thatch(img, x0, x1, y0, y1, slope_px):
    layer = new(img.width, img.height)
    poly(layer, [(x0, y1), (x0 + slope_px, y0), (x1 - slope_px, y0), (x1, y1)], BARK[3])
    for x in range(x0, x1, 3):
        for y in range(y0, y1 + 2):
            if layer.getpixel((x, min(y, img.height - 1)))[3] and (y + x) % 4 < 2:
                dot(layer, x, y, BARK[2])
    for x in range(x0, x1 + 1, 3):
        vline(layer, x, y1, y1 + 2, BARK[4])
    hline(layer, x0 + slope_px, x1 - slope_px, y0, BARK[4])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)


def watch_hut():
    img = canvas(5, 4)
    rect(img, 4, 11, 35, 23, BARK[1])
    rect(img, 7, 13, 32, 20, JOUT)
    for x in (13, 20, 26):
        vline(img, x, 13, 20, BARK[2])
    rect(img, 2, 22, 37, 27, BARK[2])
    hline(img, 2, 37, 22, BARK[4])
    frame(img, 1, 21, 38, 28, JOUT)
    for x in range(5, 37, 6):
        vline(img, x, 24, 27, BARK[1])
    for x in (6, 31):
        log_post(img, x, x + 2, 11, 31)
    thatch(img, 1, 38, 1, 10, 12)
    return img


def watch_legs():
    img = canvas(5, 2)
    for a, b in (((7, 0), (32, 15)), ((32, 0), (7, 15))):
        line(img, a[0], a[1], b[0], b[1], BARK[2], 2)
    outline(img, JOUT)
    for x in (5, 31):
        log_post(img, x, x + 3, 0, 15, seed=x)
    return img


def ticket_booth():
    img = canvas(4, 5)
    rect(img, 3, 12, 28, 39, BARK[2])
    for x in range(6, 28, 6):
        vline(img, x, 12, 39, BARK[1])
        vline(img, x + 1, 12, 39, BARK[3])
    frame(img, 2, 11, 29, 40, JOUT)
    rect(img, 7, 17, 24, 27, JOUT)
    rect(img, 9, 19, 22, 25, BARK[0])
    for x in (12, 16, 20):
        vline(img, x, 19, 25, IRON[2])
    rect(img, 5, 27, 26, 29, BARK[4])
    hline(img, 5, 26, 30, JOUT)
    rect(img, 6, 32, 25, 38, MOSS[0])
    frame(img, 6, 32, 25, 38, FIRE[3])
    text(img, 10, 33, "ZOO", CREAM, TINY, gap=2)
    thatch(img, 0, 31, 2, 11, 9)
    return img


def amber(w):
    a0, a1, a2, a3, a4 = AMBER
    s = w * 8
    img = new(s, s, a1)
    poly(img, [(1, 1), (s - 2, 1), (s * 0.62, s * 0.38), (s * 0.25, s * 0.55)], a2)
    poly(img, [(2, 2), (s * 0.55, 2), (s * 0.2, s * 0.45), (2, s * 0.6)], a3)
    poly(img, [(s - 2, s * 0.45), (s - 2, s - 2), (s * 0.45, s - 2), (s * 0.7, s * 0.7)], a0)
    cx, cy = s // 2 + 1, s // 2 + 1
    if w >= 4:
        for p, q in (((-7, -5), (-2, -1)), ((-8, 2), (-2, 1)), ((-5, 8), (-1, 3)), ((7, -3), (2, 0)), ((8, 5), (2, 2)), ((5, 9), (1, 4))):
            line(img, cx + p[0], cy + p[1], cx + q[0], cy + q[1], EARTH[0])
        oval(img, cx - 3, cy - 6, 4, 2.2, a4)
        oval(img, cx + 5, cy - 5, 4, 2.2, a4)
        oval(img, cx, cy + 1, 2.8, 4.8, EARTH[0])
        disc(img, cx, cy - 5, 2.4, EARTH[0])
        line(img, cx, cy - 7, cx - 3, cy - 11, EARTH[0])
    else:
        oval(img, cx - 1, cy, 2.2, 3, EARTH[0])
        for p in ((-5, -2), (3, -3), (-4, 3), (3, 2)):
            line(img, cx - 1, cy, cx + p[0], cy + p[1], EARTH[0])
    for p, c in (((3, 3), WHITE), ((4, 3), a4), ((3, 4), a4), ((5, 3), a4)):
        dot(img, *p, c)
    frame(img, 0, 0, s - 1, s - 1, JOUT)
    hline(img, 1, s - 2, 1, a4)
    vline(img, 1, 2, s - 2, a3)
    return img


def ribcage():
    img = canvas(6, 3)
    b0, b1, b2 = BONE
    layer = new(48, 24)
    for i, x in enumerate((7, 15, 23, 31, 38)):
        h = (13, 19, 21, 18, 12)[i]
        for p in bezier((x + 5, 23 - h), (x - 5, 23 - h + 3), (x - 2, 23), 40):
            rect(layer, int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]), b1)
            dot(layer, int(p[0]), int(p[1]), b2)
    for p in bezier((4, 11), (22, -3), (46, 12), 60):
        rect(layer, int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 2, b1)
        dot(layer, int(p[0]), int(p[1]), b2)
    for x in range(8, 44, 5):
        y = int(11 - 12 * (1 - ((x - 25) / 21) ** 2) * 0.5)
        dot(layer, x, y + 1, b0)
        dot(layer, x, y + 2, b0)
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    return img


def dino_skull():
    img = canvas(4, 3)
    b0, b1, b2 = BONE
    layer = new(32, 24)
    poly(layer, [(2, 10), (5, 4), (11, 1), (19, 2), (22, 5), (30, 8), (30, 12), (26, 14), (16, 14), (12, 12), (5, 14), (2, 13)], b1)
    poly(layer, [(7, 16), (15, 17), (28, 17), (29, 20), (21, 22), (11, 22), (5, 19)], b1)
    line(layer, 6, 4, 11, 2, b2)
    line(layer, 12, 2, 18, 3, b2)
    line(layer, 22, 6, 29, 9, b2)
    disc(layer, 9, 8, 3.2, JOUT)
    oval(layer, 18, 8, 2.8, 2.2, JOUT)
    dot(layer, 27, 10, JOUT)
    for x in range(15, 29, 4):
        poly(layer, [(x, 14), (x + 3, 14), (x + 1, 17)], b2)
    for x in range(17, 27, 4):
        poly(layer, [(x, 17), (x + 3, 17), (x + 2, 14)], b2)
    hline(layer, 8, 26, 20, b0)
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    return img


def footprint():
    img = canvas(2, 1)
    for a, b in (((2, 1), (6, 5)), ((8, 0), (8, 5)), ((13, 1), (10, 5))):
        line(img, a[0], a[1], b[0], b[1], EARTH[0], 2)
    disc(img, 8, 6, 2.6, EARTH[0])
    return img


def fossil_wall():
    img = canvas(4, 3)
    poly(img, [(2, 6), (7, 1), (24, 2), (30, 8), (29, 19), (22, 23), (6, 22), (1, 15)], ROCKJ[1])
    outline(img, JOUT)
    for r, c in ((9, ROCKJ[3]), (8, ROCKJ[0]), (6.6, ROCKJ[3]), (5.4, ROCKJ[0]), (4, ROCKJ[3]), (2.8, ROCKJ[0]), (1.4, ROCKJ[4])):
        disc(img, 12 + (9 - r) * 0.35, 12 + (9 - r) * 0.2, r, c)
    for ang in range(0, 360, 40):
        a = math.radians(ang)
        line(img, 13 + math.cos(a) * 6, 12 + math.sin(a) * 6, 13 + math.cos(a) * 8, 12 + math.sin(a) * 8, ROCKJ[0])
    line(img, 22, 7, 27, 17, ROCKJ[3], 2)
    for x, y in ((21, 5), (23, 5), (28, 18), (26, 19)):
        rect(img, x, y, x + 1, y + 1, ROCKJ[4])
    return img


def egg_nest():
    img = canvas(3, 2)
    for cx, cy, c in ((7, 8, BONE[2]), (17, 8, BONE[2]), (12, 6, BONE[1])):
        oval(img, cx, cy, 4.4, 6, JOUT)
        oval(img, cx, cy, 3.4, 5, c)
        dot(img, cx - 2, cy - 3, WHITE)
        dot(img, cx + 1, cy, AMBER[1])
        dot(img, cx - 1, cy + 2, AMBER[1])
    layer = new(24, 16)
    poly(layer, [(1, 11), (22, 11), (19, 15), (4, 15)], EARTH[2])
    for x in range(2, 20, 4):
        line(layer, x, 14, x + 6, 10, EARTH[3])
        line(layer, x + 3, 10, x + 5, 15, EARTH[1])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    return img


def rock_big():
    img = canvas(4, 2)
    s0, s1, s2, s3, s4 = ROCKJ
    poly(img, [(1, 15), (2, 9), (7, 3), (16, 1), (23, 3), (29, 8), (30, 15)], s2)
    poly(img, [(4, 10), (8, 5), (16, 2), (19, 5), (11, 8), (7, 12)], s3)
    poly(img, [(19, 7), (28, 9), (30, 15), (21, 15), (16, 11)], s1)
    line(img, 16, 11, 11, 15, s0)
    line(img, 19, 5, 24, 4, s4)
    for x in range(5, 24):
        d = (0, 1, 2, 3, 2, 1, 1, 0)[x % 8]
        for y in range(16):
            if img.getpixel((x, y))[3]:
                for k in range(d):
                    dot(img, x, y + k, MOSS[2] if k == 0 else MOSS[1])
                break
    outline(img, JOUT)
    return img


def jeep_wreck():
    """The wrecked tour jeep, nose down, its windscreen smashed (7x4, back wall)."""
    img = canvas(7, 4)
    g0, g1, g2 = JEEP
    layer = new(56, 32)
    poly(layer, [(3, 12), (16, 10), (19, 2), (21, 2), (22, 10), (35, 11), (38, 15), (52, 18), (54, 21), (53, 25), (4, 23), (2, 20)], g1)
    line(layer, 4, 12, 16, 10, g2)
    line(layer, 36, 13, 51, 18, g2)
    poly(layer, [(4, 20), (53, 22), (53, 25), (4, 23)], g0)
    line(layer, 4, 17, 52, 20, FIRE[1])
    line(layer, 4, 18, 52, 21, FIRE[1])
    line(layer, 8, 11, 9, 4, IRON[1], 2)
    line(layer, 9, 4, 20, 3, IRON[2], 2)
    poly(layer, [(24, 10), (28, 3), (36, 5), (35, 11)], SKYG)
    for a, b in (((27, 6), (32, 9)), ((32, 9), (34, 5)), ((32, 9), (30, 10))):
        line(layer, a[0], a[1], b[0], b[1], WHITE)
    line(layer, 24, 10, 28, 3, IRON[0])
    line(layer, 28, 3, 36, 5, IRON[0])
    disc(layer, 14, 15.5, 4.6, JOUT)
    disc(layer, 14, 15.5, 3.6, SIGNY[1])
    for dx in (-2, 0, 2):
        line(layer, 14 + dx - 1, 14, 14 + dx + 1, 18, FIRE[0])
    for x in (42, 46):
        line(layer, x, 17, x - 3, 22, JOUT)
    rect(layer, 52, 19, 54, 20, SIGNY[1])
    outline(layer, JOUT)
    blit(img, layer, 0, 0)
    for cx, cy, r in ((11.5, 24, 7), (43, 25.5, 6.4)):
        disc(img, cx, cy, r, JOUT)
        disc(img, cx, cy, r - 1, IRON[0])
        disc(img, cx, cy, r - 3.4, IRON[2])
        disc(img, cx, cy, 1.2, JOUT)
    for x0, y0, x1, y1 in ((1, 29, 15, 11), (30, 30, 39, 12), (47, 29, 52, 18)):
        line(img, x0, y0, x1, y1, g1)
        for t in (0.3, 0.65, 0.9):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            rect(img, int(x) + 1, int(y), int(x) + 3, int(y) + 1, g2)
    hline(img, 3, 52, 31, JOUT)
    return img


def waterfall():
    cols = (C("#0c5c70"), C("#14948c"), C("#34ccb0"), C("#a0f4d4"))
    img = new(16, 16, cols[2])
    for x in range(16):
        off = (x * 11) % 16
        for y in range(16):
            k = (y + off) % 16
            c = cols[3] if k < 5 else cols[2] if k < 11 else cols[1]
            if x % 8 == 0:
                c = cols[1] if k < 11 else cols[0]
            if x % 8 == 3 and k < 4:
                c = WHITE
            img.putpixel((x, y), c)
    return img


def jungle_sheet():
    sh = Tileset("sol-jungle", "Sol City Jurassic Zoo", terrain("sol-jungle"), base_collision(), JUNGLE)
    add = sh.add
    # The gates.
    add("gate-cap", gate_cap(), "stone", "head of a great gate pillar: blazing brazier on a carved capital (top of every pillar)")
    add("gate-shaft", gate_shaft(), "wood", "pillar logs, one tile: stack to any height", repeat="y")
    add("gate-shaft-torch", gate_shaft_torch(), "fire", "pillar logs with a flaming iron sconce and a band")
    add("gate-base", gate_base(), "stone", "pillar's stone plinth, bottom on the floor")
    add("sign-jurassic-zoo", poster_sign(12, "JURASSIC ZOO"), "sign", "the great JURASSIC ZOO board: across two pillars")
    img = poster_sign(6, "EXIT")
    add("sign-exit-gate", img, "sign", "poster EXIT board, the lintel over the exit gate: solid", coll=solid(img))
    img = palisade()
    add("palisade", img, "wood", "log stockade: solid, repeats both ways (wall above a gate, paddock walls)", coll=solid(img), repeat="xy")
    add("palisade-back", palisade(), "wood", "the same stockade as scenery", repeat="xy")
    add("palisade-top", palisade_top(), "wood", "stake points crowning a stockade", repeat="x")
    img = beam_stamp()
    add("timber-beam", img, "wood", "heavy lintel beam with an iron strap: solid", coll=solid(img), repeat="x")
    add("beam-back", beam_stamp(), "wood", "the same beam as scenery (over the park entrance)", repeat="x")
    add("torch-sconce", torch_sconce(), "fire", "wall torch with a painted flame")
    add("fire-bowl", fire_bowl(), "fire", "standing brazier ablaze, bottom on the floor")
    # Signs.
    add("sign-danger", danger_sign(), "sign", "DANGER 10000 VOLTS plate")
    add("sign-volts", volts_sign(), "sign", "high-voltage triangle")
    for name, label, d, warn in (("sign-paddock", "PADDOCK", None, False), ("sign-raptors", "RAPTORS", "right", False),
                                 ("sign-rex", "T-REX", "left", True), ("sign-marina", "MARINA", "right", False),
                                 ("sign-ocean-dr", "OCEAN DR", "left", False), ("sign-service", "SERVICE", "down", True)):
        add(name, park_board(label, d, warn), "sign", f"'{label}' park board (hang it, or put sign-post under it)")
    img = canvas(2, 1)
    log_post(img, 5, 10, 0, 7)
    add("sign-post", img, "sign", "log post under a board; stack downwards", repeat="y")
    add("sign-magic-eden", magic_eden_sign(), "sign", "MAGIC EDEN board")
    add("info-board", info_board(), "sign", "park map on posts, bottom on the floor")
    # Fences.
    add("fence-pylon", fence_pylon(), "sign", "electric fence pylon, bottom on the floor")
    add("fence-wire", fence_wire(), "sign", "live wires between pylons: its row 0 level with the pylon's row 1", repeat="x")
    add("hazard-stripes", stripes(SIGNY[1], BLACK), "sign", "warning stripe strip", repeat="x")
    # Plants.
    add("fern-big", fern(6, 4, (23, 29)), "leaf", "giant fern, bottom on the floor")
    add("fern-small", fern(3, 2, (11, 14)), "leaf", "fern, bottom on the floor")
    add("broadleaf", broadleaf(), "leaf", "elephant-ear clump, bottom on the floor")
    add("monstera", monstera(), "leaf", "split-leaf plant, bottom on the floor")
    add("heliconia", heliconia(), "leaf", "red heliconia, bottom on the floor")
    add("cycad", cycad(), "leaf", "prehistoric cycad, bottom on the floor")
    add("jungle-palm", jungle_palm(), "leaf", "tall jungle palm, foot at pixel x 28 of its bottom row")
    add("tree-trunk", tree_trunk(), "leaf", "rainforest trunk wound with a vine, stack downwards", repeat="y")
    add("canopy", canopy(), "back", "treetop mass behind walkways and along the room's top", repeat="x")
    add("canopy-fringe", canopy_fringe(), "leaf", "leaves hanging from above", repeat="x")
    add("vine-hang", vine_hang(), "leaf", "hanging vines, top against a ceiling or deck")
    add("liana", liana(), "leaf", "looping vine swag with a bloom", repeat="x")
    add("bush", bush(), "leaf", "low bush, bottom on the floor", repeat="x")
    # Walkways and buildings.
    img = canopy_deck()
    add("canopy-deck", img, "earth", "tree walkway: one-way top row, leaves below", coll=oneway(img), repeat="x")
    img = log_walkway()
    add("log-walkway", img, "wood", "log walkway one tile thick: one-way", coll=oneway(img), repeat="x")
    add("rope-rail", rope_rail(), "wood", "rope hand rail: bottom on a walkway", repeat="x")
    add("walk-post", walk_post(), "wood", "pole under walkways, stack downwards", repeat="y")
    add("watch-hut", watch_hut(), "wood", "ranger lookout: bottom row just above its log-walkway")
    add("watch-legs", watch_legs(), "wood", "lookout stilts, stack downwards", repeat="y")
    add("ticket-booth", ticket_booth(), "wood", "ticket booth, bottom on the floor")
    # Prehistory.
    img = amber(2)
    add("amber", img, "amber", "amber block with an insect: solid", coll=solid(img))
    img = amber(4)
    add("amber-big", img, "amber", "great amber slab with a mosquito: solid", coll=solid(img))
    add("ribcage", ribcage(), "amber", "fossil ribcage, bottom on the floor")
    add("dino-skull", dino_skull(), "amber", "dino skull, bottom on the floor")
    add("footprint", footprint(), "amber", "three-toed track (on a back wall or soil face)")
    add("fossil-wall", fossil_wall(), "stone", "ammonite slab for rock faces")
    add("egg-nest", egg_nest(), "amber", "nest of eggs, bottom on the floor")
    add("rock-big", rock_big(), "stone", "mossy boulder, bottom on the floor")
    add("jeep-wreck", jeep_wreck(), "jeep", "wrecked tour jeep, bottom on the floor")
    # Water.
    cols = (C("#0c5c70"), C("#14948c"), C("#34ccb0"), C("#a0f4d4"))
    add("water", water_stamp(cols), "water", "swamp water surface: hazard, repeats sideways", coll=hazard(2, 2), repeat="x")
    add("water-deep", water_stamp(cols, True), "water", "water under the surface: hazard", coll=hazard(2, 2), repeat="xy")
    add("waterfall", waterfall(), "water", "waterfall (scenery), repeats both ways", repeat="xy")
    return sh


# ======================================================================================
# sol-interior stamps.

def int_panel(ramp_, variant=0):
    a0, a1, a2 = ramp_[:3]
    img = new(16, 16, a1)
    hline(img, 0, 15, 0, a2)
    vline(img, 0, 0, 15, a2)
    vline(img, 15, 0, 15, a0)
    hline(img, 0, 15, 15, a0)
    if variant == 0:
        for x, y in ((4, 4), (5, 4), (11, 11), (12, 11)):
            dot(img, x, y, a2)
    else:
        for r, c in ((7, a0), (5.8, a2), (4.4, a0), (3.2, a1), (1.8, a2)):
            for y in range(3, 13):
                for x in range(1, 15):
                    if math.hypot(x + 0.5 - 8, y + 0.5 - 12) <= r:
                        img.putpixel((x, y), c)
    return img


def club_wall(variant=0):
    c0, c1, c2, c3 = CLUB
    img = new(16, 16, c1)
    hline(img, 0, 15, 0, c2)
    vline(img, 0, 0, 15, c2)
    hline(img, 0, 15, 15, c0)
    vline(img, 15, 0, 15, c0)
    if variant == 1:
        for i, (a, b) in enumerate(((7, 8), (6, 9), (5, 10), (4, 11), (5, 10), (6, 9), (7, 8))):
            hline(img, a, b, 4 + i, c2)
        rect(img, 7, 7, 8, 7, NPINK[0])
    elif variant == 2:
        for x, y, c in ((3, 3, NCYAN[0]), (11, 5, NYEL[0]), (6, 11, NPINK[0]), (13, 12, NPUR)):
            dot(img, x, y, c)
    else:
        dot(img, 3, 3, c3)
        dot(img, 4, 3, c2)
    return img


def dado(ramp_):
    a0, a1, a2 = ramp_[:3]
    img = new(16, 8, a1)
    for y, c in ((0, WHITE), (1, a2), (2, a0), (3, a1), (4, a1), (5, a0), (6, a2), (7, a0)):
        hline(img, 0, 15, y, c)
    for x in (3, 11):
        dot(img, x, 3, a2)
        dot(img, x + 1, 4, a0)
    return img


def doorway_int(style):
    """The crown over an interior door (4x2): the door sprite stands in columns 1-2."""
    img = canvas(4, 2)
    if style == "deco":
        disc(img, 16, 12, 11.4, IOUT)
        disc(img, 16, 12, 10.4, GOLD[1])
        for ang in range(0, 181, 30):
            r = math.radians(ang)
            line(img, 16, 12, 16 + math.cos(r) * 10, 12 - math.sin(r) * 10, GOLD[2])
        disc(img, 16, 12, 3.6, HRED[1])
        rect(img, 0, 10, 31, 15, HRED[1])
        frame(img, 0, 10, 31, 15, IOUT)
        hline(img, 1, 30, 11, CREAM)
        for x in range(3, 30, 5):
            rect(img, x, 13, x + 1, 13, GOLD[2])
    elif style == "club":
        disc(img, 16, 15, 14.6, IOUT)
        for rr, c in ((13.4, NPINK[0]), (12.2, NPINK[1]), (11, CLUB[0]), (9, NCYAN[0]), (7.8, NCYAN[1]), (6.6, CLUB[0])):
            disc(img, 16, 15, rr, c)
        for x, y in ((2, 3), (29, 4), (5, 1), (26, 1)):
            dot(img, x, y, NYEL[1])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dot(img, x + dx, y + dy, NYEL[0])
    elif style == "glass":
        poly(img, [(0, 10), (4, 2), (27, 2), (31, 10)], AQUA[1])
        hline(img, 4, 27, 3, AQUA[2])
        for x in range(6, 28, 8):
            poly(img, [(x, 3), (x + 3, 3), (x + 3, 10), (x - 1, 10)], WHITE)
        outline(img, IOUT)
        for x in range(0, 32, 4):
            hline(img, x, x + 3, 11, AQUA[1])
            hline(img, x + 1, x + 2, 12, AQUA[0])
        for x in (1, 29):
            rect(img, x, 11, x + 1, 15, AQST[2])
    elif style == "metal":
        rect(img, 2, 8, 29, 15, AQST[1])
        hline(img, 2, 29, 9, AQST[3])
        for x in (5, 25):
            rect(img, x, 11, x + 1, 12, AQST[3])
        frame(img, 2, 7, 29, 16, IOUT)
        rect(img, 11, 1, 20, 6, IYEL[1])
        vline(img, 15, 2, 6, IYEL[0])
        dot(img, 12, 2, WHITE)
        frame(img, 10, 0, 21, 7, IOUT)
    elif style == "pipe":
        for r, c in ((15.8, IOUT), (14.6, CGRN[0]), (13.2, CGRN[2]), (11.4, CGRN[1]), (8.6, CGRN[0]), (7.4, IOUT)):
            disc(img, 16, 16, r, c)
        for x in (1, 29):
            rect(img, x - 1, 11, x + 2, 15, CGRN[1])
            hline(img, x - 1, x + 2, 11, CGRN[2])
            frame(img, x - 1, 10, x + 2, 16, IOUT)
    elif style == "hatch":
        disc(img, 16, 16, 15.8, IOUT)
        disc(img, 16, 16, 14.8, IYEL[1])
        for y in range(16):
            for x in range(32):
                if img.getpixel((x, y)) == IYEL[1] and (x + y) % 8 < 4:
                    img.putpixel((x, y), IOUT)
        disc(img, 16, 16, 10.4, IOUT)
        disc(img, 16, 16, 9.4, AQST[1])
        disc(img, 16, 16, 6.4, IOUT)
        for x in (7, 24):
            rect(img, x, 13, x + 1, 14, AQST[3])
    return img


def tank_frame_v():
    img = canvas(2, 2)
    tube(img, 4, 0, 11, 15, (AQST[1], AQST[2], AQST[3]))
    vline(img, 3, 0, 15, IOUT)
    vline(img, 12, 0, 15, IOUT)
    disc(img, 8, 7.5, 1.8, AQST[0])
    dot(img, 7, 7, WHITE)
    return img


def tank_frame_h():
    img = canvas(2, 1)
    tube(img, 0, 1, 15, 6, (AQST[1], AQST[2], AQST[3]), vertical=False)
    hline(img, 0, 15, 0, IOUT)
    hline(img, 0, 15, 7, IOUT)
    rect(img, 7, 3, 8, 4, AQST[0])
    dot(img, 7, 3, WHITE)
    return img


def tank_arch():
    """The glass tunnel's vault: a steel arch spanning 6 tiles (6x3, back wall)."""
    img = canvas(6, 3)
    for x in range(48):
        t = (x + 0.5 - 24) / 24
        top = int(23 - 22.6 * math.sqrt(max(0, 1 - t * t)))
        t2 = (x + 0.5 - 24) / 18
        bot = int(23 - 17 * math.sqrt(max(0, 1 - t2 * t2))) if abs(t2) < 1 else 23
        if bot - top < 4:
            bot = top + 6
        for y in range(top, min(24, bot + 1)):
            c = AQST[2]
            if y == top or y >= bot:
                c = IOUT
            elif y == top + 1:
                c = AQST[3]
            elif y >= bot - 2:
                c = AQST[1]
            dot(img, x, y, c)
        if x % 8 == 4:
            dot(img, x, top + 3, AQST[0])
    return img


def porthole_big():
    """A great riveted ring with a clear centre, so the sea shows through (4x4)."""
    img = canvas(4, 4)
    for r, c in ((16, IOUT), (15, AQST[2]), (13, AQST[1]), (11, IOUT)):
        disc(img, 16, 16, r, c)
    disc(img, 16, 16, 10, CLEAR)
    for a in range(8):
        ang = a * math.pi / 4
        cx, cy = 16 + math.cos(ang) * 13.4, 16 + math.sin(ang) * 13.4
        disc(img, cx, cy, 1.4, AQST[0])
        dot(img, int(cx) - 1, int(cy) - 1, WHITE)
    line(img, 9, 14, 14, 9, WHITE)
    line(img, 10, 17, 12, 15, AQUA[2])
    return img


def coral_pink():
    img = canvas(3, 3)
    d, m, l = CORAL
    layer = new(24, 24)
    for pts in (((12, 23), (11, 13), (7, 4)), ((11, 15), (4, 13), (2, 8)), ((12, 17), (18, 12), (18, 3)), ((15, 13), (21, 12), (21, 8)),
                ((10, 19), (4, 19), (2, 16))):
        line(layer, pts[0][0], pts[0][1], pts[1][0], pts[1][1], m, 3)
        line(layer, pts[1][0], pts[1][1], pts[2][0], pts[2][1], m, 2)
        disc(layer, pts[2][0] + 1, pts[2][1], 2, l)
    outline(layer, IOUT)
    blit(img, layer, 0, 0)
    rect(img, 6, 22, 18, 23, IOUT)
    return img


def coral_orange():
    img = canvas(3, 2)
    d, m, l = CORG
    for cx, cy, r in ((7, 10, 6), (16, 9, 7), (12, 13, 4)):
        disc(img, cx, cy, r, IOUT)
        disc(img, cx, cy, r - 1, m)
        disc(img, cx - 2, cy - 2, r - 3.4, l)
        for a in range(0, 360, 60):
            ang = math.radians(a)
            dot(img, int(cx + math.cos(ang) * (r - 2.6)), int(cy + math.sin(ang) * (r - 2.6)), d)
    hline(img, 2, 21, 15, IOUT)
    return img


def coral_tubes():
    img = canvas(3, 3)
    for x0, h in ((3, 15), (9, 21), (15, 12), (19, 17)):
        frame(img, x0 - 1, 22 - h, x0 + 3, 24, IOUT)
        tube(img, x0, 23 - h, x0 + 2, 23, (CPUR[0], CPUR[1], CORAL[2]))
        hline(img, x0, x0 + 2, 23 - h, IYEL[2])
    rect(img, 1, 22, 22, 23, CPUR[0])
    return img


def seaweed():
    img = canvas(2, 2)
    for x0, ph, c, d in ((3, 0, CGRN[1], CGRN[0]), (10, 5, CGRN[2], CGRN[1])):
        for y in range(16):
            x = x0 + round(2.2 * math.sin(2 * math.pi * (y + ph) / 16))
            rect(img, x, y, x + 1, y, c)
            dot(img, x + 2, y, d)
            if y % 8 == (ph % 8):
                rect(img, x - 2, y, x - 1, y + 1, c)
    outline(img, IOUT)
    return img


def anemone():
    img = canvas(2, 2)
    for x, h, lean in ((3, 7, -2), (5, 10, -1), (8, 11, 0), (10, 9, 1), (12, 7, 2)):
        line(img, 8, 13, x + lean, 13 - h, CORAL[1], 2)
        rect(img, x + lean, 12 - h, x + lean + 1, 13 - h, IYEL[2])
    oval(img, 8, 13.5, 5, 2.5, CPUR[1])
    outline(img, IOUT)
    return img


def reef_rock():
    img = canvas(4, 2)
    poly(img, [(1, 15), (3, 8), (8, 4), (14, 7), (19, 2), (25, 6), (30, 10), (31, 15)], CPUR[0])
    poly(img, [(5, 9), (8, 6), (12, 8), (8, 12)], CPUR[1])
    poly(img, [(18, 5), (22, 4), (26, 8), (20, 10)], CPUR[1])
    for x, y, c in ((6, 8, CORAL[2]), (21, 5, IYEL[2]), (27, 11, CGRN[2]), (12, 12, CORAL[1]), (23, 12, CORG[1])):
        disc(img, x, y, 1.8, c)
    outline(img, IOUT)
    return img


def valve():
    img = canvas(2, 2)
    disc(img, 8, 8, 7.4, IOUT)
    disc(img, 8, 8, 6.4, IRED)
    disc(img, 8, 8, 4.2, IOUT)
    disc(img, 8, 8, 3.2, CLEAR)
    line(img, 2, 8, 13, 8, IRED)
    line(img, 8, 2, 8, 13, IRED)
    disc(img, 8, 8, 2, IYEL[1])
    dot(img, 4, 4, WHITE)
    return img


def steel_pipe_v():
    img = canvas(1, 2)
    tube(img, 2, 0, 5, 15, (AQUA[0], AQUA[1], AQUA[2]))
    vline(img, 1, 0, 15, IOUT)
    vline(img, 6, 0, 15, IOUT)
    rect(img, 0, 6, 7, 8, AQST[2])
    hline(img, 0, 7, 5, IOUT)
    hline(img, 0, 7, 9, IOUT)
    hline(img, 0, 7, 6, AQST[3])
    return img


def steel_pipe_h():
    img = canvas(2, 1)
    for y, c in ((1, IOUT), (2, AQUA[1]), (3, AQUA[2]), (4, AQUA[1]), (5, AQUA[0]), (6, IOUT)):
        hline(img, 0, 15, y, c)
    rect(img, 6, 0, 8, 7, AQST[2])
    vline(img, 5, 0, 7, IOUT)
    vline(img, 9, 0, 7, IOUT)
    vline(img, 6, 0, 7, AQST[3])
    return img


def drain_grate():
    img = canvas(2, 2)
    rect(img, 0, 0, 15, 15, IOUT)
    frame(img, 1, 1, 14, 14, AQST[1])
    hline(img, 2, 13, 1, AQST[2])
    for x in (4, 9):
        rect(img, x, 2, x + 1, 13, AQST[1])
        vline(img, x, 2, 13, AQST[2])
    for x, y in ((6, 12), (12, 11)):
        rect(img, x, y, x + 1, y + 1, AQUA[1])
    return img


def ladder():
    img = canvas(2, 2)
    for x0 in (2, 12):
        tube(img, x0, 0, x0 + 1, 15, (AQST[1], AQST[2], AQST[3]))
        vline(img, x0 - 1, 0, 15, IOUT)
        vline(img, x0 + 2, 0, 15, IOUT)
    for y in (2, 10):
        hline(img, 4, 11, y, IYEL[1])
        hline(img, 4, 11, y + 1, IYEL[0])
        hline(img, 4, 11, y + 2, IOUT)
    return img


def pool_tile(surface=True):
    img = new(16, 16, IPOOL[1])
    if surface:
        for x in range(16):
            wave = round(1.2 * math.sin((x + 0.5) * math.pi / 8) + 1.4)
            for y in range(16):
                c = None
                if y < wave:
                    c = CLEAR
                elif y == wave:
                    c = WHITE
                elif y <= wave + 2:
                    c = IPOOL[2]
                elif y > 11:
                    c = IPOOL[0] if bayer(x, y) < (y - 11) * 4 else IPOOL[1]
                if c is not None:
                    img.putpixel((x, y), c)
        for x0, x1, y in ((3, 8, 7), (11, 13, 10)):
            hline(img, x0, x1, y, IPOOL[3])
    else:
        for y in range(16):
            for x in range(16):
                if (x + y * 2) % 16 == 0 or (x - y * 2) % 16 == 0:
                    img.putpixel((x, y), IPOOL[2])
        hline(img, 0, 15, 15, IPOOL[0])
        vline(img, 7, 0, 15, IPOOL[0])
    return img


def pool_ladder():
    img = canvas(2, 3)
    for x0 in (3, 11):
        for p in bezier((x0 - 2, 12), (x0 - 2, -2), (x0 + 1, 8), 20):
            rect(img, int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1, AQST[3])
        rect(img, x0, 8, x0 + 1, 23, AQST[2])
    for y in (12, 17, 22):
        rect(img, 5, y, 10, y + 1, AQST[2])
        hline(img, 5, 10, y + 1, AQST[1])
    outline(img, IOUT)
    return img


def pool_float():
    img = canvas(3, 2)
    oval(img, 12, 9, 11, 6.4, IOUT)
    oval(img, 12, 9, 10, 5.4, NPINK[0])
    oval(img, 11, 7.6, 7, 2.6, NPINK[1])
    oval(img, 12, 9, 4.6, 2.6, IOUT)
    oval(img, 12, 9, 3.6, 1.6, CLEAR)
    for x, y, c in ((5, 7, WHITE), (9, 12, NCYAN[0]), (17, 6, NYEL[0]), (19, 11, WHITE)):
        rect(img, x, y, x + 1, y, c)
    return img


def column_capital():
    img = canvas(3, 2)
    rect(img, 0, 0, 23, 3, GOLD[1])
    hline(img, 0, 23, 1, GOLD[2])
    frame(img, 0, 0, 23, 4, IOUT)
    poly(img, [(2, 5), (21, 5), (18, 12), (5, 12)], GOLD[1])
    for x in range(5, 20, 4):
        line(img, x, 6, x + (x - 11) // 4, 11, GOLD[2])
        line(img, x + 1, 6, x + 1 + (x - 11) // 4, 11, GOLD[0])
    rect(img, 5, 13, 18, 15, MARBLE[2])
    hline(img, 5, 18, 15, MARBLE[0])
    outline(img, IOUT)
    return img


def column_shaft():
    img = canvas(3, 1)
    tube(img, 6, 0, 17, 7, (MARBLE[0], MARBLE[1], MARBLE[2]))
    for x in (9, 13):
        vline(img, x, 0, 7, MARBLE[0])
        vline(img, x + 1, 0, 7, MARBLE[2])
    vline(img, 5, 0, 7, IOUT)
    vline(img, 18, 0, 7, IOUT)
    return img


def column_base():
    img = canvas(3, 2)
    tube(img, 6, 0, 17, 5, (MARBLE[0], MARBLE[1], MARBLE[2]))
    vline(img, 5, 0, 5, IOUT)
    vline(img, 18, 0, 5, IOUT)
    for x0, x1, y0, y1 in ((4, 19, 6, 8), (2, 21, 9, 15)):
        frame(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, IOUT)
        rect(img, x0, y0, x1, y1, GOLD[1])
        hline(img, x0, x1, y0, GOLD[2])
    hline(img, 1, 22, 15, IOUT)
    return img


def checkin_desk():
    img = canvas(6, 3)
    rect(img, 1, 8, 46, 23, HWOOD[2])
    for x in (4, 19, 34):
        rect(img, x, 11, x + 9, 20, HWOOD[1])
        frame(img, x, 11, x + 9, 20, GOLD[1])
        poly(img, [(x + 4, 13), (x + 7, 16), (x + 5, 18), (x + 2, 16)], GOLD[2])
    rect(img, 0, 5, 47, 8, CREAM)
    hline(img, 0, 47, 8, GOLD[2])
    frame(img, 0, 4, 47, 9, IOUT)
    frame(img, 0, 9, 47, 24, IOUT)
    hline(img, 1, 46, 22, HWOOD[0])
    disc(img, 11, 4, 3.4, GOLD[1])
    rect(img, 7, 4, 15, 5, GOLD[0])
    dot(img, 10, 1, GOLD[2])
    dot(img, 10, 2, WHITE)
    vline(img, 37, 1, 4, GOLD[0])
    poly(img, [(33, 0), (42, 0), (44, 3), (31, 3)], HRED[1])
    return img


def bellhop_cart():
    img = canvas(3, 3)
    for x in (3, 19):
        vline(img, x, 4, 19, GOLD[1])
        vline(img, x + 1, 4, 19, GOLD[0])
    for p in bezier((3, 5), (12, -4), (20, 5), 30):
        rect(img, int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1, GOLD[1])
    for x0, y0, x1, y1, c, d in ((6, 13, 17, 18, HRED[1], HRED[0]), (7, 8, 18, 12, CGRN[1], CGRN[0]), (10, 4, 15, 7, HWOOD[3], HWOOD[2])):
        rect(img, x0, y0, x1, y1, c)
        hline(img, x0, x1, y1, d)
        frame(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, IOUT)
        vline(img, x0 + 3, y0, y1, CREAM)
    rect(img, 1, 19, 22, 20, GOLD[1])
    frame(img, 0, 18, 23, 21, IOUT)
    for x in (5, 18):
        disc(img, x, 22, 1.9, IOUT)
        dot(img, x, 22, GOLD[2])
    outline(img, IOUT)
    return img


def sofa(c, d, l):
    img = canvas(4, 2)
    layer = new(32, 16)
    rect(layer, 4, 1, 27, 9, c)
    for cx in (7, 24):
        disc(layer, cx, 4, 3.6, c)
    hline(layer, 6, 25, 1, l)
    for x in (12, 20):
        vline(layer, x, 3, 8, d)
        dot(layer, x - 4, 5, l)
    rect(layer, 5, 9, 26, 12, c)
    hline(layer, 5, 26, 9, l)
    hline(layer, 5, 26, 12, d)
    vline(layer, 15, 9, 12, d)
    for x0 in (1, 25):
        rect(layer, x0, 6, x0 + 5, 13, c)
        hline(layer, x0 + 1, x0 + 4, 6, l)
        vline(layer, x0 + 5, 7, 13, d)
    outline(layer, IOUT)
    blit(img, layer, 0, 0)
    for x in (4, 26):
        rect(img, x, 14, x + 1, 15, GOLD[1])
    return img


def potted_palm():
    img = canvas(3, 4)
    for ex, ey, mx, my, wd in ((1, 9, 3, 1, 2.8), (22, 8, 19, 0, 2.8), (6, 2, 9, 1, 2.2), (17, 1, 15, 1, 2.2), (2, 18, 4, 8, 2.4), (21, 17, 19, 8, 2.4)):
        frond(img, (12, 15), (mx, my), (ex, ey), wd, CGRN[1], CGRN[0], rib=CGRN[1], notch=3, edge=IOUT)
    vline(img, 11, 15, 20, HWOOD[2])
    vline(img, 12, 15, 20, HWOOD[1])
    poly(img, [(6, 22), (17, 22), (15, 31), (8, 31)], HRED[1])
    rect(img, 5, 20, 18, 22, GOLD[1])
    hline(img, 5, 18, 20, GOLD[2])
    frame(img, 4, 19, 19, 23, IOUT)
    line(img, 6, 24, 8, 31, IOUT)
    line(img, 17, 24, 15, 31, IOUT)
    hline(img, 8, 15, 31, IOUT)
    vline(img, 10, 24, 29, GOLD[1])
    return img


def chandelier():
    """Gold arms with candles and hanging crystal drops (4x3)."""
    img = canvas(4, 3)
    vline(img, 15, 0, 6, GOLD[1])
    vline(img, 16, 0, 6, GOLD[0])
    for x0, y in ((3, 11), (9, 8), (22, 8), (28, 11)):
        for p in bezier((15, 6), (x0, 3), (x0, y), 40):
            dot(img, int(p[0]), int(p[1]), GOLD[1])
            dot(img, int(p[0]), int(p[1]) + 1, GOLD[0])
        rect(img, x0 - 2, y, x0 + 2, y + 1, GOLD[2])
        rect(img, x0 - 1, y - 3, x0, y - 1, CREAM)
        dot(img, x0 - 1, y - 5, GOLD[2])
        dot(img, x0 - 1, y - 4, WHITE)
    disc(img, 16, 9, 3.4, GOLD[1])
    dot(img, 14, 7, WHITE)
    outline(img, IOUT)
    # Crystal drops, each on its own thread.
    for x, y0, y1 in ((3, 13, 17), (9, 10, 15), (13, 12, 19), (16, 12, 21), (19, 12, 19), (22, 10, 15), (28, 13, 17)):
        vline(img, x, y0, y1, MARBLE[2])
        for dx, dy, c in ((0, 0, WHITE), (-1, 1, WHITE), (0, 1, CREAM), (1, 1, GOLD[2]), (0, 2, GOLD[1])):
            dot(img, x + dx, y1 + dy, c)
    return img


def sunburst_mirror():
    img = canvas(3, 3)
    for a in range(16):
        ang = a * math.pi / 8
        r = 11.5 if a % 2 == 0 else 8.5
        line(img, 12, 12, 12 + math.cos(ang) * r, 12 + math.sin(ang) * r, GOLD[1])
    disc(img, 12, 12, 6.4, IOUT)
    disc(img, 12, 12, 5.4, GOLD[2])
    disc(img, 12, 12, 4, MARBLE[2])
    line(img, 9, 13, 14, 8, WHITE)
    line(img, 11, 15, 15, 11, MARBLE[1])
    outline(img, IOUT)
    return img


def painting():
    img = canvas(3, 2)
    board(img, 0, 0, 23, 15, GOLD[1], GOLD[2], GOLD[0], IOUT, notch=False)
    rect(img, 3, 3, 20, 12, HRED[2])
    disc(img, 12, 8.5, 4, GOLD[2])
    rect(img, 3, 9, 20, 12, CGRN[0])
    for x in (5, 11, 17):
        hline(img, x, x + 2, 11, CGRN[1])
    line(img, 6, 12, 7, 5, HWOOD[0])
    for a in ((3, 6), (5, 3), (9, 4), (10, 6)):
        line(img, 7, 5, a[0], a[1], IOUT)
    frame(img, 2, 2, 21, 13, IOUT)
    return img


def key_rack():
    img = canvas(3, 2)
    board(img, 0, 0, 23, 15, HWOOD[2], HWOOD[3], HWOOD[1], IOUT)
    for y in (3, 9):
        for x in (3, 9, 15):
            rect(img, x, y, x + 4, y + 3, HWOOD[0])
            if (x + y) % 4 != 2:
                dot(img, x + 1, y + 1, GOLD[2])
                vline(img, x + 2, y + 1, y + 3, GOLD[1])
    return img


def aquarium_wall():
    img = canvas(5, 3)
    rect(img, 0, 0, 39, 23, AQUA[0])
    rect(img, 3, 3, 36, 20, AQUA[1])
    for y in range(3, 21):
        for x in range(3, 37):
            if y < 6 or (y < 10 and bayer(x, y) < (10 - y) * 4):
                img.putpixel((x, y), AQUA[2])
    for x in (7, 29):
        for y in range(11, 21):
            xx = x + round(1.6 * math.sin(2 * math.pi * y / 10))
            rect(img, xx, y, xx + 1, y, CGRN[1])
    for cx, cy in ((13, 19), (34, 19)):
        disc(img, cx, cy, 2.8, CORAL[1])
        dot(img, cx - 1, cy - 1, CORAL[2])
    for x, y, c, f in ((13, 8, CORG[1], 1), (25, 13, IYEL[2], -1), (30, 7, CORAL[1], 1)):
        oval(img, x, y, 3.8, 2.4, c)
        poly(img, [(x - 3 * f, y), (x - 6 * f, y - 2), (x - 6 * f, y + 3)], c)
        dot(img, x + 2 * f, y - 1, IOUT)
        vline(img, x - f, y - 1, y + 1, WHITE)
    for x, y in ((18, 6), (19, 4), (22, 16)):
        dot(img, x, y, WHITE)
    line(img, 5, 10, 10, 5, WHITE)
    frame(img, 0, 0, 39, 23, IOUT)
    frame(img, 1, 1, 38, 22, GOLD[1])
    frame(img, 2, 2, 37, 21, IOUT)
    return img


def elevator_doors():
    img = canvas(3, 4)
    rect(img, 1, 6, 22, 31, GOLD[1])
    frame(img, 0, 5, 23, 32, IOUT)
    for x0, x1 in ((3, 11), (12, 20)):
        rect(img, x0, 9, x1, 31, AQST[2])
        vline(img, x0 + 2, 10, 30, AQST[3])
        vline(img, x1 - 2, 10, 30, AQST[1])
        frame(img, x0, 8, x1, 32, IOUT)
    poly(img, [(6, 5), (17, 5), (12, 0), (11, 0)], GOLD[1])
    for a in ((8, 3), (11, 1), (15, 3)):
        line(img, 11, 5, a[0], a[1], IOUT)
    dot(img, 11, 5, HRED[1])
    return img


def stair_rail():
    img = canvas(2, 2)
    rect(img, 0, 1, 15, 3, GOLD[1])
    hline(img, 0, 15, 1, GOLD[2])
    hline(img, 0, 15, 0, IOUT)
    hline(img, 0, 15, 4, IOUT)
    rect(img, 3, 5, 4, 15, GOLD[1])
    vline(img, 2, 5, 15, IOUT)
    vline(img, 5, 5, 15, IOUT)
    disc(img, 4, 10, 2, GOLD[2])
    return img


def rug():
    img = canvas(2, 1)
    rect(img, 0, 5, 15, 7, HRED[1])
    hline(img, 0, 15, 5, HRED[2])
    hline(img, 0, 15, 7, HRED[0])
    rect(img, 3, 6, 5, 6, GOLD[2])
    rect(img, 11, 6, 13, 6, GOLD[2])
    return img


def curtain():
    img = new(16, 16, HRED[1])
    for x in range(16):
        k = x % 8
        vline(img, x, 0, 15, (HRED[0], HRED[0], HRED[1], HRED[2], HRED[2], HRED[1], HRED[1], HRED[0])[k])
    return img


def valance():
    img = canvas(2, 2)
    for x in range(16):
        h = 5 + round(8 * math.sin(math.pi * (x + 0.5) / 16))
        for y in range(3, h):
            dot(img, x, y, HRED[2] if x in (5, 6, 7) else HRED[0] if x in (0, 1, 14, 15) else HRED[1])
        dot(img, x, h, GOLD[1])
        dot(img, x, h + 1, IOUT)
    for y, c in ((0, GOLD[2]), (1, GOLD[1]), (2, GOLD[0])):
        hline(img, 0, 15, y, c)
    return img


def dj_booth():
    img = canvas(6, 3)
    for cx in (10, 37):
        oval(img, cx, 5, 8, 3.4, IOUT)
        oval(img, cx, 5, 7, 2.4, AQST[0])
        oval(img, cx, 5, 2.4, 1, NPINK[0])
        line(img, cx + 6, 0, cx + 2, 4, AQST[2])
    rect(img, 19, 2, 28, 7, CLUB[0])
    for i, h in enumerate((3, 5, 2, 4)):
        vline(img, 21 + i * 2, 7 - h, 6, (NGRN, NYEL[0], NPINK[0], NCYAN[0])[i])
    rect(img, 1, 8, 46, 23, NPUR)
    rect(img, 0, 8, 47, 9, AQST[2])
    frame(img, 0, 7, 47, 10, IOUT)
    frame(img, 0, 10, 47, 23, IOUT)
    rect(img, 2, 12, 45, 22, CLUB[0])
    tw = text_width("DJ", DECO, 3)
    neon(img, 24 - tw // 2, 13, "DJ", WHITE, NPINK[0])
    for cx in (9, 39):
        for r, c in ((5.4, NCYAN[0]), (4, CLUB[0]), (2.6, NPINK[0]), (1.2, CLUB[0])):
            disc(img, cx, 17, r, c)
    return img


def speaker_wall():
    img = canvas(2, 2)
    rect(img, 0, 0, 15, 15, CLUB[0])
    frame(img, 0, 0, 15, 15, IOUT)
    hline(img, 1, 14, 1, NPUR)
    for r, c in ((6, AQST[0]), (4.6, CLUB[0]), (3, AQST[2]), (1.2, NCYAN[0])):
        disc(img, 8, 8, r, c)
    for dx, dy in ((2, 3), (13, 3), (2, 13), (13, 13)):
        dot(img, dx, dy, AQST[0])
    return img


def dance_floor(shift):
    img = canvas(2, 1)
    cols = ((NPINK[0], NPINK[1]), (NCYAN[0], NCYAN[1]), (NYEL[0], NYEL[1]), (NPUR, NPINK[1]))
    for i in range(2):
        c, l = cols[(i + shift) % 4]
        x0 = i * 8
        rect(img, x0, 0, x0 + 7, 7, c)
        hline(img, x0 + 1, x0 + 6, 1, l)
        vline(img, x0 + 1, 1, 5, l)
        dot(img, x0 + 3, 3, WHITE)
        frame(img, x0, 0, x0 + 7, 7, IOUT)
    return img


def bar_counter():
    img = canvas(4, 3)
    rect(img, 1, 8, 30, 23, CLUB[0])
    for x in (5, 13, 21, 27):
        vline(img, x, 11, 19, NPINK[0])
        vline(img, x + 1, 11, 19, NPUR)
    rect(img, 0, 5, 31, 7, AQST[2])
    hline(img, 0, 31, 5, WHITE)
    frame(img, 0, 4, 31, 8, IOUT)
    frame(img, 0, 8, 31, 23, IOUT)
    hline(img, 1, 30, 21, NCYAN[0])
    for x, c in ((6, NYEL[0]), (16, NCYAN[0]), (26, NPINK[0])):
        poly(img, [(x - 2, 0), (x + 3, 0), (x + 1, 2), (x, 2)], c)
        vline(img, x, 2, 4, WHITE)
        hline(img, x - 1, x + 2, 4, WHITE)
    return img


def bottle_shelf():
    img = canvas(4, 3)
    rect(img, 0, 0, 31, 23, CLUB[0])
    frame(img, 0, 0, 31, 23, IOUT)
    for y in (10, 20):
        hline(img, 2, 29, y, NCYAN[0])
        hline(img, 2, 29, y + 1, NPUR)
        for i, x in enumerate(range(4, 27, 5)):
            c = (NPINK[0], NGRN, NYEL[0], NCYAN[0], NPINK[1])[(i + y) % 5]
            h = 5 + (i * 3 + y) % 3
            rect(img, x, y - h + 2, x + 2, y - 1, c)
            vline(img, x + 1, y - h, y - h + 1, c)
            dot(img, x, y - h + 3, WHITE)
    return img


def stool():
    img = canvas(2, 2)
    oval(img, 8, 3.5, 6, 2.6, NPINK[0])
    hline(img, 4, 11, 2, NPINK[1])
    rect(img, 7, 6, 8, 14, AQST[2])
    vline(img, 7, 6, 14, WHITE)
    hline(img, 4, 11, 11, AQST[2])
    hline(img, 4, 11, 15, AQST[0])
    outline(img, IOUT)
    return img


def light_truss():
    img = canvas(4, 2)
    hline(img, 0, 31, 0, AQST[2])
    hline(img, 0, 31, 5, AQST[0])
    for x in range(0, 32, 8):
        line(img, x, 1, x + 7, 4, AQST[0])
        line(img, x + 7, 1, x, 4, AQST[0])
    outline(img, IOUT)
    for x, c, l in ((7, NPINK[0], NPINK[1]), (23, NCYAN[0], NCYAN[1])):
        poly(img, [(x - 2, 6), (x + 2, 6), (x + 4, 12), (x - 4, 12)], AQST[0])
        hline(img, x - 4, x + 4, 12, IOUT)
        hline(img, x - 3, x + 3, 13, c)
        hline(img, x - 2, x + 2, 14, l)
        dot(img, x, 15, WHITE)
    return img


def music_note():
    img = canvas(2, 2)
    layer = new(16, 16)
    oval(layer, 4, 12, 2.8, 2.2, NCYAN[1])
    oval(layer, 11, 10, 2.8, 2.2, NCYAN[1])
    rect(layer, 5, 3, 6, 12, NCYAN[1])
    rect(layer, 12, 1, 13, 10, NCYAN[1])
    poly(layer, [(5, 3), (13, 1), (13, 4), (5, 6)], NCYAN[1])
    outline(layer, NCYAN[0])
    outline(layer, IOUT)
    blit(img, layer, 0, 0)
    return img


def cabinet(c, l, mq):
    img = canvas(3, 4)
    layer = new(24, 32)
    poly(layer, [(4, 1), (19, 1), (21, 6), (19, 8), (19, 19), (22, 22), (20, 24), (20, 31), (3, 31), (3, 24), (1, 22), (4, 19), (4, 8), (2, 6)], c)
    vline(layer, 5, 9, 18, l)
    vline(layer, 4, 25, 30, l)
    outline(layer, IOUT)
    blit(img, layer, 0, 0)
    rect(img, 5, 2, 18, 6, mq)
    for x in (7, 11, 15):
        rect(img, x, 4, x + 1, 4, WHITE)
    rect(img, 6, 9, 17, 18, IOUT)
    rect(img, 7, 10, 16, 17, CLUB[0])
    for x, y, cc in ((8, 11, NGRN), (11, 11, NGRN), (14, 11, NGRN), (9, 14, NYEL[0]), (13, 13, NPINK[0])):
        rect(img, x, y, x + 1, y + 1, cc)
    hline(img, 10, 13, 16, NCYAN[1])
    rect(img, 4, 20, 19, 22, AQST[2])
    vline(img, 7, 18, 20, AQST[0])
    disc(img, 7.5, 18, 1.6, NPINK[0])
    for x, cc in ((12, NYEL[0]), (15, NCYAN[0])):
        rect(img, x, 19, x + 1, 20, cc)
    rect(img, 9, 25, 14, 28, IOUT)
    vline(img, 11, 26, 27, NYEL[0])
    return img


def score_board():
    img = canvas(8, 3)
    board(img, 0, 0, 63, 23, CLUB[0], NPUR, CLUB[0], IOUT)
    frame(img, 2, 2, 61, 21, NCYAN[0])
    tw = text_width("HI SCORE", TINY, 2)
    text(img, (64 - tw) // 2, 4, "HI SCORE", NYEL[0], TINY, gap=2)
    tw = text_width("10000", DECO, 2)
    text(img, (64 - tw) // 2, 11, "10000", WHITE, DECO, shadow=NPINK[0], gap=2)
    return img


def arcade_carpet():
    img = new(16, 16, CLUB[0])
    poly(img, [(3, 1), (6, 5), (0, 5)], NPINK[0])
    for k in range(6):
        dot(img, 8 + k, 4 + (k % 2), NCYAN[0])
    frame(img, 10, 9, 13, 12, NPUR)
    for x, y in ((3, 11), (4, 10), (5, 11), (4, 12)):
        dot(img, x, y, NYEL[0])
    return img


def crab_tank():
    """A glowing specimen tube with a half-built crab inside (4x6, back wall)."""
    img = canvas(4, 6)
    rect(img, 3, 7, 28, 40, WCYAN[0])
    rect(img, 6, 8, 25, 39, WCYAN[1])
    vline(img, 8, 9, 38, WCYAN[2])
    cx, cy = 16, 25
    oval(img, cx, cy, 6.4, 4.6, WMAG[0])
    oval(img, cx - 1, cy - 2, 4, 1.8, WMAG[1])
    for s in (-1, 1):
        line(img, cx + s * 5, cy - 1, cx + s * 7, cy - 7, WMAG[0], 2)
        disc(img, cx + s * 7, cy - 9, 2.8, WMAG[0])
        line(img, cx + s * 7, cy - 12, cx + s * 7, cy - 9, WCYAN[1])
        for k in (0, 3, 6):
            line(img, cx + s * 4, cy + 2 + k // 2, cx + s * (8 - k // 3), cy + 5 + k, WMAG[0])
        rect(img, cx + s * 2 - 1, cy - 5, cx + s * 2, cy - 4, WHITE)
        dot(img, cx + s * 2, cy - 4, IOUT)
    for x, y in ((11, 12), (22, 11), (21, 36), (12, 37)):
        dot(img, x, y, WHITE)
        dot(img, x, y + 1, WCYAN[2])
    for y0, y1 in ((0, 7), (40, 47)):
        rect(img, 1, y0, 30, y1, AQST[1])
        hline(img, 1, 30, y0 + 1, AQST[2])
        frame(img, 0, y0, 31, y1, IOUT)
        for x in (5, 13, 21):
            rect(img, x, y0 + 3, x + 3, y0 + 4, WNAVY[1])
    vline(img, 2, 8, 39, IOUT)
    vline(img, 29, 8, 39, IOUT)
    return img


def lab_bench():
    img = canvas(4, 2)
    rect(img, 1, 11, 30, 12, AQST[2])
    hline(img, 1, 30, 11, AQST[3])
    frame(img, 0, 10, 31, 13, IOUT)
    for x in (3, 26):
        rect(img, x, 14, x + 2, 15, AQST[1])
        frame(img, x - 1, 13, x + 3, 16, IOUT)
    for x, c, h in ((5, CGRN[2], 7), (14, CORAL[1], 5), (23, IYEL[1], 8)):
        poly(img, [(x + 1, 10 - h), (x + 3, 10 - h), (x + 3, 10 - h + 3), (x + 6, 10), (x - 2, 10), (x + 1, 10 - h + 3)], c)
        hline(img, x + 1, x + 3, 10 - h, WHITE)
    outline(img, IOUT)
    return img


def console():
    img = canvas(4, 3)
    rect(img, 2, 13, 29, 23, WNAVY[2])
    hline(img, 2, 29, 14, WNAVY[3])
    frame(img, 1, 12, 30, 24, IOUT)
    rect(img, 4, 1, 27, 11, WNAVY[1])
    frame(img, 3, 0, 28, 12, IOUT)
    rect(img, 6, 2, 15, 10, WCYAN[0])
    for a, b in (((7, 8), (9, 5)), ((9, 5), (11, 9)), ((11, 9), (14, 4))):
        line(img, a[0], a[1], b[0], b[1], WCYAN[2])
    rect(img, 17, 2, 25, 10, IOUT)
    for y, w, c in ((3, 6, WMAG[1]), (6, 8, WCYAN[1]), (8, 4, GOLD[1])):
        hline(img, 18, 18 + w - 1, y, c)
    for x, c in ((5, WMAG[1]), (11, GOLD[1]), (17, WCYAN[1]), (23, WMAG[1])):
        rect(img, x, 16, x + 2, 17, c)
    for x in range(6, 28, 5):
        vline(img, x, 20, 22, WNAVY[0])
    return img


def server_rack():
    img = canvas(2, 4)
    rect(img, 1, 1, 14, 31, WNAVY[1])
    frame(img, 0, 0, 15, 31, IOUT)
    hline(img, 1, 14, 1, WNAVY[3])
    for i, y in enumerate((4, 10, 16, 22)):
        rect(img, 2, y, 13, y + 3, WNAVY[0])
        for k, x in enumerate((3, 6)):
            dot(img, x, y + 1, (WCYAN[1], WMAG[1], GOLD[1])[(i + k) % 3])
        hline(img, 9, 12, y + 2, AQST[1])
    return img


def glass_tube():
    img = canvas(2, 5)
    rect(img, 2, 6, 13, 33, WCYAN[0])
    rect(img, 4, 7, 11, 32, WCYAN[1])
    vline(img, 5, 7, 32, WCYAN[2])
    for x, y in ((9, 11), (10, 20), (7, 27), (8, 15)):
        disc(img, x, y, 1.5, WCYAN[2])
        dot(img, x, y - 1, WHITE)
    for y0, y1 in ((0, 6), (33, 39)):
        rect(img, 1, y0, 14, y1, AQST[1])
        hline(img, 1, 14, y0 + 1, AQST[2])
        frame(img, 0, y0, 15, y1, IOUT)
        hline(img, 3, 12, y0 + 3, WMAG[1])
    vline(img, 1, 7, 32, IOUT)
    vline(img, 14, 7, 32, IOUT)
    return img


def portal_ring():
    """The machine ring the portal sprite hangs in (6x6, back wall, clear centre)."""
    img = canvas(6, 6)
    for r, c in ((23.5, IOUT), (22.6, WNAVY[2]), (20.6, WNAVY[3]), (19.4, WNAVY[1]), (17.4, WCYAN[1]), (16.4, WCYAN[2]), (15.4, IOUT)):
        disc(img, 24, 24, r, c)
    disc(img, 24, 24, 14.4, CLEAR)
    for a in range(8):
        ang = a * math.pi / 4 + math.pi / 8
        cx, cy = 24 + math.cos(ang) * 19.8, 24 + math.sin(ang) * 19.8
        disc(img, cx, cy, 2.8, IOUT)
        disc(img, cx, cy, 1.9, WMAG[1])
        dot(img, int(cx) - 1, int(cy) - 1, WMAG[2])
    for a in range(4):
        ang = a * math.pi / 2
        cx, cy = 24 + math.cos(ang) * 21, 24 + math.sin(ang) * 21
        rect(img, int(cx) - 2, int(cy) - 2, int(cx) + 1, int(cy) + 1, GOLD[1])
    return img


def conduit():
    img = canvas(2, 1)
    rect(img, 0, 1, 15, 6, WNAVY[0])
    hline(img, 0, 15, 0, IOUT)
    hline(img, 0, 15, 7, IOUT)
    for x in range(16):
        y = 3 + (1 if x in (6, 7, 8, 9) else 0)
        dot(img, x, y, WCYAN[2] if x % 8 < 5 else WCYAN[1])
        dot(img, x, y + 1, WCYAN[0])
    return img


def vault_beam(w, h):
    """Banded steel for framing a chrome-block vault."""
    img = canvas(w, h)
    rect(img, 0, 0, w * 8 - 1, h * 8 - 1, AQST[1])
    for y in range(h * 8):
        for x in range(w * 8):
            if (x + y) % 8 < 3:
                img.putpixel((x, y), AQST[0])
    if w > h:
        for y, c in ((0, IOUT), (1, AQST[3]), (6, AQST[0]), (7, IOUT)):
            hline(img, 0, w * 8 - 1, y, c)
        rect(img, 3, 3, 4, 4, GOLD[1])
    elif h > w:
        for x, c in ((0, IOUT), (1, AQST[3]), (6, AQST[0]), (7, IOUT)):
            vline(img, x, 0, h * 8 - 1, c)
        rect(img, 3, 3, 4, 4, GOLD[1])
    else:
        frame(img, 0, 0, 7, 7, IOUT)
        rect(img, 2, 2, 5, 5, GOLD[1])
        dot(img, 2, 2, WHITE)
        frame(img, 1, 1, 6, 6, AQST[3])
    return img


def breaker_alcove():
    """The hazard-striped recess the zoo breaker stands in (6x5, back wall)."""
    img = canvas(6, 5)
    rect(img, 0, 0, 47, 39, IOUT)
    for y in range(40):
        for x in range(48):
            if y < 7 or x < 6 or x >= 42:
                img.putpixel((x, y), IYEL[1] if (x + y) % 8 < 4 else IOUT)
    frame(img, 0, 0, 47, 39, IOUT)
    frame(img, 5, 6, 42, 40, IOUT)
    rect(img, 6, 7, 41, 39, AQST[0])
    for x in (9, 17, 25, 33):
        vline(img, x, 8, 39, AQST[1])
    for x0, c in ((11, IRED), (36, CGRN[2])):
        disc(img, x0, 13, 3.2, IOUT)
        disc(img, x0, 13, 2.2, c)
        dot(img, x0 - 1, 12, WHITE)
    for p in bezier((6, 20), (13, 34), (20, 39), 40) + bezier((41, 22), (34, 26), (28, 39), 40):
        rect(img, int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1, IRED)
    return img


def generator():
    img = canvas(4, 3)
    rect(img, 2, 8, 29, 23, AQST[1])
    hline(img, 2, 29, 9, AQST[3])
    frame(img, 1, 7, 30, 23, IOUT)
    for cx in (9, 22):
        for r, c in ((6, IOUT), (5, IYEL[1]), (3.6, IOUT), (2.8, AQST[2]), (1, IOUT)):
            disc(img, cx, 16, r, c)
        line(img, cx, 16, cx + 2, 14, IRED)
    for x0 in (6, 20):
        rect(img, x0, 2, x0 + 4, 7, AQST[2])
        for y in (3, 5):
            hline(img, x0 - 1, x0 + 5, y, IRED)
        disc(img, x0 + 2, 1, 1.6, IYEL[2])
    outline(img, IOUT)
    return img


def chain():
    img = canvas(1, 2)
    for y in (0, 8):
        frame(img, 2, y, 5, y + 4, AQST[2])
        dot(img, 2, y, AQST[3])
        vline(img, 3, y + 4, y + 7, AQST[1])
        vline(img, 4, y + 4, y + 7, AQST[2])
    return img


def hang_lamp():
    img = canvas(2, 3)
    vline(img, 7, 0, 10, AQST[1])
    vline(img, 8, 0, 10, AQST[2])
    poly(img, [(5, 10), (10, 10), (15, 17), (0, 17)], IRED)
    hline(img, 1, 14, 16, HRED[0])
    line(img, 5, 11, 2, 15, CORAL[2])
    disc(img, 8, 19, 3, IYEL[2])
    dot(img, 7, 18, WHITE)
    outline(img, IOUT)
    return img


def int_sheet():
    sh = Tileset("sol-interior", "Sol City interiors", terrain("sol-interior"), base_collision(), INTERIOR)
    add = sh.add
    img = canvas(2, 1)
    blit(img, platform(THEMES["sol-interior"], "platform").crop((0, 0, 16, 8)), 0, 0)
    add("ledge-gold", img, "tile", "marble and brass shelf one tile thick: one-way", coll=oneway(img), repeat="x")
    # Walls.
    for name, rmp in (("lilac", ALIL), ("pink", APNK), ("teal", ATEAL)):
        add(f"panel-{name}", int_panel(rmp), "panel", f"pale {name} panelling", repeat="xy")
        add(f"dado-{name}", dado(rmp), "panel", f"{name} moulding rail", repeat="x")
    add("panel-pink-fan", int_panel(APNK, 1), "panel", "pink panel with a deco fan", repeat="x")
    add("clubwall", club_wall(), "clubwall", "deep purple wall (club, arcade, lab)", repeat="xy")
    add("clubwall-diamond", club_wall(1), "clubwall", "purple wall with a diamond", repeat="x")
    add("clubwall-dots", club_wall(2), "clubwall", "purple wall flecked with lights", repeat="xy")
    add("tech-wall", tech_wall(), "tech", "Wormhole lab panelling", repeat="xy")
    add("tech-wall-circuit", tech_wall(1), "tech", "lab panel with circuitry", repeat="x")
    for style in ("deco", "club", "glass", "metal", "pipe", "hatch"):
        pal = {"deco": "hotel", "club": "neon", "glass": "aqua", "metal": "aqua", "pipe": "coral", "hatch": "aqua"}[style]
        add(f"doorway-{style}", doorway_int(style), pal,
            "crown over a door (4x2): the 16x32 door sprite stands in columns 1-2 right below it (door entity x = stamp x*8+16, "
            "feet y = (stamp y+6)*8)")
    # Aquarium tunnels and drains.
    add("tank-frame-v", tank_frame_v(), "aqua", "steel mullion of the glass tunnel, stack downwards", repeat="y")
    add("tank-frame-h", tank_frame_h(), "aqua", "steel transom, repeats sideways", repeat="x")
    add("tank-arch", tank_arch(), "aqua", "vaulted steel arch between two mullions", repeat="x")
    add("porthole-big", porthole_big(), "aqua", "great porthole ring with a clear centre")
    add("coral-pink", coral_pink(), "coral", "pink fan coral, bottom on the floor")
    add("coral-orange", coral_orange(), "coral", "brain coral, bottom on the floor")
    add("coral-tubes", coral_tubes(), "coral", "tube sponges, bottom on the floor")
    add("seaweed", seaweed(), "coral", "kelp, stack downwards, bottom on the floor", repeat="y")
    add("anemone", anemone(), "coral", "anemone, bottom on the floor")
    add("reef-rock", reef_rock(), "coral", "reef rock, bottom on the floor")
    add("valve", valve(), "aqua", "red valve wheel")
    add("pipe-v", steel_pipe_v(), "aqua", "water pipe, stack downwards", repeat="y")
    add("pipe-h", steel_pipe_h(), "aqua", "water pipe, repeats sideways", repeat="x")
    add("drain-grate", drain_grate(), "aqua", "storm drain grille", repeat="x")
    add("ladder", ladder(), "warn", "ladder (decor only), stack downwards", repeat="y")
    # Water.
    cols = (IPOOL[0], IPOOL[1], IPOOL[2], IPOOL[3])
    add("water", water_stamp(cols), "pool", "water surface: hazard (deadly), repeats sideways", coll=hazard(2, 2), repeat="x")
    add("water-deep", water_stamp(cols, True), "pool", "water under the surface: hazard", coll=hazard(2, 2), repeat="xy")
    add("pool-surface", pool_tile(True), "pool", "swimming pool seen from the side: harmless scenery", repeat="x")
    add("pool-tiles", pool_tile(False), "pool", "pool water over tiles: harmless scenery", repeat="xy")
    add("pool-ladder", pool_ladder(), "pool", "chrome pool steps")
    add("pool-donut", pool_float(), "neon", "donut float (on a pool or deck)")
    add("lounger", lounger(HRED[1], HRED[0], IOUT, HWOOD[3], CREAM), "hotel", "sun lounger, bottom on the floor")
    add("umbrella", umbrella(GOLD[1], GOLD[0], GOLD[2], o=IOUT), "hotel", "gold parasol, bottom on the floor")
    # Hotel.
    add("column-capital", column_capital(), "tile", "gilded column head (3x2)")
    add("column-shaft", column_shaft(), "tile", "fluted marble shaft, stack downwards", repeat="y")
    add("column-base", column_base(), "tile", "column foot, bottom on the floor")
    add("checkin-desk", checkin_desk(), "hotel", "reception desk with bell and lamp, bottom on the floor")
    add("bellhop-cart", bellhop_cart(), "hotel", "luggage trolley, bottom on the floor")
    add("sofa-red", sofa(HRED[1], HRED[0], HRED[2]), "hotel", "velvet sofa, bottom on the floor")
    add("potted-palm", potted_palm(), "hotel", "palm in a pot, bottom on the floor")
    add("chandelier", chandelier(), "hotel", "chandelier, top against the ceiling")
    add("sunburst-mirror", sunburst_mirror(), "tile", "gold sunburst mirror")
    add("painting", painting(), "hotel", "sunset painting")
    add("key-rack", key_rack(), "hotel", "pigeonholes of keys")
    add("aquarium-wall", aquarium_wall(), "aqua", "lobby fish tank")
    add("elevator-doors", elevator_doors(), "hotel", "gold lift doors (scenery), bottom on the floor")
    add("stair-rail", stair_rail(), "tile", "brass rail: bottom on a floor or balcony", repeat="x")
    add("rug", rug(), "hotel", "red runner on the floor", repeat="x")
    add("curtain", curtain(), "hotel", "velvet drapes, repeats both ways", repeat="xy")
    add("valance", valance(), "hotel", "swagged pelmet over drapes", repeat="x")
    # Club and arcade.
    add("dj-booth", dj_booth(), "neon", "DJ booth, bottom on the floor")
    add("speaker-wall", speaker_wall(), "neon", "wall of speakers (scenery)", repeat="xy")
    img = dance_floor(0)
    add("dance-floor", img, "neon", "lit dance floor tiles: solid", coll=solid(img), repeat="x")
    img = dance_floor(2)
    add("dance-floor-alt", img, "neon", "dance floor, other colours: solid", coll=solid(img), repeat="x")
    add("bar", bar_counter(), "neon", "bar counter with drinks, bottom on the floor")
    add("bottle-shelf", bottle_shelf(), "neon", "backlit bottle shelves")
    add("stool", stool(), "neon", "bar stool, bottom on the floor")
    add("light-truss", light_truss(), "neon", "stage lights under a ceiling", repeat="x")
    add("music-note", music_note(), "neon", "neon notes")
    add("cabinet-pink", cabinet(NPINK[0], NPINK[1], NCYAN[0]), "neon", "arcade cabinet, bottom on the floor")
    add("cabinet-teal", cabinet(NCYAN[0], NCYAN[1], NPINK[0]), "neon", "arcade cabinet, bottom on the floor")
    add("score-board", score_board(), "neon", "HI SCORE board")
    add("arcade-carpet", arcade_carpet(), "neon", "squiggle carpet wall, repeats both ways", repeat="xy")
    # Lab, breaker and Wormhole.
    add("crab-tank", crab_tank(), "tech", "specimen tube with a crab, bottom on the floor")
    add("lab-bench", lab_bench(), "coral", "lab bench with flasks, bottom on the floor")
    add("console", console(), "tech", "control console, bottom on the floor")
    add("server-rack", server_rack(), "tech", "server rack, bottom on the floor")
    add("glass-tube", glass_tube(), "tech", "energy tube, bottom on the floor")
    add("portal-ring", portal_ring(), "tech", "portal machine ring, clear centre: centre it on the portal")
    add("conduit", conduit(), "tech", "glowing conduit, repeats sideways", repeat="x")
    add("vault-beam-h", vault_beam(2, 1), "warn", "vault frame, top and bottom", repeat="x")
    add("vault-beam-v", vault_beam(1, 2), "warn", "vault frame, sides", repeat="y")
    add("vault-corner", vault_beam(1, 1), "warn", "vault frame, corners")
    add("breaker-alcove", breaker_alcove(), "warn", "hazard-striped recess behind the zoo breaker, bottom on the floor")
    add("generator", generator(), "warn", "generator, bottom on the floor")
    add("hazard-stripes", stripes(IYEL[1], IOUT), "warn", "warning stripe strip", repeat="x")
    add("chain", chain(), "aqua", "hanging chain, stack downwards", repeat="y")
    add("hang-lamp", hang_lamp(), "aqua", "hanging lamp, top against the ceiling")
    # Signs.
    for name, label, cols, border, gap in (
            ("sign-lobby", "LOBBY", (NYEL[1], NYEL[0]), NPINK[0], 2), ("sign-pool", "POOL", (NCYAN[1], NCYAN[0]), NPINK[0], 3),
            ("sign-club", "CLUB", (NPINK[1], NPINK[0]), NCYAN[0], 3), ("sign-dj", "DJ", (NYEL[1], NYEL[0]), NCYAN[0], 3),
            ("sign-bass", "BASS", (NCYAN[1], NPUR), NYEL[0], 3), ("sign-arcade", "ARCADE", (NCYAN[1], NPUR), NYEL[0], 2),
            ("sign-wormhole", "WORMHOLE", (WHITE, NPINK[0]), NCYAN[0], 2), ("sign-vault", "VAULT", (NYEL[1], NYEL[0]), NPUR, 2)):
        add(name, neon_board(label, cols[0], cols[1], border, CLUB[0], NPUR, IOUT, gap), "neon", f"{label} neon")
    for name, label, d, face, dark, ink, shd in (
            ("sign-exit", "EXIT", "right", CGRN[2], CGRN[1], IOUT, None), ("sign-beach", "BEACH", "left", NCYAN[0], AQST[1], IOUT, None),
            ("sign-zoo", "ZOO", "up", IYEL[1], IYEL[0], IOUT, None), ("sign-breaker", "BREAKER", "right", IYEL[1], IYEL[0], IOUT, None),
            ("sign-street", "STREET", "left", IYEL[1], IYEL[0], IOUT, None), ("sign-roof", "ROOF", "up", IYEL[1], IYEL[0], IOUT, None)):
        add(name, sign(label, d, face, WHITE, dark, ink, IOUT, shd), "warn" if name != "sign-exit" else "coral",
            f"'{label}' arrow board")
    return sh


def tech_wall(variant=0):
    n0, n1, n2, n3 = WNAVY
    img = new(16, 16, n1)
    hline(img, 0, 15, 0, n2)
    vline(img, 0, 0, 15, n2)
    hline(img, 0, 15, 15, n0)
    vline(img, 15, 0, 15, n0)
    if variant == 0:
        for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
            dot(img, x, y, n3)
            dot(img, x, y + 1, n0)
    else:
        hline(img, 0, 15, 7, n0)
        hline(img, 0, 15, 8, WCYAN[0])
        vline(img, 7, 3, 7, WCYAN[0])
        rect(img, 6, 2, 8, 3, WCYAN[1])
        rect(img, 11, 7, 12, 9, WMAG[1])
    return img


# ======================================================================================
# Writing the sheets.

BASE_NOTES = {
    "sol-day": "Miami by day: coral-stone ground under a pale sidewalk with a teal tile band (front: dark plum outline, "
               "saturated). back / back-alt (104-107,120-123) are peach stucco, window (108,109,124,125) a porthole in it, "
               "back-shadow the shade under eaves. platform (72-77) = one-way white deco ledge (the plank deck is the "
               "'boardwalk' stamp). spikes = sea urchins (hazard). tuft = beach grass, flower = hibiscus, rock = beach rocks, "
               "torch = globe bollard, stalactite = pennants, vine = bougainvillea. wall-* stamps and signs go on Back wall. "
               "Suggested dimLevel 0 (the pastels are already pale).",
    "sol-jungle": "Jurassic park: stony soil under thick grass with a ragged fringe. back / back-alt are a shaded leaf wall, "
                  "window a stone mask in the leaves, back-shadow darker leaves. platform = one-way lashed-log deck. spikes = "
                  "bone thorns (hazard). tuft = fern blades, flower = bird of paradise, rock = mossy boulder, torch = tiki "
                  "torch, stalactite = roots, vine = lianas. Suggested dimLevel 0-1.",
    "sol-interior": "Bright interiors: violet glazed tiles under cream marble with a brass nosing. back / back-alt are pale "
                    "lilac panels, window a porthole of sea, back-shadow the shade under a ceiling; leave Back wall cells "
                    "empty to show the sol-aqua or sol-deco picture. platform = one-way marble shelf. spikes = steel (hazard). "
                    "tuft = potted sprig, flower = brass stanchion, rock = steel vent box, torch = wall lamp, stalactite = "
                    "hanging lamp, vine = chain. Suggested dimLevel 0.",
}

# How the park's two gates are put together from their stamps: (stamp, x, y), in tiles,
# from the assembly's top-left, painted in this order.
ASSEMBLIES = {
    "park-entrance": {
        "tileset": "sol-jungle", "w": 16, "h": 14,
        "parts": [*[(p, x, y) for x in (0, 12) for p, y in (("gate-cap", 0), ("gate-shaft", 5), ("gate-shaft", 6),
                                                              ("gate-shaft-torch", 7), ("gate-shaft", 11), ("gate-base", 12))],
                  ("sign-jurassic-zoo", 2, 3)],
        "notes": "bottom row on the floor (floor row f = y0 + 14). The opening, columns 4-11 rows 6-13, takes the two 32x64 "
                 "park-gate leaves: side -1 at pixel x=(x0+6)*8, side 1 at x=(x0+10)*8 (frame centres), both feet y=f*8. All "
                 "scenery: nothing in it collides.",
    },
    "park-exit": {
        "tileset": "sol-jungle", "w": 10, "h": 11,
        "parts": [*[(p, x, y) for x in (0, 6) for p, y in (("gate-cap", 0), ("gate-shaft", 5), ("gate-shaft", 6), ("gate-shaft", 7),
                                                              ("gate-shaft", 8), ("gate-base", 9))],
                  ("palisade", 4, 0), ("palisade", 4, 2), ("sign-exit-gate", 2, 4)],
        "notes": "bottom row on the floor (floor row f = y0 + 11). The 16x32 power-gate stands in columns 4-5, rows 7-10: entity "
                 "x = (x0+5)*8, y = f*8. The EXIT board (columns 2-7, rows 4-6) and the stockade above the gate (columns 4-5, "
                 "rows 0-3) are solid; the room must carry the stockade or terrain on up to the ceiling so the gate cannot be "
                 "flown over.",
    },
}


def tileset_doc(sh):
    return {"version": 1, "name": sh.name, "image": f"generated/tilesets/{sh.id}.png",
            "collision": {str(k): v for k, v in sorted(sh.coll.items()) if v != "empty"}}


def check_layout(sh):
    expected = {*range(0, 72), *range(80, 88), 145, 146, 150, 151, 152, 153}
    got = {k for k, v in sh.coll.items() if k < 160 and v == "solid"}
    assert got == expected, (sh.id, sorted(got ^ expected))
    assert {k for k, v in sh.coll.items() if k < 160 and v == "oneway"} == set(range(72, 78))
    # Solid tiles must not be see-through except at the rounded corners and ragged undersides.
    for t in sorted(got):
        cell = sh.img.crop((t % COLS * T, t // COLS * T, t % COLS * T + T, t // COLS * T + T))
        holes = sum(1 for p in cell.get_flattened_data() if not p[3])
        assert holes <= 14, (sh.id, t, holes)


def stamp_image(sh, s):
    c, r = s["tile"] % COLS, s["tile"] // COLS
    return sh.img.crop((c * T, r * T, (c + s["w"]) * T, (r + s["h"]) * T))


def analyse(sh):
    pals, tile_pals = pack(sh.img)
    if len(tile_pals) > 1024:
        print("OVER", sh.id, len(tile_pals))
    first, dup, used = {}, {}, 0
    for t in range(len(tile_pals)):
        cell = sh.img.crop((t % COLS * T, t // COLS * T, t % COLS * T + T, t // COLS * T + T))
        if t in sh.swatches or not any(p[3] for p in cell.get_flattened_data()):
            continue
        used += 1
        key = (cell.tobytes(), sh.coll.get(t, "empty"))
        if key in first:
            dup[str(t)] = first[key]
        else:
            first[key] = t
    return pals, tile_pals, first, dup, used


def main():
    force = "--force" in sys.argv
    docs_dir = Path(sys.argv[sys.argv.index("--docs") + 1]) if "--docs" in sys.argv else None
    contact = Path(sys.argv[sys.argv.index("--contact") + 1]) if "--contact" in sys.argv else None
    sheets = [day_sheet(), jungle_sheet(), int_sheet()]
    manifest = {
        "about": "Sol City 2.0 (level 3): decor stamps appended under tiles 0-159 of each tileset. A stamp's tile at "
                 "(row r, col c) is tile + r*16 + c (16 columns). Room cells store tile+1. 'blank' lists stamp cells that are "
                 "fully transparent: leave them as they are in rooms. 'layer' is where a stamp is meant to go: 'Back wall' for "
                 "surfaces and structures, 'Ground' for terrain-like pieces and for objects that stand in front of those surfaces "
                 "(painting a see-through stamp over a wall on the same layer would cut a hole in it). An object with empty "
                 "collision must not replace terrain or platform cells on Ground: paint it on Back wall there instead. "
                 "'collision' lists the tiles that are not empty (a cell's class comes from the frontmost tile that has one). "
                 "'repeat' stamps tile seamlessly in that direction. 'duplicates' maps a tile to an identical earlier "
                 "tile with the same collision: a room builder should write the earlier one, to spend fewer of the 1024 "
                 "background tiles. 'assemblies' are set pieces built from several stamps. Row 10 of each sheet holds palette "
                 "swatches ('reserved'): never paint them. Made by tools/sol-city/draw-tiles.py.",
        "block_layout": {
            "note": "Tiles 0-159 keep the tilegen layout (8x5 blocks of 16 px). Block (col c, row r): TL=(2r)*16+2c, "
                    "TR=TL+1, BL=TL+16, BR=TL+17.",
            "rows": BLOCK_LAYOUT,
            "collision": "solid 0-71, 80-87, 145, 146, 150-153; oneway 72-77; hazard 78, 79, 94, 95; slope-up 129, 144; "
                         "slope-down 130, 147; slope-up-low 134, 148; slope-up-high 135, 149; slope-down-high 136, 154; "
                         "slope-down-low 137, 155",
        },
        "backgrounds": {name: {"image": f"generated/backgrounds/{name}.png", "parallax": {"x": px, "y": 0}}
                        for name, px in (("sol-sky", 0), ("sol-skyline", 20), ("zoo-sky", 0), ("zoo-jungle-far", 25),
                                         ("sol-deco", 30), ("sol-aqua", 30))},
        "assemblies": {k: {**v, "parts": [{"stamp": p, "x": x, "y": y} for p, x, y in v["parts"]]} for k, v in ASSEMBLIES.items()},
        "tilesets": {},
    }
    GEN_TS.mkdir(parents=True, exist_ok=True)
    for sh in sheets:
        sh.lay_out()
        check_layout(sh)
        pals, tile_pals, first, dup, used = analyse(sh)
        assert len(pals) <= len(sh.palettes), (sh.id, len(pals), [len(p) for p in pals])
        entry = {"image": f"generated/tilesets/{sh.id}.png", "columns": COLS, "tiles": len(tile_pals), "palettes": len(pals),
                 "nonblank_tiles": used, "distinct_tiles": len(first), "reserved": sh.swatches, "base": BASE_NOTES[sh.id],
                 "stamps": sh.stamps, "duplicates": dup}
        manifest["tilesets"][sh.id] = entry
        print(f"{sh.id}: {sh.img.width}x{sh.img.height}, {len(tile_pals)} tiles ({used} non-blank, {len(first)} distinct), "
              f"{len(pals)} palettes {[len(p) for p in pals]}, {len(sh.stamps)} stamps")
        if contact:
            contact.mkdir(parents=True, exist_ok=True)
            bg = {"sol-day": (120, 196, 248, 255), "sol-jungle": (150, 210, 220, 255), "sol-interior": (150, 220, 232, 255)}[sh.id]
            base = sh.img.crop((0, 0, 128, 80))
            contact_sheet([(sh.id + " blocks", base)], scale=6, bg=bg, width=800).save(contact / f"{sh.id}-blocks.png")
            contact_sheet([(f"{s['name']} {s['w']}x{s['h']}", stamp_image(sh, s)) for s in sh.stamps], scale=3, bg=bg,
                          width=1200).save(contact / f"{sh.id}-stamps.png")
            sh.img.save(contact / f"{sh.id}.png")
            continue
        path = GEN_TS / f"{sh.id}.png"
        if path.exists() and not force:
            print(f"  {path.relative_to(PROJECT)}: already there, left as it is")
        else:
            sh.img.save(path)
        if docs_dir:
            docs_dir.mkdir(parents=True, exist_ok=True)
            (docs_dir / f"{sh.id}.json").write_text(json.dumps(tileset_doc(sh), indent=2) + "\n")
    if contact:
        (contact / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
        return
    path = GEN_TS / "sol-city-manifest.json"
    if path.exists() and not force:
        print(f"  {path.relative_to(PROJECT)}: already there, left as it is")
        return
    path.write_text(json.dumps(manifest, indent=1) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
