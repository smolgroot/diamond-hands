#!/usr/bin/env python3
"""The backgrounds of Sol City 2.0 (level 3's redesign). First-pass art by script, as the
author asked; the author may repaint any file.

Writes 256x160 pictures to project/generated/backgrounds/:
  sol-sky.png          opaque: a bright dithered Miami sky, a deco striped sun, fat clouds
                       and the sea on the horizon (parallax 0,0)
  sol-skyline.png      transparent above: pastel deco towers, palms, a causeway and yachts
                       on turquoise water (parallax 20,0)
  zoo-sky.png          opaque: a warm hazy sky over the park, far pterodactyls (0,0)
  zoo-jungle-far.png   transparent above: a smoking volcano and misty jungle ridges with a
                       brontosaurus grazing the treetops (25,0)
  sol-deco.png         opaque: a pastel art deco wall with tall windows on the sea (30,0)
  sol-aqua.png         opaque: the bay seen through the tunnel glass: light shafts, reef,
                       kelp and shoals (30,0)

    python3 tools/sol-city/draw-backgrounds.py [--force]
    python3 tools/sol-city/draw-backgrounds.py --contact DIR  # preview only

All wrap left to right. Shapes sit on the 8 px grid and repeat, to keep the distinct
tiles low (pictures and the tileset share the console's 1024 background tiles). Files
already there are left alone unless --force.
"""

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tilekit import (CLEAR, C, bayer, bezier, contact_sheet, disc, dot, frond, line, new, oval,  # noqa: E402
                     picture_cost, poly, rect, wrap_blit, wrap_dot, wrap_rect)

ROOT = Path(__file__).resolve().parents[2]
GEN_BG = ROOT / "project" / "generated" / "backgrounds"
W, H = 256, 160


def bands(img, cols, edges, fade=4):
    """Horizontal colour bands starting at `edges`, each dithered into the next."""
    for y in range(img.height):
        band = max(i for i, e in enumerate(edges) if y >= e)
        nxt = min(band + 1, len(cols) - 1)
        to_edge = (edges[band + 1] if band + 1 < len(edges) else 10 ** 6) - y
        for x in range(img.width):
            c = cols[band]
            if nxt != band and to_edge <= fade:
                level = 16 * (fade + 1 - to_edge) // (fade + 1)
                if bayer(x, y) < level:
                    c = cols[nxt]
            img.putpixel((x, y), c)


def cloud(img, cx, base, puffs, cols):
    """Puffs (dx, dy, r) above a flat base: lit top-left, shaded underside; wraps.
    cols = (light, mid, shade, under)."""
    layer = new(W * 3, H)
    ox = cx + W
    for dx, dy, r in puffs:
        disc(layer, ox + dx, base + dy, r, cols[2])
    for dx, dy, r in puffs:
        disc(layer, ox + dx - 1, base + dy - 2, r - 1, cols[1])
    for dx, dy, r in puffs:
        disc(layer, ox + dx - 2, base + dy - 3, r - 2.6, cols[0])
    for y in range(base + 3, H):
        for x in range(W * 3):
            layer.putpixel((x, y), CLEAR)
    for x in range(W * 3):
        if layer.getpixel((x, base + 2))[3]:
            layer.putpixel((x, base + 2), cols[3])
            if layer.getpixel((x, base + 1))[3]:
                layer.putpixel((x, base + 1), cols[2])
    for k in range(3):
        img.alpha_composite(layer.crop((k * W, 0, (k + 1) * W, H)))


BIG_PUFFS = [(-16, -2, 7.5), (-5, -8, 11), (9, -4, 9), (20, -1, 6)]
SMALL_PUFFS = [(-8, -1, 5), (0, -5, 8), (9, -1, 5)]
WISP = [(-10, 0, 3), (-3, -1, 4), (5, 0, 3.4), (12, 1, 2.4)]

# --------------------------------------------------------------------------------------
# Miami's sky.

SKY = [C("#1c84f0"), C("#2c9cf8"), C("#44b4f8"), C("#68ccf8"), C("#98e0f8"), C("#c8f0f0")]
CLOUD = [C("#ffffff"), C("#f0f8ff"), C("#cce4fc"), C("#a4ccf8")]
SUN = [C("#ff5c8c"), C("#ff8c54"), C("#ffbc34"), C("#ffe458"), C("#fffcc0")]
SEA = [C("#1c9cd0"), C("#34c4d8"), C("#78e8e0"), C("#d0fcf4")]


