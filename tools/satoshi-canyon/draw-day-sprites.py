#!/usr/bin/env python3
"""The sprites of Satoshi Canyon's daytime redesign (level 5): the levers, wagons,
signer consoles and vault, the town's wassies, the wildlife, and redraws of the blocks,
the stalactite and the runaway cart for daylight. First-pass art by script, as the
author asked; the author may repaint any file. Pillow only, deterministic.

Every sheet uses ONE palette file, so they cost a single GBA sprite palette between
them: project/generated/palettes/canyon-life.png (4x4, slot 0 transparent).

Frames are numbered row by row from 0 at the top-left; characters face right with their
feet on the bottom row unless a sheet says otherwise. SHEETS below lists each sheet's
frame size, anchor and animations (the studio's sprite documents are made from it).

    python3 tools/satoshi-canyon/draw-day-sprites.py [--force] [--docs DIR]
    python3 tools/satoshi-canyon/draw-day-sprites.py --contact DIR   # preview only

--docs DIR writes the sprite documents (for the studio's write_document) there. Files
already there are left alone unless --force.
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from daykit import FONT5, Parts, contact_sheet, snap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
SPRITES = PROJECT / "generated" / "sprites"
PALETTES = PROJECT / "generated" / "palettes"
PALETTE_FILE = "canyon-life.png"

# --------------------------------------------------------------------------------------
# The shared palette. Letters name its slots in the drawings.

HEX = [
    ("K", "#28103c"),  # 1 outline, a deep plum
    ("W", "#ffffff"),  # 2 white
    ("C", "#ffe0a8"),  # 3 cream
    ("Y", "#ffc820"),  # 4 gold
    ("O", "#f87820"),  # 5 orange
    ("R", "#e43048"),  # 6 red
    ("M", "#802c38"),  # 7 maroon / dark wood
    ("N", "#b86838"),  # 8 wood
    ("P", "#ff78b0"),  # 9 pink
    ("S", "#60c8ff"),  # 10 sky blue
    ("B", "#2c5cd8"),  # 11 blue
    ("G", "#70d848"),  # 12 green
    ("g", "#187c48"),  # 13 dark green
    ("L", "#c0b8e0"),  # 14 light grey (lavender)
    ("D", "#685890"),  # 15 slate
]


def _rgb(h):
    h = h.lstrip("#")
    return tuple(snap(int(h[i:i + 2], 16)) for i in (0, 2, 4))


PAL = [None] + [_rgb(h) for _, h in HEX]
assert len(set(PAL[1:])) == 15
KEY = {".": 0, " ": 0, **{k: i + 1 for i, (k, _) in enumerate(HEX)}}
K, W, C, Y, O, R, M, N, P, S, B, G, g, L, D = range(1, 16)

RAMPS = {
    "white": (L, W, W),
    "grey": (D, L, W),
    "slate": (K, D, L),
    "yellow": (O, Y, C),
    "gold": (O, Y, W),
    "orange": (M, O, Y),
    "red": (M, R, P),
    "maroon": (K, M, R),
    "wood": (M, N, O),
    "tan": (N, C, W),
    "pink": (R, P, C),
    "sky": (B, S, W),
    "blue": (K, B, S),
    "green": (g, G, C),
    "dgreen": (K, g, G),
}

# --------------------------------------------------------------------------------------
# Index grids.


def blank(w, h):
    return [[0] * w for _ in range(h)]


def ascii_art(text, key=KEY):
    rows = [r.strip() for r in text.strip("\n").split("\n") if r.strip()]
    width = max(len(r) for r in rows)
    return [[key[ch] for ch in r.ljust(width, ".")] for r in rows]


def stamp(dst, src, x0=0, y0=0, clear=False):
    """Copies src's opaque pixels (all of them with clear) onto dst at (x0, y0)."""
    if isinstance(src, str):
        src = ascii_art(src)
    for y, row in enumerate(src):
        for x, v in enumerate(row):
            yy, xx = y0 + y, x0 + x
            if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]) and (v or clear):
                dst[yy][xx] = v
    return dst


def art(text, w=16, h=16, x=0, y=0):
    return stamp(blank(w, h), text, x, y)


def put(img, x, y, v):
    if 0 <= y < len(img) and 0 <= x < len(img[0]):
        img[y][x] = v


def pts(img, v, *points):
    for x, y in points:
        put(img, x, y, v)


def fill(img, x0, y0, x1, y1, v):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(img, x, y, v)


def copy(img):
    return [row[:] for row in img]


def flip(img):
    return [row[::-1] for row in img]


def shift(img, dx, dy):
    h, w = len(img), len(img[0])
    out = blank(w, h)
    for y in range(h):
        for x in range(w):
            if 0 <= y - dy < h and 0 <= x - dx < w:
                out[y][x] = img[y - dy][x - dx]
    return out


def outline(img, k=K):
    """Closes the silhouette: every clear pixel next to an opaque one becomes k."""
    h, w = len(img), len(img[0])
    out = copy(img)
    for y in range(h):
        for x in range(w):
            if img[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < w and 0 <= y + dy < h and img[y + dy][x + dx]:
                    out[y][x] = k
                    break
    return out


def disc(img, cx, cy, r, v, ry=None):
    ry = r if ry is None else ry
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if ((x + 0.5 - cx) / r) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                put(img, x, y, v)


def line(img, x0, y0, x1, y1, v):
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    for i in range(n + 1):
        put(img, round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), v)


def to_image(img):
    h, w = len(img), len(img[0])
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = out.load()
    for y in range(h):
        for x in range(w):
            if img[y][x]:
                px[x, y] = (*PAL[img[y][x]], 255)
    return out


def parts(w, h):
    return Parts(w, h, RAMPS, out=K)


# --------------------------------------------------------------------------------------
# Machines: lever, signer console, wagon, lift, bucket, vault, gate, HUD keys.

def lever_knob(img, cx, cy, core):
    """A bright round target on top of the handle: the part to shoot."""
    disc(img, cx, cy, 4.1, K)
    disc(img, cx, cy, 3.2, W)
    disc(img, cx, cy, 2.1, core)
    x, y = int(cx - 0.5), int(cy - 0.5)
    put(img, x, y, W if core == Y else Y)
    put(img, int(cx - 2.2), int(cy - 1.6), W)


def lever_frame(state):
    img = blank(16, 16)
    core, lamp = {"off": (R, R), "on": (G, G), "mid": (O, Y)}[state]
    knob = {"off": (4.0, 4.0), "on": (12.0, 4.0), "mid": (8.0, 4.0)}[state]
    # The thick shaft from the pivot to the knob.
    tx = {"off": 4.5, "on": 10.5, "mid": 7.5}[state]
    for dx in (-1, 2):
        line(img, 7.5 + dx, 10, tx + dx, 5, K)
    line(img, 7.5, 10, tx, 5, W)
    line(img, 8.5, 10, tx + 1, 5, L)
    lever_knob(img, knob[0], knob[1], core)
    # The housing: gold-capped iron with the signal lamp.
    stamp(img, """
    ..KKKKKKKKKKKK..
    .KYYYYYYYYYYYYK.
    .KDLLLKKKKLLDDK.
    .KDLWKxxxxKWLDK.
    .KDDDDKKKKDDDDK.
    .KKKKKKKKKKKKKK.
    """.replace("x", {R: "R", G: "G", Y: "Y"}[lamp]), 0, 10)
    put(img, 6, 13, W)
    if state == "on":
        pts(img, G, (3, 13), (12, 13))
    if state == "off":
        pts(img, R, (3, 13), (12, 13))
    return img


def lever():
    return [lever_frame("off"), lever_frame("on"), lever_frame("mid")]


BTC = """
..#.#..
#####..
.##.##.
.##.##.
.####..
.##.##.
.##.##.
#####..
..#.#..
"""


def btc(img, x, y, v, shadow=None):
    rows = [r.strip() for r in BTC.strip().split("\n")]
    for pass_v, d in ([(shadow, 1)] if shadow else []) + [(v, 0)]:
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    put(img, x + xx + d, y + yy + d, pass_v)


def signer_frame(state):
    """0 dark, 1-2 signed and glowing."""
    lit = state > 0
    img = blank(16, 32)
    body = (O, Y, C) if lit else (K, D, L)
    dark, base, light = body
    # Cap, screen head, neck and stepped base.
    fill(img, 5, 4, 10, 4, base)
    fill(img, 3, 5, 12, 5, base)
    fill(img, 2, 6, 13, 19, base)
    fill(img, 4, 20, 11, 25, base)
    fill(img, 3, 26, 12, 27, base)
    fill(img, 1, 28, 14, 30, base)
    img = outline(img)
    for x0, x1, y in ((5, 10, 4), (3, 4, 5), (3, 12, 28), (2, 13, 28)):
        fill(img, x0, y, x1, y, light)
    fill(img, 2, 6, 2, 18, light)
    fill(img, 13, 6, 13, 19, dark if not lit else O)
    fill(img, 3, 19, 13, 19, dark if not lit else O)
    fill(img, 4, 20, 4, 25, light)
    fill(img, 11, 20, 11, 25, dark if not lit else O)
    fill(img, 1, 30, 14, 30, dark if not lit else O)
    fill(img, 4, 20, 11, 20, K)
    fill(img, 3, 26, 12, 26, light)
    fill(img, 3, 27, 12, 27, K)
    # The screen with the Bitcoin.
    fill(img, 3, 7, 12, 17, K)
    if lit:
        fill(img, 4, 8, 11, 16, O)
        btc(img, 5, 8, W if state == 1 else C, M)
        for x, y in ((3, 7), (12, 7), (3, 17), (12, 17)):
            put(img, x, y, Y)
    else:
        btc(img, 5, 8, D)
    # The keyhole.
    disc(img, 8, 22.5, 2.0, K)
    fill(img, 7, 23, 8, 25, K)
    if lit:
        pts(img, W, (7, 22), (8, 22), (7, 23), (8, 23), (7, 24))
        pts(img, C, (8, 24))
    else:
        pts(img, L, (5, 22), (10, 22), (5, 23))
    # The lamp on top.
    lamp = G if lit else R
    fill(img, 7, 2, 8, 3, lamp)
    pts(img, K, (6, 2), (9, 2), (6, 3), (9, 3), (7, 1), (8, 1))
    put(img, 7, 2, W)
    if lit:
        marks = [(1, 3), (14, 12), (0, 22)] if state == 1 else [(14, 2), (0, 11), (15, 24)]
        for x, y in marks:
            for dx, dy, v in ((0, 0, W), (-1, 0, Y), (1, 0, Y), (0, -1, Y), (0, 1, Y)):
                put(img, x + dx, y + dy, v)
    return img


def signer():
    return [signer_frame(0), signer_frame(1), signer_frame(2)]


def wheel(img, x0, y0, phase):
    """A 6x4 iron wheel whose spoke turns with phase."""
    stamp(img, """
    .KKKK.
    KLDDDK
    KDDDDK
    .KKKK.
    """, x0, y0)
    spots = [[(2, 1), (3, 2)], [(3, 1), (2, 2)], [(1, 2), (4, 1)]][phase]
    for x, y in spots:
        put(img, x0 + x, y0 + y, W)


