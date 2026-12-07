#!/usr/bin/env python3
"""Draws the world map, a first pass after `.claude/mockup/map-world-mockup.png`:

    python3 tools/world-map/draw-map.py

writes project/generated/backgrounds/world-map.png (240x160, one 16-colour palette),
which both ROMs include as the map's background. Needs Pillow.

The five places sit on the roads at `MAP` in logic/src/levels.rs, and the wassie walks
`ROADS` there: move a road here and move it there too.
"""
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 240, 160
# The text bars: the title above row TOP, the chosen place's lines from row BOTTOM.
TOP, BOTTOM = 11, 116

NAVY = (16, 24, 56)
SEA = (24, 112, 232)
SEA_LIGHT = (56, 152, 248)
FOAM = (232, 248, 255)
SURF = (88, 208, 248)
GRASS = (136, 224, 80)
GRASS_DARK = (104, 200, 64)
LEAF = (40, 160, 40)
LEAF_DARK = (16, 112, 40)
ROCK = (184, 104, 56)
ROCK_DARK = (112, 56, 32)
SAND = (248, 224, 120)
SAND_EDGE = (176, 136, 64)
STEEL = (168, 176, 200)
STEEL_DARK = (104, 112, 144)

# Each island's coast, roughened with bumps along it.
ISLANDS = [
    # North west, the biggest.
    [(15, 20), (30, 15), (44, 19), (58, 22), (76, 16), (98, 17), (109, 28), (111, 46),
     (104, 56), (84, 60), (62, 58), (42, 62), (20, 60), (19, 48), (13, 34)],
    # North east, with a bay in its top right.
    [(130, 30), (142, 18), (162, 14), (176, 18), (178, 28), (198, 30), (222, 29),
     (227, 40), (224, 58), (206, 61), (184, 58), (164, 61), (140, 57), (130, 48)],
    # South west.
    [(19, 76), (34, 73), (48, 77), (72, 77), (90, 73), (106, 77), (112, 90), (110, 108),
     (92, 108), (72, 110), (46, 111), (26, 106), (17, 96), (14, 85)],
    # South east.
    [(132, 82), (146, 74), (164, 76), (188, 77), (212, 73), (226, 80), (224, 96),
     (210, 107), (190, 110), (170, 111), (150, 108), (135, 110), (128, 96)],
]

# Roads as corner points, every stretch level or upright. The first four are the legs
# the wassie walks (`ROADS` in the logic); the rest are side roads.
ROADS = [
    [(36, 96), (36, 84), (56, 84), (56, 44)],
    [(56, 44), (92, 44), (92, 36), (148, 36), (148, 44), (184, 44)],
    [(184, 44), (212, 44), (212, 96), (200, 96)],
    [(200, 96), (160, 96), (160, 104), (100, 104), (100, 92), (88, 92)],
    [(56, 52), (28, 52), (28, 30), (34, 30)],
    [(160, 96), (160, 36)],
    [(160, 36), (160, 24), (168, 24)],
    [(160, 56), (212, 56)],
    [(36, 96), (36, 106)],
    [(88, 92), (76, 92), (76, 84)],
]

# Bridges: whether they run across, their centre line, and a point in the water.
BRIDGES = [
    (True, 36, 120),
    (True, 104, 120),
    (False, 56, 68),
    (False, 160, 68),
    (False, 212, 68),
]

