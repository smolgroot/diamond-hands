#!/usr/bin/env python3
"""The daytime tilesets of Satoshi Canyon's redesign (level 5): a funky bright western
town and canyon (satoshi-day) and the lantern-lit mine and vault under it (satoshi-deep).
First-pass art by script, as the author asked; the author may repaint any file.

Writes (Pillow only, deterministic):
  project/generated/tilesets/satoshi-day.png
  project/generated/tilesets/satoshi-deep.png
  project/generated/tilesets/satoshi-day-manifest.json   every decor stamp of both
  (with --docs DIR) DIR/<id>.json   the tileset documents (image + collision), to hand
                                    to the studio's write_document

Tiles 0-159 keep the tilegen block layout (8x5 blocks of 16 px, see the manifest), so the
collision of the first satoshi tilesets and a block autotiler stay valid. Decor stamps are
appended below, packed 16 tiles wide.

    python3 tools/satoshi-canyon/draw-day-tiles.py [--force] [--docs DIR]
    python3 tools/satoshi-canyon/draw-day-tiles.py --contact DIR   # preview, writes nothing else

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

from daykit import (BIG, CLEAR, COLS, FONT3, FONT5, T, WEST, C, Sheet, banded_text, bayer, blit,  # noqa: E402
                    canvas, contact_sheet, disc, dot, get, hline, line, new, outline, oval, pack,
                    poly, rect, text, text_width, vline)

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
GEN_TS = PROJECT / "generated" / "tilesets"
STUDIO_TS = PROJECT / "studio" / "tilesets"

# --------------------------------------------------------------------------------------
# Colours: the surface.

OUT = C("#381038")          # coloured outline, a deep plum
ROCK = [C("#902c3c"), C("#bc4430"), C("#dc6434"), C("#f4883c")]   # darkest .. light
CAP = [C("#e89038"), C("#ffbc48"), C("#ffe88c")]                  # lo, mid, hi
GRN = [C("#105840"), C("#209c4c"), C("#80dc48")]
BLOOM = C("#ff5ca0")
WHITE = C("#fff8f0")
BONE = [C("#c89c8c"), C("#f4dcc0")]
WOOD = [C("#5c2434"), C("#904430"), C("#c46c38"), C("#eca458")]
CREAM = C("#ffe8b8")
RED = [C("#a01c3c"), C("#e83c40")]
TEAL = [C("#0c6c78"), C("#18ac a4".replace(" ", "")), C("#78e4cc")]
GOLD = [C("#c87410"), C("#ffc020"), C("#fff078")]
SKYB = [C("#4890e8"), C("#94d8ff")]
STL = [C("#50486c"), C("#8c84a8"), C("#d4d0ec")]
WATER = [C("#1c50b0"), C("#2c80dc"), C("#80bcf4"), C("#c8ecff")]  # the lighter two are the window glass

PAL = {
    "rock": [OUT, *ROCK, *CAP, *GRN, BLOOM, WHITE, *BONE],
    "wood": [OUT, *WOOD, CREAM, WHITE, *RED, TEAL[0], TEAL[1], *GOLD[:2], STL[0], STL[1]],
    "sign": [OUT, WOOD[0], WOOD[1], WOOD[2], CREAM, WHITE, *RED, *TEAL, *GOLD, WOOD[3]],
    "metal": [OUT, *STL, WHITE, SKYB[0], SKYB[1], WOOD[0], WOOD[1], WOOD[2], WOOD[3], RED[1], RED[0], GOLD[1], CREAM],
    "water": [OUT, *WATER, WHITE],
}

# The painted plank walls of the town (back layer): pale and quiet so the front reads.
WALLS = {
    "cream": [C("#bc8c80"), C("#d4a888"), C("#e4bc94"), C("#f0cca4")],   # seam, shade, face, light
    "teal": [C("#4c8c94"), C("#4c8c94"), C("#74b8b0"), C("#90ccc0")],
    "red": [C("#984c60"), C("#984c60"), C("#c07070"), C("#d48880")],
}
WINDOW_COL = [C("#5c8cd8"), C("#80bcf4"), C("#c8ecff"), C("#fffcf0"), C("#b47c78"), C("#9c5c68"), C("#e46870")]
PAL["wall"] = sorted({*WALLS["cream"], *WINDOW_COL})
PAL["paint"] = sorted({*WALLS["teal"], *WALLS["red"], *WINDOW_COL})

# --------------------------------------------------------------------------------------
# Colours: the mine and the vault.

DOUT = C("#200830")
DROCK = [C("#582450"), C("#843c58"), C("#ac5858"), C("#d47c5c")]
DCAP = [C("#c86434"), C("#f4a040"), C("#ffdc78")]
DBACK = [C("#18142c"), C("#241c40"), C("#302854"), C("#3c3468"), C("#4c447c")]
CYAN = [C("#1070b4"), C("#18c0e0"), C("#80f4f4")]
MAG = [C("#8c1c94"), C("#e838bc"), C("#ffa0e8")]
LAVA = [C("#901838"), C("#e83818"), C("#ff8c10"), C("#ffe448")]
POOL = [C("#102c6c"), C("#145c9c"), C("#1ca0bc"), C("#8cf4e0")]
DWOOD = [C("#481c30"), C("#7c3c30"), C("#b06438"), C("#dc9450")]

PAL.update({
    "drock": [DOUT, *DROCK, *DCAP, WHITE, DBACK[3], DBACK[4], CYAN[1], CYAN[2], MAG[1], MAG[2]],
    "dback": [*DBACK, CYAN[0], CYAN[1], MAG[0], MAG[1], DWOOD[0], DWOOD[1], DCAP[0], DCAP[1], DCAP[2]],
    "crystal": [DOUT, *CYAN, *MAG, WHITE, DROCK[0], DROCK[1], DROCK[2], STL[1], STL[2], GRN[2], GRN[1]],
    "dwood": [DOUT, *DWOOD, *GOLD, WHITE, CREAM, STL[0], STL[1], STL[2], RED[1], RED[0]],
    "dsign": [DOUT, *DWOOD, CREAM, WHITE, *GOLD, RED[0], RED[1], TEAL[0], TEAL[1], TEAL[2]],
    "lava": [DOUT, *LAVA, DROCK[0], WHITE],
    "pool": [DOUT, *POOL, WHITE],
    "vault": [DOUT, STL[0], STL[1], STL[2], *GOLD, WHITE, DWOOD[0], DWOOD[2], DBACK[2], DBACK[3], DBACK[4], C("#6c5c94")],
})


# --------------------------------------------------------------------------------------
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


def grid_art(rows, key):
    img = new(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), key[ch])
    return img


# Canyon rock: strata of sandstone. Rows 0, 7, 8 and 15 are plain, and columns 0, 7, 8
# and 15 carry the same bands in every variant, so halves join in any order.
ROCK_C = [
    "2222222222222222",
    "2222222222223222",
    "2233332222221222",
    "2222222222221222",
    "2222222222222222",
    "1111100111111111",
    "3322233332222333",
    "2222222222222222",
    "2222222222222222",
    "2222222222332222",
    "2212222222222222",
    "1111111101111111",
    "1111111111111111",
    "1110011111111001",
    "3333323333223333",
    "2222222222222222",
]
ROCK_ALT = [
    "2222222222222222",
    "2222222222222222",
    "2221112222222222",
    "2213333122222222",
    "2213322112222222",
    "1111110111111111",
    "3322233332222333",
    "2222222222222222",
    "2222222222222222",
    "2222222222222222",
    "2222222222222222",
    "1111111101111111",
    "1111111111111111",
    "1111111111100111",
    "3333323333223333",
    "2222222222222222",
]
# The sandy cap: o outline, H hi, M mid, L lo.
ROCK_TOP = [
    "oooooooooooooooo",
    "HHHHHHHHHHHHHHHH",
    "HHHMHHHHHHHMMHHH",
    "MMMMMMMMMMMMMMMM",
    "LLLLMLLLLLMLLLLL",
    "LL000LLLLL000LLL",
    "00111000L0111000",
    "1122211101222111",
]
ROCK_TOP_ALT = [
    "oooooooooooooooo",
    "HHHHHHgHHHHHHHHH",
    "HHggHgGHHHHHMMHH",
    "MMMgGGgMMMMLLMMM",
    "LLLLggLLLLMLLLLL",
    "LL000LLLLL000LLL",
    "00111000L0111000",
    "1122211101222111",
]

# Mine rock: rounded cobbles in two offset courses; columns 0, 7, 8 and 15 carry the
# same profile in every half.
CAVE_C = [
    "3320003333200033",
    "2221033222210332",
    "2222103222221022",
    "2222103222221022",
    "2222103222221022",
    "2221003222210032",
    "1110000111100001",
    "0000000000000000",
    "3300033330003333",
    "2210332222103322",
    "2210222222102222",
    "2210222222102222",
    "2210222222102222",
    "2100222221002222",
    "1000111110001111",
    "0000000000000000",
]
CAVE_ALT = [
    "3333333320033333",
    "2222222221032222",
    "2233222221032222",
    "2222222221032222",
    "2222222221032222",
    "2222222210032222",
    "1111111100001111",
    "0000000000000000",
    "3300033330003333",
    "2210332222103322",
    "2210222cC2102222",
    "2210222c12102222",
    "2210222222102222",
    "2100222221002222",
    "1000111110001111",
    "0000000000000000",
]
CAVE_ALT2 = [
    "3320003333200033",
    "2221033222210332",
    "22221032mM221022",
    "22221032m2221022",
    "2222103222221022",
    "2221003222210032",
    "1110000111100001",
    "0000000000000000",
    "3333320033333333",
    "2222210322222222",
    "2222103222222222",
    "222103222HH22222",
    "222103222M122222",
    "2210322222222222",
    "1100111111111111",
    "0000000000000000",
]
CAVE_TOP = [
    "oooooooooooooooo",
    "HHHHHHHHHHHHHHHH",
    "HHMHHHHHHHHMHHHH",
    "MMMMMLMMMMMMMLMM",
    "LLLLLLLLLLLLLLLL",
    "LL000LL0LL000LLL",
    "0001000000010000",
    "3333101333331013",
]
CAVE_TOP_ALT = [
    "oooooooooooooooo",
    "HHHHHHHHHWHHHHHH",
    "HHMHHHHHHHHMHHHH",
    "MMMMMLMMMMMMMLMM",
    "LLLLLLLLLLLLLLLL",
    "LL000LL0cL000LLL",
    "00010000CC010000",
    "333310133c331013",
]


class Theme:
    def __init__(self, tid):
        self.id = tid
        if tid == "satoshi-day":
            self.out, self.rock, self.cap = OUT, ROCK, CAP
            self.inner, self.alt, self.alt2 = ROCK_C, ROCK_ALT, ROCK_ALT
            self.top, self.top_alt = ROCK_TOP, ROCK_TOP_ALT
        else:
            self.out, self.rock, self.cap = DOUT, DROCK, DCAP
            self.inner, self.alt, self.alt2 = CAVE_C, CAVE_ALT, CAVE_ALT2
            self.top, self.top_alt = CAVE_TOP, CAVE_TOP_ALT
        self.key = {"0": self.rock[0], "1": self.rock[1], "2": self.rock[2], "3": self.rock[3],
                    "o": self.out, "L": self.cap[0], "M": self.cap[1], "H": self.cap[2],
                    "g": GRN[1], "G": GRN[2], "c": CYAN[1], "C": CYAN[2], "m": MAG[1], "W": WHITE}


def ground(th, name):
    """One 16x16 ground block: interior, then the cap and edges of its open sides."""
    sides = OPEN[name]
    interior = {"c-alt": th.alt, "c-alt2": th.alt2, "single": th.alt}.get(name, th.inner)
    img = grid_art(interior, th.key)
    r = th.rock
    if name == "c-alt2" and th.id == "satoshi-day":
        # A fossil Bitcoin pressed into the strata.
        disc(img, 8, 8, 6.6, r[0])
        disc(img, 8.5, 8.5, 6, r[3])
        disc(img, 8, 8, 5.4, r[1])
        bitcoin(img, 6, 4, CAP[1])
    if "t" in sides:
        cap = grid_art(th.top_alt if name == "t-alt" else th.top, th.key)
        img.paste(cap, (0, 0))
    if "b" in sides:
        for x in range(16):
            ragged = x in (3, 4, 11)
            dot(img, x, 12, r[1] if x % 5 else r[2])
            dot(img, x, 13, r[0] if x % 7 == 2 else r[1])
            dot(img, x, 14, th.out if ragged else r[0])
            dot(img, x, 15, CLEAR if ragged else th.out)
    if "l" in sides:
        for y in range(16):
            under_cap = "t" in sides and y < 6
            dot(img, 0, y, th.out)
            dot(img, 1, y, th.cap[2] if under_cap and y < 4 else r[3])
            if not under_cap and (y % 5) in (1, 2):
                dot(img, 2, y, r[3])
    if "r" in sides:
        for y in range(16):
            under_cap = "t" in sides and y < 6
            dot(img, 15, y, th.out)
            dot(img, 14, y, th.cap[0] if under_cap else r[0])
            if under_cap:
                if y in (1, 2):
                    dot(img, 13, y, th.cap[1])
            else:
                dot(img, 13, y, r[1])
                if y % 6 in (3, 4):
                    dot(img, 12, y, r[1])
    # Rounded corners.
    corners = [("t", "l", 0, 0, 1, 1), ("t", "r", 15, 0, -1, 1), ("b", "l", 0, 15, 1, -1), ("b", "r", 15, 15, -1, -1)]
    for v, h, x, y, sx, sy in corners:
        if v in sides and h in sides:
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                dot(img, x + sx * dx, y + sy * dy, CLEAR)
            for dx, dy in ((2, 0), (1, 1), (0, 2)):
                dot(img, x + sx * dx, y + sy * dy, th.out)
            if v == "t":
                dot(img, x + sx * 2, y + 1, th.cap[2])
    # Inner corners: the neighbouring cap or underside turns into this cell.
    H, M, L = th.cap[2], th.cap[1], th.cap[0]
    if name == "inner-tl":
        art_ = ["oHML0", "HHML0", "MML01", "LL01.", "001.."]
    elif name == "inner-tr":
        art_ = ["oHML0", "HHML0", "MML01", "LL01.", "001.."]
    elif name in ("inner-bl", "inner-br"):
        art_ = ["33...", "223..", "1123.", "00123", "o0123"]
    else:
        art_ = None
    if art_:
        for y, row in enumerate(art_):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                xx = x if name in ("inner-tl", "inner-bl") else 15 - x
                yy = y if name in ("inner-tl", "inner-tr") else 11 + y
                dot(img, xx, yy, th.key[ch])
    return img


def planks(th, name):
    """A one-way plank deck (its top tile row) with a strut under the ends."""
    img = new(16, 16)
    o = th.out
    w = WOOD if th.id == "satoshi-day" else DWOOD
    rect(img, 0, 0, 15, 5, w[2])
    hline(img, 0, 15, 0, o)
    hline(img, 0, 15, 1, w[3])
    hline(img, 0, 15, 4, w[1])
    hline(img, 0, 15, 5, o)
    for x0, x1, y in ((2, 5, 3), (9, 12, 2), (4, 6, 2)):
        hline(img, x0, x1, y, w[1])
    vline(img, 7, 1, 4, w[0])
    vline(img, 15, 1, 4, w[0])
    for x in (1, 9, 5, 13):
        dot(img, x, 2, w[0])
    if name == "platform-l":
        rect(img, 0, 1, 2, 4, w[3])
        vline(img, 0, 1, 4, o)
        vline(img, 3, 1, 4, w[0])
        dot(img, 1, 2, w[1])
        dot(img, 2, 3, w[1])
        dot(img, 0, 0, CLEAR)
        dot(img, 0, 5, CLEAR)
        dot(img, 1, 1, o)
    if name == "platform-r":
        rect(img, 13, 1, 15, 4, w[2])
        vline(img, 15, 1, 4, o)
        vline(img, 12, 1, 4, w[0])
        dot(img, 13, 2, w[3])
        dot(img, 14, 3, w[3])
        dot(img, 15, 0, CLEAR)
        dot(img, 15, 5, CLEAR)
        dot(img, 14, 1, o)
    # Under the ends: an iron-nailed diagonal brace.
    if name in ("platform-l", "platform-r"):
        strut = new(16, 16)
        for i in range(8):
            x, y = 10 - i, 6 + i
            rect(strut, x - 1, y, x + 1, y, w[1])
            dot(strut, x - 1, y, w[2])
        rect(strut, 2, 6, 4, 13, w[1])
        vline(strut, 2, 6, 13, w[2])
        outline(strut, o)
        for x in range(16):
            for y in range(6):
                strut.putpixel((x, y), CLEAR)
        if name == "platform-r":
            strut = strut.transpose(Image.FLIP_LEFT_RIGHT)
        blit(img, strut, 0, 0)
    return img


def spikes(th):
    img = new(16, 16)
    for half in (0, 8):
        for k, x0 in enumerate((0, 4, 8, 12)):
            if th.id == "satoshi-day":
                body, lit, tip = ROCK[0], ROCK[2], BONE[1]
            else:
                body, lit, tip = (CYAN[0], CYAN[1], WHITE) if k % 2 == 0 else (MAG[0], MAG[1], WHITE)
            top = 1 if (k + half // 8) % 2 == 0 else 2
            rows = [(1, 0), (1, 0), (1, 1), (1, 1), (2, 1), (2, 1), (2, 2)]
            for i, y in enumerate(range(half + top, half + 8)):
                l_, r_ = rows[min(i, len(rows) - 1)]
                for x in range(x0 + 2 - l_, x0 + 2 + r_):
                    c = lit if x < x0 + 2 else body
                    if i < 2:
                        c = tip
                    dot(img, x, y, c)
            dot(img, x0 + 1, half + top - 1, th.out)
    outline(img, th.out)
    return img


def deco(th, name):
    img = new(16, 16)
    day = th.id == "satoshi-day"
    o = th.out
    if name == "tuft":
        if day:
            for x0, x1, y1 in ((2, 0, 9), (3, 3, 6), (4, 7, 8), (9, 8, 10), (10, 11, 7), (11, 14, 9), (6, 6, 11)):
                line(img, x0 + (x0 > 6) * 0, 15, x1, y1, CAP[1] if (x1 + y1) % 2 else GRN[2])
                dot(img, x1, y1, CAP[2])
            hline(img, 2, 5, 15, GRN[1])
            hline(img, 8, 12, 15, GRN[1])
            outline(img, o)
        else:
            for x, h, col in ((2, 6, CYAN), (5, 10, MAG), (9, 8, CYAN), (12, 5, MAG)):
                for i in range(h):
                    y = 15 - i
                    wdt = 1 if i > h - 3 else 2
                    rect(img, x, y, x + wdt - 1, y, col[1])
                    dot(img, x, y, col[2])
                dot(img, x, 15 - h + 1, WHITE)
            outline(img, o)
    elif name == "flower":
        if day:
            vline(img, 7, 8, 15, GRN[1])
            vline(img, 8, 9, 15, GRN[0])
            for dx, dy in ((-1, 12), (-2, 11), (-3, 11), (2, 13), (3, 12), (4, 12)):
                dot(img, 7 + dx, dy, GRN[2])
            for cx, cy in ((7.5, 3.5), (4.5, 6), (10.5, 6), (7.5, 8.5)):
                disc(img, cx, cy, 2.4, BLOOM)
            disc(img, 7.5, 6, 2.2, CAP[1])
            dot(img, 7, 5, WHITE)
            dot(img, 7, 2, WHITE)
            dot(img, 4, 5, WHITE)
            outline(img, o)
        else:
            for x, y, r, col in ((5, 7, 4.5, MAG), (11, 10, 3.2, CYAN)):
                rect(img, x - 1, y, x, 15, WHITE)
                oval(img, x, y, r, r * 0.75, col[1])
                for px_, py_ in ((x - 2, y - 2), (x - 1, y - 2), (x - 2, y - 1), (x + 1, y)):
                    dot(img, px_, py_, col[2])
                hline(img, int(x - r + 1), int(x + r - 2), y + 1, col[0])
                for xx in range(16):
                    for yy in range(y + 2, y + 5):
                        if abs(xx - x + 0.5) > 1.2 and get(img, xx, yy) in (col[0], col[1], col[2]):
                            dot(img, xx, yy, CLEAR)
            outline(img, o)
    elif name == "rock":
        r = th.rock
        poly(img, [(1, 15), (1, 12), (3, 9), (7, 8), (11, 9), (14, 12), (14, 15)], r[2])
        poly(img, [(3, 10), (7, 9), (9, 10), (6, 11), (3, 12)], r[3])
        poly(img, [(9, 12), (13, 12), (14, 15), (8, 15)], r[1])
        dot(img, 5, 10, th.cap[2])
        dot(img, 4, 10, th.cap[2])
        dot(img, 10, 13, r[0])
        outline(img, o)
    elif name == "torch":
        if day:
            # A lantern on a post.
            rect(img, 7, 8, 8, 15, WOOD[1])
            vline(img, 7, 8, 15, WOOD[2])
            rect(img, 5, 14, 10, 15, WOOD[1])
            rect(img, 5, 2, 10, 7, GOLD[1])
            rect(img, 6, 3, 7, 6, GOLD[2])
            vline(img, 8, 2, 7, WOOD[0])
            hline(img, 4, 11, 1, RED[1])
            hline(img, 5, 10, 0, RED[1])
            hline(img, 5, 10, 8, RED[0])
            outline(img, o)
        else:
            rect(img, 7, 8, 8, 14, DWOOD[2])
            vline(img, 8, 9, 14, DWOOD[1])
            rect(img, 5, 9, 10, 10, STL[0])
            poly(img, [(5, 7), (5, 4), (7, 0), (8, 3), (10, 2), (10, 6), (9, 7)], DCAP[0])
            poly(img, [(6, 7), (6, 5), (7, 3), (9, 5), (8, 7)], DCAP[1])
            rect(img, 7, 5, 8, 7, DCAP[2])
            outline(img, o)
    elif name == "stalactite":
        r = th.rock
        for x0, x1, h in ((0, 5, 9), (5, 11, 15), (11, 15, 7)):
            mid = (x0 + x1) // 2
            poly(img, [(x0, 0), (x1, 0), (mid + 1, h - 1), (mid, h - 1)], r[2])
            poly(img, [(mid + 1, 0), (x1, 0), (mid + 1, h - 1)], r[1])
            line(img, x0 + 1, 1, mid, h - 3, r[3])
        hline(img, 0, 15, 0, r[0])
        outline(img, o)
    elif name == "vine":
        if day:
            for x0, h, phase in ((3, 15, 0), (11, 11, 2)):
                for y in range(h):
                    x = x0 + [0, 0, 1, 1, 1, 0, 0, -1, -1, -1][(y + phase) % 10]
                    dot(img, x, y, GRN[1])
                    if y % 4 == 1:
                        dot(img, x + 1, y, GRN[2])
                        dot(img, x + 2, y, GRN[2])
                        dot(img, x + 1, y + 1, GRN[1])
                    if y % 4 == 3:
                        dot(img, x - 1, y, GRN[2])
                        dot(img, x - 2, y, GRN[1])
                dot(img, x0, h - 1, BLOOM)
        else:
            for x0, h, phase in ((3, 14, 0), (9, 9, 3), (12, 12, 5)):
                for y in range(h):
                    x = x0 + [0, 0, 1, 1, 0, 0, -1, -1][(y + phase) % 8]
                    dot(img, x, y, DWOOD[2] if y % 3 else DWOOD[3])
                    dot(img, x + 1, y, DWOOD[1])
                    if y == h // 2:
                        dot(img, x - 1, y + 1, DWOOD[2])
                        dot(img, x - 2, y + 2, DWOOD[2])
    return img


def planked_wall(colour, variant=0):
    """A painted wall of vertical boards, seams every 4 px; it repeats every 16."""
    seam, shade, face, light = WALLS[colour]
    img = new(16, 16, face)
    for x in range(16):
        if x % 4 == 3:
            vline(img, x, 0, 15, seam)
        elif x % 4 == 0:
            vline(img, x, 0, 15, light)
    # Board ends and nails, staggered.
    hline(img, 4, 6, 5, seam)
    hline(img, 4, 6, 6, light)
    hline(img, 12, 14, 13, seam)
    hline(img, 12, 14, 14, light)
    for x, y in ((1, 2), (9, 10), (5, 8), (13, 0)):
        dot(img, x, y, seam)
    if variant == 1:
        # A knot, a split and a darker repainted board.
        for y in range(16):
            for x in (8, 9, 10):
                if img.getpixel((x, y)) == face:
                    img.putpixel((x, y), shade)
        for x, y in ((1, 9), (2, 9), (1, 10), (2, 11)):
            dot(img, x, y, shade)
        dot(img, 2, 10, seam)
        vline(img, 13, 3, 7, shade)
    return img


def window_block(colour):
    """A sash window set into the wall: sky in its panes, a rosy curtain, a sill."""
    img = planked_wall(colour)
    blue, mid, pale, frame, frame_s, deep, curtain = WINDOW_COL
    rect(img, 2, 0, 13, 13, deep)
    rect(img, 3, 1, 12, 12, frame)
    rect(img, 4, 2, 11, 11, mid)
    rect(img, 4, 7, 11, 11, blue)
    for x, y in ((5, 5), (6, 4), (7, 3), (8, 2), (9, 6), (10, 5)):
        dot(img, x, y, pale)
    vline(img, 7, 2, 11, frame)
    vline(img, 8, 2, 11, frame_s)
    hline(img, 4, 11, 6, frame)
    # The curtain, tied back.
    for x, y in ((4, 2), (5, 2), (6, 2), (4, 3), (5, 3), (4, 4), (11, 2), (10, 2), (9, 2), (11, 3), (10, 3), (11, 4)):
        dot(img, x, y, curtain)
    rect(img, 1, 13, 14, 14, frame)
    hline(img, 1, 14, 15, deep)
    return img


def plank_shadow():
    """Under the eaves: the top of the wall in shade, stepping out through a dither."""
    img = planked_wall("cream")
    seam, shade, face, light = WALLS["cream"]
    deep, deeper = WINDOW_COL[5], WINDOW_COL[4]
    once = {light: face, face: shade, shade: seam, seam: deeper}
    twice = {light: seam, face: deeper, shade: deeper, seam: deep}
    for y in range(16):
        for x in range(16):
            c = img.getpixel((x, y))
            if y < 4 or (y == 4 and bayer(x, y) < 8):
                img.putpixel((x, y), twice[c])
            elif y < 10 or (y < 12 and bayer(x, y) < (12 - y) * 6):
                img.putpixel((x, y), once[c])
    hline(img, 0, 15, 0, deep)
    return img


def cave_back(variant=0, shadow=False):
    """The mine's back wall: big soft stones in cool dim violet (a torus of cells, so it
    repeats every 16 px)."""
    seeds = [(2, 2), (10, 1), (6, 8), (14, 7), (1, 12), (10, 13)]
    shade = [2, 1, 2, 1, 1, 2]
    img = new(16, 16)

    def cell(x, y):
        best = []
        for i, (sx, sy) in enumerate(seeds):
            dx = min((x - sx) % 16, (sx - x) % 16)
            dy = min((y - sy) % 16, (sy - y) % 16)
            best.append((dx * dx * 0.8 + dy * dy * 1.2, i))
        return min(best)[1]

    for y in range(16):
        for x in range(16):
            i = cell(x, y)
            k = shade[i]
            if cell(x, y + 1) != i or cell(x + 1, y) != i:
                k = 0 if cell(x, y + 1) != i else max(0, k - 1)
            elif cell(x, y - 1) != i:
                k = k + 1
            if shadow:
                k = max(0, k - 1)
            img.putpixel((x, y), DBACK[k])
    if variant == 1:
        for x, y, col in ((4, 4, CYAN[0]), (4, 3, CYAN[1]), (5, 4, CYAN[0]), (11, 11, MAG[0]), (11, 10, MAG[1]), (12, 11, MAG[0])):
            dot(img, x, y, col)
    return img


def cave_window():
    """A timbered niche with a little lantern burning in it."""
    img = cave_back()
    rect(img, 2, 2, 13, 13, DBACK[0])
    rect(img, 5, 5, 10, 12, DWOOD[0])
    for x, y in ((6, 5), (9, 5), (4, 8), (11, 8), (6, 11), (9, 11), (7, 3), (8, 3), (3, 7), (12, 7)):
        dot(img, x, y, DWOOD[1])
    rect(img, 6, 7, 9, 10, DCAP[0])
    rect(img, 7, 7, 8, 9, DCAP[1])
    dot(img, 7, 8, DCAP[2])
    hline(img, 6, 9, 6, DWOOD[1])
    hline(img, 6, 9, 11, DWOOD[1])
    vline(img, 7, 3, 5, DWOOD[1])
    # The posts and lintel.
    for x in (1, 13):
        rect(img, x, 1, x + 1, 15, DWOOD[1])
        vline(img, x + 1, 1, 15, DWOOD[0])
    rect(img, 0, 0, 15, 2, DWOOD[1])
    hline(img, 0, 15, 2, DWOOD[0])
    return img


def slope(th, kind):
    """A slope block: sandy cap along the face, rock below. Heights over the block's
    bottom edge from `a` at the left to `b` at the right."""
    a, b = {"slope-up": (0, 16), "slope-down": (16, 0), "gentle-up-1": (0, 8), "gentle-up-2": (8, 16),
            "gentle-down-1": (16, 8), "gentle-down-2": (8, 0)}[kind]
    body = grid_art(th.inner, th.key)
    img = new(16, 16)
    for x in range(16):
        h = a + (b - a) * (x + 0.5) / 16
        top = int(math.floor(16 - h + 0.001))
        top = max(0, min(15, top))
        for y in range(top, 16):
            d = y - top
            if d == 0:
                c = th.out
            elif d <= 2:
                c = th.cap[2]
            elif d == 3:
                c = th.cap[1]
            elif d == 4 or (d == 5 and x % 5 < 2):
                c = th.cap[0]
            elif d <= 6:
                c = th.rock[0]
            else:
                c = body.getpixel((x, y))
            img.putpixel((x, y), c)
    return img


def terrain(tid):
    th = Theme(tid)
    img = new(8 * 16, 5 * 16)
    for r, row in enumerate(BLOCK_LAYOUT):
        for c, name in enumerate(row):
            if name in OPEN:
                block = ground(th, name)
            elif name.startswith("platform"):
                block = planks(th, name)
            elif name == "spikes":
                block = spikes(th)
            elif name.startswith("slope") or name.startswith("gentle"):
                block = slope(th, name)
            elif tid == "satoshi-day" and name in ("back", "back-alt"):
                block = planked_wall("cream", name == "back-alt")
            elif tid == "satoshi-day" and name == "window":
                block = window_block("cream")
            elif tid == "satoshi-day" and name == "back-shadow":
                block = plank_shadow()
            elif name in ("back", "back-alt", "back-shadow"):
                block = cave_back(name == "back-alt", name == "back-shadow")
            elif name == "window":
                block = cave_window()
            else:
                block = deco(th, name)
            img.paste(block, (c * 16, r * 16))
    return img


# --------------------------------------------------------------------------------------
# Stamp parts shared by both sheets.

def beam(img, x0, y0, x1, y1, w, hi=True):
    """A squared timber: face, a lit top/left edge and a shaded bottom/right one."""
    rect(img, x0, y0, x1, y1, w[2])
    if x1 - x0 >= y1 - y0:
        if hi:
            hline(img, x0, x1, y0, w[3])
        hline(img, x0, x1, y1, w[1])
    else:
        if hi:
            vline(img, x0, y0, y1, w[3])
        vline(img, x1, y0, y1, w[1])


def star(img, cx, cy, c, hi=None):
    pts = ["...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", ".#...#."]
    for y, row in enumerate(pts):
        for x, ch in enumerate(row):
            if ch == "#":
                dot(img, cx - 3 + x, cy - 3 + y, c)
    if hi:
        dot(img, cx, cy - 1, hi)
        dot(img, cx - 1, cy, hi)


def bitcoin(img, x, y, c):
    """A 7x9 Bitcoin sign."""
    rows = ["..#.#..", "#####..", ".##.##.", ".##.##.", ".####..", ".##.##.", ".##.##.", "#####..", "..#.#.."]
    for yy, row in enumerate(rows):
        for xx, ch in enumerate(row):
            if ch == "#":
                dot(img, x + xx, y + yy, c)


def arrow(img, x, y, direction, c, shadow=None):
    """A chunky arrow in a 9x7 (sideways) or 7x7 (up/down) box."""
    if direction in ("left", "right"):
        rows = ["...#.....", "..##.....", ".########", "#########", ".########", "..##.....", "...#....."]
        if direction == "right":
            rows = [r[::-1] for r in rows]
    else:
        rows = ["...#...", "..###..", ".#####.", "#######", "..###..", "..###..", "..###.."]
        if direction == "down":
            rows = rows[::-1]
    for pass_c, d in ([(shadow, 1)] if shadow else []) + [(c, 0)]:
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    dot(img, x + xx + d, y + yy + d, pass_c)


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


def rail_stamp(w, o):
    img = canvas(4, 1)
    for x0 in range(0, 32, 8):
        rect(img, x0 + 1, 6, x0 + 5, 7, w[1])
        hline(img, x0 + 1, x0 + 5, 6, w[2])
        dot(img, x0 + 5, 7, w[0])
    hline(img, 0, 31, 3, o)
    hline(img, 0, 31, 4, STL[2])
    hline(img, 0, 31, 5, STL[0])
    for x in range(1, 32, 8):
        dot(img, x + 1, 5, o)
    return img


def trestle_stamp(w, o):
    img = canvas(4, 4)
    for bay in (0, 16):
        # Braces first, behind the posts.
        for a, b in (((3, 4), (16, 29)), ((16, 4), (3, 29))):
            line(img, bay + a[0], a[1], bay + b[0], b[1], w[1], 1)
            line(img, bay + a[0], a[1] + 1, bay + b[0], b[1] + 1, w[0], 1)
    for bay in (0, 16):
        rect(img, bay, 0, bay + 3, 31, w[1])
        vline(img, bay, 0, 31, w[2])
        vline(img, bay + 3, 0, 31, w[0])
        for y in (9, 22):
            dot(img, bay + 1, y, w[0])
    rect(img, 0, 0, 31, 3, w[1])
    hline(img, 0, 31, 0, w[2])
    hline(img, 0, 31, 3, w[0])
    for x in (1, 17):
        dot(img, x, 1, o)
        dot(img, x + 1, 2, o)
    return img


def cable_stamp(o, c):
    img = canvas(4, 1)
    hline(img, 0, 31, 3, o)
    hline(img, 0, 31, 4, c)
    for x in range(3, 32, 8):
        dot(img, x, 4, o)
    return img


def slant_cable_stamp(o, c, run, up):
    """A `run`-tile piece of a sloping tram cable, climbing (or falling) one tile over
    its length: the next piece goes one row up (or down) and carries straight on."""
    img = canvas(run, 1)
    w = run * 8
    for x in range(w):
        k = x * 8 // w
        y = 7 - k if up else k
        dot(img, x, y, o)
        dot(img, x, min(7, y + 1), c)
    return img


# --------------------------------------------------------------------------------------
# Surface stamps.

def cable_post():
    img = canvas(2, 6)
    beam(img, 6, 6, 9, 47, WOOD)
    rect(img, 6, 20, 9, 21, STL[0])
    rect(img, 4, 44, 11, 47, STL[1])
    hline(img, 4, 11, 44, STL[2])
    beam(img, 1, 6, 14, 8, WOOD)
    line(img, 2, 12, 6, 17, WOOD[1], 2)
    line(img, 13, 12, 9, 17, WOOD[1], 2)
    # The pulley wheel the cable runs over (the cable is at y 3-4).
    disc(img, 8, 4, 3.4, STL[1])
    disc(img, 8, 4, 1.6, GOLD[1])
    dot(img, 6, 2, STL[2])
    outline(img, OUT)
    hline(img, 0, 3, 3, OUT)
    hline(img, 12, 15, 3, OUT)
    hline(img, 0, 3, 4, STL[1])
    hline(img, 12, 15, 4, STL[1])
    return img


def saloon_sign():
    img = canvas(12, 3)
    board(img, 1, 2, 94, 22, RED[1], RED[1], RED[0], OUT)
    # A gold inner frame and finials.
    for x0, x1, y in ((3, 92, 4), (3, 92, 20)):
        hline(img, x0, x1, y, GOLD[1])
    vline(img, 3, 4, 20, GOLD[1])
    vline(img, 92, 4, 20, GOLD[1])
    hline(img, 3, 92, 21, RED[0])
    for cx in (12, 48, 83):
        rect(img, cx - 3, 1, cx + 3, 2, GOLD[1])
        rect(img, cx - 1, 0, cx + 1, 0, GOLD[2])
        hline(img, cx - 3, cx + 3, 2, GOLD[0])
    banded_text(img, 13, 6, "SALOON", [WHITE, WHITE, CREAM, CREAM, CREAM, GOLD[2], GOLD[2], GOLD[2], GOLD[1], GOLD[1], GOLD[1], GOLD[0], GOLD[0]],
                BIG, outline_c=OUT, gap=2)
    for cx in (8, 87):
        star(img, cx, 12, GOLD[1], WHITE)
    return img


def bank_sign():
    img = canvas(8, 3)
    # A pediment over a teal board.
    poly(img, [(14, 6), (32, 0), (50, 6)], GOLD[1])
    line(img, 15, 5, 31, 0, GOLD[2])
    line(img, 33, 1, 49, 6, GOLD[0])
    disc(img, 32, 4, 2.2, TEAL[1])
    outline(img, OUT)
    board(img, 1, 6, 62, 22, TEAL[1], TEAL[2], TEAL[0], OUT)
    hline(img, 4, 59, 8, GOLD[1])
    hline(img, 4, 59, 20, GOLD[1])
    # A gold coin.
    disc(img, 12.5, 14.5, 6.2, GOLD[0])
    disc(img, 12, 14, 5.2, GOLD[1])
    bitcoin(img, 10, 10, WHITE)
    text(img, 23, 10, "BANK", CREAM, WEST, shadow=OUT, gap=1)
    star(img, 59 - 3, 14, GOLD[2])
    return img


def sheriff_sign():
    img = canvas(10, 2)
    board(img, 0, 1, 79, 14, WOOD[1], WOOD[2], WOOD[0], OUT, rivet=GOLD[1])
    star(img, 12, 8, GOLD[1], WHITE)
    dot(img, 12, 4, GOLD[2])
    text(img, 19, 3, "SHERIFF", CREAM, WEST, shadow=OUT)
    return img


def jail_sign():
    img = canvas(6, 2)
    board(img, 0, 1, 47, 14, TEAL[0], TEAL[1], OUT, OUT)
    text(img, 9, 3, "JAIL", WHITE, WEST, shadow=OUT)
    for x in (3, 5, 42, 44):
        vline(img, x, 4, 11, CREAM)
        dot(img, x, 12, OUT)
    return img


def store_sign():
    img = canvas(12, 2)
    board(img, 0, 1, 95, 14, GOLD[1], GOLD[2], GOLD[0], OUT)
    w = text_width("SUPPLIES", WEST)
    text(img, (96 - w) // 2, 3, "SUPPLIES", RED[0], WEST, shadow=CREAM)
    # A sack on the left, a lamp-oil can on the right.
    for x0 in (4, 82):
        poly(img, [(x0 + 1, 12), (x0, 9), (x0 + 3, 6), (x0 + 5, 6), (x0 + 9, 9), (x0 + 8, 12)], WOOD[2])
        rect(img, x0 + 3, 4, x0 + 5, 5, WOOD[2])
        hline(img, x0 + 3, x0 + 5, 6, OUT)
        vline(img, x0 + 2, 8, 11, WOOD[3])
        hline(img, x0 + 1, x0 + 8, 12, OUT)
    return img


def hotel_sign():
    img = canvas(8, 2)
    board(img, 0, 1, 63, 14, RED[1], RED[1], RED[0], OUT)
    hline(img, 3, 60, 3 - 1, CREAM)
    w = text_width("HOTEL", WEST)
    text(img, (64 - w) // 2, 4, "HOTEL", CREAM, WEST, shadow=OUT)
    for cx in (7, 56):
        star(img, cx, 8, GOLD[1])
    return img


def swing_doors():
    img = canvas(4, 4)
    rect(img, 0, 0, 31, 31, OUT)
    # The warm dark inside.
    rect(img, 3, 4, 28, 31, WOOD[0])
    rect(img, 3, 4, 28, 9, OUT)
    for y in range(10, 14):
        for x in range(3, 29):
            if bayer(x, y) < (14 - y) * 4:
                dot(img, x, y, OUT)
    # A lamp and the bar's bottles inside.
    rect(img, 15, 4, 16, 6, GOLD[0])
    rect(img, 13, 7, 18, 8, GOLD[1])
    hline(img, 14, 17, 9, GOLD[1])
    for x, c in ((6, TEAL[1]), (9, RED[1]), (22, GOLD[1]), (25, TEAL[1])):
        rect(img, x, 7, x + 1, 9, c)
        dot(img, x, 6, c)
    hline(img, 4, 27, 10, WOOD[1])
    # The frame.
    beam(img, 0, 0, 31, 3, WOOD)
    beam(img, 0, 4, 2, 31, WOOD)
    beam(img, 29, 4, 31, 31, WOOD)
    # Two batwing doors, louvred, with scalloped tops.
    for x0, x1, flip in ((3, 15, False), (16, 28, True)):
        rect(img, x0, 14, x1, 26, TEAL[1])
        for i, x in enumerate(range(x0, x1 + 1)):
            k = i if not flip else (x1 - x0 - i)
            top = [11, 11, 12, 13, 14, 14, 14, 14, 13, 13, 14, 15, 16][k]
            vline(img, x, top, 14, TEAL[1])
            dot(img, x, top - 1, OUT)
        for y in (16, 19, 22):
            hline(img, x0 + 2, x1 - 2, y, TEAL[0])
            hline(img, x0 + 2, x1 - 2, y + 1, CREAM)
        vline(img, x0, 12 if flip else 11, 26, OUT)
        vline(img, x1, 12 if not flip else 11, 26, OUT)
        hline(img, x0, x1, 27, OUT)
    dot(img, 14, 19, GOLD[1])
    dot(img, 17, 19, GOLD[1])
    # Floorboards.
    rect(img, 3, 29, 28, 31, WOOD[1])
    hline(img, 3, 28, 29, WOOD[2])
    return img


def window_lit():
    img = canvas(3, 3)
    rect(img, 1, 0, 22, 20, OUT)
    rect(img, 2, 1, 21, 19, CREAM)
    rect(img, 4, 3, 19, 17, GOLD[1])
    rect(img, 6, 5, 17, 17, GOLD[1])
    disc(img, 12, 11, 5, CREAM)
    disc(img, 12, 11, 2.5, WHITE)
    # Curtains.
    for y in range(3, 18):
        reach = [6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 3, 3, 4, 4][y - 3]
        hline(img, 4, 3 + reach, y, RED[1])
        hline(img, 20 - reach, 19, y, RED[1])
        dot(img, 4, y, RED[0])
        dot(img, 19, y, RED[0])
    for x in (5, 18):
        dot(img, x, 12, GOLD[1])
    vline(img, 11, 3, 17, WOOD[1])
    vline(img, 12, 3, 17, CREAM)
    hline(img, 4, 19, 9, WOOD[1])
    rect(img, 0, 20, 23, 22, WOOD[2])
    hline(img, 0, 23, 20, WOOD[3])
    hline(img, 0, 23, 23, OUT)
    return img


def window_shutter():
    img = canvas(3, 3)
    rect(img, 5, 0, 18, 18, OUT)
    rect(img, 6, 1, 17, 17, WHITE)
    rect(img, 7, 2, 16, 16, SKYB[1])
    rect(img, 7, 10, 16, 16, SKYB[0])
    for x, y in ((8, 7), (9, 6), (10, 5), (11, 4), (13, 12), (14, 11)):
        dot(img, x, y, WHITE)
        dot(img, x + 1, y, WHITE)
    vline(img, 11, 2, 16, WHITE)
    vline(img, 12, 2, 16, STL[2])
    hline(img, 7, 16, 9, WHITE)
    for x0 in (0, 19):
        rect(img, x0, 1, x0 + 4, 17, OUT)
        rect(img, x0 + 1, 2, x0 + 3, 16, RED[1])
        for y in range(4, 16, 3):
            hline(img, x0 + 1, x0 + 3, y, RED[0])
        vline(img, x0 + 1, 2, 16, RED[1])
    # A flower box.
    rect(img, 3, 19, 20, 23, OUT)
    rect(img, 4, 20, 19, 22, WOOD[2])
    hline(img, 4, 19, 20, WOOD[3])
    for x in range(4, 20):
        dot(img, x, 18, WOOD[0] if x % 3 else SKYB[0])
    for x, c in ((5, RED[1]), (9, GOLD[1]), (13, RED[1]), (17, GOLD[1])):
        rect(img, x, 16, x + 1, 17, c)
        dot(img, x, 16, CREAM)
    return img


def porch_post():
    img = canvas(1, 6)
    beam(img, 2, 0, 5, 47, WOOD)
    vline(img, 1, 0, 47, OUT)
    vline(img, 6, 0, 47, OUT)
    # A turned collar, mid-way.
    for y, c in ((20, OUT), (21, WOOD[3]), (22, WOOD[2]), (23, WOOD[1]), (24, OUT)):
        hline(img, 0, 7, y, c)
    for y, c in ((26, OUT), (27, CREAM), (28, WOOD[1]), (29, OUT)):
        hline(img, 1, 6, y, c)
    for y in (20, 24):
        dot(img, 0, y, CLEAR)
        dot(img, 7, y, CLEAR)
    return img


def awning():
    img = canvas(4, 2)
    for x in range(32):
        red = (x // 8) % 2 == 0
        base, dark = (RED[1], RED[0]) if red else (CREAM, GOLD[0])
        k = x % 8
        bottom = [10, 11, 12, 13, 13, 12, 11, 10][k]
        vline(img, x, 3, bottom, base)
        dot(img, x, 3, WHITE if not red else CREAM)
        dot(img, x, 9, dark)
        dot(img, x, bottom, dark)
        dot(img, x, bottom + 1, OUT)
        if k == 7:
            vline(img, x, 4, 10, dark)
    hline(img, 0, 31, 0, OUT)
    hline(img, 0, 31, 1, WOOD[2])
    hline(img, 0, 31, 2, OUT)
    return img


def railing():
    img = canvas(4, 2)
    for x0 in range(0, 32, 8):
        # Turned balusters.
        rect(img, x0 + 3, 5, x0 + 4, 12, WOOD[2])
        vline(img, x0 + 3, 5, 12, WOOD[3])
        rect(img, x0 + 2, 8, x0 + 5, 9, WOOD[2])
        dot(img, x0 + 2, 8, WOOD[3])
        dot(img, x0 + 5, 9, WOOD[1])
    outline(img, OUT)
    hline(img, 0, 31, 1, OUT)
    hline(img, 0, 31, 2, WOOD[3])
    hline(img, 0, 31, 3, WOOD[2])
    hline(img, 0, 31, 4, OUT)
    hline(img, 0, 31, 12, OUT)
    hline(img, 0, 31, 13, WOOD[2])
    hline(img, 0, 31, 14, WOOD[1])
    hline(img, 0, 31, 15, OUT)
    return img


def roof_trim():
    img = canvas(4, 1)
    hline(img, 0, 31, 0, OUT)
    hline(img, 0, 31, 1, WOOD[3])
    hline(img, 0, 31, 2, WOOD[2])
    hline(img, 0, 31, 3, OUT)
    hline(img, 0, 31, 4, CREAM)
    for x0 in range(0, 32, 8):
        # Scalloped drops with a teal bead.
        hline(img, x0, x0 + 6, 5, CREAM)
        hline(img, x0 + 1, x0 + 5, 6, CREAM)
        hline(img, x0 + 2, x0 + 4, 7, GOLD[0])
        dot(img, x0 + 3, 5, TEAL[1])
        dot(img, x0 + 7, 5, OUT)
        dot(img, x0, 6, OUT)
        dot(img, x0 + 6, 6, OUT)
        dot(img, x0 + 1, 7, OUT)
        dot(img, x0 + 5, 7, OUT)
    return img


def barrel():
    b = canvas(2, 2)
    for yy in range(1, 16):
        inset = [3, 3, 2, 2, 1, 1, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3][yy]
        hline(b, inset, 15 - inset, yy, WOOD[2])
        dot(b, inset, yy, WOOD[1])
        dot(b, inset + 2, yy, WOOD[3])
        dot(b, 15 - inset, yy, WOOD[0])
        dot(b, 14 - inset, yy, WOOD[1])
        dot(b, 7, yy, WOOD[1])
        dot(b, 11, yy, WOOD[1])
    oval(b, 8, 3, 5, 2, WOOD[3])
    oval(b, 8, 3, 3.4, 1.1, WOOD[1])
    for yy, inset in ((6, 1), (11, 2)):
        hline(b, inset, 15 - inset, yy, OUT)
        hline(b, inset + 1, 14 - inset, yy - 1, GOLD[0])
    outline(b, OUT)
    return b


def crate(img, x, y, s, label=False):
    rect(img, x, y, x + s - 1, y + s - 1, OUT)
    rect(img, x + 1, y + 1, x + s - 2, y + s - 2, WOOD[2])
    hline(img, x + 1, x + s - 2, y + 1, WOOD[3])
    vline(img, x + 1, y + 1, y + s - 2, WOOD[3])
    hline(img, x + 2, x + s - 2, y + s - 2, WOOD[1])
    vline(img, x + s - 2, y + 2, y + s - 2, WOOD[1])
    rect(img, x + 3, y + 3, x + s - 4, y + s - 4, WOOD[1])
    rect(img, x + 3, y + 3, x + s - 5, y + s - 5, WOOD[2])
    line(img, x + 3, y + s - 4, x + s - 4, y + 3, WOOD[3])
    line(img, x + 4, y + s - 4, x + s - 4, y + 4, WOOD[1])
    if label:
        rect(img, x + s // 2 - 2, y + s // 2 - 2, x + s // 2 + 2, y + s // 2 + 2, RED[1])
        dot(img, x + s // 2, y + s // 2, CREAM)
        dot(img, x + s // 2 - 1, y + s // 2, CREAM)
        dot(img, x + s // 2 + 1, y + s // 2, CREAM)


def crate_pile():
    img = canvas(3, 3)
    crate(img, 0, 12, 12)
    crate(img, 12, 12, 12, True)
    crate(img, 5, 1, 12)
    return img


def hitch_post():
    img = canvas(4, 2)
    for x in (3, 26):
        beam(img, x, 4, x + 2, 15, WOOD)
    beam(img, 1, 5, 30, 7, WOOD)
    # A rope looped on the rail.
    for x, y in ((14, 8), (14, 9), (15, 10), (16, 11), (17, 11), (18, 10), (19, 9), (19, 8), (17, 12), (17, 13), (18, 14)):
        dot(img, x, y, CREAM)
    for x in (15, 16, 17, 18):
        dot(img, x, 5, CREAM)
        dot(img, x, 7, CREAM)
    outline(img, OUT)
    return img


def wagon_wheel():
    img = canvas(3, 3)
    cx, cy = 12, 12
    disc(img, cx, cy, 11, WOOD[2])
    disc(img, cx, cy, 8, CLEAR)
    for k in range(8):
        a = k * math.pi / 4
        line(img, cx - 0.5, cy - 0.5, cx - 0.5 + math.cos(a) * 9, cy - 0.5 + math.sin(a) * 9, WOOD[1], 1)
    for y in range(24):
        for x in range(24):
            if img.getpixel((x, y)) == WOOD[2]:
                d = (x + y) - (cx + cy)
                if d < -8:
                    img.putpixel((x, y), WOOD[3])
                elif d > 8:
                    img.putpixel((x, y), WOOD[1])
    disc(img, cx, cy, 3.2, GOLD[1])
    disc(img, cx, cy, 1.2, WOOD[0])
    dot(img, cx - 2, cy - 2, CREAM)
    outline(img, OUT)
    return img


def saguaro(img, x0, trunk_top, bottom, arms):
    """A saguaro: trunk 7 wide at x0, arms as (side, elbow_y, tip_y, reach)."""
    def pipe(xa, ya, xb, yb):
        rect(img, xa, ya, xb, yb, GRN[1])
    pipe(x0, trunk_top + 2, x0 + 6, bottom)
    pipe(x0 + 1, trunk_top, x0 + 5, trunk_top + 1)
    for side, ey, ty, reach in arms:
        if side < 0:
            ax0 = x0 - reach
            pipe(ax0, ey, x0, ey + 4)
            pipe(ax0, ty + 1, ax0 + 4, ey + 3)
            pipe(ax0 + 1, ty, ax0 + 3, ty)
            dot(img, ax0, ey + 4, CLEAR)
        else:
            ax1 = x0 + 6 + reach
            pipe(x0 + 6, ey, ax1, ey + 4)
            pipe(ax1 - 4, ty + 1, ax1, ey + 3)
            pipe(ax1 - 3, ty, ax1 - 1, ty)
            dot(img, ax1, ey + 4, CLEAR)
    # Ribs and light.
    src = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if src.getpixel((x, y)) != GRN[1]:
                continue
            left = get(src, x - 1, y)[3] == 0
            right = get(src, x + 1, y)[3] == 0
            up = get(src, x, y - 1)[3] == 0
            down = get(src, x, y + 1)[3] == 0
            if left or up:
                img.putpixel((x, y), GRN[2])
            elif right or down:
                img.putpixel((x, y), GRN[0])
    for y in range(trunk_top + 3, bottom + 1):
        dot(img, x0 + 4, y, GRN[0])
        if y % 4 == 0:
            dot(img, x0 + 2, y, BONE[1])
    for side, ey, ty, reach in arms:
        ax = x0 - reach + 2 if side < 0 else x0 + 6 + reach - 2
        for y in range(ty + 2, ey + 2):
            dot(img, ax, y, GRN[0])
        dot(img, ax - 1, ty + 4, BONE[1])


def flower_head(img, x, y):
    for dx, dy in ((0, 0), (-1, 1), (0, 1), (1, 1), (-2, 0), (2, 0), (-1, -1), (1, -1)):
        dot(img, x + dx, y + dy, BLOOM)
    dot(img, x, y, CAP[2])
    dot(img, x - 1, y - 1, WHITE)


def cactus_tall():
    img = canvas(3, 6)
    saguaro(img, 9, 4, 46, [(-1, 24, 12, 7), (1, 31, 20, 7)])
    flower_head(img, 12, 3)
    flower_head(img, 4, 11)
    outline(img, OUT)
    return img


def cactus_small():
    img = canvas(2, 3)
    saguaro(img, 7, 4, 22, [])
    rect(img, 2, 14, 6, 16, GRN[1])
    rect(img, 2, 9, 4, 14, GRN[1])
    hline(img, 3, 3, 8, GRN[1])
    vline(img, 2, 9, 15, GRN[2])
    hline(img, 3, 6, 16, GRN[0])
    vline(img, 4, 9, 13, GRN[0])
    flower_head(img, 10, 3)
    outline(img, OUT)
    return img


def cactus_flower():
    img = canvas(2, 2)
    for cx, cy, rx, ry in ((5, 11, 3.8, 4.6), (11, 10.5, 3.5, 4), (8, 5.5, 3.2, 3.8)):
        pad = canvas(2, 2)
        oval(pad, cx, cy, rx, ry, GRN[1])
        oval(pad, cx - 1, cy - 1, rx - 1.6, ry - 1.8, GRN[2])
        outline(pad, GRN[0])
        blit(img, pad, 0, 0)
        for dx, dy in ((-1, 1), (1, -1), (2, 2), (-2, -1)):
            dot(img, int(cx + dx), int(cy + dy), BONE[1])
    flower_head(img, 7, 1)
    flower_head(img, 13, 5)
    hline(img, 2, 13, 15, ROCK[1])
    outline(img, OUT)
    return img


def tombstone():
    img = canvas(2, 2)
    disc(img, 8, 6.5, 5.6, BONE[0])
    rect(img, 3, 6, 12, 13, BONE[0])
    disc(img, 7, 6, 4.6, BONE[1])
    rect(img, 3, 6, 10, 13, BONE[1])
    # R I P, tight.
    for x, y in ((4, 6), (5, 6), (4, 7), (6, 7), (4, 8), (5, 8), (4, 9), (6, 9), (4, 10), (6, 10),
                 (8, 6), (8, 7), (8, 8), (8, 9), (8, 10),
                 (10, 6), (11, 6), (10, 7), (12, 7), (10, 8), (11, 8), (10, 9), (10, 10)):
        dot(img, x, y, ROCK[0])
    outline(img, OUT)
    rect(img, 1, 14, 14, 15, ROCK[1])
    hline(img, 1, 14, 14, ROCK[3])
    for x in (2, 3, 12, 13, 14):
        dot(img, x, 13, GRN[2])
    dot(img, 2, 12, GRN[2])
    dot(img, 13, 12, GRN[1])
    return img


def grave_cross():
    img = canvas(2, 3)
    beam(img, 6, 3, 9, 20, WOOD)
    beam(img, 2, 8, 13, 10, WOOD)
    dot(img, 7, 9, STL[0])
    dot(img, 8, 9, STL[0])
    outline(img, OUT)
    # A cowboy hat hung on top.
    hat = canvas(2, 3)
    oval(hat, 9, 6, 6.5, 1.7, WOOD[1])
    rect(hat, 7, 1, 11, 5, WOOD[1])
    hline(hat, 7, 11, 4, RED[1])
    hline(hat, 8, 10, 1, WOOD[3])
    outline(hat, OUT)
    blit(img, hat, 0, 0)
    # The mound.
    oval(img, 8, 23, 7.5, 3.4, WOOD[1])
    hline(img, 3, 11, 20, WOOD[3])
    for x in range(1, 15):
        if img.getpixel((x, 19))[3] == 0 and img.getpixel((x, 20))[3]:
            dot(img, x, 19, OUT)
    return img


def fence():
    img = canvas(4, 2)
    for x0 in (2, 10, 18, 26):
        beam(img, x0, 4, x0 + 3, 15, WOOD)
        rect(img, x0 + 1, 2, x0 + 2, 3, WOOD[3])
    outline(img, OUT)
    for y in (6, 11):
        hline(img, 0, 31, y - 1, OUT)
        hline(img, 0, 31, y, WOOD[3])
        hline(img, 0, 31, y + 1, WOOD[1])
        hline(img, 0, 31, y + 2, OUT)
        for x0 in (3, 11, 19, 27):
            dot(img, x0, y, OUT)
    return img


def cow_skull():
    img = canvas(3, 2)
    # Horns.
    for pts in ([(8, 6), (4, 6), (2, 4), (1, 1)], [(15, 6), (19, 6), (21, 4), (22, 1)]):
        for a, b in zip(pts, pts[1:]):
            line(img, a[0], a[1], b[0], b[1], BONE[0], 2)
        line(img, pts[0][0], pts[0][1], pts[1][0], pts[1][1], BONE[1])
    poly(img, [(7, 3), (16, 3), (17, 7), (14, 10), (13, 14), (10, 14), (9, 10), (6, 7)], BONE[1])
    poly(img, [(14, 10), (16, 7), (15, 7), (12, 12), (12, 14), (13, 14)], BONE[0])
    for x0 in (8, 13):
        rect(img, x0, 6, x0 + 2, 8, OUT)
        dot(img, x0, 6, BONE[0])
    dot(img, 10, 12, OUT)
    dot(img, 13, 12, OUT)
    vline(img, 11, 3, 5, BONE[0])
    outline(img, OUT)
    return img


def direction_sign(w, label, way, face, light, dark, ink, post_x=None):
    img = canvas(w, 3)
    W = w * 8
    px_ = W // 2 - 2 if post_x is None else post_x
    beam(img, px_, 16, px_ + 3, 23, WOOD)
    vline(img, px_ - 1, 18, 23, OUT)
    vline(img, px_ + 4, 18, 23, OUT)
    board(img, 0, 0, W - 1, 19, face, light, dark, OUT, rivet=ink)
    tw = text_width(label, WEST)
    if way == "down":
        text(img, (W - tw) // 2, 2, label, ink, WEST, shadow=OUT)
        arrow(img, W // 2 - 4, 12, "down", ink, OUT)
    elif way in ("left", "right"):
        text(img, (W - tw) // 2, 2, label, ink, WEST, shadow=OUT)
        arrow(img, W // 2 - 5, 12, way, ink, OUT)
        for dx in (-9, 7):
            hline(img, W // 2 + dx - 3, W // 2 + dx + 1, 15, ink)
    else:
        text(img, (W - tw) // 2, 3, label, ink, WEST, shadow=CREAM)
        hline(img, (W - tw) // 2, (W + tw) // 2, 14, ink)
        for dx in (-6, 0, 6):
            rect(img, W // 2 + dx, 16, W // 2 + dx + 1, 16, ink)
    return img


def wanted():
    img = canvas(3, 3)
    rect(img, 0, 0, 23, 23, CREAM)
    hline(img, 0, 23, 0, OUT)
    hline(img, 0, 23, 23, OUT)
    vline(img, 0, 9, 23, OUT)
    vline(img, 23, 9, 23, OUT)
    hline(img, 1, 22, 22, GOLD[0])
    for x, y in ((0, 0), (23, 0), (0, 23), (23, 23), (23, 14), (1, 8)):
        dot(img, x, y, CLEAR)
    # "WANTED" in the 3x5 hand, spanning the whole sheet.
    x = 0
    for ch in "WANTED":
        text(img, x, 2, ch, RED[0], FONT3)
        x += 4
    # The culprit: a bear in a bandit mask.
    rect(img, 6, 9, 17, 17, OUT)
    rect(img, 7, 10, 16, 17, WOOD[2])
    for ex in (6, 15):
        rect(img, ex, 8, ex + 2, 10, WOOD[1])
    hline(img, 7, 16, 12, OUT)
    hline(img, 7, 16, 13, OUT)
    dot(img, 9, 12, WHITE)
    dot(img, 14, 12, WHITE)
    rect(img, 10, 14, 13, 15, CREAM)
    hline(img, 11, 12, 14, OUT)
    hline(img, 8, 15, 18, RED[1])
    text(img, 4, 18, "$", WOOD[0], FONT3)
    for x0 in (9, 13, 17):
        rect(img, x0, 20, x0 + 1, 21, WOOD[0])
    dot(img, 12, 0, WOOD[0])
    return img


def jail_bars():
    img = canvas(4, 4)
    rect(img, 0, 0, 31, 31, OUT)
    # Stone surround.
    rect(img, 1, 1, 30, 30, STL[1])
    hline(img, 1, 30, 1, STL[2])
    vline(img, 1, 1, 30, STL[2])
    hline(img, 2, 30, 30, STL[0])
    vline(img, 30, 2, 30, STL[0])
    for x in (8, 16, 24):
        vline(img, x, 2, 4, STL[0])
        vline(img, x - 3, 27, 29, STL[0])
    for y in (9, 16, 23):
        hline(img, 2, 4, y, STL[0])
        hline(img, 27, 29, y + 2, STL[0])
    rect(img, 5, 5, 26, 26, OUT)
    rect(img, 6, 6, 25, 25, WOOD[0])
    rect(img, 6, 6, 25, 10, OUT)
    for x in (8, 13, 18, 23):
        vline(img, x, 5, 26, STL[1])
        vline(img, x - 1, 6, 25, STL[2])
        vline(img, x + 1, 6, 25, OUT)
    for y in (12, 20):
        hline(img, 5, 26, y, STL[1])
        hline(img, 5, 26, y + 1, OUT)
        for x in (8, 13, 18, 23):
            dot(img, x, y, STL[2])
    rect(img, 3, 27, 28, 28, STL[2])
    return img


def windmill_tower():
    img = canvas(4, 8)
    back = canvas(4, 8)
    # Lattice legs from the ground to the top deck, crossed between the levels.
    def leg_x(y, side):
        k = (y - 12) / (63 - 12)
        return round(13 - 10 * k) if side < 0 else round(18 + 10 * k)

    levels = [14, 26, 38, 50, 63]
    for a, b in zip(levels, levels[1:]):
        line(back, leg_x(a, -1), a, leg_x(b, 1), b, WOOD[1])
        line(back, leg_x(a, 1), a, leg_x(b, -1), b, WOOD[1])
    for y in levels[:-1]:
        hline(back, leg_x(y, -1), leg_x(y, 1), y, WOOD[2])
        hline(back, leg_x(y, -1), leg_x(y, 1), y + 1, WOOD[0])
    blit(img, back, 0, 0)
    for side in (-1, 1):
        for y in range(12, 64):
            x = leg_x(y, side)
            dot(img, x, y, WOOD[3] if side < 0 else WOOD[2])
            dot(img, x + 1, y, WOOD[2] if side < 0 else WOOD[1])
    # The deck, the axle head and a ladder.
    beam(img, 7, 11, 24, 13, WOOD)
    beam(img, 14, 5, 17, 10, WOOD)
    rect(img, 15, 4, 16, 8, STL[0])
    outline(img, OUT)
    for y in range(18, 62, 4):
        hline(img, 15, 17, y, WOOD[3])
    for x in (14, 18):
        for y in range(16, 63):
            if img.getpixel((x, y))[3] == 0:
                dot(img, x, y, WOOD[1])
    return img


def water_tank():
    img = canvas(8, 6)
    # Conical roof.
    poly(img, [(32, 0), (60, 14), (3, 14)], RED[1])
    poly(img, [(32, 0), (60, 14), (40, 14)], RED[0])
    for x in range(8, 60, 7):
        line(img, 32, 1, x, 13, RED[0])
    line(img, 31, 1, 7, 13, CREAM)
    rect(img, 30, 0, 33, 2, GOLD[1])
    # The tank's staves.
    rect(img, 6, 15, 57, 42, WOOD[2])
    for x in range(6, 58):
        k = (x - 6) % 6
        if k == 5:
            vline(img, x, 15, 42, WOOD[0])
        elif k == 0:
            vline(img, x, 15, 42, WOOD[3])
    rect(img, 48, 15, 57, 42, WOOD[1])
    for x in range(48, 58):
        if (x - 6) % 6 == 5:
            vline(img, x, 15, 42, WOOD[0])
    rect(img, 6, 15, 57, 16, WOOD[0])
    for y in (20, 36):
        rect(img, 5, y, 58, y + 1, STL[1])
        hline(img, 5, 58, y, STL[2])
        hline(img, 5, 58, y + 2, OUT)
        for x in range(9, 58, 9):
            dot(img, x, y + 1, OUT)
    # A painted Bitcoin roundel.
    disc(img, 32, 29, 10, OUT)
    disc(img, 32, 29, 9, GOLD[1])
    disc(img, 32, 29, 7.4, CREAM)
    bitcoin(img, 29, 24, WOOD[0])
    # The floor ring.
    beam(img, 3, 43, 60, 46, WOOD)
    for x in range(6, 60, 6):
        dot(img, x, 45, OUT)
    rect(img, 7, 47, 12, 47, WOOD[1])
    rect(img, 51, 47, 56, 47, WOOD[1])
    outline(img, OUT)
    return img


def tower_legs():
    img = canvas(8, 4)
    braces = canvas(8, 4)
    for a, b in (((10, 1), (53, 30)), ((53, 1), (10, 30))):
        line(braces, a[0], a[1], b[0], b[1], WOOD[2], 2)
    hline(braces, 10, 53, 0, WOOD[2])
    hline(braces, 10, 53, 31, WOOD[1])
    outline(braces, OUT)
    for x in range(64):
        braces.putpixel((x, 0), WOOD[2] if 10 <= x <= 53 else braces.getpixel((x, 0)))
    blit(img, braces, 0, 0)
    for x0 in (7, 51):
        beam(img, x0, 0, x0 + 5, 31, WOOD)
        vline(img, x0 - 1, 0, 31, OUT)
        vline(img, x0 + 6, 0, 31, OUT)
        for y in (3, 28):
            dot(img, x0 + 2, y, OUT)
            dot(img, x0 + 3, y, OUT)
    rect(img, 30, 14, 33, 17, STL[1])
    dot(img, 31, 15, OUT)
    return img


def headframe():
    img = canvas(12, 12)
    # The sloped back legs and the upright shaft legs.
    back = canvas(12, 12)
    for a, b in (((46, 20), (84, 95)), ((52, 20), (90, 95))):
        line(back, a[0], a[1], b[0], b[1], WOOD[2], 2)
    for y, x0 in ((46, 48), (70, 50)):
        xa = 46 + int((y - 20) * 38 / 75)
        hline(back, 44, xa, y, WOOD[2])
        hline(back, 44, xa, y + 1, WOOD[1])
    line(back, 48, 70, 68, 47, WOOD[1], 2)
    line(back, 52, 95, 80, 71, WOOD[1], 2)
    outline(back, OUT)
    blit(img, back, 0, 0)
    legs = canvas(12, 12)
    levels = (22, 46, 70, 94)
    for a, b in zip(levels, levels[1:]):
        line(legs, 20, a, 41, b, WOOD[1], 2)
        line(legs, 41, a, 20, b, WOOD[1], 2)
    outline(legs, OUT)
    blit(img, legs, 0, 0)
    for x0 in (16, 41):
        beam(img, x0, 18, x0 + 4, 95, WOOD)
        vline(img, x0 - 1, 20, 95, OUT)
        vline(img, x0 + 5, 20, 95, OUT)
    for y in (46, 70):
        beam(img, 14, y, 47, y + 2, WOOD)
        hline(img, 14, 47, y - 1, OUT)
        hline(img, 14, 47, y + 3, OUT)
        for x in (18, 43):
            dot(img, x, y + 1, STL[0])
    # The deck under the wheel.
    beam(img, 10, 18, 54, 22, WOOD)
    hline(img, 10, 54, 17, OUT)
    hline(img, 10, 54, 23, OUT)
    vline(img, 9, 18, 22, OUT)
    vline(img, 55, 18, 22, OUT)
    # The great pulley wheel.
    cx, cy = 32, 11
    wheel = canvas(12, 12)
    disc(wheel, cx, cy, 10.5, STL[1])
    disc(wheel, cx, cy, 8, CLEAR)
    for k in range(6):
        a = k * math.pi / 3 + 0.2
        line(wheel, cx - 0.5, cy - 0.5, cx - 0.5 + math.cos(a) * 8.5, cy - 0.5 + math.sin(a) * 8.5, RED[1])
    disc(wheel, cx, cy, 3, GOLD[1])
    disc(wheel, cx, cy, 1, OUT)
    for y in range(24):
        for x in range(96):
            if wheel.getpixel((x, y)) == STL[1] and (x - cx) + (y - cy) < -6:
                wheel.putpixel((x, y), STL[2])
    outline(wheel, OUT)
    blit(img, wheel, 0, 0)
    # Cables off the wheel: down the shaft and back along the stay.
    vline(img, 22, 11, 82, STL[1])
    vline(img, 21, 11, 82, OUT)
    line(img, 40, 6, 80, 78, OUT)
    # The ore bucket hanging in the shaft.
    poly(img, [(14, 83), (30, 83), (28, 93), (16, 93)], STL[1])
    hline(img, 14, 30, 83, STL[2])
    for x, y, c in ((17, 82, GOLD[1]), (20, 81, CREAM), (23, 82, GOLD[1]), (26, 81, WOOD[3]), (19, 82, WOOD[3])):
        rect(img, x, y, x + 2, y, c)
    for x, y in ((14, 84), (30, 84), (15, 90), (29, 90)):
        dot(img, x, y, OUT)
    line(img, 14, 84, 16, 93, OUT)
    line(img, 30, 84, 28, 93, OUT)
    hline(img, 16, 28, 94, OUT)
    # A red warning pennant on the top of the stay.
    vline(img, 52, 2, 17, OUT)
    poly(img, [(53, 2), (63, 5), (53, 8)], RED[1])
    dot(img, 55, 5, CREAM)
    return img


def rope_rail():
    img = canvas(4, 2)
    for x0 in (1, 17):
        beam(img, x0, 3, x0 + 2, 15, WOOD)
    outline(img, OUT)
    for x in range(32):
        k = (x - 2) % 16
        y = 5 + round(4 * math.sin(math.pi * k / 16))
        if img.getpixel((x, y)) not in (WOOD[2], WOOD[3], WOOD[1]):
            dot(img, x, y, CREAM)
            dot(img, x, y + 1, OUT)
    for x0 in (1, 17):
        hline(img, x0, x0 + 2, 5, CREAM)
    return img


def eagle_nest():
    img = canvas(6, 3)
    rng = random.Random(5)
    # Eggs first, the twigs woven in front.
    for cx, cy, gold in ((15, 11, False), (24, 9, True), (33, 11, False)):
        oval(img, cx, cy, 4.5, 6, GOLD[1] if gold else CREAM)
        oval(img, cx + 1.5, cy + 1, 2.5, 4, GOLD[0] if gold else WOOD[3])
        oval(img, cx - 1, cy - 1.5, 2, 3, GOLD[2] if gold else WHITE)
    outline(img, OUT)
    bowl = canvas(6, 3)
    poly(bowl, [(3, 13), (12, 12), (24, 15), (36, 12), (45, 13), (40, 21), (30, 23), (17, 23), (8, 21)], WOOD[1])
    for _ in range(70):
        x = rng.randrange(1, 46)
        y = rng.randrange(13, 23)
        dx = rng.randrange(5, 11) * rng.choice((-1, 1))
        dy = rng.randrange(-3, 3)
        if get(bowl, x, y)[3]:
            line(bowl, x, y, x + dx, y + dy, rng.choice((WOOD[0], WOOD[2], WOOD[2], WOOD[3])))
    for x in range(48):
        for y in range(0, 12):
            if y < 12 - (abs(x - 24) > 17) * 3:
                bowl.putpixel((x, y), CLEAR)
    outline(bowl, OUT)
    blit(img, bowl, 0, 0)
    # A feather stuck in the rim.
    for i in range(7):
        dot(img, 41 + i // 2, 11 - i, WHITE)
        dot(img, 42 + i // 2, 11 - i, CREAM)
    dot(img, 44, 4, OUT)
    return img


def rock_spire():
    img = canvas(3, 6)
    # A hoodoo: a cap stone on a waisted column of strata.
    widths = []
    for y in range(48):
        if y < 3:
            w = 5 + y * 2
        elif y < 10:
            w = 11 if y < 8 else 9
        elif y < 16:
            w = [4, 4, 4, 5, 6, 6][y - 10]
        else:
            w = 6 + (y - 16) // 6 + (1 if (y // 5) % 2 else 0)
        widths.append(min(11, w))
    for y in range(48):
        w = widths[y]
        band = (y + 2) // 5
        base = [ROCK[2], ROCK[1], ROCK[3], ROCK[2]][band % 4]
        hline(img, 12 - w, 11 + w, y, base)
        dot(img, 12 - w, y, ROCK[3])
        dot(img, 13 - w, y, ROCK[3])
        hline(img, 12 + w // 2, 11 + w, y, ROCK[1] if base != ROCK[1] else ROCK[0])
        if (y + 2) % 5 == 4:
            hline(img, 12 - w, 11 + w, y, ROCK[0])
    hline(img, 5, 18, 0, CAP[2])
    hline(img, 3, 20, 1, CAP[2])
    hline(img, 2, 21, 2, CAP[1])
    hline(img, 1, 22, 3, CAP[0])
    outline(img, OUT)
    return img


def twigs(img, cx, base, r, colours, seed, n=26):
    rng = random.Random(seed)
    for i in range(n):
        a = math.pi * (0.05 + 0.9 * rng.random())
        length = r * (0.55 + 0.45 * rng.random())
        mx, my = cx + math.cos(a) * length * 0.55, base - math.sin(a) * length * 0.6
        ex, ey = cx + math.cos(a) * length, base - math.sin(a) * length
        c = colours[i % len(colours)]
        line(img, cx + rng.randrange(-2, 3), base, mx, my, c)
        line(img, mx, my, ex + rng.randrange(-2, 3), ey + rng.randrange(-1, 2), c)


def dry_bush():
    img = canvas(2, 2)
    for pts in (((7, 15), (5, 10), (1, 8)), ((5, 10), (4, 5)), ((8, 15), (8, 9), (6, 4), (7, 2)), ((8, 9), (11, 6), (11, 2)),
                ((9, 15), (11, 11), (15, 9)), ((11, 11), (13, 5)), ((7, 14), (2, 13)), ((9, 14), (14, 13)), ((6, 4), (2, 3))):
        for a, b in zip(pts, pts[1:]):
            line(img, a[0], a[1], b[0], b[1], WOOD[1])
    for pts in (((7, 14), (6, 10), (3, 9)), ((8, 12), (9, 8), (11, 7)), ((10, 13), (12, 11), (14, 10))):
        for a, b in zip(pts, pts[1:]):
            line(img, a[0], a[1], b[0], b[1], WOOD[3])
    for x, y in ((1, 8), (4, 5), (7, 2), (11, 2), (15, 9), (13, 5), (2, 3)):
        dot(img, x, y, WOOD[2])
    hline(img, 4, 12, 15, WOOD[0])
    return img


def flowers():
    img = canvas(2, 1)
    for x, y, c in ((2, 2, BLOOM), (7, 4, CAP[1]), (12, 1, WHITE)):
        vline(img, x, y + 2, 7, GRN[1])
        dot(img, x + 1, 6, GRN[2])
        dot(img, x - 1, 5, GRN[2])
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            dot(img, x + dx, y + dy, c)
        dot(img, x, y, CAP[2] if c != CAP[1] else ROCK[1])
    hline(img, 4, 5, 7, GRN[2])
    hline(img, 9, 10, 7, GRN[1])
    outline(img, OUT)
    return img


def grass():
    img = canvas(2, 1)
    for x0, x1, y1, c in ((2, 0, 3, GRN[1]), (3, 3, 1, GRN[2]), (4, 6, 3, GRN[2]), (8, 7, 4, GRN[1]),
                          (11, 9, 2, CAP[1]), (12, 12, 1, CAP[2]), (13, 15, 3, CAP[1])):
        line(img, x0, 7, x1, y1, c)
    hline(img, 1, 5, 7, GRN[1])
    hline(img, 7, 9, 7, GRN[1])
    hline(img, 10, 14, 7, CAP[0])
    return img


def chimney():
    img = canvas(2, 3)
    rect(img, 3, 5, 12, 23, ROCK[1])
    for y in range(7, 24, 4):
        hline(img, 3, 12, y, ROCK[0])
        for x in range(5 if (y // 4) % 2 else 8, 13, 6):
            vline(img, x, y - 3, y - 1, ROCK[0])
    for y in range(5, 24, 4):
        hline(img, 4, 9, y, ROCK[2] if y + 3 < 24 else ROCK[1])
    vline(img, 3, 5, 23, ROCK[3])
    vline(img, 12, 5, 23, ROCK[0])
    rect(img, 1, 2, 14, 4, CAP[1])
    hline(img, 1, 14, 2, CAP[2])
    hline(img, 1, 14, 4, CAP[0])
    rect(img, 4, 0, 11, 1, ROCK[0])
    outline(img, OUT)
    return img


def mini_flag(img, x, y, colour, mark):
    rect(img, x, y, x + 6, y + 7, colour)
    rows = ["#.#.", "###.", "#..#", "###.", "#..#", "###.", "#.#."]
    for yy, row in enumerate(rows):
        for xx, ch in enumerate(row):
            if ch == "#":
                dot(img, x + 2 + xx, y + yy, mark)


def banner():
    """Bunting: little orange Bitcoin flags between bright pennants."""
    img = canvas(6, 2)

    def sag(x):
        return 1 + round(3.2 * math.sin(math.pi * (x % 24) / 24))
    cols = [GRN[2], BLOOM, CAP[2]]
    n = 0
    for x0 in range(2, 48, 8):
        y = sag(x0 + 3) + 1
        if n % 2 == 0:
            mini_flag(img, x0, y, ROCK[3], WHITE)
        else:
            c = cols[(n // 2) % 3]
            for i in range(7):
                hline(img, x0 + i // 2, x0 + 6 - i // 2, y + i, c)
            dot(img, x0 + 1, y + 1, WHITE)
        n += 1
    outline(img, OUT)
    for x in range(48):
        dot(img, x, sag(x), OUT)
        dot(img, x, sag(x) - 1, CAP[2])
    return img


def river(frame_top=True):
    img = canvas(4, 2)
    rect(img, 0, 0 if not frame_top else 4, 31, 15, WATER[1])
    if frame_top:
        for x in range(32):
            h = [3, 3, 2, 2, 1, 1, 1, 2, 2, 3, 3, 4, 4, 4, 4, 4][x % 16]
            vline(img, x, h, 6, WATER[2])
            dot(img, x, h, WHITE)
            dot(img, x, h + 1, WATER[3])
            dot(img, x, h - 1, CLEAR)
        for x0, y, n in ((1, 8, 6), (17, 7, 4), (9, 11, 7), (24, 12, 6), (3, 14, 4)):
            hline(img, x0, x0 + n, y, WATER[2])
            dot(img, x0 + 1, y, WATER[3])
        for x in range(32):
            if bayer(x, 0) < 8:
                dot(img, x, 13, WATER[0])
            hline(img, x, x, 15, WATER[0] if bayer(x, 1) < 12 else WATER[1])
            if bayer(x, 2) < 8:
                dot(img, x, 14, WATER[0])
    else:
        rect(img, 0, 0, 31, 15, WATER[0])
        for x0, y, n, c in ((2, 2, 7, 1), (19, 5, 5, 1), (8, 9, 8, 1), (26, 12, 8, 1), (13, 14, 4, 1), (4, 6, 2, 2), (22, 1, 3, 1)):
            for i in range(n):
                dot(img, (x0 + i) % 32, y, WATER[c])
            if c == 2:
                dot(img, x0, y, WATER[2])
    return img


# --------------------------------------------------------------------------------------
# Mine and vault stamps.

def support_post():
    img = canvas(1, 4)
    beam(img, 1, 0, 6, 31, DWOOD)
    vline(img, 0, 0, 31, DOUT)
    vline(img, 7, 0, 31, DOUT)
    for y0, y1, x in ((3, 11, 3), (15, 20, 5), (23, 29, 3)):
        vline(img, x, y0, y1, DWOOD[1])
    for y in (1, 17):
        rect(img, 1, y, 6, y + 2, STL[0])
        hline(img, 1, 6, y, STL[1])
        dot(img, 2, y + 1, STL[2])
        dot(img, 5, y + 1, STL[2])
    return img


def support_beam():
    img = canvas(4, 1)
    beam(img, 0, 1, 31, 6, DWOOD)
    hline(img, 0, 31, 0, DOUT)
    hline(img, 0, 31, 7, DOUT)
    for x0, x1, y in ((4, 12, 3), (18, 22, 4), (24, 29, 3)):
        hline(img, x0, x1, y, DWOOD[1])
    for x in (0, 16):
        rect(img, x + 1, 1, x + 2, 6, STL[0])
        vline(img, x + 1, 1, 6, STL[1])
        dot(img, x + 1, 2, STL[2])
        dot(img, x + 1, 5, STL[2])
    return img


def lantern():
    img = canvas(2, 3)
    # A warm halo, dithered.
    for y in range(24):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 13)
            if 6 < d < 9.5 and bayer(x, y) < (9.5 - d) * 2.2:
                dot(img, x, y, GOLD[0])
    body = canvas(2, 3)
    vline(body, 7, 0, 3, STL[1])
    vline(body, 8, 0, 3, STL[0])
    hline(body, 6, 9, 4, STL[1])
    hline(body, 4, 11, 6, RED[1])
    hline(body, 5, 10, 5, RED[1])
    hline(body, 4, 11, 7, RED[0])
    rect(body, 4, 8, 11, 17, GOLD[1])
    rect(body, 5, 9, 10, 16, GOLD[2])
    rect(body, 7, 11, 8, 15, WHITE)
    dot(body, 6, 13, CREAM)
    dot(body, 9, 13, CREAM)
    for x in (4, 11):
        vline(body, x, 8, 17, STL[0])
    hline(body, 3, 12, 18, RED[1])
    hline(body, 3, 12, 19, RED[0])
    hline(body, 6, 9, 20, STL[1])
    outline(body, DOUT)
    blit(img, body, 0, 0)
    return img


def shard(img, x, base, h, w, lean, ramp):
    """A crystal: a leaning prism with a lit left face and a dark right face."""
    tipx = x + lean
    top = base - h
    poly(img, [(x - w, base), (tipx - w, top + w + 1), (tipx, top), (tipx, base)], ramp[1])
    poly(img, [(tipx, top), (tipx + w, top + w + 1), (x + w, base), (tipx, base)], ramp[0])
    line(img, x - w + 1, base - 1, tipx - w + 1, top + w + 1, ramp[2])
    line(img, tipx, top + 1, tipx, top + h // 2, ramp[2])
    dot(img, tipx - 1, top + 2, WHITE)


def crystals(w, h, spec, rocks=True):
    img = canvas(w, h)
    H = h * 8
    for x, hh, ww, lean, ramp in spec:
        one = canvas(w, h)
        shard(one, x, H - 2, hh, ww, lean, ramp)
        outline(one, DOUT)
        blit(img, one, 0, 0)
    if rocks:
        base = canvas(w, h)
        for x in range(2, w * 8 - 2):
            top = H - 4 + (1 if (x * 7) % 5 < 2 else 0) + (1 if x < 4 or x > w * 8 - 5 else 0)
            vline(base, x, top, H - 1, DROCK[1])
            dot(base, x, top, DROCK[2])
        outline(base, DOUT)
        blit(img, base, 0, 0)
    return img


def sparkle(img, x, y, c=WHITE):
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        dot(img, x + dx, y + dy, c)


def crystal_big(ramp):
    img = crystals(3, 3, [(4, 11, 2, -2, ramp), (19, 13, 2, 2, ramp), (11, 21, 4, 0, ramp), (7, 8, 2, -2, ramp), (16, 8, 2, 1, ramp)])
    sparkle(img, 20, 5)
    sparkle(img, 3, 9)
    return img


def crystal_small():
    img = crystals(2, 2, [(4, 8, 2, -1, MAG), (8, 13, 2, 0, CYAN), (12, 7, 2, 1, MAG)])
    sparkle(img, 13, 3)
    return img


def gold_vein():
    img = canvas(4, 3)
    poly(img, [(2, 9), (8, 3), (18, 5), (25, 1), (30, 6), (29, 14), (22, 17), (20, 22), (10, 21), (3, 17)], DROCK[0])
    poly(img, [(5, 10), (9, 6), (17, 8), (24, 4), (27, 8), (26, 13), (19, 15), (17, 19), (10, 18), (6, 15)], DROCK[1])
    outline(img, DOUT)
    for pts in ([(5, 15), (9, 13), (12, 14)], [(12, 12), (17, 10), (20, 11), (25, 6)], [(14, 18), (17, 15)]):
        for a, b in zip(pts, pts[1:]):
            line(img, a[0], a[1], b[0], b[1], GOLD[0], 2)
            line(img, a[0], a[1], b[0], b[1], GOLD[1])
    for cx, cy, r in ((9, 12, 2.6), (18, 10, 3), (24, 8, 2), (14, 17, 2), (22, 13, 1.6)):
        disc(img, cx, cy, r, GOLD[0])
        disc(img, cx - 0.5, cy - 0.5, r - 0.6, GOLD[1])
        dot(img, int(cx - 1), int(cy - 1), GOLD[2])
    sparkle(img, 18, 9)
    sparkle(img, 8, 11, GOLD[2])
    return img


def lava(surface=True):
    img = canvas(4, 2)
    if surface:
        for x in range(32):
            top = [3, 3, 2, 2, 2, 3, 3, 4, 4, 3, 2, 1, 1, 2, 3, 4][x % 16]
            vline(img, x, top, 15, LAVA[2])
            dot(img, x, top, WHITE if x % 16 in (11, 12) else LAVA[3])
            dot(img, x, top + 1, LAVA[3])
            dot(img, x, top + 2, LAVA[3] if bayer(x, top) < 8 else LAVA[2])
        for x in range(32):
            for y in range(10, 16):
                if bayer(x, y) < (y - 9) * 3:
                    dot(img, x, y, LAVA[1])
        for cx, cy, r in ((6, 9, 2), (22, 11, 2.4), (29, 8, 1.4)):
            disc(img, cx, cy, r, LAVA[3])
            dot(img, cx - 1, cy - 1, WHITE)
        # Crusts floating.
        for x0, y, n in ((11, 8, 5), (1, 13, 4), (16, 14, 4)):
            hline(img, x0, x0 + n, y, LAVA[0])
            hline(img, x0 + 1, x0 + n - 1, y + 1, LAVA[1])
        dot(img, 3, 0, LAVA[3])
        dot(img, 19, 1, LAVA[2])
    else:
        rect(img, 0, 0, 31, 15, LAVA[1])
        for cx, cy, rx, ry in ((6, 4, 6, 2.4), (22, 9, 7, 2.8), (12, 13, 5, 1.8), (28, 1, 4, 1.4)):
            for ox in (-32, 0, 32):
                for oy in (-16, 0, 16):
                    oval(img, cx + ox, cy + oy, rx, ry, LAVA[2])
        for x0, y, n, c in ((3, 4, 5, 3), (20, 8, 6, 3), (10, 13, 3, 3), (14, 2, 6, 0), (1, 10, 6, 0), (25, 14, 5, 0), (28, 5, 5, 0)):
            for i in range(n):
                dot(img, (x0 + i) % 32, y, LAVA[c])
    return img


def pool():
    img = canvas(4, 2)
    for x in range(32):
        top = [3, 3, 3, 2, 2, 2, 3, 3, 4, 4, 4, 3, 3, 3, 3, 3][x % 16]
        vline(img, x, top, 15, POOL[2])
        dot(img, x, top, POOL[3])
        vline(img, x, 8, 15, POOL[1])
        if bayer(x, 7) < 8:
            dot(img, x, 7, POOL[1])
        if bayer(x, 12) < 8:
            dot(img, x, 12, POOL[0])
        vline(img, x, 13, 15, POOL[0])
    for x0, y, n in ((1, 6, 5), (18, 5, 7), (9, 10, 5), (25, 11, 5)):
        hline(img, x0, x0 + n, y, POOL[3] if y < 8 else POOL[2])
    sparkle(img, 13, 6)
    return img


def level_sign(label, face, light, dark):
    img = canvas(4, 2)
    board(img, 2, 1, 29, 14, face, light, dark, DOUT, rivet=CREAM)
    tw = text_width(label, WEST)
    text(img, 16 - tw // 2, 3, label, WHITE, WEST, shadow=DOUT)
    return img


def vault_sign():
    img = canvas(6, 2)
    board(img, 0, 0, 47, 15, GOLD[1], GOLD[2], GOLD[0], DOUT, rivet=WHITE)
    rect(img, 4, 2, 43, 13, DOUT)
    tw = text_width("VAULT", WEST)
    text(img, 24 - tw // 2, 3, "VAULT", GOLD[2], WEST, shadow=GOLD[0])
    return img


def lift_sign():
    img = canvas(5, 2)
    board(img, 0, 1, 39, 14, TEAL[1], TEAL[2], TEAL[0], DOUT)
    text(img, 4, 3, "LIFT", WHITE, WEST, shadow=DOUT)
    for rows, y in (((0, 1), 3), ((1, 0), 9)):
        for i in range(3):
            k = i if rows[0] == 0 else 2 - i
            hline(img, 34 - k, 34 + k, y + i, GOLD[2])
    return img


def up_sign():
    img = canvas(3, 2)
    board(img, 1, 0, 22, 15, GOLD[1], GOLD[2], GOLD[0], DOUT)
    for i in range(6):
        hline(img, 11 - i, 12 + i, 3 + i, DOUT)
    rect(img, 9, 9, 14, 12, DOUT)
    return img


def exit_sign():
    img = canvas(5, 2)
    board(img, 0, 1, 39, 14, RED[1], RED[1], RED[0], DOUT)
    arrow(img, 3, 4, "up", GOLD[2], DOUT)
    text(img, 13, 4, "TOWN", CREAM, FONT5, shadow=DOUT)
    return img


def ladder():
    img = canvas(2, 4)
    for x0 in (2, 11):
        beam(img, x0, 0, x0 + 2, 31, DWOOD)
        vline(img, x0 - 1, 0, 31, DOUT)
        vline(img, x0 + 3, 0, 31, DOUT)
    for y in (2, 10, 18, 26):
        hline(img, 5, 10, y - 1, DOUT)
        hline(img, 5, 10, y, DWOOD[3])
        hline(img, 5, 10, y + 1, DWOOD[2])
        hline(img, 5, 10, y + 2, DOUT)
    return img


def pipe():
    img = canvas(4, 2)
    for y, c in zip(range(4, 12), (STL[1], STL[2], STL[2], STL[1], STL[1], STL[1], STL[0], STL[0])):
        hline(img, 0, 31, y, c)
    hline(img, 0, 31, 3, DOUT)
    hline(img, 0, 31, 12, DOUT)
    rect(img, 12, 2, 17, 13, DOUT)
    rect(img, 13, 3, 16, 12, STL[1])
    vline(img, 13, 3, 12, STL[2])
    vline(img, 16, 3, 12, STL[0])
    for y in (4, 11):
        dot(img, 14, y, DOUT)
    for x, y in ((24, 9), (25, 9), (25, 10), (26, 10), (3, 8), (4, 8)):
        dot(img, x, y, DWOOD[2])
    return img


def mushrooms():
    img = canvas(2, 2)
    for x, y, r, ramp in ((5, 7, 4.8, MAG), (12, 11, 3.4, CYAN), (2, 13, 2, CYAN)):
        m = canvas(2, 2)
        rect(m, int(x) - 1, int(y), int(x), 15, STL[2])
        vline(m, int(x), int(y) + 1, 15, STL[1])
        for yy in range(int(y - r), int(y) + 2):
            for xx in range(16):
                if ((xx + 0.5 - x) / r) ** 2 + ((yy + 0.5 - y - 1) / (r * 0.9)) ** 2 <= 1:
                    dot(m, xx, yy, ramp[1])
        hline(m, int(x - r + 1), int(x + r - 2), int(y) + 1, ramp[0])
        dot(m, int(x - r / 2), int(y - r / 2), WHITE)
        dot(m, int(x - r / 2) + 1, int(y - r / 2), ramp[2])
        dot(m, int(x + 1), int(y - 1), ramp[2])
        outline(m, DOUT)
        blit(img, m, 0, 0)
    return img


def cart_wreck():
    img = canvas(4, 2)
    # The cart tipped on its nose, a wheel off, ore spilt.
    poly(img, [(3, 3), (20, 7), (17, 14), (6, 13)], DWOOD[2])
    line(img, 4, 4, 19, 8, DWOOD[3])
    line(img, 4, 8, 18, 11, STL[1])
    line(img, 6, 13, 17, 14, DWOOD[1])
    line(img, 10, 6, 9, 12, DWOOD[1])
    line(img, 15, 7, 13, 13, DWOOD[1])
    outline(img, DOUT)
    for cx, cy, c in ((22, 13, GOLD[1]), (25, 14, GOLD[0]), (20, 14, GOLD[2]), (24, 11, GOLD[1]), (19, 6, GOLD[1]), (16, 5, GOLD[0])):
        lump = canvas(4, 2)
        disc(lump, cx, cy, 2, c)
        dot(lump, cx - 1, cy - 1, GOLD[2])
        outline(lump, DOUT)
        blit(img, lump, 0, 0)
    wheel = canvas(4, 2)
    disc(wheel, 27.5, 8.5, 3.8, STL[0])
    disc(wheel, 27.5, 8.5, 2.2, STL[1])
    dot(wheel, 27, 8, STL[2])
    outline(wheel, DOUT)
    blit(img, wheel, 0, 0)
    disc(img, 6, 13.5, 2.4, STL[0])
    dot(img, 5, 13, STL[2])
    return img


def vault_wall():
    img = canvas(8, 8)
    d = C("#6c5c94")
    rect(img, 0, 0, 63, 63, DBACK[3])
    for py in (0, 32):
        for px_ in (0, 32):
            rect(img, px_, py, px_ + 31, py + 31, DBACK[2])
            rect(img, px_ + 2, py + 2, px_ + 29, py + 29, DBACK[3])
            hline(img, px_ + 2, px_ + 29, py + 2, DBACK[4])
            vline(img, px_ + 2, py + 2, py + 29, DBACK[4])
            rect(img, px_ + 6, py + 6, px_ + 25, py + 25, DBACK[2])
            rect(img, px_ + 7, py + 7, px_ + 25, py + 25, DBACK[3])
            for rx, ry in ((4, 4), (27, 4), (4, 27), (27, 27), (15, 4), (4, 15), (27, 15), (15, 27)):
                dot(img, px_ + rx, py + ry, d)
                dot(img, px_ + rx + 1, py + ry + 1, DOUT)
    # Gold girders between the panels.
    for k in (0, 32):
        rect(img, 0, k, 63, k + 1, GOLD[0])
        hline(img, 0, 63, k, GOLD[1])
        hline(img, 0, 63, (k + 63) % 64, DOUT)
    for k in (0, 32):
        vline(img, k, 0, 63, GOLD[0])
        for y in (0, 1, 32, 33):
            dot(img, k, y, GOLD[1])
    for k in (0, 32):
        for j in (0, 32):
            rect(img, j, k, j + 2, k + 2, GOLD[1])
            dot(img, j, k, GOLD[2])
            dot(img, j + 2, k + 2, DOUT)
    # An embossed Bitcoin medallion in two of the panels.
    for px_, py in ((0, 0), (32, 32)):
        disc(img, px_ + 16, py + 16, 7.6, GOLD[0])
        disc(img, px_ + 15.5, py + 15.5, 6.4, DBACK[4])
        bitcoin(img, px_ + 13, py + 12, GOLD[1])
    # Vent slots in the others.
    for px_, py in ((32, 0), (0, 32)):
        for y in (12, 16, 20):
            hline(img, px_ + 11, px_ + 20, py + y, DOUT)
            hline(img, px_ + 11, px_ + 20, py + y + 1, d)
    return img


def coin(img, x, y):
    c = canvas(1, 1)
    oval(c, 3.5, 3, 3.6, 2.2, GOLD[1])
    hline(c, 2, 4, 2, GOLD[2])
    hline(c, 2, 5, 4, GOLD[0])
    outline(c, DOUT)
    blit(img, c, x, y)


def coin_pile():
    img = canvas(6, 3)
    for y in range(24):
        for x in range(48):
            h = 19 * max(0, 1 - ((x - 24) / 23.0) ** 2) ** 0.8
            if 23 - y < h:
                dot(img, x, y, GOLD[0])
    outline(img, DOUT)
    rng = random.Random(8)
    spots = []
    for y in range(6, 20, 2):
        for x in range(2, 42, 5):
            xx, yy = x + rng.randrange(-1, 3), y + rng.randrange(-1, 2)
            h = 19 * max(0, 1 - ((xx + 3 - 24) / 22.0) ** 2) ** 0.8
            if 23 - (yy + 2) < h - 1:
                spots.append((xx, yy))
    for x, y in spots:
        coin(img, x, y)
    for x, y in ((1, 19), (40, 19), (9, 20), (20, 19), (31, 20)):
        coin(img, x, y)
    # A big coin standing, two gems and glints.
    disc(img, 24, 8, 6.5, DOUT)
    disc(img, 24, 8, 5.5, GOLD[1])
    disc(img, 23.5, 7.5, 4, GOLD[2])
    bitcoin(img, 21, 4, GOLD[0])
    for gx, gy, c in ((10, 14, RED[1]), (36, 13, STL[2])):
        poly(img, [(gx - 3, gy), (gx - 1, gy - 2), (gx + 2, gy - 2), (gx + 4, gy), (gx, gy + 4)], c)
        dot(img, gx - 1, gy - 1, WHITE)
        for dx, dy in ((-4, 0), (-2, -3), (3, -3), (5, 0), (0, 5), (-1, -3), (0, -3), (1, -3), (2, 3), (-2, 3), (4, 1), (-3, 1)):
            dot(img, gx + dx, gy + dy, DOUT)
    sparkle(img, 33, 6)
    sparkle(img, 13, 8)
    return img


def pickaxe_rack():
    img = canvas(3, 3)
    beam(img, 1, 13, 22, 15, DWOOD)
    for x in (1, 21):
        beam(img, x, 10, x + 1, 23, DWOOD)
    outline(img, DOUT)
    for cx in (7, 16):
        p = canvas(3, 3)
        beam(p, cx - 1, 4, cx, 21, DWOOD)
        for dx, dy in ((-5, 6), (-4, 5), (-3, 3), (-2, 2), (-1, 2), (0, 2), (1, 2), (2, 3), (3, 5), (4, 6)):
            dot(p, cx + dx, dy - 1, STL[2])
            dot(p, cx + dx, dy, STL[1])
        rect(p, cx - 1, 1, cx, 3, STL[0])
        outline(p, DOUT)
        blit(img, p, 0, 0)
    for x in (4, 12, 19):
        dot(img, x, 14, STL[2])
    return img


def skull():
    img = canvas(2, 2)
    disc(img, 8, 8.5, 5.5, CREAM)
    rect(img, 5, 11, 11, 15, CREAM)
    for x0 in (4, 9):
        rect(img, x0, 8, x0 + 2, 10, DOUT)
        dot(img, x0 + 1, 9, RED[1])
    dot(img, 7, 12, DOUT)
    dot(img, 8, 11, DOUT)
    for x in (6, 8, 10):
        vline(img, x, 14, 15, DOUT)
    hline(img, 11, 12, 13, DWOOD[3])
    dot(img, 12, 6, DWOOD[3])
    dot(img, 13, 8, DWOOD[3])
    hline(img, 6, 8, 4, WHITE)
    outline(img, DOUT)
    return img


def lift_cable():
    img = canvas(2, 4)
    for x in (3, 11):
        for y in range(32):
            k = y % 8
            if k in (0, 5):
                hline(img, x, x + 1, y, STL[1])
            elif k in (1, 2, 3, 4):
                dot(img, x - (1 if k in (2, 3) else 0), y, STL[1])
                dot(img, x + 1 + (1 if k in (2, 3) else 0), y, STL[0])
            else:
                dot(img, x, y, STL[2])
                dot(img, x + 1, y, STL[1])
    outline(img, DOUT)
    for x in range(16):
        for y, src in ((0, 8), (31, 23)):
            img.putpixel((x, y), img.getpixel((x, src)))
    return img


def stalagmite():
    img = canvas(2, 3)
    for tipx, top, halfw in ((6, 2, 5), (12, 12, 3)):
        s = canvas(2, 3)
        for y in range(top, 24):
            k = (y - top) / (23 - top)
            w = max(0, round(halfw * k ** 0.85))
            hline(s, tipx - w, tipx + w, y, DROCK[2])
            if w:
                hline(s, tipx + 1, tipx + w, y, DROCK[1])
                dot(s, tipx - w + 1, y, DROCK[3])
            if (y + tipx) % 6 == 0:
                hline(s, tipx - w, tipx + w, y, DROCK[0])
        dot(s, tipx, top, DCAP[2])
        dot(s, tipx, top + 1, DCAP[1])
        outline(s, DOUT)
        blit(img, s, 0, 0)
    return img


def roots():
    img = canvas(3, 2)
    for pts in ([(2, 0), (3, 5), (1, 9), (2, 13)], [(7, 0), (9, 4), (8, 8), (11, 12), (10, 15)], [(14, 0), (13, 6), (16, 9)],
                [(20, 0), (19, 3), (21, 7), (19, 11)], [(8, 5), (5, 8)], [(20, 6), (23, 9)], [(13, 4), (11, 6)]):
        for a, b in zip(pts, pts[1:]):
            line(img, a[0], a[1], b[0], b[1], DWOOD[2])
            line(img, a[0] + 1, a[1], b[0] + 1, b[1], DWOOD[1])
    hline(img, 0, 23, 0, DWOOD[0])
    for x, y in ((2, 14), (10, 15), (19, 12), (16, 10)):
        dot(img, x, min(15, y), DWOOD[3])
    return img


# --------------------------------------------------------------------------------------
# The sheets.

def surface_sheet():
    sh = Sheet("satoshi-day", "Satoshi Canyon by day", terrain("satoshi-day"), base_collision("satoshi-canyon"), PAL)
    back = "Back wall"
    sh.add("rail", rail_stamp(WOOD, OUT), "metal", "a rail laid on the ground: put it in the row just above the floor", repeat="x")
    sh.add("trestle", trestle_stamp(WOOD, OUT), "wood", "wooden bridge supports; Back wall, stack them under a bridge", layer=back, repeat="xy")
    sh.add("cable", cable_stamp(OUT, STL[1]), "metal", "thin tram cable (y 3-4 of its row), lines up with cable-post's top row", layer=back, repeat="x")
    sh.add("cable-post", cable_post(), "metal", "tram cable post with a pulley; its top row is the cable's row; bottom on the ground", layer=back)
    sh.add("saloon-sign", saloon_sign(), "sign", "SALOON board 12x3, over the swing doors")
    sh.add("bank-sign", bank_sign(), "sign", "BANK board with a gold coin")
    sh.add("sheriff-sign", sheriff_sign(), "sign", "SHERIFF board with a star")
    sh.add("jail-sign", jail_sign(), "sign", "JAIL board")
    sh.add("store-sign", store_sign(), "sign", "SUPPLIES board")
    sh.add("hotel-sign", hotel_sign(), "sign", "HOTEL board")
    sh.add("swing-doors", swing_doors(), "sign", "saloon batwing doors in a dark doorway; bottom on the boardwalk", layer=back)
    sh.add("window-lit", window_lit(), "wood", "warm lit window with red curtains", layer=back)
    sh.add("window-shutter", window_shutter(), "metal", "window with red shutters and a flower box", layer=back)
    sh.add("porch-post", porch_post(), "wood", "turned porch post, stack downwards", repeat="y")
    sh.add("awning", awning(), "wood", "red and cream striped awning; empty collision (give row 0 a one-way override to make it a ledge)", repeat="x")
    sh.add("railing", railing(), "wood", "balcony railing; bottom row sits on the walkway", repeat="x")
    sh.add("roof-trim", roof_trim(), "wood", "scalloped eave trim for the top of a facade", repeat="x")
    sh.add("barrel", barrel(), "wood", "barrel")
    sh.add("crate-pile", crate_pile(), "wood", "three stacked crates (decor, not the breakable blocks)")
    sh.add("hitch-post", hitch_post(), "wood", "hitching rail with a looped rope")
    sh.add("wagon-wheel", wagon_wheel(), "wood", "wagon wheel leaning on a wall")
    sh.add("cactus-tall", cactus_tall(), "rock", "saguaro 3x6, in flower; bottom on the ground")
    sh.add("cactus-small", cactus_small(), "rock", "small saguaro")
    sh.add("cactus-flower", cactus_flower(), "rock", "prickly pear with pink blooms")
    sh.add("tombstone", tombstone(), "rock", "RIP headstone with grass")
    sh.add("grave-cross", grave_cross(), "wood", "wooden cross with a hat on it, over a mound")
    sh.add("fence", fence(), "wood", "ranch fence", repeat="x")
    sh.add("cow-skull", cow_skull(), "rock", "bleached longhorn skull")
    sh.add("sign-mine", direction_sign(5, "MINE", "down", WOOD[2], WOOD[3], WOOD[1], CREAM), "sign", "MINE + down arrow on a post")
    sh.add("sign-eagle", direction_sign(6, "EAGLE", "left", TEAL[1], TEAL[2], TEAL[0], WHITE), "sign", "EAGLE + left arrow on a post")
    sh.add("sign-jail-way", direction_sign(6, "JAIL", "right", RED[1], RED[1], RED[0], CREAM), "sign", "JAIL + right arrow on a post")
    sh.add("sign-town", direction_sign(6, "GULCH", "none", GOLD[1], GOLD[2], GOLD[0], RED[0]), "sign", "GULCH town name board on a post")
    sh.add("wanted", wanted(), "sign", "WANTED poster (a masked bear)")
    sh.add("jail-bars", jail_bars(), "metal", "barred jail window in a stone surround", layer=back)
    sh.add("windmill-tower", windmill_tower(), "metal",
           "lattice tower; place a 'windmill' entity (the wheel head) at pixel x = left + 16, y = top + 6", layer=back)
    sh.add("water-tank", water_tank(), "metal", "great water tank with a Bitcoin roundel; stand it on tower-legs", layer=back)
    sh.add("tower-legs", tower_legs(), "wood", "legs and braces under water-tank (same column), stack downwards", layer=back, repeat="y")
    sh.add("headframe", headframe(), "metal", "mine headframe with pulley wheel, ore bucket and pennant; bottom on the ground", layer=back)
    sh.add("rope-rail", rope_rail(), "wood", "rope handrail for bridges: put it in the two rows above the deck", repeat="x")
    sh.add("eagle-nest", eagle_nest(), "sign", "twig nest with eggs (one golden) and a feather; bottom on the ledge")
    sh.add("rock-spire", rock_spire(), "rock", "hoodoo rock spire; bottom on the ground", layer=back)
    sh.add("dry-bush", dry_bush(), "wood", "dry bush")
    sh.add("flowers", flowers(), "rock", "desert flowers, in the row above the ground")
    sh.add("grass", grass(), "rock", "grass tuft, in the row above the ground")
    sh.add("chimney", chimney(), "rock", "brick chimney for a roof")
    sh.add("banner", banner(), "rock", "bunting with little Bitcoin flags, strung between buildings", repeat="x")
    sh.add("river", river(True), "water", "river surface: hazard (the logic treats it as deadly water)",
           coll={(r, c): "hazard" for r in range(2) for c in range(4)}, repeat="x")
    sh.add("river-deep", river(False), "water", "deep water under the river row; repeats both ways, no collision of its own", repeat="xy")
    # Extras beyond the contract: the other two paint colours for facades.
    for colour in ("teal", "red"):
        sh.add(f"wall-{colour}", planked_wall(colour), "paint", f"{colour} plank facade (like the cream 'back' block)", layer=back, repeat="xy")
        sh.add(f"wall-{colour}-alt", planked_wall(colour, 1), "paint", f"{colour} plank facade, knotted variant", layer=back, repeat="xy")
        sh.add(f"wall-{colour}-window", window_block(colour), "paint", f"sash window in the {colour} facade", layer=back)
    for run, up in ((2, True), (6, True), (3, False)):
        name = f"cable-{'u' if up else 'd'}{run}"
        sh.add(name, slant_cable_stamp(OUT, STL[1], run, up), "metal",
               f"tram cable {'climbing' if up else 'falling'} a tile every {run} tiles", layer=back)
    return sh


def deep_sheet():
    sh = Sheet("satoshi-deep", "Satoshi Canyon mine", terrain("satoshi-deep"), base_collision("satoshi-mine"), PAL)
    back = "Back wall"
    hazard = lambda w, h: {(r, c): "hazard" for r in range(h) for c in range(w)}  # noqa: E731
    sh.add("rail", rail_stamp(DWOOD, DOUT), "dwood", "mine rail: put it in the row just above the floor", repeat="x")
    sh.add("trestle", trestle_stamp(DWOOD, DOUT), "dwood", "timber bridge supports", layer=back, repeat="xy")
    sh.add("support-post", support_post(), "dwood", "mine timber upright with iron bands, stack downwards", layer=back, repeat="y")
    sh.add("support-beam", support_beam(), "dwood", "mine timber crossbeam", layer=back, repeat="x")
    sh.add("lantern", lantern(), "dwood", "hanging lantern with a warm halo; its top row hangs from the ceiling")
    sh.add("crystal-blue", crystal_big(CYAN), "crystal", "cyan crystal cluster; bottom on the floor")
    sh.add("crystal-pink", crystal_big(MAG), "crystal", "pink crystal cluster; bottom on the floor")
    sh.add("crystal-small", crystal_small(), "crystal", "small mixed crystals")
    sh.add("gold-vein", gold_vein(), "gold", "gold vein breaking out of the rock (over a wall)", layer=back)
    sh.add("lava", lava(True), "lava", "lava surface: hazard", coll=hazard(4, 2), repeat="x")
    sh.add("lava-deep", lava(False), "lava", "lava under the surface row; repeats both ways, no collision", repeat="xy")
    sh.add("pool", pool(), "pool", "cave pool: hazard (deadly water)", coll=hazard(4, 2), repeat="x")
    sh.add("sign-l1", level_sign("L1", TEAL[1], TEAL[2], TEAL[0]), "dsign", "L1 painted board")
    sh.add("sign-l2", level_sign("L2", RED[1], RED[1], RED[0]), "dsign", "L2 painted board")
    sh.add("sign-l3", level_sign("L3", DWOOD[2], DWOOD[3], DWOOD[1]), "dsign", "L3 painted board")
    sh.add("sign-vault", vault_sign(), "dsign", "VAULT gold board")
    sh.add("sign-lift", lift_sign(), "dsign", "LIFT board with up and down marks")
    sh.add("sign-up", up_sign(), "dsign", "up arrow board")
    sh.add("sign-exit", exit_sign(), "dsign", "TOWN + up arrow board")
    sh.add("ladder", ladder(), "dwood", "ladder (decor only: no climbing), stack downwards", layer=back, repeat="y")
    sh.add("pipe", pipe(), "vault", "steel pipe with a flange", layer=back, repeat="x")
    sh.add("mushrooms", mushrooms(), "crystal", "glowing mushrooms; bottom on the floor")
    sh.add("cart-wreck", cart_wreck(), "dwood", "tipped mine cart with spilt gold")
    sh.add("vault-wall", vault_wall(), "vault", "riveted gold-and-steel vault wall; Back wall, repeats both ways", layer=back, repeat="xy")
    sh.add("coin-pile", coin_pile(), "dwood", "heap of coins and gems; bottom on the floor")
    sh.add("pickaxe-rack", pickaxe_rack(), "dwood", "rack with two pickaxes")
    sh.add("skull", skull(), "dwood", "a skull")
    sh.add("cable", cable_stamp(DOUT, STL[1]), "vault", "thin cable (y 3-4 of its row)", layer=back, repeat="x")
    sh.add("lift-cable", lift_cable(), "vault", "two lift chains, stack downwards", layer=back, repeat="y")
    sh.add("stalagmite", stalagmite(), "drock", "stalagmite; bottom on the floor")
    sh.add("roots", roots(), "dwood", "roots hanging from a ceiling (its top row against the rock)")
    return sh


PAL["gold"] = [DOUT, *GOLD, WHITE, DROCK[0], DROCK[1]]

# Collision of tiles 0-159: exactly the first satoshi tilesets'.


def base_collision(src):
    coll = json.loads((STUDIO_TS / f"{src}.json").read_text())["collision"]
    return {int(k): v for k, v in coll.items() if int(k) < 160}


def tileset_doc(sh):
    return {"version": 1, "name": sh.name, "image": f"generated/tilesets/{sh.id}.png",
            "collision": {str(k): v for k, v in sorted(sh.coll.items()) if v != "empty"}}


BASE_NOTES = {
    "satoshi-day": "Daytime canyon: warm terracotta strata with a sandy lit cap (value: front mid and saturated, back "
                   "walls pale). back / back-alt (104-107,120-123) are cream painted planks, window (108,109,124,125) a "
                   "sash window in them (opaque), back-shadow the shade under eaves. Stamps wall-teal / wall-red (+ -alt, "
                   "-window) give other facade colours. platform = one-way plank deck (rows 6-15 below it are only "
                   "struts at the ends). spikes = sharp red rock (hazard). tuft = dry grass, flower = desert bloom, torch = "
                   "lantern post, vine = hanging green creeper. Suggested dimLevel 0-1.",
    "satoshi-deep": "Mine and vault: mauve-brown cobbles with a lantern-gold lit cap against a dim blue-violet back wall. "
                    "back-alt has crystal glints, window is a timbered niche with a lantern, back-shadow darker. spikes = "
                    "cyan/pink crystal spikes (hazard). tuft = crystals, flower = glow mushrooms, torch = wall torch, vine = "
                    "roots. Suggested dimLevel 0-2.",
}


def check_layout(sh):
    expected = {*range(0, 72), *range(80, 88), 145, 146, 150, 151, 152, 153}
    solid = {k for k, v in sh.coll.items() if k < 160 and v == "solid"}
    assert solid == expected, (sh.id, sorted(solid ^ expected))
    assert {k for k, v in sh.coll.items() if k < 160 and v == "oneway"} == set(range(72, 78))
    # Solid tiles must not be see-through except at the rounded corners and ragged undersides.
    for t in sorted(solid):
        cell = sh.img.crop((t % COLS * T, t // COLS * T, t % COLS * T + T, t // COLS * T + T))
        holes = sum(1 for p in cell.get_flattened_data() if not p[3])
        assert holes <= 14, (sh.id, t, holes)


def main():
    force = "--force" in sys.argv
    docs_dir = Path(sys.argv[sys.argv.index("--docs") + 1]) if "--docs" in sys.argv else None
    contact = Path(sys.argv[sys.argv.index("--contact") + 1]) if "--contact" in sys.argv else None
    sheets = [surface_sheet(), deep_sheet()]
    manifest = {
        "about": "Satoshi Canyon by day (level 5 redesign): decor stamps appended under tiles 0-159 of each tileset. "
                 "A stamp's tile at (row r, col c) is tile + r*16 + c (16 columns). Room cells store tile+1. "
                 "'blank' lists stamp cells that are fully transparent: leave them empty (0) in rooms. "
                 "Stamps go on the Ground layer unless 'layer' says otherwise; collision lists the tiles that are not empty. "
                 "'repeat' stamps tile seamlessly in that direction. 'duplicates' maps a tile to an identical earlier tile "
                 "with the same collision: a room builder may use the earlier one to spend fewer of the 1024 tiles. "
                 "Made by tools/satoshi-canyon/draw-day-tiles.py.",
        "block_layout": {
            "note": "Tiles 0-159 keep the tilegen layout (8x5 blocks of 16 px). Block (col c, row r): TL=(2r)*16+2c, "
                    "TR=TL+1, BL=TL+16, BR=TL+17. Collision of 0-159 is that of the first satoshi tilesets.",
            "rows": BLOCK_LAYOUT,
            "collision": "solid 0-71, 80-87, 145, 146, 150-153; oneway 72-77; hazard 78, 79, 94, 95; slope-up 129, 144; slope-down 130, 147; "
                         "slope-up-low 134, 148; slope-up-high 135, 149; slope-down-high 136, 154; slope-down-low 137, 155",
        },
        "tilesets": {},
    }
    GEN_TS.mkdir(parents=True, exist_ok=True)
    for sh in sheets:
        sh.layout()
        check_layout(sh)
        pals, tile_pals = pack(sh.img)
        assert len(tile_pals) <= 1024, (sh.id, len(tile_pals))
        # Identical tiles (pixels and collision), for builders that want to save tiles.
        first, dup = {}, {}
        for t in range(len(tile_pals)):
            cell = sh.img.crop((t % COLS * T, t // COLS * T, t % COLS * T + T, t // COLS * T + T))
            if not any(p[3] for p in cell.get_flattened_data()):
                continue
            key = (cell.tobytes(), sh.coll.get(t, "empty"))
            if key in first:
                dup[str(t)] = first[key]
            else:
                first[key] = t
        stamp_cells = sum(s["w"] * s["h"] - len(s.get("blank", [])) for s in sh.stamps)
        entry = {"image": f"generated/tilesets/{sh.id}.png", "source": "satoshi-canyon" if sh.id == "satoshi-day" else "satoshi-mine",
                 "columns": COLS, "tiles": len(tile_pals), "palettes": len(pals), "distinct_tiles": len(first),
                 "base": BASE_NOTES[sh.id], "stamps": sh.stamps, "duplicates": dup}
        manifest["tilesets"][sh.id] = entry
        print(f"{sh.id}: {sh.img.width}x{sh.img.height}, {len(tile_pals)} tiles ({len(first)} distinct, stamp cells {stamp_cells}), "
              f"{len(pals)} palettes {[len(p) for p in pals]}, {len(sh.stamps)} stamps")
        if contact:
            contact.mkdir(parents=True, exist_ok=True)
            contact_sheet([(sh.id, sh.img)], scale=4, bg=(100, 96, 128, 255), width=sh.img.width * 4 + 16).save(contact / f"{sh.id}.png")
            base = sh.img.crop((0, 0, 128, 80))
            contact_sheet([(sh.id + " blocks", base)], scale=8, width=1040).save(contact / f"{sh.id}-blocks.png")
            contact_sheet([(s["name"], stamp_image(sh, s)) for s in sh.stamps], scale=4,
                          bg=(150, 200, 245, 255) if sh.id == "satoshi-day" else (60, 48, 92, 255)).save(contact / f"{sh.id}-stamps.png")
            sh.img.save(contact / f"{sh.id}-raw.png")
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
    path = GEN_TS / "satoshi-day-manifest.json"
    if path.exists() and not force:
        print(f"  {path.relative_to(PROJECT)}: already there, left as it is")
        return
    path.write_text(json.dumps(manifest, indent=1) + "\n")
    print("wrote", path)


def stamp_image(sh, s):
    c, r = s["tile"] % COLS, s["tile"] // COLS
    return sh.img.crop((c * T, r * T, (c + s["w"]) * T, (r + s["h"]) * T))


if __name__ == "__main__":
    main()