def sky_picture():
    img = new(W, H, SKY[0])
    bands(img, SKY, [0, 24, 48, 72, 96, 112])
    # A deco sun: warm bands from pink at its foot to cream at the crown, slit like a
    # shutter below the middle.
    sx, sy, r = 184, 44, 19
    for y in range(sy - r - 3, sy + r + 4):
        for x in range(sx - r - 3, sx + r + 4):
            d = math.hypot(x + 0.5 - sx, y + 0.5 - sy)
            k = (y - (sy - r)) / (2 * r)
            if d <= r:
                c = SUN[4] if k < 0.2 else SUN[3] if k < 0.45 else SUN[2] if k < 0.66 else SUN[1] if k < 0.82 else SUN[0]
                slit = {sy + 3: 1, sy + 8: 2, sy + 9: 2, sy + 13: 2, sy + 14: 2}.get(y)
                if slit:
                    continue
                img.putpixel((x, y), c)
            elif d <= r + 2.6 and y < sy + 2 and bayer(x, y) < 7:
                img.putpixel((x, y), SUN[4])
    cloud(img, 40, 48, BIG_PUFFS, CLOUD)
    cloud(img, 112, 32, WISP, CLOUD)
    cloud(img, 240, 80, SMALL_PUFFS, CLOUD)
    cloud(img, 128, 88, SMALL_PUFFS, CLOUD)
    # Gulls far off.
    for gx, gy in ((88, 18),):
        for dx, dy in ((0, 0), (1, 1), (2, 2), (3, 1), (4, 2), (5, 1), (6, 0)):
            dot(img, gx + dx, gy + dy, SKY[0] if gy > 23 else CLOUD[0])
    # The sea on the horizon: the skyline covers it, so it stays plain.
    for y in range(128, H):
        for x in range(W):
            img.putpixel((x, y), SEA[2] if y == 128 else SEA[0] if y < 136 else SEA[1])
    return img.convert("RGB")


# --------------------------------------------------------------------------------------
# The skyline.

# Fifteen colours in all, so that the build gives the whole picture one palette.
W0, WS, FAR = C("#ffffff"), C("#cce0f8"), C("#a4ccf0")
PF, PS = C("#f8b0d0"), C("#d888bc")
MF, MS = C("#90e0cc"), C("#50b0b4")
LF, LS = C("#bcb0f0"), C("#9084d4")
EF, WIN = C("#ffc89c"), C("#58a4e4")
G1, G0 = C("#2cac70"), C("#147468")
A1, A2 = C("#2cc0d4"), C("#70e4dc")

K = {
    # The far haze and the towers: (shade, face, light).
    "f": WS, "fl": W0, "fs": FAR,
    "p": (PS, PF, W0), "m": (MS, MF, W0), "l": (LS, LF, W0), "e": (PS, EF, W0), "w": (FAR, WS, W0),
    "win": WIN, "winl": W0, "ink": LS,
    "g0": G0, "g1": G1, "g2": MF, "tk": PS,
    "s": EF, "ss": PS,
    "a0": WIN, "a1": A1, "a2": A2, "a3": W0,
}