def wagon_frame(phase):
    img = blank(32, 16)
    # Thin rim corners above, the rim at row 6.
    for x0 in (1, 29):
        fill(img, x0, 3, x0 + 1, 5, S)
        pts(img, K, (x0 - 1, 3), (x0 - 1, 4), (x0 - 1, 5), (x0 + 2, 3), (x0 + 2, 4), (x0 + 2, 5), (x0, 2), (x0 + 1, 2))
        put(img, x0, 3, W)
    fill(img, 0, 6, 31, 6, S)
    pts(img, W, (2, 6), (3, 6), (4, 6), (8, 6))
    pts(img, K, (0, 6), (31, 6))
    fill(img, 0, 7, 31, 7, K)
    pts(img, B, (1, 7), (30, 7))
    # The body, sloping in towards the wheels.
    for y, inset in ((8, 1), (9, 2), (10, 2), (11, 3), (12, 3)):
        fill(img, inset + 1, y, 30 - inset, y, B)
        pts(img, K, (inset, y), (31 - inset, y))
        put(img, inset + 1, y, S)
    fill(img, 4, 13, 27, 13, K)
    # Rivets and the friendly yellow arrow.
    for x in (5, 26):
        pts(img, S, (x, 8), (x, 11))
    # A big double chevron: it points where the cart goes.
    for x0 in (10, 17):
        for dy, off in enumerate((0, 1, 2, 1, 0)):
            y = 8 + dy
            pts(img, Y, (x0 + off, y), (x0 + off + 1, y), (x0 + off + 2, y))
            put(img, x0 + off + 3, y, K)
            put(img, x0 + off - 1, y, K)
        put(img, x0, 8, C)
        put(img, x0 + 1, 8, C)
    wheel(img, 5, 12, phase)
    wheel(img, 21, 12, phase)
    if phase:
        marks = [(1, 13), (0, 13), (2, 15)] if phase == 1 else [(0, 15), (2, 13), (3, 14)]
        for i, (x, y) in enumerate(marks):
            put(img, x, y, W if i == 0 else L)
    return img


def wagon():
    return [wagon_frame(0), wagon_frame(1), wagon_frame(2)]


