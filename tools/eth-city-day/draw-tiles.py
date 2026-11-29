#!/usr/bin/env python3
"""Ethereum City by day: the terrain and the sky of level 4's daytime redesign.

Writes (first-pass art, Pillow only, deterministic, nothing random without a seed):
  project/generated/backgrounds/eth-day-sky.png       256x160 opaque sky (parallax 0,0)
  project/generated/backgrounds/eth-day-skyline.png   256x160 hazy daylight Manhattan (parallax 20,0)
  project/generated/tilesets/eth-office-day.png       wormhole-hq recoloured for daylight + office decor
  project/generated/tilesets/eth-brownstone-day.png   eth-brownstone in the sun + street decor
  project/generated/tilesets/eth-skyscraper-day.png   eth-skyscraper as a bright lobby + office decor
  project/generated/tilesets/eth-underground.png      eth-subway as a clean NYC subway + subway decor
                                                       + the Solana Trenches sewer rows (448-591) as-is
  project/generated/tilesets/eth-day-manifest.json    every decor stamp and the sewer index map
  (with --docs DIR) DIR/<id>.json                     the four tileset documents (image + collision),
                                                       to hand to the studio's write_document

Tiles 0-159 of each tileset keep the tilegen block layout of their source sheet, pixel for
pixel where it matters, so existing collision and the room builder's autotile stay valid.
Decor stamps are appended below, packed first-fit 16 tiles wide; the manifest gives each
one's top-left tile index, size in tiles, collision and the cells that are blank.

Every tileset is checked with a copy of the build's palette packer (gba-studio codegen
image.rs `tileset`): at most 15 colours per tile, and the palettes it would make.

    python3 tools/eth-city-day/draw-tiles.py [--docs DIR]
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
GEN_TS = PROJECT / "generated" / "tilesets"
GEN_BG = PROJECT / "generated" / "backgrounds"
STUDIO_TS = PROJECT / "studio" / "tilesets"
T = 8
COLS = 16


# --------------------------------------------------------------------------------------
# Colours. Every colour is snapped to the GBA's 5 bits a channel, so the PNG shows exactly
# what the console will.

def snap(v):
    v5 = v >> 3
    return (v5 << 3) | (v5 >> 2)


def C(h):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (snap(r), snap(g), snap(b), 255)


CLEAR = (0, 0, 0, 0)
NAVY = C("#1e1a3e")
WHITE = C("#ffffff")
CREAM = C("#fff2d6")
TEAL = [C("#0e7c84"), C("#22c0b4"), C("#86f2dc")]
PINK = [C("#a8286c"), C("#f2559a"), C("#ffa4cc")]
YEL = [C("#d08a10"), C("#ffc824"), C("#fff28a")]
VIO = [C("#4a2ea0"), C("#7f5cf0"), C("#bcaaff")]
RED = [C("#a01830"), C("#e83440")]
SKY = [C("#4a9cf0"), C("#9ad8ff")]
GRN = [C("#1c6c3c"), C("#3aac48"), C("#94e454")]
BRN = [C("#6c3a2a"), C("#ac6a3a"), C("#e0a868")]
STL = [C("#4c5a80"), C("#8a9cc4"), C("#c8d8ee")]
TERRA = C("#d86a40")
CONCRETE = C("#d4ccc0")
ASPHALT = C("#4e4c68")

# Design palettes: each decor stamp is drawn with the colours of one, so a stamp's tiles
# always fit one hardware palette and the tileset's palette count stays predictable.
PAL = {
    "funk": [NAVY, WHITE, CREAM, *TEAL, *PINK, *YEL, VIO[0], VIO[1], RED[1]],
    "nature": [NAVY, WHITE, *GRN, BRN[0], BRN[1], *STL, *SKY, *RED, YEL[1]],
    "city": [NAVY, WHITE, *VIO, *STL, BRN[0], BRN[1], GRN[1], GRN[2], ASPHALT, CONCRETE, YEL[1]],
    "office": [NAVY, WHITE, *STL, *BRN, *GRN, RED[1], *SKY, TERRA],
    "brand": [NAVY, WHITE, *YEL, BRN[0], BRN[1], *VIO, *PINK, GRN[1], CREAM],
    "subsign": [NAVY, WHITE, CREAM, *VIO, *TEAL, PINK[1], PINK[2], YEL[1], YEL[2], GRN[1], RED[1]],
    "subgear": [NAVY, WHITE, *STL, TEAL[1], VIO[1], BRN[0], BRN[1], *YEL, GRN[1], RED[1], C("#2c2a50")],
}
# The subway's glazed wall tile (also redrawn into the back blocks of eth-underground).
SUB_TILE = [C("#f6eedc"), C("#ffffff"), C("#d2c6b4"), C("#b4a894")]  # face, glaze, grout, deep grout
SUB_SHADE = [C("#d2c6b4"), C("#e6dccb"), C("#b4a894"), C("#9a8e7c")]
PAL["subwall"] = [*SUB_TILE, SUB_SHADE[1], SUB_SHADE[3], TEAL[1], TEAL[2], VIO[0], VIO[1], NAVY]
for _name, _pal in PAL.items():
    assert len(set(_pal)) == len(_pal) <= 15, (_name, len(_pal))


def bgr(c):
    return (c[0] >> 3) | ((c[1] >> 3) << 5) | ((c[2] >> 3) << 10)


# --------------------------------------------------------------------------------------
# The build's palette packer (gba-studio codegen/src/image.rs `tileset` and `background`).

def pack(img):
    """(palettes, palette of each tile) as the build sorts them, or raises."""
    img = img.convert("RGBA")
    w, h = img.size
    assert w % T == 0 and h % T == 0, img.size
    px = img.load()
    pals, tile_pals = [], []
    for ty in range(h // T):
        for tx in range(w // T):
            cols = sorted({bgr(px[x, y]) for y in range(ty * T, ty * T + T) for x in range(tx * T, tx * T + T) if px[x, y][3] >= 128})
            if len(cols) > 15:
                raise ValueError(f"tile {ty * (w // T) + tx} has {len(cols)} colours")
            best, miss = None, None
            for i, p in enumerate(pals):
                m = sum(1 for c in cols if c not in p)
                if len(p) + m <= 15 and (miss is None or m < miss):
                    best, miss = i, m
            if best is None:
                if len(pals) == 16:
                    raise ValueError(f"tile {ty * (w // T) + tx} needs a 17th palette")
                pals.append([])
                best = len(pals) - 1
            for c in cols:
                if c not in pals[best]:
                    pals[best].append(c)
            tile_pals.append(best)
    return pals, tile_pals


def picture_cost(img):
    """Distinct tiles and palettes of an image used as a room background."""
    pals, tile_pals = pack(img)
    img = img.convert("RGBA")
    w, _ = img.size
    px = img.load()
    seen = set()
    for t, p in enumerate(tile_pals):
        tx, ty = t % (w // T), t // (w // T)
        pal = pals[p]
        key = (p, tuple((pal.index(bgr(px[x, y])) + 1) if px[x, y][3] >= 128 else 0
                        for y in range(ty * T, ty * T + T) for x in range(tx * T, tx * T + T)))
        seen.add(key)
    return len(seen), max(1, len(pals))


# --------------------------------------------------------------------------------------
# Pixel helpers.

def canvas(w, h):
    """A transparent stamp of w x h tiles."""
    return Image.new("RGBA", (w * T, h * T), CLEAR)


def rect(img, x0, y0, x1, y1, c):
    if x1 < x0 or y1 < y0:
        return
    ImageDraw.Draw(img).rectangle([x0, y0, x1, y1], fill=c)


def dot(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), c)


def hline(img, x0, x1, y, c):
    rect(img, min(x0, x1), y, max(x0, x1), y, c)


def vline(img, x, y0, y1, c):
    rect(img, x, min(y0, y1), x, max(y0, y1), c)


def disc(img, cx, cy, r, c):
    """A filled pixel circle, centre and radius in pixels (halves allowed)."""
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                dot(img, x, y, c)


def poly(img, pts, c):
    ImageDraw.Draw(img).polygon(pts, fill=c)


def outline(img, c=NAVY, diagonal=False):
    """Draws c on every clear pixel that touches the shape (4-way, or 8-way)."""
    w, h = img.size
    px = img.load()
    out = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3]:
                continue
            nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
            if diagonal:
                nb += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
            for dx, dy in nb:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] and px[nx, ny] != c:
                    out.append((x, y))
                    break
    for p in out:
        px[p] = c
    return img


def colours_of(img):
    return {p for p in img.get_flattened_data() if p[3]}


# Fonts: a 5x7 for signs and a 3x5 for small print. '#' is ink.
FONT5 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    " ": ["....."] * 7,
}
FONT3 = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"], "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."], "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "Z": ["###", "..#", ".#.", "#..", "###"],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"], "3": ["##.", "..#", ".#.", "..#", "##."],
    "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "##.", "..#", "##."],
    "6": [".##", "#..", "###", "#.#", "###"], "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"], "9": ["###", "#.#", "###", "..#", "##."],
    "!": [".#.", ".#.", ".#.", "...", ".#."], "?": ["##.", "..#", ".#.", "...", ".#."],
    ".": ["...", "...", "...", "...", ".#."], "%": ["#.#", "..#", ".#.", "#..", "#.#"],
    "+": ["...", ".#.", "###", ".#.", "..."], "-": ["...", "...", "###", "...", "..."],
    "$": [".##", "##.", ".#.", ".##", "##."], ":": ["...", ".#.", "...", ".#.", "..."],
    " ": ["...", "...", "...", "...", "..."],
}


def text(img, x, y, s, c, font=FONT5, scale=1, shadow=None, gap=1):
    """Draws s with its top-left at (x, y); returns the width drawn."""
    cx = x
    for ch in s:
        glyph = font[ch]
        for gy, row in enumerate(glyph):
            for gx, v in enumerate(row):
                if v == "#":
                    if shadow is not None:
                        rect(img, cx + gx * scale + 1, y + gy * scale + 1, cx + gx * scale + scale, y + gy * scale + scale, shadow)
        for gy, row in enumerate(glyph):
            for gx, v in enumerate(row):
                if v == "#":
                    rect(img, cx + gx * scale, y + gy * scale, cx + gx * scale + scale - 1, y + gy * scale + scale - 1, c)
        cx += (len(glyph[0]) + gap) * scale
    return cx - x - gap * scale


def text_width(s, font=FONT5, scale=1, gap=1):
    return sum((len(font[ch][0]) + gap) * scale for ch in s) - gap * scale


def eth_diamond(img, cx, top, hgt, light, mid, dark, ink):
    """The Ethereum octahedron: a tall diamond split into a lit left and a shaded right,
    its lower point set off by a notch. cx is its middle column, hgt its height."""
    half = hgt * 3 // 8
    mid_y = top + hgt * 9 // 16
    for y in range(top, top + hgt):
        if y <= mid_y:
            w = round(half * (y - top) / (mid_y - top))
        else:
            w = round(half * (top + hgt - 1 - y) / (top + hgt - 1 - mid_y))
        for x in range(cx - w, cx + w + 1):
            dot(img, x, y, light if x < cx else mid)
        dot(img, cx - w - 1, y, ink)
        dot(img, cx + w + 1, y, ink)
    dot(img, cx, top - 1, ink)
    dot(img, cx, top + hgt, ink)
    # The belt where the two pyramids meet, and the lower pyramid's darker faces.
    for x in range(cx - half + 1, cx + half):
        dot(img, x, mid_y + 1, ink if abs(x - cx) > half - 3 else dark)
    for y in range(mid_y + 2, top + hgt):
        w = round(half * (top + hgt - 1 - y) / (top + hgt - 1 - mid_y))
        for x in range(cx + 1, cx + w + 1):
            dot(img, x, y, dark)


# --------------------------------------------------------------------------------------
# Stamps and the sheets they are packed into.

class Stamp:
    def __init__(self, name, img, pal, notes="", layer="Ground", coll=None, repeat=None):
        assert img.width % T == 0 and img.height % T == 0, name
        self.name, self.img, self.pal, self.notes, self.layer = name, img, pal, notes, layer
        self.w, self.h = img.width // T, img.height // T
        self.coll = coll or {}  # (row, col) -> class
        self.repeat = repeat
        extra = colours_of(img) - set(PAL[pal])
        assert not extra, f"{name}: colours outside palette {pal}: {sorted(extra)}"


def rows_coll(stamp_w, rows, cls, cols=None):
    """Collision for whole rows of a stamp (or some columns of them)."""
    return {(r, c): cls for r in rows for c in (cols if cols is not None else range(stamp_w))}


class Sheet:
    def __init__(self, tid, name, base, coll):
        self.id, self.name = tid, name
        self.img = base.copy()
        self.coll = dict(coll)  # tile index -> class
        self.used = set()  # (row, col) taken below row 10
        self.stamps = []
        self.extra = {}

    @property
    def rows(self):
        return self.img.height // T

    def grow(self, rows):
        if rows > self.rows:
            big = Image.new("RGBA", (COLS * T, rows * T), CLEAR)
            big.paste(self.img, (0, 0))
            self.img = big

    def place(self, st, first_row=10):
        r = first_row
        while True:
            for c in range(0, COLS - st.w + 1):
                if all((r + dr, c + dc) not in self.used for dr in range(st.h) for dc in range(st.w)):
                    return self._put(st, r, c)
            r += 1

    def _put(self, st, r, c):
        self.grow(r + st.h)
        self.img.paste(st.img, (c * T, r * T))
        tile = r * COLS + c
        blank = []
        for dr in range(st.h):
            for dc in range(st.w):
                self.used.add((r + dr, c + dc))
                idx = (r + dr) * COLS + c + dc
                cell = st.img.crop((dc * T, dr * T, dc * T + T, dr * T + T))
                if not any(cell.getpixel((x, y))[3] for x in range(T) for y in range(T)):
                    blank.append(idx)
                cls = st.coll.get((dr, dc))
                if cls:
                    self.coll[idx] = cls
        entry = {"name": st.name, "tile": tile, "w": st.w, "h": st.h, "layer": st.layer, "palette": st.pal}
        by_class = {}
        for (dr, dc), cls in sorted(st.coll.items()):
            by_class.setdefault(cls, []).append((r + dr) * COLS + c + dc)
        entry["collision"] = by_class or "empty"
        if blank:
            entry["blank"] = blank
        if st.repeat:
            entry["repeat"] = st.repeat
        entry["notes"] = st.notes
        self.stamps.append(entry)
        return tile

    def append_rows(self, img):
        """Pastes a 128-wide strip under everything placed so far; returns its first tile."""
        r = max([self.rows] + [rr + 1 for rr, _ in self.used])
        self.grow(r + img.height // T)
        self.img.paste(img, (0, r * T))
        for rr in range(r, r + img.height // T):
            for c in range(COLS):
                self.used.add((rr, c))
        return r * COLS


# --------------------------------------------------------------------------------------
# Tiles 0-159: the source sheets recoloured.

BLOCK_LAYOUT = [
    ["tl", "t", "tr", "pillar-top", "inner-tl", "inner-tr", "single", "t-alt"],
    ["l", "c", "r", "pillar", "inner-bl", "inner-br", "c-alt", "c-alt2"],
    ["bl", "b", "br", "pillar-bottom", "platform-l", "platform", "platform-r", "spikes"],
    ["tuft", "flower", "rock", "torch", "back", "back-alt", "window", "back-shadow"],
    ["slope-up", "slope-down", "gentle-up-1", "gentle-up-2", "gentle-down-1", "gentle-down-2", "stalactite", "vine"],
]


def block_tiles(name):
    for r, row in enumerate(BLOCK_LAYOUT):
        if name in row:
            c = row.index(name)
            tl = 2 * r * 16 + 2 * c
            return [tl, tl + 1, tl + 16, tl + 17]
    raise KeyError(name)


def tiles_of(*names):
    out = []
    for n in names:
        out += block_tiles(n)
    return set(out)


BACK = tiles_of("back", "back-alt", "back-shadow")
WINDOW = tiles_of("window")
SPIKES = tiles_of("spikes")
GREENS = tiles_of("tuft", "vine")


def hexmap(m):
    return {C(k)[:3]: C(v) for k, v in m.items()}


def recolour(src, front, regions=()):
    """Maps every pixel of tiles 0-159 through `front`, or through the first region map
    whose tile set holds the pixel's tile. Unmapped colours are an error."""
    img = src.convert("RGBA").copy()
    px = img.load()
    front = hexmap(front)
    regions = [(tiles, hexmap(m)) for tiles, m in regions]
    for y in range(img.height):
        for x in range(img.width):
            p = px[x, y]
            if not p[3]:
                continue
            t = (y // T) * COLS + x // T
            key = (snap(p[0]), snap(p[1]), snap(p[2]))
            m = front
            for tiles, rm in regions:
                if t in tiles and key in rm:
                    m = rm
                    break
            if key not in m:
                raise KeyError(f"tile {t}: no colour for #{p[0]:02x}{p[1]:02x}{p[2]:02x}")
            px[x, y] = m[key]
    return img


def flood(img, x0, y0, box, colour):
    """Pixels of `colour` 4-connected to (x0, y0) inside box (x0, y0, x1, y1 inclusive)."""
    px = img.load()
    seen, todo = set(), [(x0, y0)]
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
            continue
        if px[x, y][:3] != colour[:3] or not px[x, y][3]:
            continue
        seen.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return seen


def window_origin():
    t = block_tiles("window")[0]
    return (t % COLS) * T, (t // COLS) * T


def panes(src, seeds, box):
    """The dark pane pixels of the source's 16x16 window block."""
    ox, oy = window_origin()
    s = src.convert("RGBA")
    out = set()
    for sx, sy in seeds:
        c = s.getpixel((ox + sx, oy + sy))
        out |= flood(s, ox + sx, oy + sy, (ox + box[0], oy + box[1], ox + box[2], oy + box[3]), c)
    return out


def sky_panes(img, pts, light, mid, glint):
    """Panes that reflect the sky: lighter at the top, one diagonal glint."""
    ys = [y for _, y in pts]
    top, bot = min(ys), max(ys)
    for x, y in pts:
        c = light if (y - top) < (bot - top + 1) * 0.45 else mid
        if (x + y) % 9 in (0, 1) and (y - top) < (bot - top) * 0.8:
            c = glint
        img.putpixel((x, y), c)


def glass_panes(img, pts, glint):
    """Panes left clear so the sky pictures behind the room show through, with a glint."""
    for x, y in pts:
        img.putpixel((x, y), CLEAR)
    for x, y in pts:
        if (x + y) % 11 == 0 and y % 2 == 0:
            img.putpixel((x, y), glint)


def base_collision(src_doc):
    coll = json.loads((STUDIO_TS / f"{src_doc}.json").read_text())["collision"]
    return {int(k): v for k, v in coll.items() if int(k) < 160}


def office_base():
    src = Image.open(PROJECT / "generated/tilesets/wormhole-hq.png")
    front = {
        "#101018": "#1e1e4e", "#181821": "#4a58a0", "#212939": "#6a80c4", "#5a5a6b": "#8698d0",
        "#8c949c": "#b2c2ea", "#bdc6d6": "#eef4ff", "#52adce": "#2ed8d0",
        "#c642ff": "#ff5cb8", "#6b18ad": "#a8287c", "#adf7ff": "#ffffff",
    }
    back = {"#5a5a6b": "#e2eaf8", "#212939": "#d0dbf2", "#101018": "#bac8ec"}
    img = recolour(src, front, [(BACK, back)])
    # The porthole: its ring stays steel, the glass goes clear for the city behind.
    ox, oy = window_origin()
    glass = panes(src, [(8, 8)], (2, 2, 13, 13))
    s = src.convert("RGBA")
    ring = {(x, y) for y in range(oy, oy + 16) for x in range(ox, ox + 16)
            if s.getpixel((x, y))[:3] in ((0xbd, 0xc6, 0xd6), (0x8c, 0x94, 0x9c))}
    for y in range(oy, oy + 16):
        for x in range(ox, ox + 16):
            if (x, y) in glass or (x, y) in ring:
                continue
            p = s.getpixel((x, y))
            near = any((x + dx, y + dy) in ring for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if p[:3] == (0x10, 0x10, 0x18) and near:
                img.putpixel((x, y), C("#1e1e4e"))
            else:
                img.putpixel((x, y), hexmap(back).get((snap(p[0]), snap(p[1]), snap(p[2])), img.getpixel((x, y))))
    glass_panes(img, glass, WHITE)
    return img


def brownstone_base():
    src = Image.open(PROJECT / "generated/tilesets/eth-brownstone.png")
    front = {
        "#100810": "#22163a", "#180810": "#5e2a3c", "#291018": "#7c3444", "#522921": "#a8463c",
        "#733931": "#cc5e44", "#9c5242": "#ee8a5c", "#6b6b63": "#a89890", "#8c8c84": "#d0c2b2",
        "#ada59c": "#efe4d0", "#cec6b5": "#ffffff", "#ffde6b": "#ffd848", "#8c6bf7": "#ff6cb4",
    }
    back = {"#100810": "#b0606a", "#291018": "#c87470", "#522921": "#e49880"}
    greens = {"#6b6b63": "#2e8a4a", "#ada59c": "#6cc850", "#cec6b5": "#b4f070"}
    lamp = {"#8c6bf7": "#86f2dc", "#ffde6b": "#ffffff", "#6b6b63": "#4c5a80", "#ada59c": "#8a9cc4"}
    flower = {"#6b6b63": "#2e8a4a", "#ada59c": "#6cc850", "#cec6b5": "#b4f070"}
    cones = {"#9c5242": "#ff8a28", "#522921": "#d04a18"}
    img = recolour(src, front, [
        (BACK | WINDOW, back), (GREENS, greens), (tiles_of("torch"), lamp),
        (tiles_of("flower"), flower), (SPIKES, cones)])
    # Traffic-cone stripes on the spikes.
    sx, sy = (block_tiles("spikes")[0] % COLS) * T, (block_tiles("spikes")[0] // COLS) * T
    for x in range(sx, sx + 16):
        for y in (sy + 9, sy + 10):
            if img.getpixel((x, y)) != C("#22163a") and img.getpixel((x, y))[3]:
                img.putpixel((x, y), WHITE)
    # Sash windows reflect the sky.
    glass = panes(src, [(5, 5), (9, 5), (5, 8), (9, 8), (5, 12), (9, 12)], (4, 4, 11, 14))
    sky_panes(img, glass, C("#bfe6ff"), C("#6ab4f4"), WHITE)
    return img


def skyscraper_base():
    src = Image.open(PROJECT / "generated/tilesets/eth-skyscraper.png")
    front = {
        "#080818": "#201a3c", "#101021": "#6a5a74", "#181831": "#4a3e62", "#39395a": "#ae9888",
        "#5a6384": "#d8c6aa", "#7b84ad": "#f4e8d0", "#6b739c": "#a8601c", "#8c94b5": "#dc9a2c",
        "#b5bdd6": "#ffd048", "#d6def7": "#fff4a8", "#ffde6b": "#ffd848", "#a58cff": "#3ee0d8",
    }
    back = {"#39395a": "#b4cce8", "#181831": "#94acd8", "#080818": "#7a92c6"}
    greens = {"#6b739c": "#2e8a4a", "#b5bdd6": "#6cc850", "#d6def7": "#b4f070"}
    spikes = {"#7b84ad": "#ffd048", "#39395a": "#a8601c"}
    img = recolour(src, front, [(BACK | WINDOW, back), (GREENS, greens), (SPIKES, spikes)])
    glass = panes(src, [(5, 5), (9, 5), (5, 8), (9, 8), (5, 12), (9, 12)], (4, 4, 11, 14))
    glass_panes(img, glass, WHITE)
    return img


# The subway's back wall is redrawn as glazed subway tile in running bond (SUB_TILE).


def subway_bond(img, x0, y0, w, h, pal, accents=()):
    """Rectangular 8x4 tiles in running bond (grout on the right and bottom edges)."""
    face, glaze, grout, deep = pal
    for y in range(h):
        for x in range(w):
            row = y // 4
            off = 4 if row % 2 else 0
            lx, ly = (x + off) % 8, y % 4
            c = face
            if ly == 3:
                c = grout
            elif lx == 7:
                c = grout
            elif ly == 0 and lx < 3:
                c = glaze
            img.putpixel((x0 + x, y0 + y), c)
    for ax, ay, col in accents:
        row = ay // 4
        off = 4 if row % 2 else 0
        bx = ((ax + off) // 8) * 8 - off
        for y in range(row * 4, row * 4 + 3):
            for x in range(bx, bx + 7):
                if 0 <= x < w and 0 <= y < h:
                    img.putpixel((x0 + x, y0 + y), col)


def subway_base():
    src = Image.open(PROJECT / "generated/tilesets/eth-subway.png")
    front = {
        "#101018": "#1e1c3c", "#298452": "#26c4b8", "#293139": "#6c7cae", "#182129": "#4c3c8c",
        "#a5a59c": "#c8d0e8", "#dedece": "#ffffff", "#636b6b": "#8a94bc",
        "#ffd64a": "#ffd848", "#e74239": "#ff5a7a", "#39bd73": "#86f2dc",
    }
    img = recolour(src, front, [(BACK | WINDOW, {"#636b6b": "#f6eedc", "#293139": "#d2c6b4", "#101018": "#b4a894",
                                                  "#dedece": "#ffffff", "#a5a59c": "#d2c6b4"})])
    for name, pal, acc in (("back", SUB_TILE, []), ("back-alt", SUB_TILE, [(2, 5, C("#e6dccb")), (9, 9, C("#d2c6b4"))]),
                           ("back-shadow", SUB_SHADE, []), ("window", SUB_TILE, [])):
        t = block_tiles(name)[0]
        subway_bond(img, (t % COLS) * T, (t // COLS) * T, 16, 16, pal, accents=acc)
    # A station clock in the window block.
    ox, oy = window_origin()
    disc(img, ox + 8, oy + 8, 7, C("#1e1c3c"))
    disc(img, ox + 8, oy + 8, 6, C("#8a94bc"))
    disc(img, ox + 8, oy + 8, 5, WHITE)
    for a in range(12):
        ang = a * math.pi / 6
        dot(img, ox + 8 + round(math.sin(ang) * 4.2) - (1 if math.sin(ang) < -0.1 else 0),
            oy + 8 - round(math.cos(ang) * 4.2) - (1 if math.cos(ang) < -0.1 else 0) + 0, C("#8a94bc"))
    vline(img, ox + 7, oy + 4, oy + 7, C("#1e1c3c"))
    hline(img, ox + 7, ox + 10, oy + 7, C("#1e1c3c"))
    dot(img, ox + 5, oy + 5, C("#c8d0e8"))
    return img


# --------------------------------------------------------------------------------------
# Decor for the street (eth-brownstone-day).

def awning(colour):
    """Shop awning, 2x2 tiles: L and R end caps and a repeatable M. Vertical stripes
    of the colour and white, lit at the top, shaded under the curve, scalloped hem.
    Its top tile row is a one-way platform: the rail at y 0-1 is what the feet meet."""
    ramp = {"teal": TEAL, "pink": PINK, "yellow": YEL}[colour]
    dark, mid, light = ramp
    w = 16 * 3
    img = Image.new("RGBA", (w, 16), CLEAR)
    for x in range(w):
        on = (x // 4) % 2 == 0
        for y in range(2, 12):
            if on:
                c = light if y < 4 else (mid if y < 9 else dark)
            else:
                c = WHITE if y < 9 else CREAM
            img.putpixel((x, y), c)
        # Scallops: each stripe ends in a rounded tongue.
        for y in (12, 13):
            lx = x % 4
            if y == 12 or lx in (1, 2):
                img.putpixel((x, y), dark if on else CREAM)
    for x in range(w):
        img.putpixel((x, 0), NAVY)
        img.putpixel((x, 1), dark)
    for x in range(w):
        lx = x % 4
        if lx in (0, 3):
            img.putpixel((x, 13), NAVY)
        img.putpixel((x, 14), NAVY if lx in (1, 2) else CLEAR)
    # Rail highlight.
    for x in range(w):
        if x % 8 in (2, 3):
            img.putpixel((x, 1), mid)
    pieces = {}
    mid_piece = img.crop((16, 0, 32, 16))
    left = img.crop((0, 0, 16, 16))
    right = img.crop((32, 0, 48, 16))
    # End caps: a navy edge and a rolled tip.
    for piece, edge in ((left, 0), (right, 15)):
        px = piece.load()
        for y in range(0, 14):
            px[edge, y] = NAVY
        px[edge, 14] = CLEAR
        inner = 1 if edge == 0 else 14
        for y in range(2, 12):
            px[inner, y] = light if y < 6 else mid
    pieces["l"], pieces["m"], pieces["r"] = left, mid_piece, right
    return pieces


def board(w, h, bg, rim, shade, ink=NAVY):
    """A sign board: navy edge, a lit rim on top and left, a shade on the bottom."""
    img = Image.new("RGBA", (w, h), CLEAR)
    rect(img, 0, 0, w - 1, h - 1, ink)
    rect(img, 1, 1, w - 2, h - 2, bg)
    hline(img, 1, w - 2, 1, rim)
    vline(img, 1, 1, h - 2, rim)
    hline(img, 2, w - 2, h - 2, shade)
    return img


def sign(label, w, bg, rim, shade, ink, icon=None, ink_shadow=None):
    img = canvas(w, 2)
    b = board(w * T, 14, bg, rim, shade)
    img.paste(b, (0, 1))
    tw = text_width(label)
    iw = 0 if icon is None else icon.width + 3
    x = (w * T - tw - iw) // 2 + iw
    text(img, x, 4, label, ink, shadow=ink_shadow)
    if icon is not None:
        img.alpha_composite(icon, (x - iw, (16 - icon.height) // 2))
    return img


def icon_pizza():
    img = Image.new("RGBA", (9, 9), CLEAR)
    poly(img, [(0, 0), (8, 0), (4, 8)], YEL[1])
    hline(img, 0, 8, 0, YEL[0])
    hline(img, 0, 8, 1, YEL[0])
    for x, y in ((3, 3), (5, 3), (4, 5)):
        dot(img, x, y, RED[1])
    return img


def icon_cup():
    img = Image.new("RGBA", (9, 9), CLEAR)
    rect(img, 1, 3, 6, 8, WHITE)
    rect(img, 7, 4, 8, 6, WHITE)
    dot(img, 7, 5, CLEAR)
    hline(img, 1, 6, 3, CREAM)
    dot(img, 2, 0, WHITE)
    dot(img, 3, 1, WHITE)
    dot(img, 4, 0, WHITE)
    dot(img, 5, 1, WHITE)
    return img


def icon_bagel():
    img = Image.new("RGBA", (9, 9), CLEAR)
    disc(img, 4.5, 4.5, 4.5, YEL[0])
    disc(img, 4.5, 4.0, 3.5, YEL[1])
    disc(img, 4.5, 4.5, 1.5, CLEAR)
    dot(img, 3, 2, CREAM)
    dot(img, 6, 3, CREAM)
    return img


def graffiti(label, fill, light, rim, font=FONT5, scale=1):
    """Bubble graffiti: fill with a lit top half, a coloured rim, a navy edge, drips."""
    w = (text_width(label, font, scale) + 4 + 7) // 8
    img = canvas(max(w, 2), 2)
    x = (img.width - text_width(label, font, scale)) // 2
    y = 2 if scale == 1 else 1
    layer = Image.new("RGBA", img.size, CLEAR)
    text(layer, x, y, label, fill, font=font, scale=scale)
    rows = len(font["A"]) * scale
    for yy in range(y, y + rows // 2):
        for xx in range(img.width):
            if layer.getpixel((xx, yy)) == fill:
                layer.putpixel((xx, yy), light)
    outline(layer, rim, diagonal=True)
    outline(layer, NAVY)
    # Paint drips under a few letters.
    rng = random.Random(label)
    bottom = y + rows + 1
    for _ in range(3):
        dx = rng.randrange(x + 1, x + text_width(label, font, scale) - 1)
        if layer.getpixel((dx, bottom))[3] == 0:
            continue
        for yy in range(bottom + 1, min(img.height, bottom + 2 + rng.randrange(1, 3))):
            layer.putpixel((dx, yy), rim)
    img.alpha_composite(layer)
    return img


def shop_window(kind):
    """A display window, 4x3 tiles: white frame, a violet-lit shop inside, goods on show,
    glass glints. Back layer art (no collision)."""
    img = canvas(4, 3)
    rect(img, 0, 0, 31, 23, NAVY)
    rect(img, 1, 1, 30, 22, WHITE)
    rect(img, 3, 3, 28, 19, VIO[0])
    hline(img, 3, 28, 3, VIO[1])
    rect(img, 1, 20, 30, 22, CREAM)
    hline(img, 1, 30, 22, YEL[0])
    hline(img, 3, 28, 19, NAVY)
    if kind == "pizza":
        # A whole pie on a stand and a slice beside it.
        rect(img, 7, 14, 18, 18, CREAM)
        disc(img, 12.5, 12.5, 6, YEL[0])
        disc(img, 12.5, 12.5, 5, YEL[1])
        for x, y in ((10, 10), (14, 11), (11, 14), (15, 14), (12, 12)):
            rect(img, x, y, x + 1, y + 1, RED[1])
        poly(img, [(20, 11), (27, 11), (23, 18)], YEL[1])
        hline(img, 20, 27, 11, YEL[0])
        dot(img, 23, 14, RED[1])
        vline(img, 12, 18, 18, NAVY)
    elif kind == "cafe":
        # Cups and a croissant on a shelf, steam rising.
        hline(img, 4, 27, 14, CREAM)
        hline(img, 4, 27, 15, YEL[0])
        for cx in (6, 13):
            rect(img, cx, 9, cx + 4, 13, WHITE)
            rect(img, cx + 5, 10, cx + 5, 12, WHITE)
            hline(img, cx, cx + 4, 9, TEAL[2])
            for s in range(3):
                dot(img, cx + 1 + (s % 2), 6 - s, WHITE)
        poly(img, [(20, 13), (22, 9), (25, 9), (27, 13)], YEL[0])
        hline(img, 21, 26, 10, YEL[1])
        hline(img, 21, 26, 11, YEL[1])
        hline(img, 5, 26, 17, PINK[1])
    elif kind == "nft":
        # Two framed apes on the wall, a spotlight on each.
        for fx, bgc in ((5, PINK[1]), (17, TEAL[1])):
            rect(img, fx, 6, fx + 9, 16, YEL[1])
            rect(img, fx + 1, 7, fx + 8, 15, bgc)
            disc(img, fx + 4.5, 11.5, 3.2, YEL[0])
            rect(img, fx + 3, 11, fx + 6, 14, CREAM)
            dot(img, fx + 3, 10, NAVY)
            dot(img, fx + 6, 10, NAVY)
            hline(img, fx + 4, fx + 5, 13, NAVY)
            dot(img, fx + 4, 4, YEL[2])
            dot(img, fx + 5, 4, YEL[2])
    elif kind == "bagel":
        # Bagels stacked on two racks.
        for ry in (10, 16):
            hline(img, 4, 27, ry, CREAM)
            for bx in range(5, 26, 6):
                b = icon_bagel().crop((0, 0, 9, 8)).resize((6, 5), Image.NEAREST)
                img.alpha_composite(b, (bx, ry - 5))
    # Glints on the glass.
    for gx in (5, 6, 22):
        for d in range(4):
            if img.getpixel((gx + d, 4 + d)) == VIO[0]:
                img.putpixel((gx + d, 4 + d), WHITE)
    return img


def shop_door():
    img = canvas(2, 4)
    rect(img, 0, 0, 15, 31, NAVY)
    rect(img, 1, 1, 14, 31, TEAL[1])
    vline(img, 1, 1, 31, TEAL[2])
    rect(img, 3, 3, 12, 22, VIO[0])
    hline(img, 3, 12, 3, VIO[1])
    rect(img, 3, 24, 12, 29, CREAM)
    hline(img, 3, 12, 29, YEL[0])
    rect(img, 11, 14, 12, 17, YEL[1])
    for d in range(5):
        dot(img, 5 + d, 5 + d, WHITE)
    # An ETH sticker on the glass.
    disc(img, 7.5, 11.5, 3.6, VIO[1])
    for y, (x0, x1) in zip(range(9, 14), [(7, 7), (6, 8), (6, 8), (6, 8), (7, 7)]):
        hline(img, x0, x1, y, WHITE)
    return img


def billboard():
    """The giant ETH billboard, 8x6 tiles: steel frame, violet board, the diamond, ETH and
    ULTRA SOUND, bulbs on top. Row 0 (frame top) and row 5 (catwalk) are one-way."""
    img = canvas(8, 6)
    w = 64
    rect(img, 0, 0, w - 1, 39, NAVY)
    rect(img, 1, 1, w - 2, 38, STL[1])
    hline(img, 1, w - 2, 1, STL[2])
    rect(img, 3, 3, w - 4, 36, VIO[0])
    for y in range(3, 37):
        for x in range(3, w - 3):
            # A dithered glow behind the diamond.
            if (x - 14) ** 2 + (y - 20) ** 2 < 150 and (x + y) % 2 == 0:
                img.putpixel((x, y), VIO[1])
            elif (x - 14) ** 2 + (y - 20) ** 2 < 70:
                img.putpixel((x, y), VIO[1])
    eth_diamond(img, 14, 6, 28, WHITE, VIO[2], VIO[1], NAVY)
    text(img, 27, 7, "ETH", WHITE, shadow=NAVY)
    text(img, 27, 17, "ULTRA", YEL[1], font=FONT3, shadow=NAVY)
    text(img, 27, 24, "SOUND", YEL[1], font=FONT3, shadow=NAVY)
    hline(img, 46, 58, 9, STL[2])
    hline(img, 46, 58, 12, STL[2])
    # Catwalk along the bottom: a one-way grate.
    rect(img, 0, 40, w - 1, 42, NAVY)
    for x in range(1, w - 1):
        img.putpixel((x, 40), STL[2] if x % 4 else STL[1])
        img.putpixel((x, 41), STL[0] if x % 4 else NAVY)
    for x in range(2, w - 2, 10):
        vline(img, x, 43, 47, NAVY)
        vline(img, x + 1, 43, 46, STL[0])
    # Lamps on arms over the board.
    for x in (8, 30, 52):
        dot(img, x, 39, NAVY)
    return img


def billboard_legs():
    img = canvas(8, 2)
    for lx in (8, 48):
        rect(img, lx, 0, lx + 7, 15, NAVY)
        rect(img, lx + 1, 0, lx + 6, 15, STL[0])
        vline(img, lx + 2, 0, 15, STL[1])
        for y in (3, 11):
            dot(img, lx + 4, y, STL[2])
    for y in range(16):
        x = 16 + (y * 32) // 16
        dot(img, x, y, NAVY)
        dot(img, x + 1, y, STL[0])
        x2 = 47 - (y * 32) // 16
        dot(img, x2, y, NAVY)
        dot(img, x2 - 1, y, STL[0])
    return img


def street_tree():
    img = canvas(4, 6)
    # Trunk and grate.
    rect(img, 13, 26, 18, 44, BRN[0])
    rect(img, 14, 26, 15, 44, BRN[1])
    rect(img, 4, 44, 27, 47, NAVY)
    for x in range(5, 27, 2):
        vline(img, x, 45, 46, STL[1])
    # Crown: three overlapping bunches, lit from the top-left.
    blobs = [(9, 16, 8), (21, 15, 9), (15, 9, 9), (16, 20, 7)]
    for cx, cy, r in blobs:
        disc(img, cx, cy, r, GRN[0])
    for cx, cy, r in blobs:
        disc(img, cx - 1, cy - 1, r - 1.5, GRN[1])
    for cx, cy, r in blobs:
        disc(img, cx - 3, cy - 3, r / 2.6, GRN[2])
    # Leafy texture: dark notches in the mid tone.
    rng = random.Random(7)
    for _ in range(26):
        x, y = rng.randrange(3, 29), rng.randrange(2, 26)
        if img.getpixel((x, y)) == GRN[1]:
            img.putpixel((x, y), GRN[0])
    # A couple of branches peeking out.
    dot(img, 12, 26, BRN[0])
    dot(img, 19, 25, BRN[0])
    outline(img)
    return img


def hydrant():
    img = canvas(2, 2)
    rect(img, 4, 5, 11, 15, RED[1])
    rect(img, 5, 3, 10, 4, RED[1])
    rect(img, 6, 1, 9, 2, YEL[1])
    rect(img, 2, 8, 13, 10, RED[1])
    rect(img, 1, 8, 1, 10, STL[2])
    rect(img, 14, 8, 14, 10, STL[2])
    vline(img, 5, 5, 14, WHITE)
    vline(img, 10, 5, 15, RED[0])
    hline(img, 3, 12, 14, RED[0])
    rect(img, 3, 14, 12, 15, RED[0])
    dot(img, 7, 9, STL[2])
    outline(img)
    return img


def trash_can():
    img = canvas(2, 2)
    rect(img, 3, 3, 12, 15, GRN[0])
    for x in range(3, 13):
        for y in range(4, 15):
            if (x + y) % 3 == 0:
                img.putpixel((x, y), GRN[1])
    rect(img, 2, 2, 13, 3, STL[1])
    hline(img, 2, 13, 2, STL[2])
    # A banana peel on the rim and a crumpled paper.
    dot(img, 5, 1, YEL[1])
    dot(img, 4, 2, YEL[1])
    dot(img, 6, 2, YEL[1])
    rect(img, 9, 0, 11, 1, WHITE)
    outline(img)
    return img


def bench():
    img = canvas(4, 2)
    for y in (3, 6):
        rect(img, 2, y, 29, y + 1, BRN[1])
    rect(img, 1, 9, 30, 10, BRN[1])
    for x in (4, 27):
        rect(img, x, 2, x + 1, 15, NAVY)
    for x in (4, 26):
        rect(img, x - 1, 14, x + 3, 15, NAVY)
    hline(img, 2, 29, 4, BRN[0])
    hline(img, 2, 29, 7, BRN[0])
    hline(img, 1, 30, 10, BRN[0])
    outline(img)
    return img


def news_box():
    img = canvas(2, 2)
    rect(img, 2, 2, 13, 12, SKY[0])
    rect(img, 4, 4, 11, 8, WHITE)
    for y in (5, 7):
        hline(img, 5, 10, y, STL[1])
    hline(img, 2, 13, 2, SKY[1])
    rect(img, 6, 10, 9, 10, NAVY)
    vline(img, 3, 13, 15, NAVY)
    vline(img, 12, 13, 15, NAVY)
    outline(img)
    return img


def street_lamp():
    """A bishop's-crook lamp post, 2x6 tiles: base, fluted pole, crook, lantern (unlit)."""
    img = canvas(2, 6)
    rect(img, 3, 42, 9, 47, STL[0])
    rect(img, 4, 40, 8, 41, STL[0])
    rect(img, 5, 10, 7, 39, STL[0])
    vline(img, 5, 10, 47, STL[1])
    hline(img, 3, 9, 44, STL[1])
    # The crook: up and over to the right.
    for x, y in ((6, 9), (7, 8), (8, 7), (9, 7), (10, 7), (11, 8), (12, 9)):
        dot(img, x, y, STL[0])
        dot(img, x, y - 1, STL[0])
    # Lantern hanging from the crook's end.
    rect(img, 10, 11, 14, 11, STL[0])
    rect(img, 11, 12, 13, 15, SKY[1])
    dot(img, 11, 12, WHITE)
    hline(img, 10, 14, 16, STL[0])
    outline(img)
    return img


def flower_box():
    img = canvas(2, 1)
    rect(img, 1, 4, 14, 7, BRN[1])
    hline(img, 1, 14, 7, BRN[0])
    for x, c in ((2, RED[1]), (5, YEL[1]), (8, WHITE), (11, RED[1]), (13, YEL[1])):
        dot(img, x, 1, c)
        dot(img, x + 1, 2, c)
        dot(img, x - 1, 2, c)
        dot(img, x, 3, GRN[1])
    for x in range(1, 15, 3):
        dot(img, x, 3, GRN[0])
    outline(img)
    return img


def fountain():
    """Plaza fountain, 6x4 tiles: a jet and arcs over a top bowl, a wide stone basin.
    Row 2 (the basin's rim) is one-way."""
    img = canvas(6, 4)
    # Basin.
    rect(img, 2, 16, 45, 31, STL[1])
    rect(img, 1, 16, 46, 18, STL[2])
    hline(img, 1, 46, 16, WHITE)
    rect(img, 4, 19, 43, 21, SKY[0])
    hline(img, 4, 43, 19, SKY[1])
    for x in range(6, 42, 5):
        dot(img, x, 20, WHITE)
    hline(img, 2, 45, 30, STL[0])
    hline(img, 2, 45, 31, STL[0])
    for x in range(8, 44, 10):
        rect(img, x, 23, x + 4, 27, STL[0])
        hline(img, x, x + 4, 23, STL[2])
    # Column and top bowl.
    rect(img, 21, 8, 26, 16, STL[1])
    vline(img, 22, 8, 16, STL[2])
    rect(img, 15, 7, 32, 9, STL[2])
    hline(img, 15, 32, 7, WHITE)
    # The jet and its arcs.
    rect(img, 23, 0, 24, 6, SKY[1])
    dot(img, 23, 0, WHITE)
    for side in (-1, 1):
        for i in range(12):
            x = 23.5 + side * (2 + i)
            y = 2 + (i * i) // 9
            dot(img, int(x), y, SKY[1] if i % 3 else WHITE)
            if y + 1 < 16:
                dot(img, int(x), y + 1, SKY[0])
    outline(img)
    return img


def planter():
    """Rooftop garden bed, 4x2 tiles: tomatoes and a sunflower in a wooden box.
    Row 1 (the box's top) is one-way."""
    img = canvas(4, 2)
    rect(img, 0, 9, 31, 15, BRN[1])
    for x in range(0, 32, 8):
        vline(img, x, 10, 15, BRN[0])
    hline(img, 0, 31, 12, BRN[0])
    hline(img, 0, 31, 8, GRN[0])
    # Plants.
    for x in range(2, 30, 4):
        vline(img, x, 3, 8, GRN[1])
        dot(img, x - 1, 4, GRN[2])
        dot(img, x + 1, 6, GRN[2])
    for x, y in ((4, 5), (12, 4), (21, 6), (26, 4)):
        rect(img, x, y, x + 1, y + 1, RED[1])
    disc(img, 17, 2.5, 2.5, YEL[1])
    dot(img, 17, 2, BRN[0])
    outline(img)
    return img


def hotdog_cart():
    """Hot dog cart, 4x4 tiles: striped umbrella (its top row is one-way), the cart with
    HOT DOGS on it, wheels."""
    img = canvas(4, 4)
    # Umbrella dome.
    for y in range(1, 9):
        half = int(14 * math.sqrt(max(0, 1 - ((8 - y) / 8.0) ** 2)))
        for x in range(16 - half, 16 + half):
            stripe = ((x - 16) * 8 // max(half, 1)) % 2 == 0
            c = (YEL[1] if stripe else RED[1]) if y < 7 else (YEL[0] if stripe else RED[1])
            img.putpixel((x, y), c)
    hline(img, 2, 29, 9, RED[1])
    for x in range(2, 30, 3):
        dot(img, x, 10, RED[1])
    vline(img, 15, 10, 15, NAVY)
    vline(img, 16, 10, 15, NAVY)
    # Cart.
    rect(img, 2, 16, 29, 27, WHITE)
    hline(img, 2, 29, 16, CREAM)
    rect(img, 2, 18, 29, 25, RED[1])
    text(img, 3, 19, "HOTDOG", WHITE, font=FONT3)
    hline(img, 2, 29, 27, CREAM)
    for cx in (8, 23):
        disc(img, cx, 28.5, 3.2, NAVY)
        disc(img, cx, 28.5, 1.4, YEL[1])
    outline(img)
    return img


# City kit.

def water_tower():
    """Rooftop water tank, 4x6 tiles: conical roof, staved barrel with hoops, stilts.
    The roof's flat middle (row 0, columns 1-2) is one-way."""
    img = canvas(4, 6)
    # Roof.
    for y in range(0, 9):
        half = 6 + (y * 9) // 8
        rect(img, 16 - half, y + 1, 15 + half, y + 1, BRN[0] if y > 1 else BRN[1])
    rect(img, 9, 0, 22, 1, BRN[1])
    hline(img, 9, 22, 0, NAVY)
    for y in range(2, 10):
        half = 6 + ((y - 1) * 9) // 8
        dot(img, 16 - half + 1, y, BRN[1])
    # Barrel with staves and hoops.
    rect(img, 3, 10, 28, 33, BRN[1])
    for x in range(3, 29, 3):
        vline(img, x, 10, 33, BRN[0])
    for y in (14, 22, 30):
        hline(img, 3, 28, y, STL[0])
        hline(img, 3, 28, y - 1, STL[1])
    hline(img, 2, 29, 34, STL[0])
    # Stilts and braces.
    for x in (5, 15, 25):
        rect(img, x, 35, x + 1, 47, STL[0])
    for y in range(36, 47):
        dot(img, 6 + (y - 36), y, STL[1])
        dot(img, 24 - (y - 36), y, STL[1])
    outline(img)
    # Keep the roof's top flat for the feet.
    hline(img, 9, 22, 0, NAVY)
    return img


def ac_unit():
    """Rooftop AC unit, 2x2 tiles: a steel box with a fan grille and vents; its top edge
    (row 0, y 0) is one-way."""
    img = canvas(2, 2)
    rect(img, 1, 1, 14, 13, STL[2])
    hline(img, 1, 14, 1, WHITE)
    disc(img, 7, 7.5, 4.5, STL[0])
    disc(img, 7, 7.5, 3.5, STL[1])
    for a in range(4):
        ang = a * math.pi / 2 + 0.4
        dot(img, 6 + round(math.cos(ang) * 2), 7 + round(math.sin(ang) * 2), NAVY)
    dot(img, 6, 7, NAVY)
    for y in range(3, 13, 2):
        hline(img, 12, 13, y, STL[0])
    rect(img, 2, 14, 3, 15, STL[0])
    rect(img, 12, 14, 13, 15, STL[0])
    outline(img)
    return img


def satellite_dish():
    img = canvas(2, 2)
    # A dish facing up-left on a short mast.
    for y in range(1, 11):
        for x in range(1, 12):
            if (x - 3) ** 2 + (y - 3) ** 2 < 60 and (x - 1) + (y - 1) > 6 and x + y < 19:
                img.putpixel((x, y), WHITE if x + y < 13 else STL[2])
    vline(img, 9, 10, 14, STL[0])
    rect(img, 7, 14, 12, 15, STL[0])
    for i in range(4):
        dot(img, 6 - i, 6 - i, STL[0])
    dot(img, 2, 2, VIO[1])
    outline(img)
    return img


def laundry_line():
    img = canvas(6, 2)
    pts = [(x, 2 + round(3 * math.sin(math.pi * x / 47))) for x in range(48)]
    for x, y in pts:
        dot(img, x, y, NAVY)
    clothes = [(6, 5, WHITE, "shirt"), (15, 4, VIO[1], "sock"), (21, 5, GRN[1], "shirt"),
               (31, 4, YEL[1], "pants"), (40, 4, VIO[2], "sock")]
    for x, w, c, kind in clothes:
        y = 2 + round(3 * math.sin(math.pi * x / 47)) + 1
        if kind == "shirt":
            rect(img, x, y, x + w, y + 7, c)
            rect(img, x - 1, y, x + w + 1, y + 2, c)
            dot(img, x + w // 2, y, NAVY)
        elif kind == "pants":
            rect(img, x, y, x + w, y + 2, c)
            rect(img, x, y + 3, x + 1, y + 8, c)
            rect(img, x + w - 1, y + 3, x + w, y + 8, c)
        else:
            rect(img, x, y, x + 1, y + 5, c)
            rect(img, x, y + 5, x + 3, y + 6, c)
        dot(img, x, y - 1, BRN[1])
    return img


def fire_escape(piece):
    """Fire escape balcony, 2x2 tiles (l, m repeatable, r): railing above, a grate floor
    whose top is one-way (row 1)."""
    img = canvas(2, 2)
    # Floor grate at the top of row 1.
    rect(img, 0, 8, 15, 10, NAVY)
    for x in range(16):
        dot(img, x, 8, STL[1] if x % 3 else STL[0])
    # Railing: top bar and balusters.
    hline(img, 0, 15, 1, NAVY)
    hline(img, 0, 15, 2, STL[0])
    for x in range(1, 16, 3):
        vline(img, x, 3, 7, NAVY)
    # Bracket under the floor.
    if piece in ("l", "r"):
        edge = 0 if piece == "l" else 15
        vline(img, edge, 1, 10, NAVY)
        vline(img, edge + (1 if piece == "l" else -1), 2, 9, STL[0])
        for i in range(5):
            dot(img, edge + (i if piece == "l" else -i), 11 + i, NAVY)
    return img


def fire_ladder():
    img = canvas(2, 2)
    for x in (3, 12):
        vline(img, x, 0, 15, NAVY)
        vline(img, x + 1, 0, 15, STL[0])
    for y in range(2, 16, 4):
        hline(img, 4, 11, y, STL[1])
        hline(img, 4, 11, y + 1, NAVY)
    return img


def subway_globe():
    """Subway entrance lamp post, 2x4 tiles: a green glass globe on an iron post."""
    img = canvas(2, 4)
    disc(img, 8, 6, 5.5, GRN[1])
    disc(img, 7, 5, 3, GRN[2])
    dot(img, 6, 3, WHITE)
    dot(img, 5, 4, WHITE)
    rect(img, 6, 11, 9, 12, STL[0])
    rect(img, 7, 13, 8, 29, STL[0])
    vline(img, 7, 13, 29, STL[1])
    rect(img, 5, 29, 10, 31, STL[0])
    hline(img, 5, 10, 29, STL[1])
    outline(img)
    return img


def subway_rail():
    img = canvas(2, 2)
    hline(img, 0, 15, 3, NAVY)
    hline(img, 0, 15, 4, STL[0])
    for x in range(1, 16, 4):
        vline(img, x, 5, 15, NAVY)
        vline(img, x + 1, 5, 15, STL[0])
    hline(img, 0, 15, 10, NAVY)
    return img


def roundel(img, cx, cy, label, bg, ring=None):
    disc(img, cx, cy, 6.5, NAVY)
    disc(img, cx, cy, 5.5, bg)
    if ring:
        dot(img, int(cx) - 3, int(cy) - 4, ring)
        dot(img, int(cx) - 4, int(cy) - 3, ring)
    tw = text_width(label, FONT3)
    text(img, int(cx - tw / 2 + 0.5), int(cy) - 2, label, WHITE, font=FONT3)


def subway_sign(label, w, pal_violet=VIO[1]):
    img = canvas(w, 2)
    rect(img, 0, 1, w * T - 1, 14, NAVY)
    hline(img, 1, w * T - 2, 2, WHITE)
    hline(img, 1, w * T - 2, 13, WHITE)
    roundel(img, 8.5, 8, "L2", pal_violet)
    tw = text_width(label)
    x = 16 + (w * T - 16 - tw) // 2
    text(img, x, 5, label, WHITE)
    return img


def sidewalk(kind):
    """Solid 2x1 street-top pieces: sidewalk slabs, asphalt, a manhole lid, a steam grate.
    All repeat sideways."""
    img = canvas(2, 1)
    if kind in ("sidewalk", "manhole", "grate"):
        rect(img, 0, 0, 15, 7, CONCRETE)
        hline(img, 0, 15, 0, WHITE)
        hline(img, 0, 15, 6, STL[1])
        hline(img, 0, 15, 7, NAVY)
        vline(img, 15, 1, 6, STL[1])
        dot(img, 4, 3, STL[2])
        dot(img, 10, 4, STL[2])
    if kind == "road":
        rect(img, 0, 0, 15, 7, ASPHALT)
        hline(img, 0, 15, 0, STL[0])
        hline(img, 0, 15, 7, NAVY)
        for x in (3, 11):
            dot(img, x, 3, STL[0])
        hline(img, 5, 10, 1, YEL[1])
    if kind == "manhole":
        rect(img, 2, 1, 13, 5, STL[0])
        hline(img, 2, 13, 1, NAVY)
        for x in range(3, 13, 2):
            dot(img, x, 3, NAVY)
        hline(img, 3, 12, 5, NAVY)
    if kind == "grate":
        rect(img, 2, 1, 13, 5, NAVY)
        for x in range(3, 13, 2):
            vline(img, x, 2, 4, STL[0])
    return img


def concrete_fill():
    img = canvas(2, 2)
    rect(img, 0, 0, 15, 15, STL[1])
    rng = random.Random(3)
    for _ in range(14):
        dot(img, rng.randrange(16), rng.randrange(16), STL[0])
    for _ in range(8):
        dot(img, rng.randrange(16), rng.randrange(16), STL[2])
    return img


# --------------------------------------------------------------------------------------
# Office decor (eth-office-day and eth-skyscraper-day).

def desk():
    """Office desk, 4x4 tiles: a monitor with a chart going up, a mug, a plant. The desk
    top (row 2) is one-way."""
    img = canvas(4, 4)
    # Monitor.
    rect(img, 6, 1, 23, 13, NAVY)
    rect(img, 7, 2, 22, 12, STL[0])
    rect(img, 8, 3, 21, 11, NAVY)
    pts = [(8, 10), (10, 9), (12, 10), (14, 7), (16, 8), (18, 5), (21, 3)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ImageDraw.Draw(img).line([x0, y0, x1, y1], fill=GRN[2])
    for x, top, bot, c in ((9, 7, 9, GRN[1]), (13, 8, 10, RED[1]), (17, 5, 8, GRN[1]), (20, 3, 6, GRN[1])):
        vline(img, x, top, bot, c)
    rect(img, 13, 14, 16, 15, STL[0])
    # Mug and a little plant.
    rect(img, 26, 10, 29, 15, WHITE)
    vline(img, 30, 11, 13, WHITE)
    hline(img, 26, 29, 10, SKY[1])
    rect(img, 1, 12, 4, 15, TERRA)
    for x, y in ((1, 9), (2, 8), (3, 10), (4, 9), (2, 11), (3, 7)):
        dot(img, x, y, GRN[1])
    # Desk.
    rect(img, 0, 16, 31, 19, BRN[2])
    hline(img, 0, 31, 16, WHITE)
    hline(img, 0, 31, 19, BRN[1])
    rect(img, 1, 20, 12, 31, BRN[1])
    for y in (22, 27):
        hline(img, 2, 11, y, BRN[0])
        dot(img, 6, y + 2, STL[2])
    rect(img, 28, 20, 30, 31, BRN[1])
    rect(img, 14, 20, 20, 21, STL[1])
    outline(img)
    hline(img, 0, 31, 16, WHITE)
    return img


def plant_tall():
    img = canvas(2, 4)
    rect(img, 4, 24, 11, 31, TERRA)
    hline(img, 3, 12, 24, TERRA)
    hline(img, 4, 11, 31, BRN[1])
    vline(img, 4, 25, 30, BRN[2])
    vline(img, 8, 8, 24, GRN[0])
    leaves = [(4, 8, -1), (11, 6, 1), (3, 15, -1), (12, 13, 1), (5, 20, -1), (11, 19, 1), (8, 3, 0)]
    for x, y, d in leaves:
        disc(img, x, y, 3.2, GRN[1])
        disc(img, x - 0.8, y - 0.8, 1.6, GRN[2])
        dot(img, x + d, y + 1, GRN[0])
    outline(img)
    return img


def plant_small():
    img = canvas(2, 2)
    rect(img, 4, 10, 11, 15, TERRA)
    hline(img, 3, 12, 10, TERRA)
    hline(img, 4, 11, 15, BRN[1])
    rect(img, 6, 3, 9, 9, GRN[1])
    vline(img, 7, 3, 9, GRN[2])
    rect(img, 3, 5, 4, 8, GRN[1])
    rect(img, 11, 4, 12, 7, GRN[1])
    hline(img, 4, 5, 8, GRN[1])
    hline(img, 10, 11, 7, GRN[1])
    dot(img, 7, 2, RED[1])
    outline(img)
    return img


def water_cooler():
    img = canvas(2, 4)
    # Bottle.
    rect(img, 4, 1, 11, 10, SKY[1])
    rect(img, 6, 11, 9, 12, SKY[0])
    vline(img, 5, 2, 9, WHITE)
    hline(img, 4, 11, 5, SKY[0])
    # Body.
    rect(img, 3, 13, 12, 31, WHITE)
    vline(img, 12, 13, 31, STL[2])
    rect(img, 5, 16, 10, 19, STL[1])
    dot(img, 6, 18, SKY[0])
    dot(img, 9, 18, RED[1])
    hline(img, 3, 12, 31, STL[1])
    outline(img)
    return img


def elevator():
    """Elevator, 4x5 tiles: an indicator with an up arrow, steel doors with a seam."""
    img = canvas(4, 5)
    rect(img, 0, 6, 31, 39, STL[0])
    rect(img, 2, 8, 29, 39, STL[2])
    vline(img, 15, 8, 39, STL[1])
    vline(img, 16, 8, 39, NAVY)
    vline(img, 3, 8, 39, WHITE)
    vline(img, 17, 8, 39, WHITE)
    for x in range(5, 28, 6):
        dot(img, x, 20, STL[1])
    # Indicator.
    rect(img, 10, 0, 21, 5, NAVY)
    text(img, 12, 0, "42", GRN[2], font=FONT3)
    poly(img, [(19, 1), (21, 4), (17, 4)], GRN[2])
    # Call button.
    rect(img, 0, 20, 1, 23, STL[1])
    outline(img)
    return img


def window_module():
    """Curtain-wall window, 4x4 tiles, repeats both ways: steel mullions on its left and
    top edges, clear panes (the sky pictures show through) with glints."""
    img = canvas(4, 4)
    rect(img, 0, 0, 31, 2, STL[1])
    hline(img, 0, 31, 0, STL[2])
    hline(img, 0, 31, 2, STL[0])
    rect(img, 0, 0, 2, 31, STL[1])
    vline(img, 0, 0, 31, STL[2])
    vline(img, 2, 0, 31, STL[0])
    hline(img, 3, 31, 16, STL[0])
    vline(img, 17, 3, 31, STL[0])
    for x0, y0 in ((5, 5), (20, 19)):
        for d in range(5):
            dot(img, x0 + d, y0 + 4 - d, WHITE)
        for d in range(3):
            dot(img, x0 + 2 + d, y0 + 6 - d, WHITE)
    return img


def server_rack():
    img = canvas(2, 4)
    rect(img, 1, 0, 14, 31, NAVY)
    rect(img, 2, 1, 13, 30, STL[0])
    rng = random.Random(9)
    for y in range(3, 29, 4):
        hline(img, 3, 12, y, NAVY)
        hline(img, 3, 12, y + 1, STL[1])
        for x in range(4, 12, 2):
            c = rng.choice([GRN[2], GRN[1], SKY[1], RED[1], STL[1]])
            dot(img, x, y + 2, c)
    return img


def coffee_machine():
    img = canvas(2, 2)
    rect(img, 2, 1, 13, 15, STL[0])
    rect(img, 3, 2, 12, 4, STL[1])
    dot(img, 4, 3, RED[1])
    dot(img, 6, 3, GRN[2])
    rect(img, 4, 7, 11, 13, NAVY)
    rect(img, 6, 10, 9, 13, WHITE)
    dot(img, 7, 8, BRN[0])
    dot(img, 7, 9, BRN[0])
    hline(img, 2, 13, 15, NAVY)
    outline(img)
    return img


def chart_screen():
    """Wall screen, 4x3 tiles: candles going up and +420%."""
    img = canvas(4, 3)
    rect(img, 0, 0, 31, 21, NAVY)
    rect(img, 1, 1, 30, 20, STL[0])
    rect(img, 2, 2, 29, 19, NAVY)
    rng = random.Random(5)
    y = 16
    for x in range(4, 27, 3):
        step = rng.choice([-3, -2, -1, 1])
        top = max(9, y + step)
        c = GRN[1] if top < y else RED[1]
        a, b = sorted((y, top))
        rect(img, x, a, x + 1, b + 1, c)
        vline(img, x, a - 1, b + 2, c)
        y = top
    text(img, 4, 3, "+420%", GRN[2], font=FONT3)
    rect(img, 13, 22, 18, 23, STL[0])
    return img


def kong_sign():
    """KONG CORP in gold mounted letters, 8x2 tiles, with a banana."""
    img = canvas(8, 2)
    layer = Image.new("RGBA", img.size, CLEAR)
    x0 = (64 - text_width("KONG CORP")) // 2
    text(layer, x0, 4, "KONG CORP", YEL[1])
    for y in range(4, 8):
        for x in range(64):
            if layer.getpixel((x, y)) == YEL[1]:
                layer.putpixel((x, y), YEL[2])
    for y in range(9, 11):
        for x in range(64):
            if layer.getpixel((x, y)) == YEL[1]:
                layer.putpixel((x, y), YEL[0])
    outline(layer, NAVY, diagonal=True)
    img.alpha_composite(layer)
    return img


def reception():
    """Reception desk, 6x3 tiles: marble top (row 0, one-way), violet front, KONG."""
    img = canvas(6, 3)
    rect(img, 0, 0, 47, 3, WHITE)
    hline(img, 0, 47, 3, CREAM)
    rect(img, 1, 4, 46, 23, VIO[1])
    vline(img, 1, 4, 23, VIO[2])
    hline(img, 1, 46, 23, VIO[0])
    rect(img, 1, 4, 46, 5, VIO[0])
    tw = text_width("KONG")
    text(img, (48 - tw) // 2, 10, "KONG", YEL[1], shadow=VIO[0])
    outline(img)
    hline(img, 0, 47, 0, WHITE)
    return img


def nft_frame():
    img = canvas(2, 2)
    rect(img, 0, 0, 15, 15, YEL[0])
    rect(img, 1, 1, 14, 14, YEL[1])
    rect(img, 2, 2, 13, 13, PINK[1])
    disc(img, 8, 9, 4.5, BRN[1])
    rect(img, 5, 9, 10, 13, CREAM)
    dot(img, 6, 8, NAVY)
    dot(img, 9, 8, NAVY)
    hline(img, 6, 9, 11, NAVY)
    rect(img, 4, 4, 11, 5, VIO[0])
    hline(img, 1, 14, 1, YEL[2])
    return img


def hodl_poster():
    img = canvas(2, 3)
    rect(img, 0, 0, 15, 23, NAVY)
    rect(img, 1, 1, 14, 22, PINK[1])
    text(img, 1, 2, "HODL", WHITE, font=FONT3, gap=0)
    eth_diamond(img, 8, 9, 12, WHITE, VIO[2], VIO[1], NAVY)
    hline(img, 1, 14, 22, PINK[0])
    return img


def ape_bust():
    """A gold ape bust on a plinth, 2x3 tiles: Kong Corp's founder."""
    img = canvas(2, 3)
    rect(img, 2, 17, 13, 23, VIO[1])
    hline(img, 2, 13, 17, VIO[2])
    hline(img, 2, 13, 23, VIO[0])
    disc(img, 8, 9, 6, YEL[0])
    disc(img, 7, 8, 5, YEL[1])
    rect(img, 4, 9, 11, 13, YEL[2])
    dot(img, 5, 8, NAVY)
    dot(img, 10, 8, NAVY)
    hline(img, 6, 9, 12, YEL[0])
    rect(img, 4, 15, 11, 16, YEL[0])
    dot(img, 1, 8, YEL[1])
    dot(img, 14, 8, YEL[1])
    outline(img)
    return img


# --------------------------------------------------------------------------------------
# Subway decor (eth-underground).

def wall_band():
    """2x2 tiles of subway wall with a teal and a violet stripe: paint it on the Back
    wall layer in a row to run a band along a station."""
    img = canvas(2, 2)
    subway_bond(img, 0, 0, 16, 16, SUB_TILE)
    rect(img, 0, 6, 15, 8, TEAL[1])
    hline(img, 0, 15, 6, TEAL[2])
    rect(img, 0, 9, 15, 10, VIO[1])
    hline(img, 0, 15, 11, VIO[0])
    return img


def station_sign(label):
    w = (16 + text_width(label) + 10 + 7) // 8
    return subway_sign(label, w)


def roundel_stamp():
    img = canvas(2, 2)
    roundel(img, 8, 8, "L2", VIO[1], ring=VIO[2])
    return img


def station_bench():
    img = canvas(4, 2)
    rect(img, 1, 5, 30, 7, BRN[1])
    hline(img, 1, 30, 5, YEL[2])
    rect(img, 2, 1, 29, 3, BRN[1])
    hline(img, 2, 29, 1, YEL[2])
    hline(img, 1, 30, 8, BRN[0])
    for x in (4, 26):
        rect(img, x, 1, x + 1, 15, STL[0])
        rect(img, x - 1, 14, x + 3, 15, STL[0])
    outline(img)
    return img


def turnstile():
    """Waist-high turnstile, 2x3 tiles: a steel cabinet with a card reader and its
    tripod arms turning out to the right."""
    img = canvas(2, 3)
    rect(img, 1, 9, 10, 22, STL[1])
    vline(img, 1, 9, 22, STL[2])
    hline(img, 1, 10, 9, STL[2])
    rect(img, 2, 10, 9, 11, NAVY)
    dot(img, 3, 10, GRN[1])
    dot(img, 5, 10, RED[1])
    rect(img, 3, 14, 8, 16, STL[0])
    rect(img, 0, 22, 11, 23, STL[0])
    # Hub and arms.
    rect(img, 10, 13, 11, 15, STL[0])
    hline(img, 11, 15, 14, STL[2])
    for i in range(4):
        dot(img, 12 + i, 13 - i, STL[2])
        dot(img, 12 + i, 15 + i, STL[0])
    outline(img)
    return img


def poster(kind):
    img = canvas(3, 4)
    rect(img, 0, 0, 23, 31, NAVY)
    if kind == "moon":
        rect(img, 1, 1, 22, 30, VIO[0])
        text(img, 6, 2, "WEN", YEL[2], font=FONT3)
        text(img, 2, 8, "MOON?", YEL[2], font=FONT3)
        disc(img, 15, 20, 5, CREAM)
        disc(img, 17, 18, 4.5, VIO[0])
        for x, y in ((4, 16), (9, 27), (20, 28), (5, 24)):
            dot(img, x, y, WHITE)
        # A tiny rocket.
        rect(img, 5, 19, 6, 23, WHITE)
        dot(img, 5, 18, PINK[1])
        dot(img, 6, 24, YEL[1])
        dot(img, 5, 25, YEL[1])
    elif kind == "dip":
        rect(img, 1, 1, 22, 30, CREAM)
        text(img, 2, 2, "BUY", NAVY, font=FONT3)
        text(img, 2, 8, "THE DIP", NAVY, font=FONT3, gap=0)
        for i, (top, bot, c) in enumerate([(15, 18, RED[1]), (17, 21, RED[1]), (20, 25, RED[1]), (19, 24, GRN[1]), (15, 21, GRN[1])]):
            rect(img, 3 + i * 4, top, 4 + i * 4, bot, c)
            vline(img, 3 + i * 4, top - 1, bot + 1, c)
    elif kind == "gas":
        rect(img, 1, 1, 22, 30, TEAL[1])
        text(img, 2, 2, "GAS", NAVY, font=FONT3)
        text(img, 2, 8, "FEES:", NAVY, font=FONT3)
        text(img, 2, 14, "0.01", WHITE, font=FONT3)
        # A smiling gas pump.
        rect(img, 8, 20, 15, 29, PINK[1])
        rect(img, 9, 21, 14, 23, WHITE)
        dot(img, 10, 26, NAVY)
        dot(img, 13, 26, NAVY)
        hline(img, 10, 13, 28, NAVY)
        vline(img, 17, 22, 27, NAVY)
        dot(img, 16, 21, NAVY)
    hline(img, 1, 22, 30, NAVY)
    return img


def car(piece):
    """Parked subway car, 4x4 tiles a piece: 'l' (cab with headlight and an L2 sign),
    'm' (window and door, repeatable), 'r' (rear). The roof row (0) is one-way."""
    img = canvas(4, 4)
    body = STL[2]
    rect(img, 0, 1, 31, 27, body)
    hline(img, 0, 31, 0, NAVY)
    hline(img, 0, 31, 1, STL[1])
    hline(img, 0, 31, 2, WHITE)
    # Stripes under the windows.
    rect(img, 0, 18, 31, 19, TEAL[1])
    rect(img, 0, 20, 31, 20, VIO[1])
    hline(img, 0, 31, 27, STL[0])
    rect(img, 0, 28, 31, 31, CLEAR)
    # Windows (lit inside) and a door.
    def win(x0, x1):
        rect(img, x0, 6, x1, 14, NAVY)
        rect(img, x0 + 1, 7, x1 - 1, 13, YEL[2])
        hline(img, x0 + 1, x1 - 1, 7, YEL[1])
        dot(img, x0 + 1, 12, WHITE)
    if piece == "m":
        win(3, 13)
        rect(img, 18, 5, 29, 26, NAVY)
        rect(img, 19, 6, 23, 25, STL[1])
        rect(img, 24, 6, 28, 25, STL[1])
        rect(img, 20, 8, 22, 14, YEL[2])
        rect(img, 25, 8, 27, 14, YEL[2])
        rect(img, 18, 18, 29, 20, NAVY)
        rect(img, 19, 18, 28, 19, TEAL[1])
        rect(img, 19, 20, 28, 20, VIO[1])
    elif piece == "l":
        win(12, 22)
        win(25, 31)
        # Rounded nose, headlight, L2 roundel.
        for y in range(1, 28):
            if y < 4 or y > 24:
                dot(img, 0, y, CLEAR)
        vline(img, 1, 3, 25, NAVY)
        vline(img, 0, 4, 24, NAVY)
        rect(img, 3, 6, 9, 11, NAVY)
        text(img, 4, 7, "L2", YEL[1], font=FONT3, gap=0)
        rect(img, 3, 22, 5, 24, YEL[1])
        dot(img, 3, 22, WHITE)
    elif piece == "r":
        win(0, 9)
        win(13, 23)
        for y in range(1, 28):
            if y < 4 or y > 24:
                dot(img, 31, y, CLEAR)
        vline(img, 30, 3, 25, NAVY)
        vline(img, 31, 4, 24, NAVY)
        rect(img, 26, 22, 28, 24, RED[1])
    # Bogies.
    for x in ((5, 13) if piece == "l" else (18, 26) if piece == "r" else (6, 22)):
        rect(img, x - 4, 28, x + 4, 29, NAVY)
        disc(img, x, 29.5, 2.4, NAVY)
        dot(img, x, 29, STL[1])
    return img


def tunnel_light():
    img = canvas(2, 2)
    rect(img, 1, 2, 4, 5, STL[0])
    hline(img, 4, 7, 4, STL[0])
    disc(img, 10, 7, 4, YEL[2])
    disc(img, 9.5, 6.5, 2, WHITE)
    for x in range(7, 14, 2):
        vline(img, x, 3, 11, STL[0])
    hline(img, 6, 13, 11, STL[0])
    outline(img)
    return img


def ibeam(cap):
    img = canvas(2, 2)
    rect(img, 4, 0, 11, 15, NAVY)
    rect(img, 5, 0, 10, 15, C("#2c2a50"))
    vline(img, 6, 0, 15, STL[0])
    vline(img, 9, 0, 15, STL[0])
    if cap:
        rect(img, 1, 0, 14, 3, NAVY)
        rect(img, 2, 1, 13, 2, STL[0])
        for x in (3, 7, 12):
            dot(img, x, 1, STL[2])
    else:
        dot(img, 7, 4, STL[1])
        dot(img, 7, 12, STL[1])
    return img


def tracks():
    img = canvas(2, 1)
    for x in range(1, 16, 5):
        rect(img, x, 5, x + 2, 7, BRN[0])
    rect(img, 0, 3, 15, 4, STL[1])
    hline(img, 0, 15, 3, STL[2])
    hline(img, 0, 15, 5, NAVY)
    return img


# --------------------------------------------------------------------------------------
# The sheets.

def brownstone_sheet():
    sh = Sheet("eth-brownstone-day", "ETH brownstone (day)", brownstone_base(), base_collision("eth-brownstone"))
    one = "oneway"
    for colour in ("teal", "pink", "yellow"):
        p = awning(colour)
        for k, desc in (("l", "left end"), ("m", "middle, repeat it"), ("r", "right end")):
            sh.place(Stamp(f"awning-{colour}-{k}", p[k], "funk",
                           f"{colour} striped awning, {desc}. Row 0 is one-way: its rail at y 0-1 is the walking surface. Lay l, m x n, r on one row.",
                           coll=rows_coll(2, [0], one), repeat="x" if k == "m" else None))
    sh.place(Stamp("sign-pizza", sign("PIZZA", 6, RED[1], PINK[1], RED[1], YEL[2], icon_pizza(), NAVY), "funk", "shop sign; hang over a shop window/awning"))
    sh.place(Stamp("sign-gm-cafe", sign("GM CAFE", 8, TEAL[1], TEAL[2], TEAL[0], WHITE, icon_cup(), NAVY), "funk", "shop sign"))
    sh.place(Stamp("sign-nft", sign("NFT", 4, VIO[1], PINK[2], VIO[0], YEL[1], None, NAVY), "funk", "shop sign (gallery)"))
    sh.place(Stamp("sign-bagels", sign("BAGELS", 6, YEL[1], YEL[2], YEL[0], NAVY, icon_bagel()), "funk", "shop sign"))
    for kind in ("pizza", "cafe", "nft", "bagel"):
        sh.place(Stamp(f"shop-window-{kind}", shop_window(kind), "funk", "display window at street level; its bottom row sits on the sidewalk"))
    sh.place(Stamp("shop-door", shop_door(), "funk", "glass shop door, 2x4; bottom on the sidewalk"))
    sh.place(Stamp("hotdog-cart", hotdog_cart(), "funk", "the Hot Dog Wassie's cart; put the NPC beside it. Row 0 (umbrella top) is one-way.", coll={(0, c): one for c in (1, 2)}))
    sh.place(Stamp("graffiti-wagmi", graffiti("WAGMI", PINK[1], PINK[2], TEAL[1]), "funk", "spray paint; Ground layer over a back wall (clear background)"))
    sh.place(Stamp("graffiti-gm", graffiti("GM", YEL[1], YEL[2], VIO[1], FONT3, 2), "funk", "spray paint; Ground layer over a back wall"))
    sh.place(Stamp("billboard", billboard(), "city", "giant ETH billboard 8x6 for a rooftop; row 0 (frame top) and row 5 (catwalk) are one-way. Put billboard-legs under it.",
                   coll={**rows_coll(8, [0], one), **rows_coll(8, [5], one)}))
    sh.place(Stamp("billboard-legs", billboard_legs(), "city", "steel legs and braces under the billboard; repeat it downwards", repeat="y"))
    sh.place(Stamp("water-tower", water_tower(), "city", "rooftop water tank 4x6; row 0 columns 1-2 (the flat roof top) are one-way", coll={(0, 1): one, (0, 2): one}))
    sh.place(Stamp("street-tree", street_tree(), "nature", "street tree 4x6 with its grate on the bottom row; stand it on the sidewalk"))
    sh.place(Stamp("street-lamp", street_lamp(), "nature", "bishop's-crook lamp post 2x6 (unlit by day); bottom on the sidewalk"))
    sh.place(Stamp("fountain", fountain(), "nature", "plaza fountain 6x4; row 2 (basin rim) is one-way", coll=rows_coll(6, [2], one)))
    sh.place(Stamp("planter", planter(), "nature", "rooftop garden bed 4x2; row 1 (the box top) is one-way", coll=rows_coll(4, [1], one)))
    sh.place(Stamp("bench", bench(), "nature", "park bench 4x2"))
    sh.place(Stamp("hydrant", hydrant(), "nature", "fire hydrant"))
    sh.place(Stamp("trash-can", trash_can(), "nature", "wire trash can (with a banana peel)"))
    sh.place(Stamp("news-box", news_box(), "nature", "newspaper box"))
    sh.place(Stamp("flower-box", flower_box(), "nature", "window flower box 2x1; under a facade window"))
    sh.place(Stamp("subway-sign", subway_sign("SUBWAY", 8), "city", "subway entrance sign 8x2 with the L2 roundel; over the stairs"))
    sh.place(Stamp("subway-globe", subway_globe(), "city", "entrance lamp post 2x4 with the green globe; one each side of the stairs"))
    sh.place(Stamp("subway-rail", subway_rail(), "city", "entrance railing 2x2; repeat it along the stair opening", repeat="x"))
    for k in ("l", "m", "r"):
        sh.place(Stamp(f"fire-escape-{k}", fire_escape(k), "city",
                       "fire escape balcony 2x2: l, m x n, r. Row 1 is one-way (grate floor at its top).",
                       coll=rows_coll(2, [1], one), repeat="x" if k == "m" else None))
    sh.place(Stamp("fire-ladder", fire_ladder(), "city", "fire escape ladder 2x2 (decor only, no climbing); repeat it downwards", repeat="y"))
    sh.place(Stamp("laundry-line", laundry_line(), "city", "laundry on a line 6x2; between two fire escapes"))
    sh.place(Stamp("ac-unit", ac_unit(), "city", "rooftop/window AC unit; row 0 is one-way", coll=rows_coll(2, [0], one)))
    sh.place(Stamp("satellite-dish", satellite_dish(), "city", "rooftop satellite dish"))
    for kind in ("sidewalk", "road", "manhole", "grate"):
        sh.place(Stamp(f"{kind}-top", sidewalk(kind), "city",
                       f"solid street-top piece 2x1 ({kind}); repeat it sideways along the street surface, fill under it with brick c blocks or concrete-fill",
                       coll=rows_coll(2, [0], "solid"), repeat="x"))
    sh.place(Stamp("concrete-fill", concrete_fill(), "city", "solid concrete fill 2x2; repeats both ways", coll=rows_coll(2, [0, 1], "solid"), repeat="xy"))
    return sh


def office_decor(sh):
    one = "oneway"
    sh.place(Stamp("desk", desk(), "office", "office desk 4x4 with a monitor (chart going up); row 2 (desk top) is one-way", coll=rows_coll(4, [2], one)))
    sh.place(Stamp("window-wall", window_module(), "office",
                   "curtain-wall window 4x4, Back wall layer, repeats both ways (mullions on its left/top edge); panes are clear so the sky pictures show through: leave the Ground layer empty there",
                   layer="Back wall", repeat="xy"))
    sh.place(Stamp("elevator", elevator(), "office", "elevator doors 4x5 with floor indicator; bottom on the floor"))
    sh.place(Stamp("chart-screen", chart_screen(), "office", "wall screen 4x3: candles up, +420%"))
    sh.place(Stamp("plant-tall", plant_tall(), "office", "potted plant 2x4"))
    sh.place(Stamp("water-cooler", water_cooler(), "office", "water cooler 2x4"))
    sh.place(Stamp("server-rack", server_rack(), "office", "server rack 2x4 with blinkenlights"))
    sh.place(Stamp("plant-small", plant_small(), "office", "small potted cactus 2x2"))
    sh.place(Stamp("coffee-machine", coffee_machine(), "office", "coffee machine 2x2; stand it on a desk or counter"))
    sh.place(Stamp("kong-sign", kong_sign(), "brand", "KONG CORP mounted gold letters 8x2, over the lobby or on a wall"))
    sh.place(Stamp("reception", reception(), "brand", "reception desk 6x3; row 0 (marble top) is one-way", coll=rows_coll(6, [0], one)))
    sh.place(Stamp("ape-bust", ape_bust(), "brand", "gold ape bust on a plinth 2x3"))
    sh.place(Stamp("hodl-poster", hodl_poster(), "brand", "HODL poster 2x3"))
    sh.place(Stamp("nft-frame", nft_frame(), "brand", "framed NFT ape 2x2"))


def office_sheet():
    sh = Sheet("eth-office-day", "ETH office (day)", office_base(), base_collision("wormhole-hq"))
    office_decor(sh)
    return sh


def skyscraper_sheet():
    sh = Sheet("eth-skyscraper-day", "ETH skyscraper (day)", skyscraper_base(), base_collision("eth-skyscraper"))
    office_decor(sh)
    return sh


SEWER_FIRST, SEWER_ROWS = 448, 9


def underground_sheet():
    sh = Sheet("eth-underground", "ETH underground (subway + sewer)", subway_base(), base_collision("eth-subway"))
    one = "oneway"
    sh.place(Stamp("sign-mainnet-st", station_sign("MAINNET ST"), "subsign", "station name sign: MAINNET ST (L2 roundel); on the platform wall"))
    sh.place(Stamp("sign-rollup-sq", station_sign("ROLLUP SQ"), "subsign", "station name sign: ROLLUP SQ"))
    for k in ("l", "m", "r"):
        sh.place(Stamp(f"car-{k}", car(k), "subgear",
                       "parked subway car 4x4 piece: l (cab), m x n (windows+door), r (rear). Row 0 (the roof) is one-way; the body is decor. Stand its wheels (row 3) on the track floor.",
                       coll=rows_coll(4, [0], one), repeat="x" if k == "m" else None))
    for kind in ("moon", "dip", "gas"):
        sh.place(Stamp(f"poster-{kind}", poster(kind), "subsign", "station poster 3x4 (crypto joke)"))
    sh.place(Stamp("wall-band", wall_band(), "subwall", "subway-tile wall with the teal+violet stripe, Back wall layer, repeat it sideways (matches the back block)", layer="Back wall", repeat="x"))
    sh.place(Stamp("roundel-l2", roundel_stamp(), "subsign", "L2 line roundel 2x2"))
    sh.place(Stamp("bench", station_bench(), "subgear", "station bench 4x2"))
    sh.place(Stamp("turnstile", turnstile(), "subgear", "turnstile 2x3"))
    sh.place(Stamp("tunnel-light", tunnel_light(), "subgear", "caged tunnel light 2x2, on a wall"))
    sh.place(Stamp("ibeam-cap", ibeam(True), "subgear", "steel column top 2x2 (under a ceiling)"))
    sh.place(Stamp("ibeam", ibeam(False), "subgear", "steel column 2x2; repeat it downwards", repeat="y"))
    sh.place(Stamp("tracks", tracks(), "subgear", "rails on sleepers 2x1, decor on top of a track floor; repeat sideways", repeat="x"))
    # The Trenches sewer rows, as they are.
    trenches = Image.open(PROJECT / "assets/tilesets/trenches.png").convert("RGBA")
    crop = trenches.crop((0, SEWER_FIRST // COLS * T, COLS * T, (SEWER_FIRST // COLS + SEWER_ROWS) * T))
    base = sh.append_rows(crop)
    tcoll = json.loads((STUDIO_TS / "trenches.json").read_text())["collision"]
    sewer_map = {}
    for i in range(SEWER_FIRST, SEWER_FIRST + SEWER_ROWS * COLS):
        sewer_map[i] = base + i - SEWER_FIRST
        cls = tcoll.get(str(i))
        if cls and cls != "empty":
            sh.coll[base + i - SEWER_FIRST] = cls
    sh.extra = {"sewer_base": base, "sewer_map": sewer_map}
    return sh


# --------------------------------------------------------------------------------------
# Backgrounds.

def bayer(x, y):
    return [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]][y % 4][x % 4]


SKY_BANDS = [C("#3a74e6"), C("#4c8cf0"), C("#64a6f6"), C("#80c0fa"), C("#a2d6fc"), C("#c8ecfc")]
SUN = [C("#ffb230"), C("#ffe050"), C("#fff8c8")]
CLOUD = [C("#ffffff"), C("#e2ecff"), C("#b4c8f2")]


def day_sky():
    """Banded azure, lighter at the horizon; each band hands over to the next through a
    2-row ordered dither on tile rows, so a band costs one tile. A sun in shades, chunky
    3-tone clouds, an ETH blimp and a plane's trail."""
    w, h = 256, 160
    img = Image.new("RGBA", (w, h), SKY_BANDS[0])
    px = img.load()
    edges = [0, 32, 56, 80, 104, 128]  # top of each band
    for y in range(h):
        band = max(i for i, e in enumerate(edges) if y >= e)
        nxt = min(band + 1, len(SKY_BANDS) - 1)
        to_edge = (edges[band + 1] if band + 1 < len(edges) else h) - y
        for x in range(w):
            c = SKY_BANDS[band]
            if nxt != band and to_edge <= 4:
                # 4 rows before the next band: 25%, 50%, 50%, 75% of its colour.
                level = {4: 3, 3: 6, 2: 9, 1: 12}[to_edge]
                if bayer(x, y) < level:
                    c = SKY_BANDS[nxt]
            px[x, y] = c

    def cloud(cx, cy, puffs, rng):
        """Puffs: (dx, dy, r). Lit white on top, light body, shaded flat underside."""
        layer = Image.new("RGBA", (w, h), CLEAR)
        for dx, dy, r in puffs:
            disc(layer, cx + dx, cy + dy, r, CLOUD[2])
        for dx, dy, r in puffs:
            disc(layer, cx + dx - 1, cy + dy - 2, r - 1, CLOUD[1])
        for dx, dy, r in puffs:
            disc(layer, cx + dx - 2, cy + dy - 3, r - 2.5, CLOUD[0])
        # Flat bottom.
        bottom = cy + max(dy for _, dy, _ in puffs) + 2
        for y in range(int(bottom), h):
            for x in range(w):
                layer.putpixel((x, y), CLEAR)
        for x in range(w):
            if layer.getpixel((x, int(bottom) - 1))[3]:
                layer.putpixel((x, int(bottom) - 1), CLOUD[2])
        return layer

    rng = random.Random(11)
    clouds = [
        (40, 30, [(-14, 2, 7), (-4, -3, 10), (8, 0, 8), (17, 3, 5)]),
        (150, 52, [(-9, 1, 6), (0, -2, 8), (10, 2, 6)]),
        (226, 82, [(-12, 2, 6), (-2, -2, 9), (9, 0, 7), (18, 3, 4)]),
        (92, 92, [(-6, 1, 5), (2, -1, 6), (9, 2, 4)]),
        (16, 112, [(-10, 2, 6), (0, -3, 9), (11, 1, 7), (21, 3, 5)]),
    ]
    for cx, cy, puffs in clouds:
        img.alpha_composite(cloud(cx, cy, puffs, rng))
        # The wrap: a cloud near an edge repeats on the other side.
        if cx < 30:
            img.alpha_composite(cloud(cx + w, cy, puffs, rng))
        if cx > w - 30:
            img.alpha_composite(cloud(cx - w, cy, puffs, rng))
    # The sun, wearing shades.
    sx, sy = 196, 26
    for a in range(12):
        ang = a * math.pi / 6 + 0.26
        for r in range(15, 19 if a % 2 == 0 else 17):
            dot(img, sx + round(math.cos(ang) * r), sy + round(math.sin(ang) * r), SUN[0])
            dot(img, sx + round(math.cos(ang) * r) + 1, sy + round(math.sin(ang) * r), SUN[0])
    disc(img, sx, sy, 12.5, SUN[0])
    disc(img, sx, sy, 11.5, SUN[1])
    disc(img, sx - 2, sy - 2, 7, SUN[2])
    navy = C("#28285a")
    rect(img, sx - 9, sy - 3, sx + 9, sy - 2, navy)
    rect(img, sx - 8, sy - 2, sx - 2, sy + 2, navy)
    rect(img, sx + 2, sy - 2, sx + 8, sy + 2, navy)
    dot(img, sx - 7, sy - 1, WHITE)
    dot(img, sx + 3, sy - 1, WHITE)
    for x in range(sx - 4, sx + 5):
        dy = round(((x - sx) / 4.0) ** 2 * 2)
        dot(img, x, sy + 8 - dy, SUN[0])
    # The ETH blimp.
    bx, by = 104, 22
    for y in range(-6, 7):
        half = int(17 * math.sqrt(max(0, 1 - (y / 6.5) ** 2)))
        for x in range(-half, half + 1):
            c = CLOUD[1] if y < -3 else (VIO[1] if y < 4 else VIO[0])
            dot(img, bx + x, by + y, c)
    poly(img, [(bx - 17, by - 1), (bx - 23, by - 6), (bx - 21, by), (bx - 23, by + 6)], VIO[0])
    rect(img, bx - 4, by + 7, bx + 4, by + 9, navy)
    eth_diamond(img, bx + 6, by - 4, 9, WHITE, CLOUD[1], VIO[1], navy)
    text(img, bx - 9, by - 2, "GM", WHITE, font=FONT3)
    # A plane drawing its trail across the top.
    for x in range(0, 62):
        dot(img, 252 - x, 9 + x // 10, CLOUD[0] if x % 7 else CLOUD[1])
    dot(img, 254, 8, navy)
    dot(img, 253, 8, WHITE)
    dot(img, 254, 7, WHITE)
    return img.convert("RGB")


LAV = {
    "far": C("#c6caf4"), "far_win": C("#b4baee"), "far_pink": C("#dccaf2"),
    "lit": C("#aab4ee"), "shade": C("#8a94d8"), "win": C("#d8ecff"), "edge": C("#eef2ff"),
    "deep": C("#727ac4"), "eth": C("#6a50d0"), "eth_lit": C("#c8b8ff"),
    "tank": C("#9a88b0"), "tank_d": C("#7a6c98"), "tree": C("#7ab49e"), "tree_d": C("#5a948a"),
}


def day_skyline():
    """Hazy daylight Manhattan, transparent above: a far row of pale towers (a few blush
    pink), the midtown landmarks (a stepped tower with an ETH diamond on its mast, a
    crowned art-deco spire with sunburst arches, a pyramid-roofed tower, a slim glass
    needle), then a nearer row with water tanks, and trees at the base. Sunlit faces
    left, shaded right, windows reflecting the sky on a 4 px grid so tiles repeat.
    The picture wraps left to right."""
    w, h = 256, 160
    img = Image.new("RGBA", (w, h), CLEAR)

    def R(x0, y0, x1, y1, c):
        for x in range(x0, x1 + 1):
            rect(img, x % w, y0, x % w, y1, c)

    def D(x, y, c):
        if 0 <= y < h:
            img.putpixel((x % w, y), c)

    def G(x, y):
        return img.getpixel((x % w, y))

    def windows(x0, x1, top, colour, on, step_y=4):
        for y in range(top - top % 4 + 4, h, step_y):
            for x in range(x0, x1 + 1):
                if x % 4 == 0 and G(x, y) == on:
                    D(x, y, colour)
                    D(x + 1, y, colour)

    def block(x0, wid, top, face, shade, win, edge=None):
        R(x0, top, x0 + wid - 1, h - 1, face)
        sw = max(2, wid // 4)
        R(x0 + wid - sw, top, x0 + wid - 1, h - 1, shade)
        if edge:
            R(x0, top, x0, h - 1, edge)
            R(x0, top, x0 + wid - sw - 1, top, edge)
        if win:
            windows(x0 + 2, x0 + wid - sw - 2, top + 2, win, face)

    rng = random.Random(21)
    # Far row: pale, low contrast, sparse windows; one in four blushes pink.
    x = 0
    k = 0
    while x < w:
        bw = rng.choice([16, 24, 16, 32])
        top = rng.randrange(84, 108) // 4 * 4
        face = LAV["far_pink"] if k % 4 == 2 else LAV["far"]
        R(x, top, x + bw - 1, h - 1, face)
        R(x + bw - 3, top, x + bw - 1, h - 1, LAV["far_win"])
        for y in range(top + 4, h, 8):
            for xx in range(x + 2, x + bw - 4, 4):
                D(xx, y, LAV["far_win"])
        if rng.random() < 0.4:
            R(x + bw // 2, top - 6, x + bw // 2, top - 1, LAV["far_win"])
        x += bw
        k += 1
    # The pyramid-roofed tower.
    px0, ptop = 112, 74
    R(px0, ptop, px0 + 15, h - 1, LAV["lit"])
    R(px0 + 11, ptop, px0 + 15, h - 1, LAV["shade"])
    R(px0, ptop, px0, h - 1, LAV["edge"])
    for y in range(ptop - 10, ptop):
        half = (y - (ptop - 10)) * 8 // 10
        R(px0 + 8 - half, y, px0 + 7, y, LAV["edge"])
        R(px0 + 8, y, px0 + 8 + half, y, LAV["lit"])
    R(px0 + 7, ptop - 14, px0 + 8, ptop - 11, LAV["eth_lit"])
    windows(px0 + 2, px0 + 9, ptop + 2, LAV["win"], LAV["lit"])
    # The crowned art-deco spire: stacked arches with sunburst windows, then a needle.
    cx, base = 172, 66
    R(cx - 9, base, cx + 8, h - 1, LAV["lit"])
    R(cx + 4, base, cx + 8, h - 1, LAV["shade"])
    R(cx - 9, base, cx - 9, h - 1, LAV["edge"])
    for i in range(5):
        half = 9 - 2 * i
        yb = base - 5 * i
        for y in range(yb - 6, yb):
            for xx in range(cx - half, cx + half):
                if ((xx + 0.5 - cx) / half) ** 2 + ((y + 0.5 - yb) / 6.0) ** 2 <= 1:
                    D(xx, y, LAV["edge"] if xx < cx else LAV["lit"])
        for kx in range(-half + 2, half - 1, 3):
            D(cx + kx, yb - 3, LAV["shade"])
            D(cx + kx, yb - 2, LAV["shade"])
            D(cx + kx - 1, yb - 2, LAV["shade"])
    for y in range(base - 46, base - 26):
        D(cx - 1, y, LAV["edge"])
        if y > base - 36:
            D(cx, y, LAV["lit"])
    windows(cx - 7, cx + 2, base + 2, LAV["win"], LAV["lit"])
    # The stepped tower with the ETH diamond on its mast.
    ex, base = 60, 58
    for half, top in [(15, base + 22), (11, base + 6), (8, base - 6), (5, base - 14)]:
        R(ex - half, top, ex + half - 1, h - 1, LAV["lit"])
        R(ex + half // 2, top, ex + half - 1, h - 1, LAV["shade"])
        R(ex - half, top, ex - half, h - 1, LAV["edge"])
        R(ex - half, top, ex + half // 2 - 1, top, LAV["edge"])
    windows(ex - 13, ex + 6, base - 12, LAV["win"], LAV["lit"])
    for y in range(base - 30, base - 14):
        D(ex - 1, y, LAV["edge"])
        D(ex, y, LAV["shade"])
    eth_diamond(img, ex, base - 45, 13, LAV["eth_lit"], LAV["eth"], LAV["eth"], LAV["deep"])
    # A slim glass needle by the wrap seam.
    nx = 226
    R(nx, 52, nx + 11, h - 1, LAV["lit"])
    R(nx + 8, 52, nx + 11, h - 1, LAV["shade"])
    R(nx, 52, nx, h - 1, LAV["edge"])
    for y in range(40, 52):
        half = (y - 40) * 6 // 12
        R(nx + 6 - half, y, nx + 5, y, LAV["edge"])
        R(nx + 6, y, nx + 6 + half, y, LAV["lit"])
    for y in range(26, 40):
        D(nx + 5, y, LAV["edge"])
    for y in range(56, h, 4):
        R(nx + 1, y, nx + 7, y, LAV["win"])
    # Near row: lower blocks with water tanks and a lit cornice.
    x = 4
    while x < w + 4:
        bw = rng.choice([24, 32, 24, 40])
        top = rng.randrange(112, 128) // 4 * 4
        block(x, bw, top, LAV["shade"], LAV["deep"], LAV["lit"], LAV["lit"])
        if rng.random() < 0.6:
            tx = x + rng.randrange(4, max(5, bw - 12))
            R(tx, top - 11, tx + 7, top - 5, LAV["tank"])
            R(tx + 5, top - 11, tx + 7, top - 5, LAV["tank_d"])
            for kk in range(5):
                R(tx + kk, top - 12 - kk // 2, tx + 7 - kk, top - 12 - kk // 2, LAV["tank"])
            R(tx + 1, top - 4, tx + 1, top - 1, LAV["tank_d"])
            R(tx + 6, top - 4, tx + 6, top - 1, LAV["tank_d"])
        x += bw
    # Trees along the base.
    for tx in range(6, w, 22):
        r = 4 + (tx * 7) % 3
        disc(img, tx, h - 6, r, LAV["tree_d"])
        disc(img, tx - 1, h - 7, r - 1.5, LAV["tree"])
    rect(img, 0, h - 2, w - 1, h - 1, LAV["tree_d"])
    return img


# --------------------------------------------------------------------------------------

def check(sheet_img):
    pals, tile_pals = pack(sheet_img)
    return {"tiles": len(tile_pals), "palettes": len(pals)}


def tileset_doc(sh):
    return {"version": 1, "name": sh.name, "image": f"generated/tilesets/{sh.id}.png",
            "collision": {str(k): v for k, v in sorted(sh.coll.items()) if v != "empty"}}


def main():
    # --docs DIR: also write each tileset's studio document (image + collision) as DIR/<id>.json,
    # for the studio's write_document (kind tileset).
    docs_dir = Path(sys.argv[sys.argv.index("--docs") + 1]) if "--docs" in sys.argv else None
    GEN_TS.mkdir(parents=True, exist_ok=True)
    GEN_BG.mkdir(parents=True, exist_ok=True)
    sheets = [office_sheet(), brownstone_sheet(), skyscraper_sheet(), underground_sheet()]
    manifest = {
        "about": "Ethereum City by day: decor stamps appended under tiles 0-159 of each tileset. "
                 "A stamp's tile at (row r, col c) is tile + r*16 + c (16 columns). Room cells store tile+1. "
                 "'blank' lists stamp cells that are fully transparent: leave them empty (0) in rooms. "
                 "Stamps go on the Ground layer unless 'layer' says otherwise; collision lists the tiles that are not empty. "
                 "Made by tools/eth-city-day/draw-tiles.py.",
        "block_layout": {
            "note": "Tiles 0-159 keep the tilegen layout of the source sheet (8x5 blocks of 16 px). "
                    "Block (col c, row r): TL=(2r)*16+2c, TR=TL+1, BL=TL+16, BR=TL+17. Collision of 0-159 is the source's.",
            "rows": BLOCK_LAYOUT,
            "collision": "solid 0-71, 80-87, 145, 146, 150-153; oneway 72-77; hazard 78, 79, 94, 95; slope-up 129, 144; slope-down 130, 147; "
                         "slope-up-low 134, 148; slope-up-high 135, 149; slope-down-high 136, 154; slope-down-low 137, 155",
        },
        "tilesets": {},
    }
    sources = {"eth-office-day": "wormhole-hq", "eth-brownstone-day": "eth-brownstone",
               "eth-skyscraper-day": "eth-skyscraper", "eth-underground": "eth-subway"}
    base_notes = {
        "eth-office-day": "Daylight office: pale steel-blue panels, teal trim, quiet pale back wall. The window block "
                          "(108,109,124,125) is a porthole with CLEAR glass: the sky pictures show through it when the Ground "
                          "layer is empty there. Spikes stay steel. Suggested dimLevel 1-2 (Back wall dimmed).",
        "eth-brownstone-day": "Sunny brick (front: saturated, dark mortar, cream stone cap; back wall: pale salmon brick). "
                              "Window block = sash window with sky-blue panes (opaque). tuft = grass, flower = yellow/pink, "
                              "torch = unlit teal lamp, vine = green ivy, spikes = orange traffic cones (still hazard). "
                              "Suggested dimLevel 1-2.",
        "eth-skyscraper-day": "Kong Tower lobby: cream limestone blocks with GOLD trim (the old snow cap), pale glass-blue "
                              "back wall. The arched window block has CLEAR panes (sky pictures show through). tuft/vine are "
                              "green plants. Suggested dimLevel 1-2.",
        "eth-underground": "Clean NYC subway: light steel panels with violet seams and a teal top stripe; back blocks "
                           "(back, back-alt, back-shadow) redrawn as cream glazed subway tile in running bond; the window "
                           "block is a station clock; spikes = steel third rail (hazard). Use stamp wall-band on the Back "
                           "wall layer for the teal+violet band. Rows from sewer_base on are the Trenches sewer, unchanged "
                           "and darker by design. Suggested dimLevel 3-5.",
    }
    for sh in sheets:
        path = GEN_TS / f"{sh.id}.png"
        sh.img.save(path)
        cost = check(sh.img)
        entry = {"image": f"generated/tilesets/{sh.id}.png", "source": sources[sh.id], "columns": COLS,
                 "tiles": cost["tiles"], "palettes": cost["palettes"], "base": base_notes[sh.id], "stamps": sh.stamps}
        if sh.extra:
            entry["sewer_base"] = sh.extra["sewer_base"]
            entry["sewer_note"] = ("Trenches tiles 448-591 (rows 28-36) appended as-is: new index = trenches index - 448 + sewer_base. "
                                   "Collision copied from studio/tilesets/trenches.json. Arcade module and shaft recipes in reports/studio.md 1b apply after remapping.")
            entry["sewer_map"] = {str(k): v for k, v in sh.extra["sewer_map"].items()}
            manifest["sewer_map"] = entry["sewer_map"]
        manifest["tilesets"][sh.id] = entry
        print(f"{sh.id}: {sh.img.width}x{sh.img.height}, {cost['tiles']} tiles, {cost['palettes']} palettes, {len(sh.stamps)} stamps -> {path}")
        if docs_dir:
            docs_dir.mkdir(parents=True, exist_ok=True)
            (docs_dir / f"{sh.id}.json").write_text(json.dumps(tileset_doc(sh), indent=2) + "\n")
    sky = day_sky()
    sky.save(GEN_BG / "eth-day-sky.png")
    skyline = day_skyline()
    skyline.save(GEN_BG / "eth-day-skyline.png")
    for name, im in (("eth-day-sky", sky), ("eth-day-skyline", skyline)):
        tiles, pals = picture_cost(im)
        manifest.setdefault("backgrounds", {})[name] = {"image": f"generated/backgrounds/{name}.png", "tiles": tiles, "palettes": pals}
        print(f"{name}: {tiles} distinct tiles, {pals} palettes")
    (GEN_TS / "eth-day-manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print("wrote", GEN_TS / "eth-day-manifest.json")


if __name__ == "__main__":
    main()
