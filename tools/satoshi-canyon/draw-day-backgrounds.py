#!/usr/bin/env python3
"""The backgrounds of Satoshi Canyon's daytime redesign (level 5). First-pass art by
script, as the author asked; the author may repaint any file.

Writes 256x160 pictures to project/generated/backgrounds/:
  satoshi-day-sky.png     opaque: a bright dithered sky, fat clouds, a sun in a cowboy
                          hat and a far-off eagle; wraps left to right (parallax 0,0)
  satoshi-day-mesas.png   transparent above: hazy lavender and salmon mesas, one with a
                          giant faded Bitcoin carved in it, a pale town and windmills;
                          wraps left to right (parallax 20,0)
  satoshi-deep-back.png   opaque: the cavern's depth, soft lantern glows, far timbering
                          and faint crystals, low contrast; wraps both ways (30,30)

    python3 tools/satoshi-canyon/draw-day-backgrounds.py [--force]
    python3 tools/satoshi-canyon/draw-day-backgrounds.py --contact DIR  # preview only

Shapes sit on the 8 px grid and repeat, to keep the distinct tiles low (pictures and
the tileset share the console's 1024 background tiles). Files already there are left
alone unless --force.
"""

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from daykit import CLEAR, C, bayer, contact_sheet, disc, dot, line, new, oval, picture_cost, poly, rect  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GEN_BG = ROOT / "project" / "generated" / "backgrounds"
W, H = 256, 160


def wrap_dot(img, x, y, c, wrap_y=False):
    if wrap_y:
        y %= img.height
    if 0 <= y < img.height:
        img.putpixel((x % img.width, y), c)


# --------------------------------------------------------------------------------------
# The sky.

SKY_BANDS = [C("#2c70e8"), C("#3c8cf0"), C("#50a8f8"), C("#6cc0f8"), C("#90d4f8"), C("#bce8f8")]
CLOUD = [C("#ffffff"), C("#e4f0ff"), C("#b8d0fc"), C("#94b4f0")]
SUN = [C("#ff9420"), C("#ffc830"), C("#ffe868"), C("#fffcd0")]
INK = C("#381038")
HAT = [C("#80303c"), C("#b45838"), C("#e08c48")]