def tower(img, x0, w, top, key, style, base=128):
    """One deco tower, its edges on the 8 px grid so that its floors repeat."""
    shade, face, light = K[key]
    right = x0 + w - 1
    wrap_rect(img, x0, top, right, base, face)
    # Lit left flank, shaded right one.
    wrap_rect(img, x0, top, x0 + 1, base, light)
    wrap_rect(img, right - (5 if w >= 24 else 3), top, right, base, shade)
    if style == "stripes":
        for y in range((top // 8 + 1) * 8, base - 4, 8):
            wrap_rect(img, x0 + 3, y + 2, right - (7 if w >= 24 else 5), y + 4, K["win"])
            wrap_rect(img, right - (4 if w >= 24 else 2), y + 2, right - 1, y + 4, K["ink"])
            wrap_rect(img, x0, y + 6, right, y + 6, light)
    elif style == "grid":
        for y in range((top // 8 + 1) * 8, base - 4, 8):
            for x in range(x0 + 3, right - 6, 8):
                wrap_rect(img, x + 0, y + 2, x + 3, y + 5, K["win"])
                wrap_dot(img, x, y + 2, K["a3"])
            wrap_rect(img, right - 3, y + 2, right - 2, y + 5, K["ink"])
    else:  # fins
        for x in range(x0 + 4, right - 5, 8):
            wrap_rect(img, x, top + 4, x + 3, base, K["win"])
            wrap_rect(img, x, top + 4, x, base, K["a3"])
        for y in range((top // 8 + 2) * 8, base, 16):
            wrap_rect(img, x0 + 2, y, right - 6, y, light)


def crown(img, x0, w, top, key, kind):
    shade, face, light = K[key]
    mid = x0 + w // 2
    if kind == "step":
        for i, (inset, h) in enumerate(((4, 5), (8, 10))):
            if w - 2 * inset < 2:
                break
            wrap_rect(img, x0 + inset, top - h, x0 + w - 1 - inset, top, face)
            wrap_rect(img, x0 + inset, top - h, x0 + inset, top, light)
            wrap_rect(img, x0 + w - 3 - inset, top - h, x0 + w - 1 - inset, top, shade)
        wrap_rect(img, mid - 1, top - 20, mid, top - 11, light)
    elif kind == "round":
        for dy in range(0, w // 2):
            half = int(math.sqrt(max(0, (w / 2) ** 2 - (dy + 0.5) ** 2)))
            if dy > 11:
                break
            wrap_rect(img, mid - half, top - dy, mid + half - 1, top - dy, face)
            wrap_dot(img, mid - half, top - dy, light)
            wrap_rect(img, mid + max(0, half - 4), top - dy, mid + half - 1, top - dy, shade)
        cap = min(w // 2, 12)
        wrap_rect(img, mid - 1, top - cap - 7, mid, top - cap + 1, K["ink"])
        wrap_rect(img, mid - 1, top - cap - 9, mid, top - cap - 8, K["p"][1])
    elif kind == "slant":
        for i in range(w):
            h = 12 - i * 12 // w
            wrap_rect(img, x0 + i, top - h, x0 + i, top, face if i < w - 5 else shade)
            wrap_dot(img, x0 + i, top - h, light)
    elif kind == "flat":
        wrap_rect(img, x0 - 1, top - 2, x0 + w, top - 1, light)
        wrap_rect(img, x0 + 4, top - 6, x0 + 11, top - 3, shade)


def far_palm(img, x, base, h, lean):
    pts = bezier((x, base), (x + lean, base - h * 0.5), (x + lean * 2, base - h), 40)
    for px_, py_ in pts:
        wrap_rect(img, px_, py_, px_ + 1, py_, K["g0"])
    tx, ty = int(pts[-1][0]), int(pts[-1][1])
    layer = new(40, 32)
    cx, cy = 20, 14
    for ex, ey, mx, my, col in ((-15, 5, -9, -8, 0), (15, 6, 9, -7, 1), (-11, -6, -5, -11, 1), (11, -7, 5, -12, 2),
                                (-6, 11, -9, 0, 1), (7, 10, 9, -1, 2), (0, -10, -1, -7, 2)):
        c = (K["g0"], K["g1"], K["g2"])[col]
        frond(layer, (cx, cy), (cx + mx, cy + my), (cx + ex, cy + ey), 3.2, c, K["g0"], notch=3)
    wrap_blit(img, layer, tx - cx, ty - cy)


def skyline_picture():
    img = new(W, H)
    # Two near-twin halves, 128 px each: a repeated tower costs its tiles once.
    for off in (0, 128):
        # A far, hazy row.
        for x0, w, top in ((0, 16, 96), (32, 16, 80), (64, 24, 104), (104, 16, 88)):
            x0 += off
            wrap_rect(img, x0, top, x0 + w - 1, 127, K["fs"])
            wrap_rect(img, x0, top, x0 + 1, 127, K["f"])
            for y in range(top + 4, 124, 8):
                for x in range(x0 + 3, x0 + w - 4, 8):
                    wrap_rect(img, x, y, x + 1, y + 1, K["f"])
        # The pastel front row.
        pink = (24, 80, "p", "stripes", "step")
        white = (24, 64, "w", "fins", "round")
        peach = (16, 96, "e", "grid", "flat")
        last = (24, 88, "m", "stripes", "slant") if off == 0 else (24, 88, "l", "fins", "step")
        for x0, (w, top, key, style, cr) in ((8, pink), (40, white), (72, peach), (96, last)):
            tower(img, x0 + off, w, top, key, style)
            crown(img, x0 + off, w, top, key, cr)
    # The shore: low houses, greenery, a strip of sand.
    for x in range(W):
        bump = (3, 5, 6, 6, 5, 3, 2, 2, 4, 5, 5, 4, 2, 1, 1, 2)[x % 16]
        wrap_rect(img, x, 124 - bump, x, 127, K["g1"])
        wrap_dot(img, x, 124 - bump, K["g2"])
        if bump > 3:
            wrap_dot(img, x, 125 - bump, K["g2"] if x % 3 else K["g1"])
        wrap_rect(img, x, 125, x, 127, K["g0"])
    wrap_rect(img, 0, 128, W - 1, 129, K["s"])
    wrap_rect(img, 0, 130, W - 1, 130, K["ss"])
    for x, h, lean in ((26, 30, 3), (90, 22, -2), (154, 30, 3), (218, 22, -2)):
        far_palm(img, x, 129, h, lean)
    # The water, with the towers' broken reflections.
    for y in range(131, H):
        c = K["a0"] if y < 136 else K["a1"] if y < 152 else K["a2"]
        for x in range(W):
            d = c
            if y in (135,) and bayer(x, y) < 8:
                d = K["a1"]
            if y in (150, 151) and bayer(x, y) < (y - 149) * 5:
                d = K["a2"]
            img.putpixel((x, y), d)
    for x0 in range(0, W, 64):
        for dx, w, key in ((8, 20, "p"), (40, 20, "m")):
            for y, off, n in ((132, 2, w - 6), (134, 5, w - 10), (137, 3, w - 12)):
                wrap_rect(img, x0 + dx + off, y, x0 + dx + off + n, y, K[key][1])
    # The causeway on its arches.
    wrap_rect(img, 0, 142, W - 1, 142, K["w"][2])
    wrap_rect(img, 0, 143, W - 1, 144, K["w"][1])
    wrap_rect(img, 0, 145, W - 1, 145, K["w"][0])
    for x in range(0, W, 16):
        wrap_rect(img, x + 6, 146, x + 9, 150, K["w"][0])
        wrap_rect(img, x + 6, 146, x + 6, 150, K["w"][1])
        wrap_rect(img, x + 5, 146, x + 10, 146, K["w"][0])
        wrap_rect(img, x + 4, 151, x + 11, 151, K["a3"])
        wrap_dot(img, x + 3, 139, K["ink"])
        wrap_rect(img, x + 3, 140, x + 3, 141, K["ink"])
    # Ripples and two yachts.
    for y, x0, n, step in ((148, 14, 4, 32), (154, 2, 6, 32), (157, 18, 4, 32)):
        for x in range(x0, W, step):
            wrap_rect(img, x, y, x + n, y, K["a3"])
    for x, y in ((64, 153), (192, 153)):
        layer = new(24, 16)
        poly(layer, [(10, 0), (10, 9), (3, 9)], K["w"][2])
        poly(layer, [(12, 2), (12, 9), (18, 9)], K["p"][1])
        poly(layer, [(1, 11), (21, 11), (18, 14), (5, 14)], K["w"][2])
        rect(layer, 4, 13, 18, 13, K["p"][0])
        rect(layer, 11, 0, 11, 10, K["ink"])
        wrap_blit(img, layer, x, y - 10)
        wrap_rect(img, x, y + 5, x + 22, y + 5, K["a3"])
    return img


# --------------------------------------------------------------------------------------
# The park's sky.

ZSKY = [C("#38a0e4"), C("#54bce8"), C("#7cd4e4"), C("#a8e4d8"), C("#d4f0c8"), C("#f8ecb4")]
ZCLOUD = [C("#fffcf0"), C("#f4f8e0"), C("#d0ecdc"), C("#a8d8dc")]


def zoo_sky_picture():
    img = new(W, H, ZSKY[0])
    bands(img, ZSKY, [0, 24, 48, 72, 96, 120])
    # A hazy sun.
    sx, sy = 192, 28
    for y in range(sy - 16, sy + 16):
        for x in range(sx - 16, sx + 16):
            d = math.hypot(x + 0.5 - sx, y + 0.5 - sy)
            if d < 10:
                img.putpixel((x, y), C("#fffce0"))
            elif d < 13:
                img.putpixel((x, y), C("#fff4a8"))
            elif d < 16 and (x + y) % 2 == 0:
                img.putpixel((x, y), C("#d4f0c8"))
    cloud(img, 128, 40, BIG_PUFFS, ZCLOUD)
    cloud(img, 24, 80, SMALL_PUFFS, ZCLOUD)
    cloud(img, 232, 56, SMALL_PUFFS, ZCLOUD)
    # Pterodactyls riding the haze.
    ink = C("#386890")

    def ptero(x, y, big=True):
        rows = (["###...........###", ".#####.....#####.", "...####...####...", ".....#######.....", "..###.####.......", ".....#.##........",
                 ".........#......."] if big else ["##.......##", ".###...###.", "...#####...", ".##.###....", ".....#....."])
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    wrap_dot(img, x + xx, y + yy, ink)

    ptero(216, 56)
    ptero(152, 62, False)
    ptero(12, 50, False)
    return img.convert("RGB")


# --------------------------------------------------------------------------------------
# The volcano and the far jungle.

J = {
    # The volcano, hazed blue-violet.
    "v0": C("#7478b4"), "v1": C("#8c94cc"), "v2": C("#a8b4dc"),
    "lava": C("#ff7c54"), "lava2": C("#ffc468"),
    "smoke0": C("#b8c0d4"), "smoke1": C("#dce0e8"), "smoke2": C("#f8f8f4"),
    # Far, middle and near ridges.
    "r0": C("#74bcb4"), "r1": C("#94d4c0"),
    "s0": C("#3c9488"), "s1": C("#58b490"), "s2": C("#88d498"),
    "t0": C("#1c6464"), "t1": C("#2c8468"), "t2": C("#48a870"),
    "mist": C("#c8ecd4"),
    "dino": C("#38787c"),
}


def ridge(img, base, amps, cols, lumps, step=16):
    """A treeline: a wavy ridge made of round crowns repeating every `step` pixels."""
    dark, mid, light = cols
    for x in range(W):
        y0 = base
        for a, k, ph in amps:
            y0 += a * math.sin(2 * math.pi * (k * x / W + ph))
        y0 = int(round(y0 / 2) * 2)
        top = y0 - lumps[x % step]
        for y in range(top, H):
            d = y - top
            c = mid
            if d < 2:
                c = light
            elif d < 4 and (x + y) % 2 == 0:
                c = light
            img.putpixel((x, y), c)
    # Clumps of shade inside the foliage, on a repeating grid.
    for y in range(base + 6, H, 8):
        off = (y // 8 % 2) * 8
        for x in range(off, W + 16, 16):
            for dx, dy in ((0, 2), (1, 1), (2, 0), (3, 0), (4, 1), (5, 2), (2, 1), (3, 1)):
                if img.getpixel(((x + dx) % W, min(H - 1, y + dy)))[3]:
                    wrap_dot(img, x + dx, y + dy, dark)
            for dx, dy in ((9, 3), (10, 2), (11, 3)):
                if y + dy < H and img.getpixel(((x + dx) % W, y + dy))[:3] == mid[:3]:
                    wrap_dot(img, x + dx, y + dy, light)


def volcano(img):
    cx, top = 80, 40
    for y in range(top, 120):
        d = y - top
        half = 10 + d * 5 // 8
        for x in range(cx - half, cx + half + 1):
            c = J["v1"]
            if x > cx + 4 + d // 4:
                c = J["v0"]
            elif x < cx - 6 - d // 2:
                c = J["v2"]
            wrap_dot(img, x, y, c)
    # The crater's lip, glowing, and two tongues of lava.
    for x in range(cx - 9, cx + 10):
        dip = int(3 * (1 - ((x - cx) / 10) ** 2))
        for y in range(top, top + dip):
            wrap_dot(img, x, y, CLEAR)
        wrap_dot(img, x, top + dip, J["lava2"])
        wrap_dot(img, x, top + dip + 1, J["lava"])
    for pts in (((cx - 4, top + 4), (cx - 8, top + 18), (cx - 6, top + 30)), ((cx + 3, top + 4), (cx + 9, top + 14), (cx + 8, top + 22))):
        for px_, py_ in bezier(*pts, 40):
            wrap_rect(img, px_, py_, px_ + 1, py_, J["lava"])
        wrap_dot(img, pts[0][0], pts[0][1] + 2, J["lava2"])
    # The smoke plume leaning away on the wind.
    puffs = ((cx, 34, 6), (cx + 5, 26, 8), (cx + 14, 19, 9), (cx + 27, 15, 10), (cx + 42, 13, 8), (cx + 54, 15, 6), (cx + 63, 14, 4))
    for x, y, r in puffs:
        disc(img, x, y, r, J["smoke0"])
    for x, y, r in puffs:
        disc(img, x - 1, y - 1.5, r - 1.6, J["smoke1"])
    for x, y, r in puffs[1:]:
        disc(img, x - 3, y - 3.5, r - 5, J["smoke2"])


def bronto(img, x, base):
    """A brontosaurus, small with distance, its neck raised over the treetops."""
    c = J["dino"]
    layer = new(56, 48)
    for p in bezier((34, 40), (20, 30), (22, 9), 60):
        half = 4.2 - 2.4 * (40 - p[1]) / 31
        disc(layer, p[0], p[1], half, c)
    oval(layer, 18.5, 7.5, 6, 3.4, c)
    oval(layer, 40, 41, 15, 9, c)
    for p in bezier((50, 40), (55, 38), (55, 32), 20):
        disc(layer, p[0], p[1], 1.6, c)
    dot(layer, 16, 6, J["mist"])
    wrap_blit(img, layer, x, base - 48)


def tree_fern(img, x, base, h, col, shade):
    wrap_rect(img, x, base - h, x + 1, base, shade)
    layer = new(40, 28)
    cx, cy = 20, 12
    for ex, ey, mx, my in ((-16, 6, -10, -8), (16, 7, 10, -7), (-11, -6, -6, -10), (11, -7, 6, -11), (-8, 12, -11, 1), (9, 11, 11, 0)):
        frond(layer, (cx, cy), (cx + mx, cy + my), (cx + ex, cy + ey), 3.4, col, shade, notch=3)
    wrap_blit(img, layer, x - cx, base - h - cy)


def jungle_far_picture():
    img = new(W, H)
    volcano(img)
    lumps16 = (0, 2, 3, 4, 4, 3, 2, 0, 1, 3, 5, 6, 6, 5, 3, 1)
    # The farthest ridge, swimming in haze.
    ridge(img, 102, ((4, 4, 0.2),), (J["r0"], J["r0"], J["r1"]), lumps16)
    bronto(img, 112, 118)
    # The middle forest.
    ridge(img, 118, ((3, 4, 0.6),), (J["s0"], J["s1"], J["s2"]), lumps16)
    for x in (28, 156, 220):
        tree_fern(img, x, 126, 22, J["s1"], J["s0"])
    # Mist lying between the two nearer rows.
    for y in range(128, 138):
        for x in range(W):
            level = 16 - abs(y - 134) * 3
            if img.getpixel((x, y))[3] and bayer(x, y) < level:
                img.putpixel((x, y), J["mist"])
    ridge(img, 140, ((2, 4, 0.3),), (J["t0"], J["t1"], J["t2"]), lumps16)
    for x in (60, 188):
        tree_fern(img, x, 146, 22, J["t2"], J["t0"])
    return img


# --------------------------------------------------------------------------------------
# The deco wall.

D = {
    "wall": C("#ccece4"), "wall2": C("#e4f8f0"), "line": C("#a8d4d0"), "deep": C("#8cb8c4"),
    "pil": C("#f8d8dc"), "pil2": C("#fff0f0"), "pils": C("#e0b4c8"),
    "gold": C("#fcd890"), "golds": C("#e8b47c"),
    "frame": C("#fffcf4"), "frames": C("#d8cce0"),
    "sky0": C("#84c8f8"), "sky1": C("#a8dcfc"), "sky2": C("#d0f0fc"),
    "sea": C("#80d8dc"), "sea2": C("#c0f4ec"), "palm": C("#6cb8ac"), "trunk": C("#b4a0b8"),
}


def deco_picture():
    """A 128 px bay, twice over: one tall arched window and a fluted pilaster."""
    bay = new(128, H, D["wall"])
    # Wallpaper: faint fans on a 16 px lattice.
    for oy in range(0, H, 16):
        for ox in range(0, 128, 16):
            sx = ox + (8 if (oy // 16) % 2 else 0)
            for r in (6.5,):
                for y in range(16):
                    for x in range(16):
                        d = math.hypot(x + 0.5 - 8, y + 0.5 - 11)
                        if y <= 11 and r - 1 < d <= r:
                            bay.putpixel(((sx + x) % 128, oy + y), D["wall2"])
            bay.putpixel(((sx + 8) % 128, oy + 9), D["line"])
    # The cornice and its stepped teeth.
    rect(bay, 0, 0, 127, 5, D["pil"])
    rect(bay, 0, 0, 127, 1, D["pil2"])
    rect(bay, 0, 6, 127, 7, D["gold"])
    rect(bay, 0, 8, 127, 8, D["golds"])
    for x in range(0, 128, 8):
        rect(bay, x + 2, 9, x + 5, 11, D["pil"])
        rect(bay, x + 3, 12, x + 4, 13, D["pils"])
    # The window: a frame, an arch, the sea beyond.
    x0, x1, top, sill = 40, 103, 24, 128
    cx = (x0 + x1 + 1) / 2
    rad = (x1 - x0 + 1) / 2

    def inside(x, y, grow):
        if y > sill + grow:
            return False
        if y >= top + rad:
            return x0 - grow <= x <= x1 + grow
        return math.hypot(x + 0.5 - cx, y + 0.5 - (top + rad)) <= rad + grow

    for y in range(top - 8, sill + 8):
        for x in range(x0 - 8, x1 + 9):
            if inside(x, y, 0):
                c = D["sky0"] if y < 56 else D["sky1"] if y < 80 else D["sky2"]
                if y in (54, 55, 78, 79) and bayer(x, y) < 8:
                    c = D["sky1"] if y < 60 else D["sky2"]
                if y >= 104:
                    c = D["sea"] if y > 105 else D["sea2"]
                    if y in (110, 111, 118) and (x // 4) % 3 == 0:
                        c = D["sea2"]
                bay.putpixel((x, y), c)
            elif inside(x, y, 3):
                bay.putpixel((x, y), D["frame"])
            elif inside(x, y, 5):
                bay.putpixel((x, y), D["frames"])
    for px_, py_, r in ((56, 60, 6), (64, 57, 7), (72, 61, 5)):
        disc(bay, px_, py_, r, D["frame"])
    rect(bay, 50, 62, 78, 66, D["frame"])
    # A palm beyond the glass.
    for p in bezier((90, 112), (84, 96), (86, 78), 40):
        rect(bay, int(p[0]), int(p[1]), int(p[0]) + 2, int(p[1]), D["trunk"])
    layer = new(128, H)
    for ex, ey, mx, my in ((-19, 8, -12, -9), (14, 9, 10, -8), (-12, -9, -6, -13), (12, -10, 5, -14), (-8, 17, -13, 2), (9, 16, 12, 1)):
        frond(layer, (87, 78), (87 + mx, 78 + my), (87 + ex, 78 + ey), 4, D["palm"], D["palm"], notch=3)
    for y in range(H):
        for x in range(128):
            if layer.getpixel((x, y))[3] and inside(x, y, 0):
                bay.putpixel((x, y), D["palm"])
    # Glazing bars.
    for x in (int(cx) - 1, int(cx)):
        for y in range(top, sill + 1):
            if inside(x, y, 0):
                bay.putpixel((x, y), D["frame"] if x < cx else D["frames"])
    for yy in (56, 80, 104):
        for x in range(x0, x1 + 1):
            bay.putpixel((x, yy), D["frame"])
            bay.putpixel((x, yy + 1), D["frames"])
    for a in (-60, -30, 30, 60):
        ang = math.radians(a)
        line(bay, cx, top + rad, cx + math.sin(ang) * rad, top + rad - math.cos(ang) * rad, D["frame"])
    # Sill.
    rect(bay, x0 - 8, sill + 1, x1 + 8, sill + 3, D["frame"])
    rect(bay, x0 - 6, sill + 4, x1 + 6, sill + 5, D["frames"])
    # The keystone fan above the arch.
    for a in range(-4, 5):
        ang = a * math.pi / 10
        line(bay, cx, top - 1, cx + math.sin(ang) * 12, top - 1 - math.cos(ang) * 10, D["gold"])
    disc(bay, cx, top - 1, 4, D["golds"])
    # The pilaster, with a stepped capital and a sconce.
    for x, c in zip(range(0, 24), [D["pils"]] + [D["pil2"]] * 3 + [D["pil"], D["pils"], D["pil"]] + [D["pil2"], D["pil"], D["pil"], D["pils"]]
                    + [D["pil2"], D["pil"], D["pil"], D["pils"]] + [D["pil2"], D["pil"], D["pils"]] + [D["pil"]] * 4 + [D["pils"]] * 2):
        rect(bay, x, 16, x, 135, c)
    rect(bay, 0, 14, 23, 17, D["gold"])
    rect(bay, 0, 18, 23, 19, D["golds"])
    rect(bay, 0, 132, 23, 135, D["gold"])
    poly(bay, [(6, 56), (17, 56), (13, 66), (10, 66)], D["gold"])
    rect(bay, 5, 54, 18, 55, D["frame"])
    for y in range(40, 54):
        for x in range(2, 22):
            if bayer(x, y) < (y - 40) and abs(x - 11.5) < (y - 38) * 0.8:
                bay.putpixel((x, y), D["frame"])
    # Wainscot.
    rect(bay, 0, 136, 127, 137, D["frame"])
    rect(bay, 0, 138, 127, 139, D["golds"])
    rect(bay, 0, 140, 127, H - 1, D["line"])
    for x in range(0, 128, 16):
        rect(bay, x + 2, 143, x + 13, 156, D["wall"])
        rect(bay, x + 2, 143, x + 13, 143, D["deep"])
        rect(bay, x + 2, 156, x + 13, 156, D["wall2"])
        for k, (a, b) in enumerate(((7, 8), (6, 9), (5, 10), (6, 9), (7, 8))):
            rect(bay, x + a, 147 + k, x + b, 147 + k, D["pil"])
    rect(bay, 0, 158, 127, H - 1, D["deep"])
    img = new(W, H)
    img.paste(bay, (0, 0))
    img.paste(bay, (128, 0))
    return img.convert("RGB")


# --------------------------------------------------------------------------------------
# The aquarium.

A = {
    "w0": C("#b8fcf0"), "w1": C("#8cf0ec"), "w2": C("#64dce8"), "w3": C("#48c4e4"), "w4": C("#38a8dc"), "w5": C("#2c90d0"),
    "ray": C("#e0fff8"),
    "far": C("#3c8cc4"), "far2": C("#4ca0cc"),
    "reef": C("#5874c0"), "reef2": C("#7090d0"),
    "kelp": C("#2c9cac"), "kelp2": C("#48bcb4"),
    "pink": C("#a884cc"), "pink2": C("#c8a0dc"),
    "sand": C("#6cb4c8"),
}


def aqua_picture():
    """Everything but the shoals repeats every 128 px, on the 8 px grid."""
    img = new(W, H, A["w0"])
    cols = [A["w0"], A["w1"], A["w2"], A["w3"], A["w4"], A["w5"]]
    bands(img, cols, [0, 24, 48, 72, 104, 136], fade=4)
    # Shafts of light slanting from the surface: one tile across for two down.
    lighter = {A["w0"]: A["ray"], A["w1"]: A["w0"], A["w2"]: A["w1"], A["w3"]: A["w2"], A["w4"]: A["w3"]}
    for x0, wd, depth in ((16, 14, 96), (56, 6, 64), (144, 14, 96), (184, 6, 64)):
        for y in range(depth):
            for k in range(wd):
                x = (x0 + y // 2 + k) % W
                c = img.getpixel((x, y))
                if c in lighter and (y < depth - 16 or bayer(x, y) < 8):
                    img.putpixel((x, y), lighter[c])
    for x0 in range(0, W, 64):
        wrap_rect(img, x0 + 2, 1, x0 + 14, 1, A["ray"])
        wrap_rect(img, x0 + 34, 4, x0 + 41, 4, A["ray"])
    # The reef, twice over.
    for off in (0, 128):
        # Far rock stacks.
        for x0, w, top in ((8, 32, 112), (72, 24, 128)):
            for x in range(w):
                t = (x - w / 2 + 0.5) / (w / 2)
                h = int(top + (t * t) * 24)
                wrap_rect(img, off + x0 + x, h, off + x0 + x, H - 1, A["far"])
                wrap_dot(img, off + x0 + x, h, A["far2"])
        # A sunken deco arch.
        for y in range(104, 150):
            for x in range(96, 128):
                d = math.hypot(x + 0.5 - 112, y + 0.5 - 122)
                if (y < 122 and 11 <= d <= 16) or (y >= 122 and (96 <= x <= 100 or 123 <= x <= 127)):
                    wrap_dot(img, off + x, y, A["far2"] if x < 112 and (d > 14 or x < 98) else A["far"])
    for x in range(W):
        h = 148 + int(round(3 * math.sin(2 * math.pi * x / 32)))
        wrap_rect(img, x, h, x, H - 1, A["reef"])
        wrap_dot(img, x, h, A["reef2"])
    for off in (0, 128):
        for cx, cy, r in ((24, 152, 10), (96, 154, 8)):
            for y in range(int(cy - r), H):
                for x in range(int(cx - r), int(cx + r) + 1):
                    d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                    if d <= r:
                        wrap_dot(img, off + x, y, A["pink2"] if d > r - 2 and x <= cx else A["pink"])
            for a in (-50, 0, 50):
                ang = math.radians(a)
                wrap_dot(img, off + int(cx + math.sin(ang) * (r - 4)), int(cy - math.cos(ang) * (r - 4)), A["pink2"])
        bx, by = off + 56, 150
        for pts in (((0, 0), (-2, -14), (-9, -22)), ((0, -8), (6, -14), (6, -24)), ((-1, -4), (-10, -8), (-12, -14))):
            for p in bezier(*[(bx + dx, by + dy) for dx, dy in pts], 40):
                wrap_rect(img, p[0], p[1], p[0] + 1, p[1] + 1, A["reef2"])
        for x0, top in ((4, 104), (80, 120)):
            for y in range(top, 152):
                x = off + x0 + round(3 * math.sin(2 * math.pi * y / 16))
                wrap_rect(img, x, y, x + 1, y, A["kelp"])
                if y % 8 == 0:
                    side = 1 if y % 16 else -1
                    for k in range(1, 5):
                        wrap_rect(img, x + side * k, y - k // 2, x + side * k, y - k // 2 + 1, A["kelp2"])

    # Shoals, pale in the distance.
    def fish(x, y, c, d, big=False):
        rows = (["....#####.....", "..########...#", ".##o#######.##", "##############", ".##########.##", "..########...#", "....#####....."]
                if big else ["..###...", ".#####.#", "#o######", ".#####.#", "..###..."])
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch != ".":
                    wrap_dot(img, x + (xx if d > 0 else len(row) - 1 - xx), y + yy, A["ray"] if ch == "o" else c)

    for x, y in ((24, 33), (40, 41), (24, 49), (56, 33)):
        fish(x, y, A["w4"], 1)
    for x, y in ((176, 57), (192, 65), (208, 57), (200, 49)):
        fish(x, y, A["w5"], -1)
    fish(136, 81, A["far2"], 1, True)
    fish(72, 81, A["reef2"], -1, True)
    for x, y in ((96, 25), (152, 33)):
        fish(x, y, A["w3"], -1)
    # Bubbles rising in strings.
    for x0, y0, n in ((44, 92, 4), (116, 60, 3), (172, 92, 4), (244, 60, 3)):
        for i in range(n):
            x, y = x0 + (i % 2) * 8, y0 - i * 16
            r = 1 + (i % 2 == 0)
            for a in range(0, 360, 30):
                ang = math.radians(a)
                wrap_dot(img, int(round(x + math.cos(ang) * (r + 0.5))), int(round(y + math.sin(ang) * (r + 0.5))), A["ray"])
    return img.convert("RGB")


PICTURES = (("sol-sky", sky_picture), ("sol-skyline", skyline_picture), ("zoo-sky", zoo_sky_picture),
            ("zoo-jungle-far", jungle_far_picture), ("sol-deco", deco_picture), ("sol-aqua", aqua_picture))


def main():
    force = "--force" in sys.argv
    contact = Path(sys.argv[sys.argv.index("--contact") + 1]) if "--contact" in sys.argv else None
    for name, fn in PICTURES:
        im = fn()
        tiles, pals = picture_cost(im)
        colours = len({p for p in im.convert("RGBA").get_flattened_data() if p[3]})
        print(f"{name}: {tiles} distinct tiles, {pals} palettes, {colours} colours")
        if contact:
            contact.mkdir(parents=True, exist_ok=True)
            im.save(contact / f"{name}.png")
            contact_sheet([(name, im.convert("RGBA"))], scale=3, bg=(255, 0, 255, 255), width=W * 3 + 16).save(contact / f"{name}-x3.png")
            continue
        path = GEN_BG / f"{name}.png"
        if path.exists() and not force:
            print(f"  {path.name}: already there, left as it is")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path)
        print("  wrote", path)


if __name__ == "__main__":
    main()