# Forests, as polygons: a tree stands wherever one fits inside, clear of the roads.
FORESTS = [
    # North west: thick along the top, down the west shore, and two groves.
    [(10, 12), (62, 12), (66, 24), (82, 12), (104, 12), (100, 28), (80, 34), (68, 42),
     (52, 40), (50, 28), (32, 28), (24, 34), (24, 56), (34, 66), (8, 66), (8, 22)],
    [(100, 14), (118, 14), (118, 32), (96, 34), (86, 32)],
    [(62, 48), (86, 46), (96, 42), (118, 42), (118, 66), (60, 66)],
    [(32, 56), (52, 56), (52, 66), (32, 66)],
    [(32, 34), (52, 34), (52, 49), (32, 49)],
    # North east.
    [(130, 12), (158, 12), (158, 34), (148, 34), (140, 40), (126, 40)],
    [(164, 28), (232, 24), (232, 40), (164, 40)],
    [(126, 44), (156, 46), (158, 68), (126, 68)],
    [(164, 44), (210, 44), (210, 54), (164, 54)],
    [(164, 58), (210, 58), (210, 70), (164, 70)],
    [(214, 36), (234, 36), (234, 68), (214, 68)],
    # South west.
    [(8, 68), (50, 68), (50, 80), (32, 82), (30, 116), (8, 116)],
    [(60, 68), (74, 68), (74, 88), (60, 90)],
    [(78, 68), (118, 68), (118, 90), (106, 90), (96, 80), (80, 82)],
    [(40, 88), (54, 88), (54, 116), (40, 116)],
    [(60, 96), (72, 90), (74, 98), (96, 98), (98, 116), (58, 116)],
    [(104, 108), (118, 104), (118, 116), (104, 116)],
    # South east.
    [(124, 68), (157, 68), (157, 88), (148, 94), (124, 94)],
    [(164, 68), (208, 68), (208, 88), (194, 92), (164, 92)],
    [(216, 68), (234, 68), (234, 104), (216, 108)],
    [(124, 108), (156, 108), (156, 116), (124, 116)],
    [(162, 108), (178, 100), (208, 100), (232, 88), (232, 116), (162, 116)],
]

TREE = [
    "..kkkk..",
    ".kllmmk.",
    "kllmmmmk",
    "klmmmmdk",
    "kmmmmddk",
    "kmmmdddk",
    ".kddddk.",
    "..kkkk..",
]
TREE_COLOURS = {"k": NAVY, "l": GRASS_DARK, "m": LEAF, "d": LEAF_DARK}

DOT = [(0, -1), (-1, 0), (1, 0), (0, 1)]
AROUND = DOT + [(-1, -1), (1, -1), (-1, 1), (1, 1)]