def lift_frame(phase):
    img = blank(32, 16)
    # Surface at row 8: lit planks with iron corners over an iron rim painted with
    # yellow hazard marks (so it reads as a machine, not a bridge).
    fill(img, 0, 8, 31, 8, C)
    fill(img, 0, 9, 31, 9, N)
    fill(img, 0, 10, 31, 10, M)
    for x in (7, 15, 23):
        fill(img, x, 9, x, 10, K)
        put(img, x, 8, N)
    for x in range(32):
        put(img, x, 11, Y if (x // 3) % 2 == 0 else K)
        put(img, x, 12, O if ((x + 1) // 3) % 2 == 0 else K)
    for x in (0, 28):
        fill(img, x, 8, x + 3, 11, D)
        fill(img, x, 8, x + 3, 8, W)
        fill(img, x, 9, x, 11, L)
        pts(img, Y, (x + 2, 10))
    pts(img, K, (0, 8), (31, 8), (0, 11), (31, 11), (0, 12), (31, 12))
    # Chains at both ends and a gear with its counterweight below.
    for x in (2, 28):
        for k in range(3):
            y = 13 + k
            odd = (k + phase) % 2
            if odd:
                pts(img, L, (x, y), (x + 1, y))
            else:
                put(img, x, y, D)
                put(img, x + 1, y, L)
    stamp(img, """
    .KDDDDDDDDK.
    ..KLYYYYLK..
    ...KKKKKK...
    """, 10, 13)
    spots = [[(13, 13), (17, 14)], [(15, 13), (19, 14)], [(17, 13), (13, 14)]][phase]
    for x, y in spots:
        put(img, x, y, W)
    if phase:
        pts(img, K, (11 + phase, 13), (20 - phase, 13))
    return img


def lift():
    return [lift_frame(0), lift_frame(1), lift_frame(2)]


def bucket_frame(phase):
    img = blank(32, 32)
    # The thin ropes down the edges, from the yoke.
    for x in (1, 30):
        for y in range(8, 24):
            put(img, x, y, K)
            if (y + phase) % 3 == 0:
                put(img, x, y, N)
    # The yoke and the hanger under the wheel.
    fill(img, 1, 7, 30, 7, D)
    fill(img, 2, 6, 29, 6, L)
    fill(img, 1, 8, 30, 8, K)
    fill(img, 2, 5, 11, 5, K)
    fill(img, 20, 5, 29, 5, K)
    pts(img, K, (0, 6), (0, 7), (31, 6), (31, 7), (1, 5), (30, 5))
    fill(img, 3, 8, 4, 9, K)
    fill(img, 27, 8, 28, 9, K)
    fill(img, 14, 5, 17, 5, D)
    # The pulley wheel, rows 0-5.
    disc(img, 16, 3, 3.6, K, 3.2)
    disc(img, 16, 3, 2.6, L, 2.3)
    spokes = [[(15, 1), (16, 4)], [(17, 2), (14, 3)], [(17, 4), (14, 2)]][phase]
    for x, y in spokes:
        put(img, x, y, D)
    fill(img, 15, 2, 16, 3, Y)
    put(img, 15, 2, W)
    pts(img, K, (13, 5), (18, 5), (12, 4), (19, 4))
    # A bulb of a warning lamp on the yoke ends.
    for x in (6, 25):
        pts(img, Y if phase != 2 else W, (x, 5))
        pts(img, K, (x - 1, 5), (x + 1, 5), (x, 4))
    # The floor: surface at row 24, painted red and cream, a gold rail under.
    fill(img, 0, 24, 31, 24, C)
    fill(img, 0, 25, 31, 27, R)
    fill(img, 0, 28, 31, 28, M)
    for x0 in range(3, 30, 8):
        fill(img, x0, 25, x0 + 2, 27, C)
        fill(img, x0, 27, x0 + 2, 27, L)
    fill(img, 0, 29, 31, 29, K)
    pts(img, K, (0, 24), (31, 24), (0, 25), (0, 26), (0, 27), (0, 28), (31, 25), (31, 26), (31, 27), (31, 28))
    for x in (1, 30):
        fill(img, x, 24, x, 25, Y)
    for x in (5, 24):
        fill(img, x, 30, x + 2, 30, D)
        fill(img, x, 31, x + 2, 31, K)
        pts(img, K, (x - 1, 30), (x + 3, 30))
    return img


def bucket():
    return [bucket_frame(0), bucket_frame(1), bucket_frame(2)]


def arch_mask(x, y, x0, x1, y0, r):
    """Whether (x, y) is inside a rectangle from y0 down whose top corners are rounded."""
    if x < x0 or x > x1 or y < y0:
        return False
    for cx in (x0 + r, x1 - r):
        outer = x < cx if cx == x0 + r else x > cx
        if outer and y < y0 + r and (x - cx) ** 2 + (y - (y0 + r)) ** 2 > r * r + r * 0.6:
            return False
    return True


def vault_frame_only():
    img = blank(32, 64)
    for y in range(64):
        for x in range(32):
            if arch_mask(x, y, 0, 31, 0, 11) and not arch_mask(x, y, 5, 26, 6, 7):
                c = D
                if not arch_mask(x - 1, y - 1, 0, 31, 0, 11) or x == 1:
                    c = L
                put(img, x, y, c)
    # Gold lining round the opening and the outline.
    for y in range(64):
        for x in range(32):
            if img[y][x] == 0:
                continue
            inner = any(arch_mask(x + dx, y + dy, 5, 26, 6, 7) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            outer = any(not arch_mask(x + dx, y + dy, 0, 31, 0, 11) and y + dy < 64 for dx, dy in ((1, 0), (-1, 0), (0, -1)))
            if inner:
                img[y][x] = Y if x < 16 else O
            if outer:
                img[y][x] = K
    # Rivets down the jambs and over the arch.
    for x, y in [(2, 14), (2, 26), (2, 38), (2, 50), (2, 60), (29, 14), (29, 26), (29, 38), (29, 50), (29, 60), (7, 3), (15, 2), (24, 3)]:
        put(img, x, y, W)
        put(img, x, y + 1, K)
    # Footing blocks.
    for x0 in (0, 26):
        fill(img, x0, 61, x0 + 5, 63, Y)
        fill(img, x0, 63, x0 + 5, 63, O)
        fill(img, x0, 60, x0 + 5, 60, K)
    return img


def vault_slab(lamps):
    img = blank(32, 64)
    for y in range(64):
        for x in range(32):
            if arch_mask(x, y, 5, 26, 6, 7):
                c = L
                if x >= 23:
                    c = D
                if not arch_mask(x - 1, y - 1, 5, 26, 6, 7) and x < 23:
                    c = W
                put(img, x, y, c)
    # Plate seams and bolts.
    for y in (20, 47):
        fill(img, 5, y, 26, y, D)
        fill(img, 5, y + 1, 26, y + 1, W)
    for x, y in ((7, 23), (24, 23), (7, 44), (24, 44), (7, 51), (24, 51), (7, 60), (24, 60)):
        put(img, x, y, K)
        put(img, x - 0, y - 1, W)
    fill(img, 5, 63, 26, 63, K)
    # Three lamps on a slate strip.
    fill(img, 6, 9, 25, 16, D)
    fill(img, 6, 17, 25, 17, W)
    for i, x0 in enumerate((7, 13, 19)):
        lamp = """
        .KKKK.
        KKGGKK
        KGWGGK
        KGGGgK
        KKggKK
        .KKKK.
        """ if i < lamps else """
        .KKKK.
        KKMMKK
        KMRMMK
        KMMMMK
        KKMMKK
        .KKKK.
        """
        stamp(img, lamp, x0, 10)
    # The great wheel.
    cx, cy = 16, 34
    for y in range(22, 47):
        for x in range(4, 29):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if 7.0 <= d <= 10.2:
                put(img, x, y, Y if (x - cx) + (y - cy) < 3 else O)
            if 10.2 < d <= 11.2 or 6.0 <= d < 7.0:
                put(img, x, y, K)
    for k in range(6):
        a = k * math.pi / 3 + math.pi / 6
        for r in range(2, 7):
            x, y = cx - 0.5 + math.cos(a) * r, cy - 0.5 + math.sin(a) * r
            put(img, int(round(x)), int(round(y)), Y)
            put(img, int(round(x)) + 1, int(round(y)), O)
        hx, hy = cx - 0.5 + math.cos(a) * 8.6, cy - 0.5 + math.sin(a) * 8.6
        put(img, int(round(hx)), int(round(hy)), W)
    disc(img, cx, cy, 3.4, K)
    disc(img, cx, cy, 2.4, Y)
    put(img, cx - 2, cy - 2, W)
    # A Bitcoin on the lower plate.
    btc(img, 13, 50, O, K)
    return img


def vault():
    frame = vault_frame_only()
    frames = []
    for lamps in range(4):
        img = vault_slab(lamps)
        stamp(img, frame)
        frames.append(img)
    # Half open: the slab risen halfway, the hoard's glow beneath it.
    img = blank(32, 64)
    for y in range(6, 64):
        for x in range(5, 27):
            if arch_mask(x, y, 5, 26, 6, 7):
                glow = y - 36
                c = K
                if glow > 4 and (x + y) % 2 == 0:
                    c = M
                if glow > 12:
                    c = M if (x + y) % 2 else O
                if glow > 20:
                    c = O if (x + y) % 2 else Y
                put(img, x, y, c)
    slab = vault_slab(3)
    for y in range(6, 34):
        for x in range(5, 27):
            src = y + 28
            if arch_mask(x, y, 5, 26, 6, 7) and src < 63 and slab[src][x]:
                img[y][x] = slab[src][x]
    fill(img, 5, 34, 26, 34, K)
    fill(img, 5, 35, 26, 35, Y)
    for x, y in ((9, 55), (21, 50), (15, 59)):
        for dx, dy, v in ((0, 0, W), (-1, 0, C), (1, 0, C), (0, -1, C), (0, 1, C)):
            put(img, x + dx, y + dy, v)
    stamp(img, frame)
    frames.append(img)
    # Open: the frame, and the slab's foot tucked into the arch.
    img = blank(32, 64)
    for y in range(6, 12):
        for x in range(5, 27):
            if arch_mask(x, y, 5, 26, 6, 7):
                put(img, x, y, D if y < 10 else K)
    for x in range(8, 25, 4):
        put(img, x, 9, W)
    stamp(img, frame)
    frames.append(img)
    return frames


def gate_frame(state):
    """0 shut, 1 half, 2 open: the bars rise into the iron lintel."""
    img = blank(16, 32)
    bottom = {0: 31, 1: 19, 2: 8}[state]
    for x in (1, 5, 9, 13):
        for y in range(5, bottom - 1):
            put(img, x, y, L)
            put(img, x + 1, y, D)
        # Spiked tips.
        put(img, x, bottom - 1, L)
        put(img, x + 1, bottom - 1, D)
        put(img, x, bottom, W)
    for y in (bottom - 5, bottom - 15):
        if y > 5:
            fill(img, 1, y, 14, y, L)
            fill(img, 1, y + 1, 14, y + 1, D)
            for x in (1, 5, 9, 13):
                put(img, x, y, Y)
    img = outline(img)
    # The lintel with hazard stripes.
    fill(img, 0, 0, 15, 5, D)
    fill(img, 0, 0, 15, 0, K)
    fill(img, 0, 5, 15, 5, K)
    fill(img, 0, 1, 15, 1, L)
    for x in range(16):
        for y in (2, 3, 4):
            put(img, x, y, Y if ((x + y) // 3) % 2 == 0 else K)
    pts(img, K, (0, 1), (15, 1))
    fill(img, 0, 2, 0, 4, K)
    fill(img, 15, 2, 15, 4, K)
    lamp = {0: R, 1: Y, 2: G}[state]
    fill(img, 6, 1, 9, 3, K)
    fill(img, 7, 1, 8, 2, lamp)
    put(img, 7, 1, W)
    return img


def gate():
    return [gate_frame(0), gate_frame(1), gate_frame(2)]


def keys():
    """A horizontal key: ring bow on the left, two teeth on the shaft."""
    shape = """
    ........
    .aa.....
    a..a....
    a..aaaa.
    a..aaaa.
    a..a.a..
    .aa..a..
    ........
    """
    rows = [r.strip() for r in shape.strip().split("\n")]
    out = []
    for lit in (False, True):
        img = blank(8, 8)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "a":
                    img[y][x] = Y if lit else L
        if lit:
            pts(img, W, (1, 1), (0, 2), (0, 3))
            pts(img, O, (3, 5), (1, 6), (2, 6), (3, 4), (4, 4), (5, 5), (5, 6))
        else:
            pts(img, D, (3, 5), (1, 6), (2, 6), (3, 4), (4, 4), (5, 5), (5, 6))
        img = outline(img)
        if lit:
            pts(img, W, (6, 1))
        out.append(img)
    return out


# --------------------------------------------------------------------------------------
# Wildlife.

def vulture():
    """Gliding, wings up, wings down; facing right."""
    glide = art("""
    ................................
    ................................
    .K.K........................K.K.
    KLKLKK....................KKLKLK
    KDLDDDKK................KKDDDDDK
    .KKDDDDDKKK..........KKKDDDDDKK.
    ...KKDDDDDDKKKKKKKKKKDDDDDDKK...
    .....KKKDDDDDDDDDDDDDDDDKKK.....
    ........KKKMMMMMMMMWWKKK.KKK....
    .....KKKKMMMMMMMMMWWWWKKKPPPK...
    ....KMMMMMMMMMMMMMWWWWPPPPKPKK..
    .....KKKKMMMMMMMMKKWWKPPPPPYYYK.
    .........KKKKKKKKK..KK.KKKKKOYK.
    ............O..O.............K..
    ................................
    ................................
    """, 32, 16)
    up = art("""
    .....K.K........................
    ....KLKLK...............K.......
    ....KDLDDK.............KDK......
    .....KDDDDK...........KDDK......
    ......KDDDDK.........KDDDK......
    .......KDDDDDK......KDDDK.......
    ........KDDDDDKKKKKKDDDKKKKK....
    .........KKDDDDDDDDDDDKKPPPPK...
    ........KKKMMDDDDDDWWKKPPPKPKK..
    .....KKKMMMMMMMMMMWWWWPPPPPYYYK.
    ....KMMMMMMMMMMMMMWWWWPPKKKKOYK.
    .....KKKKMMMMMMMMKKWWKKKK....K..
    .........KKKKKKKKK..KK..........
    ............O..O................
    ................................
    ................................
    """, 32, 16)
    down = art("""
    ................................
    ................................
    ................................
    ........................KKKK....
    ........KKKKKKKKKKKKKKKKPPPPK...
    .....KKKMMMMMMMMMMWWWWKPPPKPKK..
    ....KMMMMMMMMMMMMMWWWWPPPPPYYYK.
    .....KKKKDDDDDDDDDWWWWKKKKKKOYK.
    ........KDDDDDDDDDKKKK.......K..
    .......KDDDDDDDDKK..............
    ......KDDDDDDDKK................
    .....KDDDDDKKK..................
    ....KDLDDKK.....................
    ...KLKLKK.......................
    ....K.K.........................
    ................................
    """, 32, 16)
    return [glide, up, down]


def tumbleweed_frame(f):
    """An airy tangle of twigs, 4-fold so a quarter turn over four frames rolls on."""
    img = blank(16, 16)
    cx, cy = 7.5, 8.0
    turn = f * math.pi / 8

    def arc(a0, r0, a1, r1, bend, v):
        for q in range(4):
            base = turn + q * math.pi / 2
            x0, y0 = cx + math.cos(a0 + base) * r0, cy + math.sin(a0 + base) * r0
            x1, y1 = cx + math.cos(a1 + base) * r1, cy + math.sin(a1 + base) * r1
            am = (a0 + a1) / 2 + base
            mx, my = cx + math.cos(am) * bend, cy + math.sin(am) * bend
            line(img, x0, y0, mx, my, v)
            line(img, mx, my, x1, y1, v)

    arc(0.0, 6.6, 1.65, 6.6, 7.1, M)       # the ragged rim
    arc(0.2, 2.0, 1.4, 6.8, 5.0, M)
    arc(0.9, 6.4, 2.6, 2.4, 3.2, N)
    arc(0.1, 5.4, 1.2, 5.0, 5.6, N)
    arc(0.5, 0.8, 1.0, 4.4, 2.8, O)
    # Light catches the upper left; the rim stays dark below.
    for y in range(16):
        for x in range(16):
            if img[y][x] == N and x + y < 10:
                img[y][x] = C
            elif img[y][x] == M and x + y < 9:
                img[y][x] = N
            elif img[y][x] == M and x + y > 20:
                img[y][x] = K
    return img


def tumbleweed():
    return [tumbleweed_frame(f) for f in range(4)]


def roadrunner():
    stand = art("""
    ................
    ................
    ...........KK...
    ..........KBBK..
    .........KKBBBK.
    .K.......KBWKBK.
    KBK......KNORKKK
    KBBK.....KNNKYYK
    .KBBK...KNCKKKK.
    ..KBBKKKNCCK....
    ...KBNNNNCCK....
    ....KNMNCCK.....
    .....KKKKK......
    ......K.K.......
    ......O.O.......
    .....KOKKOK.....
    """)
    peck = art("""
    ................
    ................
    ................
    ................
    ................
    KK..............
    KBKK............
    .KBBKKKK........
    ..KKBNNNKKKK....
    ....KNMNNNBBKK..
    ....KCCNNNBWKBK.
    .....KCCCKKORKK.
    ......KKKK.KKYK.
    ......K.K....KYK
    ......O.O.....K.
    .....KOKKOK.....
    """)
    run1 = art("""
    ................
    ................
    ................
    ................
    ............KK..
    ...........KBBK.
    ..........KKBBBK
    KKKK......KBWKBK
    KBBBKKKKKKNNORKK
    .KKBBNNNNNNCKYYY
    ....KNMNNCCCKKKK
    .....KCCCCKK....
    ....KOKKKOK.....
    ...KOK...KOK....
    ..KOK.....KOK...
    .KK.......KKKK..
    """)
    run2 = art("""
    ................
    ................
    ................
    ................
    ............KK..
    ...........KBBK.
    KKK.......KKBBBK
    KBBKK.....KBWKBK
    .KBBBKKKKKNNORKK
    ..KKBNNNNNNCKYYY
    ....KNMNNCCCKKKK
    .....KCCCCKK....
    ......KOOK......
    ......KOKOK.....
    .....KOK.KK.....
    .....KKK........
    """)
    return [stand, peck, run1, run2]


def lizard():
    rest = art("""
    ................
    ................
    ..........KKKK..
    .K......KKGGWKK.
    KgK..KKKGGOGKGGK
    KGgKKGGOGGGGGCCK
    .KGGGGGGOGGKKKK.
    ..KKgKKKKKgKK...
    """, 16, 8)
    pushup = art("""
    ................
    ..........KKKK..
    ........KKGGWKK.
    .....KKKGGOGKGGK
    .K..KGGOGGGGGCCK
    KgKKGGGGOGGKKKK.
    .KKKgKKKKKgK....
    ...KgK...KgKK...
    """, 16, 8)
    run1 = art("""
    ................
    ................
    ..........KKKK..
    ........KKGGWKK.
    K...KKKKGGOGKGGK
    gKKKGGOGGGGGGCCK
    KKGGGGGGOGKKKKK.
    .KgKK....KKgK...
    """, 16, 8)
    run2 = art("""
    ................
    ................
    ..........KKKK..
    KK......KKGGWKK.
    KgK.KKKKGGOGKGGK
    .KgKGGOGGGGGGCCK
    ..KGGGGGOGKKKKK.
    ....KgKKKgK.....
    """, 16, 8)
    return [rest, pushup, run1, run2]


MOUND = """
.....KKKKKK.....
...KKNNOONNKK...
..KNNKKKKKKNNK..
.KNOKKKKKKKKNNK.
KNNNNMMMMMMNNNMK
KMNMMMMNMMMMMMMK
.KKKKKKKKKKKKKK.
"""


def mound(img, y=9):
    stamp(img, MOUND, 0, y)
    return img


def front_lip(img, y=9):
    """The near rim of the hole, drawn over whatever is coming out of it."""
    stamp(img, """
    ..KN........NK..
    .KNOKKKKKKKKNNK.
    KNNNNNOONNNNNNMK
    KMNMMMMNMMMMMMMK
    .KKKKKKKKKKKKKK.
    """, 0, y + 2)
    return img


def prairie_dog():
    hole = mound(blank(16, 16))
    peek = mound(blank(16, 16))
    stamp(peek, """
    .KK....KK.
    KMNKKKKNMK
    KNNNNNNNNK
    KNWKNNWKNK
    KNKKCCKKNK
    KCCCKKCCCK
    .KCCWWCCK.
    """, 3, 5)
    front_lip(peek)

    def up(look):
        img = mound(blank(16, 16))
        if look == 0:
            stamp(img, """
            ..KK...KK...
            .KMNKKKNOK..
            .KNNNNNNNOK.
            .KNNNNNWKNKK
            .KMNNNNKKCCK
            .KMNNCCCCCKK
            .KMNNCCCKKK.
            .KMNCCCCCK..
            .KMKCCCKCK..
            .KMKKCWKKK..
            ..KNCCCCNK..
            ..KMNCCNMK..
            """, 2, 1)
        else:
            stamp(img, """
            ...KK..KK...
            ..KONKKNMK..
            .KONNNNNNMK.
            KKWKNNNWKNK.
            KCCKKCCKKNMK
            KKCCCKKCCNMK
            .KKKCCCCNMK.
            ..KCCCCCNMK.
            ..KCKCCCKMK.
            ..KKKWCKKMK.
            ..KNCCCCNK..
            ..KMNCCNMK..
            """, 2, 1)
        return front_lip(img)

    return [hole, peek, up(0), up(1)]


def chicken():
    stand = art("""
    ................
    ................
    ................
    ..........RR....
    .........KRRK...
    .K......KWWWWK..
    KWK.....KWKWWKK.
    KWWK...KKWWWWYYK
    KWWWKKKWWWRWWKK.
    KLWWWWWWWWRKKK..
    .KWWLLLWWWWK....
    .KLWWWWLLWWK....
    ..KLLWWWWLK.....
    ...KKKKKKK......
    .....O..O.......
    ....KOOKOOK.....
    """)
    peck = art("""
    ................
    ................
    ................
    ................
    .K..............
    KWK.............
    KWWK............
    KWWWKKKKK.......
    KLWWWWWWWKKKRK..
    .KWWLLLWWWWWRRK.
    .KLWWWWLLWWKWWK.
    ..KLLWWWWLKRWKK.
    ...KKKKKKKKRKYK.
    .....O..O...KYYK
    .....O..O....KK.
    ....KOOKOOK.....
    """)
    flap1 = art("""
    ................
    ....KKK.........
    ...KWWWK..RR....
    ...KLWWWKKRRK...
    ....KLWWWKWWWK..
    .K...KLWWWWKWKK.
    KWK...KLWWWWWYYK
    KWWKKKKKLWRWKKK.
    .KWWWWWWWKRKK...
    .KLWLLLWWWK.....
    ..KLWWWWWK......
    ...KKKKKK.......
    ....OK.OK.......
    ...KOK.KOK......
    ................
    ................
    """)
    flap2 = art("""
    ................
    ................
    ..........RR....
    .........KRRK...
    .K......KWWWWK..
    KWK.....KWKWWKK.
    KWWK...KKWWWWYYK
    KWWWKKKWWWRWWKK.
    .KWWWWWWWWRKKK..
    ..KWKKKKKWWK....
    ...KWWWWWKK.....
    ...KLWWWWWK.....
    ....KLLWWK......
    .....KKKK.......
    ....OK..OK......
    ................
    """)
    return [stand, peck, flap1, flap2]


HORSE_BODY = """
................................
................................
................................
................................
................................
................................
................................
................................
................................
................................
................................
................................
................................
.........KKKKKKKKKKKKK..........
......KKKOOOOOOONNNNNNKK........
.....KOOONNNNNNNNNNNNNNNK.......
....KONNNNNNNNNNNNNNNNNNK.......
....KONNNNNNNNNNNNNNNNNNK.......
....KNNNNNNNNNNNNNNNNNNNK.......
....KNNNNNNNNNNNNNNNNNNNK.......
....KMNNNNNNNNNNNNNNNNNMK.......
....KMMNNNNNNNNNNNNNMMMMK.......
....KMMMMMMMMMMMMMMMMMMK........
....KNNKMMKKKKKKKKKNNKMMK.......
....KNNKMMK.......KNNKMMK.......
.....KNNKMK.......KNNKMK........
.....KNNKMK.......KNNKMK........
.....KNNKMK.......KNNKMK........
.....KCCKMK.......KCCKMK........
.....KCCKDK.......KCCKDK........
.....KDDKKK.......KDDKKK........
.....KKKK.........KKKK..........
"""
HORSE_HEAD = """
................................
................................
......................K...K.....
.....................KNK.KNK....
....................KMNNKNNK....
...................KMMNNNNNKK...
..................KMMNNNNNNOOK..
.................KMMNNNNKWNNCOK.
................KMMNNNNNKKNNCCK.
...............KMMNNNNNNNNNNCCK.
...............KMNNNNNNNKKCCCCCK
..............KMMNNNNNNK.KCCCKCK
..............KMMNNNNNK...KCCCCK
.............KMMNNNNNNK....KKKK.
...............NNNNNNK..........
................NNNNNK..........
"""
HORSE_TAIL = [
    """
    .....KK
    ....KMM
    ..KKMMK
    .KMMMK.
    .KMMK..
    KMMMK..
    KMMK...
    KMMK...
    KMMMK..
    .KMMK..
    .KMK...
    ..K....
    """,
    """
    .....KK
    .KKKKMM
    KMMMMMK
    KMMKKK.
    KMMK...
    KMMK...
    .KMMK..
    ..KMMK.
    ...KKK.
    """,
]


def horse_saddle(img):
    stamp(img, """
    ..KKKKKK..
    .KMOOMMMK.
    KSBBBBBBBK
    KSBBBBBBBK
    KYYYYYYYYK
    KSBBBBBBBK
    KRKRKRKRKK
    """, 10, 12)
    pts(img, Y, (14, 15), (13, 15))
    pts(img, M, (14, 19), (14, 20))
    pts(img, Y, (14, 21), (13, 21))


def horse_frame(pose):
    """0 standing, 1 tail swish, 2-3 grazing; facing right, hooves on row 30."""
    img = blank(32, 32)
    stamp(img, HORSE_TAIL[1 if pose == 1 else 0], 0, 14)
    stamp(img, HORSE_BODY)
    if pose < 2:
        stamp(img, HORSE_HEAD)
        # The mane down the neck.
        for x, y, v in ((20, 4, M), (21, 3, K), (19, 5, M), (18, 6, M), (18, 7, K), (17, 7, M), (16, 8, M), (16, 9, K),
                        (15, 9, M), (14, 11, M), (13, 12, M), (13, 13, M), (21, 5, R)):
            put(img, x, y, v)
    else:
        d = 1 if pose == 3 else 0
        neck = blank(32, 32)
        stamp(neck, """
        KKKK........
        KNNNKK......
        KMNNNNK.....
        .KMNNNNK....
        ..KMNNNNK...
        ...KMNNNNK..
        ....KMNNNNK.
        ....KMNNKNNK
        .....KMNKKNNK
        .....KMNNNNCK
        ......KNNNCCK
        ......KCCCCKK
        .......KCCCK.
        ........KKK..
        """, 18, 15 + d)
        stamp(img, neck)
        pts(img, K, (22, 21 + d), (23, 20 + d))
        pts(img, M, (21, 20 + d), (21, 19 + d), (22, 19 + d))
        pts(img, M, (22, 17), (23, 18), (24, 19), (25, 20))
        stamp(img, """
        .G...G.
        gGgGGGg
        """, 24 if d == 0 else 25, 30)
        if d:
            pts(img, G, (31, 28), (30, 29))
    horse_saddle(img)
    return img


def horse():
    return [horse_frame(p) for p in range(4)]


# --------------------------------------------------------------------------------------
# Wassies: the townsfolk who walk, the miner at work, the four who talk.

BILL = """
.KKKKKKKKKK.
KWWWWWWWWLWK
KWWWWWWWWWWK
KLLLLLLLLLLK
.KKKKKKKKKK.
"""
BILL_OPEN = """
.KKKKKKKKKK.
KWWWWWWWWLWK
KLLLLLLLLLLK
KMMMMMMMKKK.
KMMRRMMK....
KLLLLLLK....
.KKKKKK.....
"""
EYE = """
.ddddddd.
KKKKKKKKK
KWWWWKKWK
.KWWWKKK.
..KKKKK..
"""
BILL_BIG = """
.KKKKKKKKKKKK.
KWWWWWWWWWWLWK
KWWWWWWWWWWWWK
KWWWWWWWWWWWWK
KLLLLLLLLLLLLK
.KKKKKKKKKKKK.
"""
BILL_BIG_OPEN = """
.KKKKKKKKKKKK.
KWWWWWWWWWWLWK
KWWWWWWWWWWWWK
KLLLLLLLLLLLLK
KMMMMMMMMMKKK.
KMMRRRMMMK....
KWWWWWWWWK....
KLLLLLLLLK....
.KKKKKKKK.....
"""
EYE_BIG = """
..ddddddddd...
.KKKKKKKKKKKK.
KKWWWWWWKKKWWK
.KWWWWWWKKKWK.
..KWWWWWKKKK..
...KKKKKKKK...
"""


def face_stamp(img, text, x, y, lid):
    """Stamps a bill or an eye; 'd' is the eyelid, drawn only over the head."""
    for yy, row in enumerate(r.strip() for r in text.strip().split("\n")):
        for xx, ch in enumerate(row):
            px_, py_ = x + xx, y + yy
            if ch == "." or not (0 <= px_ < len(img[0]) and 0 <= py_ < len(img)):
                continue
            if ch == "d":
                if img[py_][px_] not in (0, K):
                    img[py_][px_] = lid
            else:
                img[py_][px_] = KEY[ch]


def face(img, ex, ey, lid, bx, by, talking=False):
    face_stamp(img, EYE, ex, ey - 1, lid)
    face_stamp(img, BILL_OPEN if talking else BILL, bx, by - 1 if talking else by, lid)


def feet(c, positions, y=28, back=None, ramp="white", far="grey"):
    for i, x in enumerate(positions):
        c.rect((x, y, x + 4, y + 2), far if i == back else ramp)


def wassie(body, dy=0, feet_at=(9, 16), boots="white", far=None):
    """A standing townsfolk wassie's feet, torso and head (facing right, soles on row
    30). Returns the grid; clothes, hats, face and arms go on top."""
    c = parts(32, 32)
    for i, x in enumerate(feet_at):
        c.rect((x, 28, x + 4, 29), "slate" if i == far else boots)
    c.ellipse((8, 17 + dy, 21, 27), body)
    c.ellipse((6, 4 + dy, 22, 19 + dy), body)
    c.shade()
    return c.grid()


def dress(img, y0, y1, v, x0=0, x1=31, shade=None, shade_from=18):
    """Clothes: recolours the torso's pixels in rows y0..y1, keeping the outline."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= y < len(img) and img[y][x] not in (0, K):
                img[y][x] = shade if (shade and x >= shade_from) else v


def arm(img, points, v, hand=None):
    """A short outlined arm through the points, with a hand at its end."""
    for radius, col in ((1.9, K), (0.9, v)):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
            for i in range(n + 1):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                disc(img, x + 0.5, y + 0.5, radius, col)
    if hand:
        x, y = points[-1]
        disc(img, x + 0.5, y + 0.5, 1.6, K)
        pts(img, hand, (x, y), (x - 1, y), (x, y - 1))


HAT = """
.......KKK....KKK.......
......KaaaKKKKaaaK......
.....KaaaaaaaaaaaaK.....
.....KaaaaaaaaaaadK.....
.....KbbbbbbbbbbbbK.....
KKKKKKbbbbbbbbbbbbKKKKKK
KaaaaaaaaaaaaaaaaaaaaaaK
.KKddddddddddddddddddKK.
...KKKKKKKKKKKKKKKKKK...
"""


def hat(img, dy, crown, shade, band):
    """A western hat over the head's top: a dented crown, a band and a wide brim."""
    text = HAT.replace("a", crown).replace("d", shade).replace("b", band)
    stamp(img, text, 2, dy)


HELMET = """
....KKKKKK.....
..KKYYYYYYKK...
.KYWWYYYYYYYK..
KYWYYYYYYKKKKK.
KYYYYYYYYKWWWK.
KYYYYYYYYKWSSK.
KOOOOOOOOKKKKKK
KOOOOOOOOOOOOOOK
.KKKKKKKKKKKKKK.
"""


def helmet(img, x, y):
    stamp(img, HELMET, x, y)


def cowfolk_frame(look, f):
    """The walking townsfolk: 0 cowboy, 1 saloon dancer, 2 miner; walk frames 0-3."""
    stride = [(6, 18), (10, 14), (18, 6), (14, 10)][f]
    back = [0, 0, 1, 1][f]
    dy = -(f % 2)
    sw = [2, 0, -2, 0][f]
    if look == 0:
        img = wassie("yellow", dy, stride, "wood", back)
        dress(img, 20 + dy, 23 + dy, B, shade=B)             # shirt
        dress(img, 20 + dy, 23 + dy, M, 9, 12)               # open vest
        dress(img, 20 + dy, 23 + dy, M, 18, 20)
        dress(img, 24 + dy, 24 + dy, K)                      # belt
        dress(img, 25 + dy, 27, B, shade=D, shade_from=17)   # jeans
        pts(img, Y, (15, 24 + dy), (16, 24 + dy))
        pts(img, S, (13, 25 + dy), (13, 26 + dy))
        face(img, 12, 11 + dy, O, 19, 13 + dy)
        pts(img, R, (14, 19 + dy), (15, 19 + dy), (16, 19 + dy), (17, 19 + dy), (16, 20 + dy), (17, 20 + dy), (17, 21 + dy))  # bandana
        hat(img, dy, "N", "M", "R")
        arm(img, [(12, 21 + dy), (11 + sw, 25 + dy)], O)
    elif look == 1:
        img = wassie("pink", dy, stride, "red", back)
        # The ruffled skirt, swinging.
        c = parts(32, 32)
        c.poly([(10, 21 + dy), (19, 21 + dy), (23 + (f == 1), 27), (6 - (f == 3), 27)], "red")
        c.shade()
        stamp(img, c.grid())
        for x in range(5, 26):
            if img[27][x] not in (0, K):
                img[27][x] = W if x % 3 else P
            if img[24][x] not in (0, K) and x % 4 < 2:
                img[24][x] = P
        dress(img, 20 + dy, 21 + dy, R, 10, 19)
        pts(img, Y, (14, 21 + dy), (15, 21 + dy))
        face(img, 12, 10 + dy, R, 19, 12 + dy)
        pts(img, K, (14, 8 + dy), (17, 8 + dy), (20, 8 + dy))   # lashes
        # A feather headdress.
        for pts_, v in (([(8, 5), (5, 2), (4, 0)], S), ([(11, 4), (10, 1), (12, 0)], W), ([(7, 7), (3, 6), (1, 4)], Y)):
            arm(img, [(x, y + dy + (0 if y else -dy)) for x, y in pts_], v)
        for x in range(7, 22):
            if img[6 + dy][x] not in (0, K):
                img[6 + dy][x] = M
        pts(img, Y, (14, 6 + dy), (15, 6 + dy), (14, 5 + dy), (15, 5 + dy))
        arm(img, [(11, 20 + dy), (7 - sw // 2, 22 + dy)], P)
        pts(img, W, (6 - sw // 2, 22 + dy))
    else:
        img = blank(32, 32)
        # The pick over his shoulder, behind him.
        arm(img, [(15, 22 + dy), (5, 12 + dy)], N)
        stamp(img, """
        ....KKKK
        ..KKWLLK
        .KWLKKK.
        KLLK....
        KLK.....
        KDK.....
        .K......
        """, 0, 8 + dy)
        stamp(img, wassie("sky", dy, stride, "wood", back))
        dress(img, 20 + dy, 22 + dy, O, shade=R)             # work shirt
        dress(img, 23 + dy, 27, D, shade=K, shade_from=19)   # overalls
        for x in (11, 17):
            dress(img, 20 + dy, 22 + dy, D, x, x)            # straps
        pts(img, Y, (11, 23 + dy), (17, 23 + dy))
        face(img, 12, 11 + dy, B, 19, 13 + dy)
        helmet(img, 6, 1 + dy)
        arm(img, [(11, 21 + dy), (15, 23 + dy)], S, S)
    return outline(img)


def cowfolk():
    return [cowfolk_frame(look, f) for look in range(3) for f in range(4)]


PICK_HEADS = [
    # (art, x, y): raised high, coming down, biting the rock.
    ("""
    ....KKKKKK...
    .KKKWWWWWLKK.
    KWLLLKKKLLLDK
    KLKKK...KKDDK
    KK........KDK
    ...........K.
    """, 18, 0),
    ("""
    KKKK.......
    KWWLKK.....
    .KKWLLKK...
    ...KKWLLK..
    .....KLLDK.
    ......KLDK.
    ......KDDK.
    .......KK..
    """, 20, 6),
    ("""
    .KKK.....
    KWLLKK...
    .KKLLLK..
    ...KKLLK.
    .....KLLK
    .....KLDK
    ....KDDK.
    ....KKK..
    """, 21, 15),
]


def miner_worker_frame(f):
    """0 the pick raised, 1 swinging down, 2 the strike, a spark off the rock."""
    img = blank(32, 32)
    # The rock he works: a brown boulder with a gold seam.
    c = parts(32, 32)
    c.poly([(22, 30), (22, 26), (24, 22), (27, 21), (30, 23), (30, 30)], "wood")
    c.shade()
    stamp(img, c.grid())
    pts(img, Y, (25, 25), (26, 25), (26, 24), (28, 27), (27, 28), (23, 28))
    pts(img, W, (25, 24))
    head, hx, hy = PICK_HEADS[f]
    grip = (13, 23)
    tip = [(23, 3), (24, 10), (25, 19)][f]
    arm(img, [grip, tip], N)
    stamp(img, head, hx, hy)
    ox = -4
    oy = [0, 0, 1][f]
    body = wassie("yellow", 0, (5, 13), "wood", 0)
    stamp(img, shift(body, ox, 0))
    dress(img, 20 + oy, 22 + oy, R, 8 + ox, 21 + ox, shade=M, shade_from=18 + ox)
    dress(img, 23 + oy, 27, B, 8 + ox, 21 + ox, shade=D, shade_from=18 + ox)
    face(img, 12 + ox, 11 + oy, O, 19 + ox, 13 + oy)
    helmet(img, 6 + ox, 1 + oy)
    hand = [(15, 20), (17, 21), (17, 23)][f]
    arm(img, [(8, 21 + oy), hand], O, Y)
    img = outline(img)
    if f == 2:
        for x, y, v in ((29, 21, W), (28, 21, Y), (30, 21, W), (29, 20, Y), (29, 22, Y), (30, 16, W), (31, 18, Y),
                        (21, 29, Y), (20, 26, W), (31, 12, Y), (22, 14, Y), (31, 26, O), (30, 13, W)):
            put(img, x, y, v)
    if f == 1:
        pts(img, W, (19, 2), (23, 3), (26, 5), (29, 8))
    return img


def miner_worker():
    return [miner_worker_frame(f) for f in range(3)]


def talker_frame(who, pose, f):
    """The four townsfolk who talk: 32x32, facing right, feet on row 30."""
    talking = pose == "talk" and f == 0
    dy = 1 if (pose == "idle" and f == 1) else 0
    wave = 1 if (pose == "talk" and f == 1) else 0
    if who == "sheriff":
        img = wassie("yellow", dy, (9, 16), "wood")
        dress(img, 20 + dy, 23, B, shade=D)                  # shirt
        dress(img, 24, 24, M)                                # gun belt
        dress(img, 25, 27, N, shade=M)                       # trousers
        pts(img, Y, (15, 24), (16, 24))
        face(img, 12, 11 + dy, O, 19, 13 + dy, talking)
        # The star pinned on his chest.
        stamp(img, """
        ..Y..
        .YWY.
        YYYYY
        .YYY.
        .Y.Y.
        """, 13, 19 + dy)
        hat(img, dy, "W", "L", "M")
        pts(img, Y, (15, 4 + dy), (16, 4 + dy), (15, 5 + dy), (16, 5 + dy))
        stamp(img, """
        KKK
        KMK
        KNMK
        KMMK
        .KK
        """, 6, 23)
        if pose == "talk":
            arm(img, [(11, 21 + dy), (19, 23), (24, 19 - wave * 2)], B, Y)
        else:
            arm(img, [(10, 21 + dy), (11, 24 + dy)], B, Y)
    elif who == "barkeep":
        img = wassie("pink", dy, (9, 16), "slate")
        dress(img, 20 + dy, 22, W, shade=L)                  # shirt
        dress(img, 20 + dy, 22, K, 11, 12)                   # vest
        dress(img, 23, 27, C, shade=N, shade_from=19)        # apron
        dress(img, 23, 23, N)
        dress(img, 25, 27, D, 8, 10)
        face(img, 12, 10 + dy, R, 19, 12 + dy, talking)
        # Slicked, parted hair.
        for y in range(3 + dy, 9 + dy):
            for x in range(5, 24):
                if img[y][x] not in (0, K) and (y < 7 + dy or x < 10):
                    img[y][x] = M
        pts(img, K, (14, 5 + dy), (14, 6 + dy), (13, 7 + dy))
        pts(img, R, (9, 6 + dy), (10, 5 + dy), (11, 5 + dy), (17, 5 + dy), (18, 5 + dy))
        pts(img, R, (15, 20 + dy), (17, 20 + dy), (16, 20 + dy), (15, 19 + dy), (17, 21 + dy), (15, 21 + dy), (17, 19 + dy))  # bow tie
        # The magnificent handlebar moustache under the bill.
        stamp(img, """
        K.........K
        KMK.....KMK
        .KMKKKKKMK.
        ..KMMKMMK..
        ...KK.KK...
        """, 17, 15 + dy + (3 if talking else 0))
        # A frothy mug, hoisted as he talks.
        mx, my = (23, 17 - wave * 3) if pose == "talk" else (22, 21)
        arm(img, [(11, 22), (17, 24), (mx, my + 4)], W, P)
        stamp(img, """
        .KKKKK..
        KWWWWWK.
        KWWWWWKK.
        KYCYYYKWK
        KYCYYYKKK
        KYCYYOK..
        .KKKKK..
        """, mx, my)
    elif who == "prospector":
        img = wassie("grey", dy, (9, 16), "wood")
        dress(img, 20 + dy, 27, N, shade=M)                  # patched coat
        dress(img, 25, 27, B, 13, 18)                        # dungarees
        pts(img, C, (10, 23), (11, 23), (10, 24))
        face(img, 11, 11 + dy, D, 18, 13 + dy, talking)
        for x in range(12, 19):
            put(img, x, 9 + dy, W)                           # bushy brow
        pts(img, K, (12, 8 + dy), (19, 9 + dy))
        # The great white beard.
        stamp(img, """
        ..KKKKKKKK..
        .KWWWWWWWWK.
        KWWWLWWWWLWK
        KLWWWWLWWWK.
        .KLWWWWWLK..
        ..KLWLWLK...
        ...KKKKK....
        """, 13, 16 + dy + (3 if talking else 0))
        hat(img, dy, "M", "K", "N")
        lx, ly = (26, 12 - wave * 2) if pose == "talk" else (25, 20)
        arm(img, [(10, 21 + dy), (17, 25), (lx, ly + 1)], N, L)
        glow = W if (pose == "idle" and f == 1) or wave else C
        stamp(img, """
        ..KK..
        .K..K.
        KRRRRK
        KYggYK
        KYggYK
        KOYYOK
        KRRRRK
        .KKKK.
        """.replace("gg", "WW" if glow == W else "CC"), lx - 2, ly + 1)
    elif who == "cowgirl":
        img = blank(32, 32)
        arm(img, [(8, 13 + dy), (4, 18 + dy), (5, 23 + dy)], O)  # braid
        pts(img, R, (4, 23 + dy), (5, 23 + dy))
        stamp(img, wassie("sky", dy, (9, 16), "red"))
        dress(img, 20 + dy, 22, W, shade=L)                  # fringed blouse
        for x in range(9, 21, 2):
            put(img, x, 23, W)
        dress(img, 23, 23, R, 8, 8)
        dress(img, 24, 24, M)
        dress(img, 25, 27, B, shade=D)                       # jeans
        pts(img, Y, (15, 24), (16, 24))
        pts(img, P, (13, 20 + dy), (14, 21 + dy), (17, 20 + dy), (18, 21 + dy))
        face(img, 12, 11 + dy, B, 19, 13 + dy, talking)
        pts(img, K, (14, 9 + dy), (17, 9 + dy), (20, 9 + dy))   # lashes
        pts(img, P, (13, 15 + dy), (14, 15 + dy))              # blush
        hat(img, dy, "P", "R", "C")
        pts(img, Y, (15, 4 + dy), (16, 4 + dy), (15, 5 + dy))
        # The lasso: coiled at her hip, spun overhead while she talks.
        if pose == "talk":
            lx, ly, rx, ry = (25, 13, 5, 2) if wave == 0 else (26, 9, 4, 3)
            line(img, 23, 19, lx - 1, ly + ry, N)
            for a in range(0, 360, 12):
                x = lx + round(math.cos(math.radians(a)) * rx)
                y = ly + round(math.sin(math.radians(a)) * ry)
                put(img, x, y, C if (a // 24) % 2 == 0 else N)
            arm(img, [(11, 21), (18, 23), (23, 19)], S, S)
        else:
            for a in range(0, 360, 12):
                x = 18 + round(math.cos(math.radians(a)) * 3.5)
                y = 24 + round(math.sin(math.radians(a)) * 3.0)
                put(img, x, y, C if (a // 24) % 2 == 0 else N)
            arm(img, [(11, 21 + dy), (15, 22)], S, S)
    return outline(img)


TALKERS = ("sheriff", "barkeep", "prospector", "cowgirl")


def western_folk():
    return [talker_frame(who, pose, f) for who in TALKERS for pose in ("idle", "talk") for f in range(2)]


PORTRAIT_HAT = """
........KKKKK....KKKKK........
.......KaaaaaKKKKaaaaaK.......
......KaaaaaaaaaaaaaaaaK......
......KaaaaaaaaaaaaaaadK......
......KaaaaaaaaaaaaaaddK......
......KbbbbbbbbbbbbbbbbK......
KKKKKKKbbbbbbbbbbbbbbbbKKKKKKK
KaaaaaaaaaaaaaaaaaaaaaaaaaaaaK
.KKddddddddddddddddddddddddKK.
...KKKKKKKKKKKKKKKKKKKKKKKK...
"""


def portrait(who, talking):
    """A dialogue portrait, 32x32, drawn facing right and flipped: they speak from the
    box's right side."""
    c = parts(32, 32)
    body = {"sheriff": "yellow", "barkeep": "pink", "prospector": "grey", "cowgirl": "sky"}[who]
    outfit = {"sheriff": "blue", "barkeep": "white", "prospector": "wood", "cowgirl": "white"}[who]
    if who == "cowgirl":
        c.limb([(5, 12), (2, 21), (4, 31)], 5, "orange")
    c.rect((1, 27, 22, 33), outfit)
    c.ellipse((3, 7, 25, 35), body)
    if who == "prospector":
        c.ellipse((13, 23, 29, 36), "white")
    c.shade()
    img = c.grid()
    lid = {"sheriff": O, "barkeep": R, "prospector": D, "cowgirl": B}[who]
    ey = 14 if who != "prospector" else 15
    if who != "barkeep":
        crown, shade, band = {"sheriff": "WLM", "prospector": "MKN", "cowgirl": "PRC"}[who]
        stamp(img, PORTRAIT_HAT.replace("a", crown).replace("d", shade).replace("b", band), 0, 0)
    if who == "barkeep":
        for y in range(4, 13):
            for x in range(2, 27):
                if img[y][x] not in (0, K) and (y < 10 or x < 9):
                    img[y][x] = M
        line(img, 13, 6, 12, 10, K)
        pts(img, R, (8, 8), (9, 7), (10, 7), (16, 8), (17, 7), (18, 7))
    face_stamp(img, EYE_BIG, 9, ey - 1, lid)
    by = 19 if who != "prospector" else 20
    face_stamp(img, BILL_BIG_OPEN if talking else BILL_BIG, 18, by - 1 if talking else by, lid)
    if who == "sheriff":
        pts(img, Y, (14, 5), (15, 5), (14, 6), (15, 6), (14, 4))
        for x, y in ((8, 27), (7, 28), (8, 28), (9, 28), (6, 29), (7, 29), (8, 29), (9, 29), (10, 29), (7, 30), (9, 30), (6, 31), (10, 31)):
            put(img, x, y, Y)
        put(img, 8, 28, W)
        pts(img, K, (6, 28), (10, 28), (8, 30), (8, 31), (8, 26))
    elif who == "barkeep":
        pts(img, R, (11, 29), (12, 29), (11, 30), (14, 30), (14, 29), (13, 29), (15, 28), (15, 31), (10, 28), (10, 31))
        fill(img, 4, 28, 6, 31, D)
        # The moustache.
        stamp(img, """
        KK..........KK
        KMK........KMK
        KMMKKKKKKKKMMK
        .KMMMRMMRMMMK.
        ..KKMMMMMMKK..
        ....KKKKKK....
        """, 18, 24 if talking else 23)
    elif who == "prospector":
        for x in range(10, 22):
            put(img, x, ey - 2, W)
            if x % 2:
                put(img, x, ey - 3, L)
        pts(img, K, (9, ey - 2), (22, ey - 2))
        for x, y in ((16, 28), (19, 30), (23, 28), (21, 25), (25, 31), (15, 31)):
            if img[y][x] == W:
                img[y][x] = L
    elif who == "cowgirl":
        pts(img, Y, (14, 5), (15, 5), (14, 6), (15, 6), (14, 4))
        pts(img, K, (11, ey - 3), (15, ey - 3), (19, ey - 3), (12, ey - 2), (16, ey - 2), (20, ey - 2))
        pts(img, P, (10, 22), (11, 22), (12, 22), (13, 23))
        for x in range(3, 18, 3):
            put(img, x, 30, P)
            put(img, x, 31, P)
        pts(img, Y, (3, 26), (4, 26), (3, 27))
    return flip(outline(img))


def western_portraits():
    return [portrait(who, t) for who in TALKERS for t in (False, True)]


# --------------------------------------------------------------------------------------
# The rest of the town's life.

def windmill_frame(f):
    img = blank(32, 32)
    cx, cy = 15.5, 15.5
    turn = f * math.pi / 9  # six blades: three frames of 20 degrees
    layer_all = blank(32, 32)
    for k in range(6):
        a = turn + k * math.pi / 3
        layer = blank(32, 32)
        for y in range(32):
            for x in range(32):
                dx, dyy = x - cx, y - cy
                r = math.hypot(dx, dyy)
                if not 3.0 <= r <= 15.0:
                    continue
                d = (math.atan2(dyy, dx) - a + math.pi) % (2 * math.pi) - math.pi
                width = 0.10 + 0.30 * (r / 15.0)
                if -width <= d <= width:
                    v = W if d < 0 else L
                    if r > 11.5:
                        v = R if d < 0 else M
                    layer[y][x] = v
        layer = outline(layer)
        stamp(layer_all, layer)
    stamp(img, layer_all)
    disc(img, 16, 16, 4.2, K)
    disc(img, 16, 16, 3.2, Y)
    disc(img, 16.5, 16.5, 2.0, O)
    pts(img, W, (14, 14), (15, 14), (14, 15))
    pts(img, K, (15, 15), (16, 16))
    return img


def windmill():
    return [windmill_frame(f) for f in range(3)]


def campfire_frame(f):
    img = blank(16, 16)
    flames = [
        [(3, 12), (3, 8), (5, 9), (5, 5), (7, 7), (8, 1), (10, 6), (11, 4), (12, 8), (13, 7), (13, 12)],
        [(3, 12), (2, 9), (4, 8), (6, 3), (7, 6), (9, 3), (10, 5), (10, 2), (12, 7), (13, 10), (12, 12)],
        [(3, 12), (4, 7), (5, 8), (6, 6), (7, 2), (9, 6), (11, 3), (11, 7), (14, 8), (13, 12)],
    ][f]

    def fan(points, sx, sy, v):
        scaled = [(8 + (x - 8) * sx, 12 + (y - 12) * sy) for x, y in points]
        from PIL import ImageDraw
        m = Image.new("L", (16, 16), 0)
        ImageDraw.Draw(m).polygon(scaled, fill=1)
        for y in range(16):
            for x in range(16):
                if m.getpixel((x, y)):
                    img[y][x] = v

    fan(flames, 1.0, 1.0, R)
    fan(flames, 0.78, 0.76, O)
    fan(flames, 0.55, 0.52, Y)
    fan(flames, 0.3, 0.28, W)
    img = outline(img, M)
    for x, y in [[(3, 3), (13, 2)], [(13, 4), (4, 1)], [(2, 5), (9, 0)]][f]:
        put(img, x, y, Y)
    # Crossed logs in a ring of stones.
    stamp(img, """
    ..KK........KK..
    .KNOKK....KKONK.
    .KMNNNKKKKNNNMK.
    KKKMMNNOONNMMKKK
    KLLKKKMMMMKKKLDK
    KDDKLDKKKKLDKDDK
    .KK.KK....KK.KK.
    """, 0, 9)
    pts(img, Y, (7, 12), (8, 12))
    return img


def campfire():
    return [campfire_frame(f) for f in range(3)]


def butterfly():
    a = art("""
    .KK..KK.
    KOOKKOOK
    KOWOOWOK
    KOOKKOOK
    .KPKKPK.
    .KPKKPK.
    ..K..K..
    """, 8, 8)
    b = art("""
    ...KKK..
    ..KOOOK.
    ..KOWOK.
    ..KKOOK.
    ...KPPK.
    ...KKPK.
    .....K..
    """, 8, 8)
    return [a, b]


def balloon_frame(f):
    img = blank(32, 32)
    # The envelope: a bulb tapering to its neck, striped in gores.
    widths = [5, 7, 9, 10, 11, 12, 12, 13, 13, 13, 13, 13, 12, 12, 11, 10, 9, 8, 7, 5, 4, 3]
    for i, w in enumerate(widths):
        y = i + 1
        for x in range(16 - w, 16 + w):
            u = (x + 0.5 - 16) / w
            gore = int((math.asin(max(-1, min(1, u))) / math.pi + 0.5) * 7)
            v = [R, Y, S, P, S, Y, R][min(6, gore)]
            if x >= 16 + w - 2:
                v = {R: M, Y: O, S: B, P: R}[v]
            img[y][x] = v
    # The cream band with GM.
    for y in range(7, 16):
        w = widths[y - 1]
        for x in range(16 - w, 16 + w):
            img[y][x] = W if y not in (7, 15) else Y
            if x >= 16 + w - 2:
                img[y][x] = L if y not in (7, 15) else O
    x = 10
    for ch in "GM":
        for gy, row in enumerate(FONT5[ch]):
            for gx, v in enumerate(row):
                if v == "#":
                    put(img, x + gx, 8 + gy, B)
        x += 7
    pts(img, W, (9, 3), (10, 3), (8, 4), (9, 4), (7, 5))
    img = outline(img)
    # Ropes, burner flame and the basket.
    for x0, x1 in ((13, 12), (18, 19)):
        line(img, x0, 23, x1, 26, K)
    if f == 0:
        pts(img, Y, (15, 24), (16, 24))
        pts(img, O, (15, 23), (16, 23))
    else:
        pts(img, W, (15, 25), (16, 25))
        pts(img, Y, (15, 24), (16, 24), (15, 23), (16, 23))
        pts(img, O, (14, 24), (17, 24))
    stamp(img, """
    KKKKKKKKKK
    KCOCOCOCOK
    KNMNMNMNMK
    KMNMNMNMNK
    .KKKKKKKK.
    """, 11, 26)
    # A tiny pennant streaming off the basket.
    flag = [(21, 27), (22, 27), (23, 27), (21, 28), (22, 28)] if f == 0 else [(21, 27), (22, 28), (23, 28), (21, 28), (22, 29)]
    pts(img, R, *flag)
    return img


def balloon():
    return [balloon_frame(0), balloon_frame(1)]


def glowfly():
    a = art("""
    ........
    ...GG...
    ..GCCG..
    ..GCCG..
    ...GG...
    """, 8, 8, 0, 1)
    b = art("""
    ...Y....
    ...C....
    .YCWCY..
    ...C....
    ...Y....
    """, 8, 8, 0, 1)
    c_ = art("""
    ...W....
    .Y.Y.Y..
    ..YWY...
    WYWWWYW.
    ..YWY...
    .Y.Y.Y..
    ...W....
    """, 8, 8, 0, 0)
    return [a, b, c_]


def mole():
    hole = mound(blank(16, 16))
    peek = mound(blank(16, 16))
    stamp(peek, """
    ...KKKK...
    .KKYWYYKK.
    KYYYYCWYYK
    KOOOOOOOOK
    KDDDDDDDDK
    KDKDDDKDPPK
    """, 3, 6)
    front_lip(peek)

    def up(look):
        img = mound(blank(16, 16))
        stamp(img, """
        ....KKKK....
        ..KKYYYYKK..
        .KYWYYYWWOK.
        .KYYYYYCWOK.
        KOOOOOOOOOOK
        .KDDDDDDDDK.
        .KDKWDDDKWKK
        .KDKKDDDKKDK
        .KDDDDDDPPPK
        KPKDDDLLWKK.
        KPPKDLLLDKPK
        .KKDDLLDDKK.
        """ if look == 0 else """
        ....KKKK....
        ..KKYYYYKK..
        .KYWWYYYYOK.
        .KYWCYYYYOK.
        KOOOOOOOOOOK
        .KDDDDDDDDK.
        KKWKDDDWKDK.
        KDKKDDDKKDK.
        KPPPDDDDDDK.
        .KKWLLDDDKPK
        KPKDLLLDKPPK
        .KKDDLLDDKK.
        """, 2, 1)
        return front_lip(img)

    return [hole, peek, up(0), up(1)]


def btc_flag():
    """An orange Bitcoin flag rippling on a pole planted at x 1-2."""
    frames = []
    for f in range(2):
        img = blank(16, 32)
        cloth = blank(16, 32)
        # Offsets per column: the middle (where the sign is) moves as one.
        offs = ([0, 0, 0] + [0] * 8 + [1, 1]) if f == 0 else ([0, 0, 0] + [1] * 8 + [0, -1])
        for i, x in enumerate(range(3, 15)):
            off = offs[i + 1]
            for y in range(3, 15):
                v = O
                if y == 3:
                    v = Y
                if y >= 13:
                    v = R
                if x in (3, 4) and f == 1 or x in (14,) and f == 0 or x == 13 and f == 1:
                    v = R if y < 13 else M
                put(cloth, x, y + off, v)
        glyph = [r.strip() for r in BTC.strip().split("\n")]
        for yy, row in enumerate(glyph):
            for xx, ch in enumerate(row):
                if ch == "#":
                    put(cloth, 5 + xx, 4 + yy + (1 if f else 0), W)
        cloth = outline(cloth)
        stamp(img, cloth)
        # The pole with its gold ball.
        fill(img, 0, 3, 0, 31, K)
        fill(img, 1, 3, 1, 31, N)
        fill(img, 2, 3, 2, 31, M)
        for y in range(16, 32):
            put(img, 3, y, K)
        disc(img, 2, 2, 2.2, Y)
        pts(img, W, (1, 1))
        pts(img, K, (1, 0), (2, 0), (3, 0), (4, 1), (4, 2))
        frames.append(img)
    return frames


def drip():
    fall = art("""
    ...K....
    ..KSK...
    ..KSK...
    .KSWSK..
    .KSSBK..
    .KBBBK..
    ..KKK...
    """, 8, 8)
    hit = art("""
    ........
    ........
    ........
    ...K....
    ..KSK...
    .KSWSKK.
    KSSSBBBK
    .KKKKKK.
    """, 8, 8)
    splash = art("""
    ........
    ........
    .W....W.
    KSK..KSK
    .K.WW.K.
    ..KSSK..
    S.KBBK.S
    .KKKKKK.
    """, 8, 8)
    return [fall, hit, splash]


# --------------------------------------------------------------------------------------
# Redraws for daylight: the breakable blocks, the stalactite and the runaway cart.

def brick_block():
    """Sun-baked adobe: red bricks in cream mortar, cracked: shoot me."""
    img = blank(16, 16)
    fill(img, 0, 0, 15, 15, K)
    fill(img, 1, 1, 14, 14, C)

    def brick(x0, y0, x1, y1):
        fill(img, x0, y0, x1, y1, R)
        fill(img, x0, y0, x1, y0, O)
        fill(img, x0, y0, x0, y1, O)
        fill(img, x0 + 1, y1, x1, y1, M)
        fill(img, x1, y0 + 1, x1, y1, M)

    brick(1, 1, 6, 4)
    brick(8, 1, 14, 4)
    brick(1, 6, 3, 9)
    brick(5, 6, 11, 9)
    brick(13, 6, 14, 9)
    brick(1, 11, 7, 14)
    brick(9, 11, 14, 14)
    # The crack.
    for x, y in ((8, 6), (8, 7), (7, 8), (9, 9), (9, 10), (8, 11), (8, 12), (10, 5), (6, 9), (7, 13)):
        put(img, x, y, K)
    pts(img, Y, (2, 2), (3, 2), (9, 2), (6, 7))
    pts(img, W, (1, 1), (8, 1))
    for x, y in ((0, 0), (15, 0), (0, 15), (15, 15)):
        img[y][x] = 0
    return img


def ore_block():
    """Pale rock stuffed with gold."""
    img = blank(16, 16)
    fill(img, 0, 0, 15, 15, K)
    fill(img, 1, 1, 14, 14, L)
    fill(img, 1, 1, 14, 1, W)
    fill(img, 1, 1, 1, 14, W)
    fill(img, 2, 14, 14, 14, D)
    fill(img, 14, 2, 14, 14, D)
    for x, y in ((7, 2), (7, 3), (8, 4), (2, 8), (3, 8), (4, 9), (11, 12), (12, 11), (13, 11), (6, 13), (6, 12)):
        put(img, x, y, D)

    def nugget(cx, cy, r):
        disc(img, cx, cy, r + 1, M)
        disc(img, cx, cy, r, O)
        disc(img, cx - 0.5, cy - 0.5, r - 0.6, Y)
        put(img, int(cx - r * 0.6), int(cy - r * 0.6), W)
        put(img, int(cx - r * 0.6) + 1, int(cy - r * 0.6), C)

    nugget(5, 5, 2.4)
    nugget(10.5, 8, 2.9)
    nugget(5, 11.5, 1.6)
    nugget(12, 3.5, 1.4)
    for x, y in ((0, 0), (15, 0), (0, 15), (15, 15)):
        img[y][x] = 0
    return img


def load_block_sheen():
    import importlib.util
    spec = importlib.util.spec_from_file_location("block_sheen", ROOT / "tools" / "block-sheen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sheen_strip(block):
    """tools/block-sheen.py's sweep over a block, choosing each lighter shade among the
    shared palette's colours."""
    bs = load_block_sheen()
    lighter = {D: (L, D), L: (W, L), M: (O, R), N: (O, N), R: (P, O), O: (Y, O), Y: (W, C), C: (W, W),
               B: (S, B), S: (W, S), g: (G, g), G: (C, G), P: (C, P)}
    frames = [copy(block)]
    span = 2 * (bs.SIZE - 1)
    for f in range(bs.FRAMES):
        centre = -bs.EDGE + (span + 2 * bs.EDGE) * (f + 0.5) / bs.FRAMES
        img = copy(block)
        for y in range(16):
            for x in range(16):
                v = img[y][x]
                if v in (0, K):
                    continue
                d = abs(x + y - centre)
                if d <= bs.CORE:
                    img[y][x] = lighter.get(v, (v, v))[0]
                elif d <= bs.EDGE:
                    img[y][x] = lighter.get(v, (v, v))[1]
        frames.append(img)
    return frames


def stalactite():
    def rock(cracked):
        img = blank(16, 32)
        for y in range(0, 23):
            if y < 3:
                x0, x1 = 1, 14
            else:
                k = (y - 3) / 19
                x0 = round(2 + 5.5 * k ** 0.9)
                x1 = round(13 - 5.5 * k ** 0.8)
            for x in range(x0, x1 + 1):
                v = N
                if x <= x0 + 1:
                    v = O
                elif x >= x1 - max(1, (x1 - x0) // 3):
                    v = M
                put(img, x, y, v)
        fill(img, 1, 0, 14, 0, C)
        fill(img, 1, 1, 14, 1, Y)
        for y, x0, x1 in ((7, 4, 9), (13, 6, 9), (4, 8, 11)):
            fill(img, x0, y, x1, y, M)
            fill(img, x0, y + 1, x0 + 1, y + 1, O)
        pts(img, W, (4, 3), (6, 10))
        img = outline(img)
        if cracked:
            for x, y in ((5, 2), (6, 3), (6, 4), (7, 5), (8, 5), (9, 6), (9, 3), (10, 2), (5, 4), (4, 5), (7, 6), (7, 7)):
                put(img, x, y, K)
            for x, y, v in ((1, 9, C), (14, 7, C), (2, 15, N), (13, 14, O), (12, 20, C), (3, 22, N), (8, 27, N), (9, 29, C)):
                put(img, x, y, v)
        return img

    return [rock(False), rock(True)]


def cart_frame(f):
    """The runaway cart: red, spiked, furious. Frames 0-1 parked, 2-3 rolling."""
    img = blank(32, 16)
    rolling = f >= 2
    shake = 1 if f == 3 else 0
    # Jagged ore: dark, sharp.
    for x0, top in ((6, 2), (10, 0), (15, 2), (20, 1)):
        for i in range(5 - max(0, top - 1)):
            y = top + i + (1 if f == 1 and x0 == 10 else 0)
            fill(img, x0 + 2 - i // 2 - (i > 2), y, x0 + 3 + i // 2, y, D)
            put(img, x0 + 2 - i // 2 - (i > 2), y, L)
    # The body.
    for y in range(4, 13):
        inset = 2 + max(0, y - 8) // 1
        inset = [2, 2, 3, 3, 4, 4, 5, 5, 6][y - 4]
        fill(img, inset, y, 29 - inset + 2, y, R)
        put(img, inset, y, P)
        fill(img, 27 - inset + 2, y, 29 - inset + 2, y, M)
    fill(img, 1, 4, 30, 5, M)
    fill(img, 1, 4, 30, 4, O)
    for x in (3, 8, 23, 28):
        put(img, x, 5, Y)
    img = outline(img)
    # Eyes under heavy brows, and a snarl of teeth.
    for ex, brow in ((11, 1), (19, -1)):
        fill(img, ex, 7, ex + 3, 9, W)
        fill(img, ex + 2, 8, ex + 3, 9, K)
        put(img, ex + 2, 8, Y if rolling else K)
        for i in range(5):
            x = ex - 1 + i + (0 if brow > 0 else 0)
            y = 6 + ((i // 2) if brow > 0 else (2 - i // 2))
            put(img, x, y, K)
            put(img, x, y - 1, K)
    fill(img, 13, 11, 20, 12, K)
    for x in (14, 16, 18, 20):
        put(img, x, 11, W)
    for x in (15, 17, 19):
        put(img, x, 12, W)
    # Spikes on the nose.
    pts(img, L, (30, 7), (31, 7), (30, 9))
    pts(img, K, (31, 6), (31, 8), (30, 8), (31, 9), (30, 10))
    pts(img, L, (1, 7), (0, 7))
    pts(img, K, (0, 6), (0, 8), (1, 8))
    # Wheels.
    for x0 in (6, 21):
        wheel(img, x0, 12, (f % 2) + (1 if rolling else 0) if rolling else 0)
    if rolling:
        marks = [(1, 13, Y), (3, 15, O), (0, 14, W)] if f == 2 else [(2, 14, W), (0, 12, Y), (4, 13, O)]
        for x, y, v in marks:
            put(img, x, y, v)
        if shake:
            img = shift(img, 0, 0)
    elif f == 1:
        pts(img, K, (11, 7), (22, 7))
    return img


def mine_cart():
    return [cart_frame(f) for f in range(4)]


# --------------------------------------------------------------------------------------
# The sheets: id -> (file, frames, frame w, frame h, columns, anchor, animations).

def anim(name, frames, durations, loop=True):
    if isinstance(durations, int):
        durations = [durations] * len(frames)
    return {"name": name, "frames": [{"index": i, "duration": d} for i, d in zip(frames, durations)], "loop": loop}


def talker_anims():
    out = []
    for n, who in enumerate(TALKERS):
        b = n * 4
        out.append(anim(f"{who}_idle", [b, b + 1], [32, 24]))
        out.append(anim(f"{who}_talk", [b + 2, b + 3], 6))
    return out


def sheets():
    sheen_frames = [anim("block", [0], 60), anim("sheen", list(range(1, 9)), 3)]
    return {
        "canyon-lever": ("canyon-lever.png", lever, 16, 16, 3, (8, 16),
                         [anim("off", [0], 60), anim("on", [1], 60), anim("flip", [2], 6)]),
        "canyon-signer": ("canyon-signer.png", signer, 16, 32, 3, (8, 32), [anim("off", [0], 60), anim("on", [1, 2], 10)]),
        "canyon-wagon": ("canyon-wagon.png", wagon, 32, 16, 3, (16, 16), [anim("parked", [0], 60), anim("roll", [1, 2], 5)]),
        "canyon-lift": ("canyon-lift.png", lift, 32, 16, 3, (16, 16), [anim("parked", [0], 60), anim("roll", [1, 2], 5)]),
        "canyon-bucket": ("canyon-bucket.png", bucket, 32, 32, 3, (16, 32), [anim("parked", [0], 60), anim("roll", [1, 2], 6)]),
        "canyon-vault": ("canyon-vault.png", vault, 32, 64, 6, (16, 64),
                         [anim("lamps0", [0], 60), anim("lamps1", [1], 60), anim("lamps2", [2], 60),
                          anim("opening", [3, 4], [30, 30], False), anim("open", [5], 60)]),
        "canyon-gate": ("canyon-gate.png", gate, 16, 32, 3, (8, 32), [anim("shut", [0], 60), anim("opening", [1], 8), anim("open", [2], 60)]),
        "canyon-keys": ("canyon-keys.png", keys, 8, 8, 2, (0, 0), [anim("empty", [0], 60), anim("full", [1], 60)]),
        "vulture": ("vulture.png", vulture, 32, 16, 3, (16, 8), [anim("glide", [0], 60), anim("flap", [1, 0, 2, 0], 7)]),
        "tumbleweed": ("tumbleweed.png", tumbleweed, 16, 16, 4, (8, 16), [anim("roll", [0, 1, 2, 3], 5)]),
        "roadrunner": ("roadrunner.png", roadrunner, 16, 16, 4, (8, 16), [anim("stand", [0, 1], [48, 14]), anim("run", [2, 3], 4)]),
        "lizard": ("lizard.png", lizard, 16, 8, 4, (8, 8), [anim("rest", [0, 1], [50, 12]), anim("run", [2, 3], 4)]),
        "prairie-dog": ("prairie-dog.png", prairie_dog, 16, 16, 4, (8, 16),
                        [anim("hole", [0], 60), anim("peek", [1], 60), anim("up", [2, 3], [40, 30])]),
        "chicken": ("chicken.png", chicken, 16, 16, 4, (8, 16), [anim("peck", [0, 1], [36, 12]), anim("fly", [2, 3], 4)]),
        "horse": ("horse.png", horse, 32, 32, 4, (16, 32), [anim("idle", [0, 0, 1, 0], [60, 40, 14, 30]), anim("graze", [2, 3], 18)]),
        "cowfolk": ("cowfolk.png", cowfolk, 32, 32, 8, (16, 32),
                    [anim(f"walk{k}", [k * 4 + i for i in range(4)], 8) for k in range(3)]),
        "windmill": ("windmill.png", windmill, 32, 32, 3, (16, 16), [anim("spin", [0, 1, 2], 5)]),
        "campfire": ("campfire.png", campfire, 16, 16, 3, (8, 16), [anim("burn", [0, 1, 2], 6)]),
        "butterfly": ("butterfly.png", butterfly, 8, 8, 2, (4, 4), [anim("flap", [0, 1], 6)]),
        "balloon": ("balloon.png", balloon, 32, 32, 2, (16, 16), [anim("drift", [0, 1], 24)]),
        "glowfly": ("glowfly.png", glowfly, 8, 8, 3, (4, 4), [anim("glow", [0, 1, 2], 10)]),
        "mole": ("mole.png", mole, 16, 16, 4, (8, 16), [anim("hole", [0], 60), anim("peek", [1], 60), anim("up", [2, 3], [32, 24])]),
        "btc-flag": ("btc-flag.png", btc_flag, 16, 32, 2, (2, 32), [anim("wave", [0, 1], 12)]),
        "miner-worker": ("miner-worker.png", miner_worker, 32, 32, 3, (16, 32), [anim("work", [0, 1, 2, 1], [20, 6, 18, 8])]),
        "drip": ("drip.png", drip, 8, 8, 3, (4, 4), [anim("fall", [0], 60), anim("splash", [1, 2], 6)]),
        "western-folk": ("western-folk.png", western_folk, 32, 32, 8, (16, 32), talker_anims()),
        "western-portraits": ("western-portraits.png", western_portraits, 32, 32, 8, (0, 0), []),
        # Redraws: new files, repointed from the existing sprite documents.
        "brick-block-sheen": ("brick-block-day.png", lambda: sheen_strip(brick_block()), 16, 16, 9, (8, 16), sheen_frames),
        "ore-block-sheen": ("ore-block-day.png", lambda: sheen_strip(ore_block()), 16, 16, 9, (8, 16), sheen_frames),
        "stalactite": ("stalactite-day.png", stalactite, 16, 32, 2, (8, 8), [anim("hang", [0], 60), anim("crack", [0, 1], 3)]),
        "mine-cart": ("mine-cart-day.png", mine_cart, 32, 16, 4, (16, 15), [anim("parked", [0, 1], 30), anim("roll", [2, 3], 4)]),
    }


def build(sid, spec):
    file, make, fw, fh, cols, anchor, anims = spec
    frames = make()
    assert all(len(f) == fh and len(f[0]) == fw for f in frames), sid
    for a in anims:
        assert all(fr["index"] < len(frames) for fr in a["frames"]), (sid, a["name"])
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGBA", (cols * fw, rows * fh), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.paste(to_image(f), ((i % cols) * fw, (i // cols) * fh))
    used = {p[:3] for p in out.get_flattened_data() if p[3]}
    assert used <= set(PAL[1:]) and len(used) <= 15, sid
    doc = {"version": 1, "name": sid, "image": f"generated/sprites/{file}", "frame": {"width": fw, "height": fh},
           "anchor": {"x": anchor[0], "y": anchor[1]}, "animations": anims, "palette": f"generated/palettes/{PALETTE_FILE}"}
    return out, doc, frames


def palette_image():
    im = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    for i, c in enumerate(PAL):
        if c is not None:
            im.putpixel((i % 4, i // 4), (*c, 255))
    return im


def main():
    force = "--force" in sys.argv
    docs = Path(sys.argv[sys.argv.index("--docs") + 1]) if "--docs" in sys.argv else None
    contact = Path(sys.argv[sys.argv.index("--contact") + 1]) if "--contact" in sys.argv else None
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    built = {sid: build(sid, spec) for sid, spec in sheets().items() if not only or sid in only}
    if contact:
        contact.mkdir(parents=True, exist_ok=True)
        items = []
        for sid, (im, doc, frames) in built.items():
            im.save(contact / f"sprite-{sid}.png")
            fw, fh = doc["frame"]["width"], doc["frame"]["height"]
            cols = im.width // fw
            # Frames apart, so each can be judged.
            gap = Image.new("RGBA", (cols * (fw + 2), (im.height // fh) * (fh + 2)), (0, 0, 0, 0))
            for i in range(len(frames)):
                x, y = i % cols, i // cols
                gap.paste(im.crop((x * fw, y * fh, x * fw + fw, y * fh + fh)), (x * (fw + 2), y * (fh + 2)))
            items.append((sid, gap))
        scale = int(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 5
        contact_sheet(items, scale=scale, width=1400).save(contact / "sprites.png")
        print("contact sheets in", contact)
        return
    PALETTES.mkdir(parents=True, exist_ok=True)
    SPRITES.mkdir(parents=True, exist_ok=True)
    pal_path = PALETTES / PALETTE_FILE
    if pal_path.exists() and not force:
        have = [p for p in Image.open(pal_path).convert("RGBA").get_flattened_data()]
        assert have == list(palette_image().get_flattened_data()), f"{pal_path} holds other colours; use --force"
        print(f"{pal_path.name}: already there, left as it is")
    else:
        palette_image().save(pal_path)
        print(f"{pal_path.name}: written")
    for sid, (im, doc, _) in built.items():
        path = PROJECT / doc["image"]
        if path.exists() and not force:
            print(f"{path.name}: already there, left as it is")
        else:
            im.save(path)
            print(f"{path.name}: {im.width}x{im.height}")
        if docs:
            docs.mkdir(parents=True, exist_ok=True)
            (docs / f"{sid}.json").write_text(json.dumps(doc, indent=2) + "\n")


if __name__ == "__main__":
    main()