def sky_picture():
    img = new(W, H, SKY_BANDS[0])
    px = img.load()
    edges = [0, 32, 56, 80, 104, 128]
    for y in range(H):
        band = max(i for i, e in enumerate(edges) if y >= e)
        nxt = min(band + 1, len(SKY_BANDS) - 1)
        to_edge = (edges[band + 1] if band + 1 < len(edges) else H) - y
        for x in range(W):
            c = SKY_BANDS[band]
            if nxt != band and to_edge <= 4:
                level = {4: 3, 3: 6, 2: 9, 1: 12}[to_edge]
                if bayer(x, y) < level:
                    c = SKY_BANDS[nxt]
            px[x, y] = c

    def cloud(cx, base, puffs):
        """Puffs (dx, dy, r) above a flat base: lit top-left, blue-shaded underside."""
        layer = new(W * 3, H)
        ox = cx + W
        for dx, dy, r in puffs:
            disc(layer, ox + dx, base + dy, r, CLOUD[2])
        for dx, dy, r in puffs:
            disc(layer, ox + dx - 1, base + dy - 2, r - 1, CLOUD[1])
        for dx, dy, r in puffs:
            disc(layer, ox + dx - 2, base + dy - 3, r - 2.6, CLOUD[0])
        for y in range(base + 3, H):
            for x in range(W * 3):
                layer.putpixel((x, y), CLEAR)
        for x in range(W * 3):
            if layer.getpixel((x, base + 2))[3]:
                layer.putpixel((x, base + 2), CLOUD[3])
                if layer.getpixel((x, base + 1))[3]:
                    layer.putpixel((x, base + 1), CLOUD[2])
        for k in range(3):
            img.alpha_composite(layer.crop((k * W, 0, (k + 1) * W, H)))

    big = [(-16, -2, 7.5), (-5, -8, 11), (9, -4, 9), (20, -1, 6)]
    small = [(-8, -1, 5), (0, -5, 8), (9, -1, 5)]
    # A shape repeated at the same height, a whole number of tiles along, costs its
    # tiles once.
    cloud(40, 48, big)
    cloud(128, 48, small)
    cloud(240, 48, small)
    cloud(104, 96, small)
    cloud(208, 96, small)
    cloud(24, 96, small)

    # The sun, in a cowboy hat, grinning.
    # Low enough, and clear of the right edge, to leave the HUD's score and keys on sky.
    sx, sy = 172, 40
    for a in range(12):
        ang = a * math.pi / 6 + 0.26
        if math.sin(ang) < -0.55:
            continue
        for r in range(15, 20 if a % 2 == 0 else 18):
            dot(img, sx + round(math.cos(ang) * r - 0.5), sy + round(math.sin(ang) * r - 0.5), SUN[1])
            dot(img, sx + round(math.cos(ang) * r + 0.5), sy + round(math.sin(ang) * r - 0.5), SUN[0])
    disc(img, sx, sy, 12.5, SUN[0])
    disc(img, sx, sy, 11.4, SUN[1])
    disc(img, sx - 1.5, sy - 0.5, 8.6, SUN[2])
    disc(img, sx - 4, sy - 2, 3.5, SUN[3])
    # Eyes: one open, one winking; a wide grin and rosy cheeks.
    rect(img, sx - 5, sy - 2, sx - 4, sy + 1, INK)
    dot(img, sx - 5, sy - 2, SUN[3])
    for x, y in ((2, 0), (3, -1), (4, -1), (5, 0)):
        dot(img, sx + x, sy + y, INK)
    for x, y in ((-5, 4), (-4, 5), (-3, 6), (-2, 6), (-1, 6), (0, 6), (1, 6), (2, 6), (3, 6), (4, 5), (5, 4)):
        dot(img, sx + x, sy + y, INK)
    for x in (-8, -7, 7, 8):
        dot(img, sx + x, sy + 3, SUN[0])
    # The hat.
    hy = sy - 11
    oval(img, sx + 1, hy + 2.5, 15, 3, INK)
    oval(img, sx + 1, hy + 2, 13.8, 2, HAT[1])
    poly(img, [(sx - 7, hy + 1), (sx - 6, hy - 7), (sx - 2, hy - 9), (sx + 1, hy - 7), (sx + 4, hy - 9), (sx + 8, hy - 7), (sx + 9, hy + 1)], HAT[1])
    for a, b in (((-8, 1), (-7, -7)), ((-7, -8), (-3, -10)), ((-2, -10), (1, -8)), ((1, -8), (4, -10)), ((5, -10), (9, -8)), ((9, -7), (10, 1))):
        line(img, sx + a[0], hy + a[1], sx + b[0], hy + b[1], INK)
    rect(img, sx - 6, hy - 2, sx + 8, hy, HAT[0])
    rect(img, sx - 5, hy - 7, sx - 4, hy - 3, HAT[2])
    rect(img, sx - 10, hy + 1, sx - 4, hy + 1, HAT[2])
    rect(img, sx, hy - 2, sx + 2, hy, SUN[2])
    # A far-off eagle circling, and a little companion.
    def eagle(x, y, big_one=True):
        rows = ["#.........#", ".##.....##.", "..###.###..", "....###....", ".....#....."] if big_one else ["#.....#", ".##.##.", "...#..."]
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    dot(img, x + xx, y + yy, INK)
        if big_one:
            dot(img, x + 6, y + 3, CLOUD[0])

    eagle(98, 19)
    eagle(121, 30, False)
    return img.convert("RGB")


# --------------------------------------------------------------------------------------
# The mesas.