def land_mask():
    """The set of pixels that are island: top and cliffs."""
    mask = Image.new("1", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    for coast in ISLANDS:
        draw.polygon(coast, fill=1)
        for (ax, ay), (bx, by) in zip(coast, coast[1:] + coast[:1]):
            length = max(abs(bx - ax), abs(by - ay))
            for i in range(0, max(1, length // 7)):
                t = (i + 0.5) / max(1, length // 7)
                x, y = round(ax + (bx - ax) * t), round(ay + (by - ay) * t)
                draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=1)
    return {(x, y) for y in range(H) for x in range(W) if mask.getpixel((x, y))}


def draw_sea(px, land):
    for y in range(H):
        for x in range(W):
            # Short wave strokes, staggered, repeating every two tiles by one.
            wave = (y % 8 == 2 and 1 <= x % 16 <= 4) or (y % 8 == 1 and x % 16 in (5, 6)) \
                or (y % 8 == 6 and 9 <= x % 16 <= 12)
            px[x, y] = SEA_LIGHT if wave else SEA
    near = {(x + dx, y + dy) for x, y in land for dx, dy in AROUND} - land
    far = {(x + dx, y + dy) for x, y in near for dx, dy in DOT} - land - near
    for colour, ring in ((FOAM, near), (SURF, far)):
        for x, y in ring:
            if 0 <= x < W and 0 <= y < H:
                px[x, y] = colour


def draw_islands(px, land):
    """Grass tops standing on rocky cliffs: deep to the south, thin elsewhere."""
    grass = {
        (x, y) for x, y in land
        if all((x + dx, y + dy) in land for dx, dy in ((0, 5), (-2, 3), (2, 3), (-3, 0), (3, 0), (0, -2), (-2, -1), (2, -1)))
    }
    for x, y in land:
        if (x, y) in grass:
            px[x, y] = GRASS_DARK if (x % 8, y % 8) in ((1, 2), (5, 6)) else GRASS
        elif any((x + dx, y + dy) not in land for dx, dy in DOT):
            px[x, y] = ROCK_DARK
        elif any((x + dx, y + dy) in grass for dx, dy in DOT):
            px[x, y] = ROCK_DARK
        else:
            # Boulders four pixels wide, each with a shaded side.
            px[x, y] = ROCK_DARK if (x + (y >> 2)) % 4 == 0 else ROCK
    return grass


def road_pixels(reach):
    """Pixels within `reach` of a road's centre line."""
    out = set()
    for road in ROADS:
        for (ax, ay), (bx, by) in zip(road, road[1:]):
            assert ax == bx or ay == by, f"road stretch {(ax, ay)}-{(bx, by)} is slanted"
            for y in range(min(ay, by) - reach, max(ay, by) + reach + 1):
                for x in range(min(ax, bx) - reach, max(ax, bx) + reach + 1):
                    out.add((x, y))
    return out


def draw_roads(px, land):
    edge, fill = road_pixels(3), road_pixels(2)
    # Round the outer corners.
    edge -= {(x, y) for x, y in edge
             if sum((x + dx, y + dy) in edge for dx, dy in DOT) == 2
             and sum((x + dx, y + dy) in edge for dx, dy in AROUND) == 3}
    for x, y in edge & land:
        px[x, y] = SAND if (x, y) in fill else SAND_EDGE


def draw_bridges(px, grass):
    for across, centre, water in BRIDGES:
        at = (lambda a, c: (a, c)) if across else (lambda a, c: (c, a))
        lo = hi = water
        while at(lo, centre) not in grass:
            lo -= 1
        while at(hi, centre) not in grass:
            hi += 1
        for a in range(lo, hi + 1):
            for d in range(-4, 5):
                if abs(d) == 4 or a in (lo, hi):
                    colour = NAVY
                elif abs(d) == 3:
                    colour = FOAM
                else:
                    colour = STEEL_DARK if (a - lo) % 3 == 0 else STEEL
                px[at(a, centre + d)] = colour


def draw_forests(px, land, grass):
    mask = Image.new("1", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    for forest in FORESTS:
        draw.polygon(forest, fill=1)
    roads = road_pixels(3)
    solid = [(dx, dy) for dy, row in enumerate(TREE) for dx, c in enumerate(row) if c != "."]
    # Rows six pixels apart, every other one half a tree across; back to front.
    for row, y in enumerate(range(TOP + 1, BOTTOM - 7, 6)):
        for x in range((row % 2) * 4, W - 7, 8):
            if not mask.getpixel((x + 3, y + 4)):
                continue
            # A canopy may hang over a cliff's lip, but its middle is over grass.
            if any((x + dx, y + dy) not in land or (x + dx, y + dy) in roads for dx, dy in solid):
                continue
            if any((x + dx, y + 4) not in grass for dx in (2, 5)):
                continue
            for dx, dy in solid:
                px[x + dx, y + dy] = TREE_COLOURS[TREE[dy][dx]]


def draw_bars(px):
    for y in range(H):
        if y < TOP or y > BOTTOM:
            colour = NAVY
        elif y in (TOP, BOTTOM):
            colour = SURF
        else:
            continue
        for x in range(W):
            px[x, y] = colour


def unique_tiles(img):
    """Distinct 8x8 tiles, counting a flipped copy as the same tile."""
    seen = set()
    for ty in range(H // 8):
        for tx in range(W // 8):
            tile = img.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))
            flips = [tile, tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT),
                     tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM), tile.transpose(Image.Transpose.ROTATE_180)]
            seen.add(min(f.tobytes() for f in flips))
    return len(seen)


def main():
    img = Image.new("RGB", (W, H))
    px = img.load()
    land = land_mask()
    draw_sea(px, land)
    grass = draw_islands(px, land)
    draw_roads(px, land)
    draw_forests(px, land, grass)
    draw_bridges(px, grass)
    draw_bars(px)
    colours = len(img.getcolors())
    assert colours <= 15, f"{colours} colours: the map has one palette"
    out = Path(__file__).resolve().parents[2] / "project/generated/backgrounds/world-map.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"wrote {out}: {colours} colours, {unique_tiles(img)} tiles")


if __name__ == "__main__":
    main()