M = {
    "far": C("#c8b4ec"), "far_s": C("#b49cdc"), "far_l": C("#dcccf8"),
    "mid": C("#f4a8a0"), "mid_s": C("#d4849c"), "mid_l": C("#fcc8ac"), "mid_d": C("#bc749c"),
    "town": C("#a8709c"), "town_l": C("#c890ac"), "win": C("#fce0bc"),
    "sand": C("#f8c498"), "sand_l": C("#fcdcb0"), "sand_s": C("#e8a490"),
}


def mesa(img, x0, x1, top, bottom, face, shade, light, stripes=(), slope=8, notch=()):
    """A flat-topped mesa from x0 to x1 (may cross the wrap), its sides flaring out below
    the cliff; sunlit on the left, shaded on the right, strata stripes across."""
    cliff = top + 16
    for y in range(top, bottom):
        spread = 0 if y < cliff else min(slope * 3, y - cliff + 1)
        step = 2 if y < top + 2 else 0
        a, b = x0 - spread + step, x1 + spread - step
        shade_w = 8 if x1 - x0 < 48 else 16
        for x in range(a, b):
            c = face
            if x >= x1 - shade_w + (spread if y >= cliff else 0) - (0 if y < cliff else spread // 2):
                c = shade
            if y < top + 3:
                c = light
            elif x < a + 3:
                c = light
            for sy, sc, sh in stripes:
                if y in (sy, sy + 1):
                    c = sc if c != shade else sh
            wrap_dot(img, x, y, c)
    for nx, nw, nd in notch:
        for y in range(top, top + nd):
            for x in range(nx, nx + nw):
                wrap_dot(img, x, y, CLEAR)
        for x in range(nx, nx + nw):
            for y in range(top + nd, top + nd + 3):
                wrap_dot(img, x, y, light)
    # Vertical gullies down the cliff.
    for gx in range(x0 + 12, x1 - 6, 16):
        for y in range(top + 5, cliff + 4):
            if img.getpixel((gx % W, y)) in (face, light):
                wrap_dot(img, gx, y, shade)


def carved_bitcoin(img, x, y, body, hi, lo):
    """A giant Bitcoin sign pressed into a cliff, 22x30."""
    rows = [
        "....##..##....",
        "....##..##....",
        "##########....",
        "###########...",
        "..###...####..",
        "..###....###..",
        "..###....###..",
        "..###...###...",
        "..#########...",
        "..##########..",
        "..###....####.",
        "..###.....###.",
        "..###.....###.",
        "..###....####.",
        "############..",
        "###########...",
        "....##..##....",
        "....##..##....",
    ]
    cells = {(cx, cy) for cy, row in enumerate(rows) for cx, ch in enumerate(row) if ch == "#"}
    # Doubled to 28x36.
    big = {(cx * 2 + i, cy * 2 + j) for cx, cy in cells for i in (0, 1) for j in (0, 1)}
    for cx, cy in big:
        wrap_dot(img, x + cx + 1, y + cy + 1, hi)
    for cx, cy in big:
        wrap_dot(img, x + cx - 1, y + cy - 1, lo)
    for cx, cy in big:
        wrap_dot(img, x + cx, y + cy, body)


def building(img, x, base, w, h, kind):
    col, lit = M["town"], M["town_l"]
    top = base - h
    rect(img, x, top, x + w - 1, base, col)
    rect(img, x, top, x, base, lit)
    if kind == "false":
        # A western false front.
        rect(img, x + 1, top - 3, x + w - 2, top, col)
        rect(img, x + 3, top - 5, x + w - 4, top - 3, col)
        rect(img, x + 1, top - 3, x + 1, top, lit)
        rect(img, x - 1, top, x + w, top, lit)
    elif kind == "gable":
        poly(img, [(x - 1, top), (x + w // 2, top - 6), (x + w, top)], col)
        line(img, x - 1, top, x + w // 2, top - 6, lit)
    elif kind == "steeple":
        poly(img, [(x - 1, top), (x + w // 2, top - 12), (x + w, top)], col)
        line(img, x - 1, top, x + w // 2, top - 12, lit)
        line(img, x + w // 2, top - 16, x + w // 2, top - 11, col)
        line(img, x + w // 2 - 2, top - 14, x + w // 2 + 2, top - 14, col)
    for wx in range(x + 2, x + w - 2, 4):
        for wy in range(top + 3, base - 3, 6):
            rect(img, wx, wy, wx + 1, wy + 2, M["win"])


def far_windmill(img, x, base, h):
    col = M["town"]
    top = base - h
    line(img, x - 5, base, x, top, col)
    line(img, x + 5, base, x, top, col)
    for y in range(top + 6, base, 6):
        k = (y - top) / h
        line(img, x - int(5 * k), y, x + int(5 * k), y, col)
    for a in range(8):
        ang = a * math.pi / 4 + 0.35
        line(img, x, top, x + round(math.cos(ang) * 7), top + round(math.sin(ang) * 7), col)
    disc(img, x + 0.5, top + 0.5, 2.2, M["town_l"])


def far_tank(img, x, base):
    col = M["town"]
    rect(img, x, base - 20, x + 11, base - 11, col)
    rect(img, x, base - 20, x + 2, base - 11, M["town_l"])
    poly(img, [(x - 1, base - 20), (x + 5, base - 25), (x + 12, base - 20)], col)
    for lx in (x + 1, x + 10):
        line(img, lx, base - 11, lx, base, col)
    line(img, x + 1, base - 10, x + 10, base - 2, col)


def far_cactus(img, x, base, h):
    col = M["town"]
    rect(img, x, base - h, x + 1, base, col)
    rect(img, x - 3, base - h + 5, x - 3, base - h + 9, col)
    rect(img, x - 3, base - h + 9, x, base - h + 9, col)
    rect(img, x + 4, base - h + 3, x + 4, base - h + 7, col)
    rect(img, x + 2, base - h + 7, x + 4, base - h + 7, col)


def mesas_picture():
    img = new(W, H)
    # The far range: pale lavender, low and wide.
    far = (M["far"], M["far_s"], M["far_l"])
    stripes = ((104, M["far_s"], M["far_s"]), (120, M["far_l"], M["far"]))
    mesa(img, 8, 56, 88, 144, *far, stripes=stripes)
    mesa(img, 96, 120, 80, 144, *far, stripes=stripes)
    mesa(img, 160, 232, 96, 144, *far, stripes=stripes)
    # The nearer mesas: salmon, with the carved one.
    near = (M["mid"], M["mid_s"], M["mid_l"])
    bands = ((112, M["mid_l"], M["mid"]), (128, M["mid_s"], M["mid_d"]), (136, M["mid_l"], M["mid"]))
    mesa(img, 176, 232, 72, 152, *near, stripes=bands, slope=8, notch=((200, 8, 5),))
    carved_bitcoin(img, 186, 80, M["mid_s"], M["mid_l"], M["mid_d"])
    mesa(img, 248, 296, 104, 152, *near, stripes=bands, slope=8)
    mesa(img, 80, 104, 104, 152, *near, stripes=bands, slope=8)
    # A needle of rock.
    for y in range(92, 148):
        half = 3 if y < 96 else 2 if y < 112 else 3 if y < 128 else 3 + (y - 128) // 4
        for x in range(146 - half, 146 + half):
            wrap_dot(img, x, y, M["mid_l"] if x < 146 - half + 2 else M["mid"] if x < 147 else M["mid_s"])
    # The desert floor with its pale town.
    for y in range(144, H):
        for x in range(W):
            c = M["sand"]
            if y < 146:
                c = M["sand_l"]
            elif y >= 152 and bayer(x, y) < (y - 151) * 2:
                c = M["sand_s"]
            img.putpixel((x, y), c)
    base = 146
    building(img, 14, base, 14, 16, "false")
    building(img, 31, base, 12, 12, "gable")
    building(img, 45, base, 18, 18, "false")
    building(img, 66, base, 9, 20, "steeple")
    far_tank(img, 114, base)
    far_windmill(img, 132, base, 30)
    far_windmill(img, 238, base + 2, 22)
    building(img, 152, base, 14, 11, "gable")
    for x, h in ((5, 13), (96, 11), (172, 9), (206, 14), (225, 8)):
        far_cactus(img, x, 148, h)
    # Scrub dotted along the near ground.
    for x in range(0, W, 8):
        for dx, dy in ((3, 156), (4, 155), (5, 156), (4, 156)):
            img.putpixel((x + dx, dy), M["sand_s"])
    return img


# --------------------------------------------------------------------------------------
# The cavern.

D = {
    "void": C("#140c24"), "rock0": C("#1c1230"), "rock1": C("#24183c"), "rock2": C("#2c2048"), "rim": C("#382c58"),
    "wood0": C("#2c1830"), "wood1": C("#44243c"), "wood2": C("#5c343c"),
    "glow0": C("#3c2040"), "glow1": C("#583040"), "glow2": C("#844844"), "flame": C("#d89058"), "core": C("#f8d890"),
    "cyan0": C("#244870"), "cyan1": C("#3c84a0"), "pink0": C("#58245c"), "pink1": C("#94488c"),
}


def cavern_picture():
    """Soft rock shapes on a 64x80 torus (so the whole picture repeats it), a few dim
    features laid on the 8 px grid."""
    pw, ph = 64, 80
    cell = new(pw, ph, D["rock0"])
    seeds = [(8, 6, 1), (30, 2, 2), (50, 14, 1), (18, 26, 0), (40, 32, 2), (60, 40, 0), (6, 48, 2), (28, 52, 1),
             (50, 60, 2), (14, 68, 1), (36, 72, 0), (2, 22, 1)]

    def owner(x, y):
        best = None
        for i, (sx, sy, _) in enumerate(seeds):
            dx = min((x - sx) % pw, (sx - x) % pw)
            dy = min((y - sy) % ph, (sy - y) % ph)
            d = dx * dx * 0.75 + dy * dy * 1.35
            if best is None or d < best[0]:
                best = (d, i)
        return best[1]

    grid = [[owner(x, y) for x in range(pw)] for y in range(ph)]
    shades = [D["rock0"], D["rock1"], D["rock2"]]
    for y in range(ph):
        for x in range(pw):
            i = grid[y][x]
            k = seeds[i][2]
            c = shades[k]
            below, right = grid[(y + 2) % ph][x], grid[y][(x + 1) % pw]
            above = grid[(y - 1) % ph][x]
            if grid[(y + 1) % ph][x] != i or right != i:
                c = D["void"]
            elif below != i:
                c = shades[max(0, k - 1)]
            elif above != i and k == 2:
                c = D["rim"]
            elif above != i:
                c = shades[min(2, k + 1)]
            cell.putpixel((x, y), c)
    img = new(W, H)
    for y in range(0, H, ph):
        for x in range(0, W, pw):
            img.paste(cell, (x, y))

    def glow(cx, cy, r):
        """A dithered pool of lantern light tinting the rock."""
        for y in range(cy - r, cy + r):
            for x in range(cx - r, cx + r):
                d = math.hypot(x - cx + 0.5, y - cy + 0.5) / r
                if d >= 1:
                    continue
                c = img.getpixel((x % W, y % H))
                if c == D["void"]:
                    tint = [D["rock1"], D["glow0"], D["glow0"]]
                else:
                    tint = [D["glow0"], D["glow1"], D["glow2"]]
                level = (1 - d) * 3.2
                k = int(level)
                if bayer(x, y) < (level - k) * 16:
                    k += 1
                if k > 0:
                    wrap_dot(img, x, y, tint[min(2, k - 1)], True)

    def lantern(cx, cy):
        glow(cx, cy, 24)
        for y in range(cy - 11, cy - 4):
            wrap_dot(img, cx, y, D["wood2"], True)
        for x in range(cx - 3, cx + 4):
            wrap_dot(img, x, cy - 4, D["wood2"], True)
            wrap_dot(img, x, cy + 4, D["wood2"], True)
        for y in range(cy - 3, cy + 4):
            for x in range(cx - 2, cx + 3):
                wrap_dot(img, x, y, D["flame"] if abs(x - cx) == 2 else D["core"] if abs(y - cy) < 2 and abs(x - cx) < 2 else D["flame"], True)

    # Far timber sets: two posts and a cap beam, with braces.
    def timber(x0, width, y0, height):
        def post(px_):
            for y in range(y0, y0 + height):
                for k in range(6):
                    wrap_dot(img, px_ + k, y, D["wood2"] if k == 0 else D["wood1"] if k < 4 else D["wood0"], True)
                wrap_dot(img, px_ - 1, y, D["void"], True)
                wrap_dot(img, px_ + 6, y, D["void"], True)

        post(x0 + 1)
        post(x0 + width - 7)
        for y, c in ((-1, D["void"]), (0, D["wood2"]), (1, D["wood1"]), (2, D["wood1"]), (3, D["wood1"]), (4, D["wood1"]), (5, D["wood0"]), (6, D["void"])):
            for x in range(x0 - 4, x0 + width + 4):
                wrap_dot(img, x, y0 + y, c, True)
        for i in range(12):
            for k in range(2):
                wrap_dot(img, x0 + 7 + i, y0 + 18 - i + k, D["wood1"] if k == 0 else D["wood0"], True)
                wrap_dot(img, x0 + width - 8 - i, y0 + 18 - i + k, D["wood1"] if k == 0 else D["wood0"], True)

    timber(16, 48, 24, 112)
    timber(152, 48, 104, 112)
    lantern(40, 44)
    lantern(176, 124)
    glow(232, 36, 22)
    glow(104, 116, 20)

    def crystal(x, y, h, c0, c1):
        for i in range(h):
            half = 0 if i < 2 else 1 if i < h - 3 else 2
            for k in range(-half, half + 1):
                wrap_dot(img, x + k, y - h + i, c1 if k < 0 else c0, True)
        wrap_dot(img, x, y - h, c1, True)

    for x, y, c0, c1 in ((100, 56, "cyan0", "cyan1"), (228, 152, "pink0", "pink1"), (244, 72, "cyan0", "cyan1"),
                         (84, 144, "pink0", "pink1"), (128, 16, "pink0", "pink1")):
        crystal(x, y, 9, D[c0], D[c1])
        crystal(x - 5, y + 1, 6, D[c0], D[c1])
        crystal(x + 5, y + 1, 5, D[c0], D[c1])
    # A sagging rope slung across the far dark.
    for x in range(64, 156):
        y = 70 + round(9 * math.sin(math.pi * (x - 64) / 92))
        wrap_dot(img, x, y, D["wood1"], True)
    return img.convert("RGB")


def main():
    force = "--force" in sys.argv
    contact = Path(sys.argv[sys.argv.index("--contact") + 1]) if "--contact" in sys.argv else None
    pictures = [("satoshi-day-sky", sky_picture()), ("satoshi-day-mesas", mesas_picture()), ("satoshi-deep-back", cavern_picture())]
    for name, im in pictures:
        tiles, pals = picture_cost(im)
        colours = len({p for p in im.convert("RGBA").get_flattened_data() if p[3]})
        print(f"{name}: {tiles} distinct tiles, {pals} palettes, {colours} colours")
        if contact:
            contact.mkdir(parents=True, exist_ok=True)
            im.save(contact / f"{name}-raw.png")
            contact_sheet([(name, im.convert("RGBA"))], scale=3, bg=(80, 168, 248, 255), width=W * 3 + 16).save(contact / f"{name}.png")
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
