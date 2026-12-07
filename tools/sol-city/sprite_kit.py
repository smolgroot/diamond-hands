"""Shared helpers for Sol City's sprites (level 3's daytime Miami redesign): the two
shared OBJ palettes, a letter-grid canvas and its drawing primitives, and the
animation records of the studio's sprite documents. Pillow only, deterministic.

A frame is a Cv: a grid of palette letters ('.' is clear). Both palettes use one letter
per colour; a letter means "the nearest thing" in each (K outline, W white, Y yellow,
O orange, R red, B blue, C aqua), so drawing helpers work on either.
"""

import math

from PIL import Image, ImageDraw


def snap(v):
    """A channel rounded down to the GBA's 5 bits and spread back over 8."""
    v5 = v >> 3
    return (v5 << 3) | (v5 >> 2)


def rgb(h):
    h = h.lstrip("#")
    return tuple(snap(int(h[i:i + 2], 16)) for i in (0, 2, 4))


# sol-life: the Miami set, blocks, doors, gear, rigs and the wassies.
LIFE = [
    ("K", "#100c28"),  # 1 outline, a deep night blue
    ("W", "#f8f8f8"),  # 2 white
    ("L", "#b8b0e0"),  # 3 lavender grey
    ("D", "#585090"),  # 4 slate violet
    ("P", "#ff58a8"),  # 5 hot pink
    ("M", "#981860"),  # 6 dark magenta
    ("R", "#e82840"),  # 7 red
    ("O", "#f88828"),  # 8 orange
    ("Y", "#ffd830"),  # 9 yellow
    ("S", "#ffd8a0"),  # 10 sand
    ("g", "#086850"),  # 11 dark teal
    ("T", "#10a078"),  # 12 teal (the wassie)
    ("G", "#68e8b0"),  # 13 mint
    ("C", "#50d0f8"),  # 14 aqua
    ("B", "#2858c8"),  # 15 blue
]

# sol-zoo: timber, iron, jungle and fire.
ZOO = [
    ("K", "#181020"),  # 1 outline
    ("W", "#fff8d8"),  # 2 warm white, the flames' core
    ("Y", "#ffd830"),  # 3 yellow
    ("O", "#f87818"),  # 4 orange
    ("R", "#d82818"),  # 5 red
    ("M", "#801818"),  # 6 blood / ember
    ("N", "#a86028"),  # 7 timber
    ("n", "#582c18"),  # 8 dark timber
    ("S", "#e8b868"),  # 9 pale wood / hide
    ("G", "#78c838"),  # 10 leaf
    ("g", "#207038"),  # 11 dark leaf
    ("L", "#b0b8c8"),  # 12 iron light / smoke
    ("D", "#586078"),  # 13 iron
    ("B", "#3860b0"),  # 14 blue
    ("C", "#70d0e8"),  # 15 aqua
]

PALETTES = {"sol-life": LIFE, "sol-zoo": ZOO}


def colour_map(palette):
    return {k: rgb(h) for k, h in PALETTES[palette]}


for _name, _hex in PALETTES.items():
    assert len(_hex) == 15 and len(set(colour_map(_name).values())) == 15, _name


# --------------------------------------------------------------------------------------
# The canvas.

class Cv:
    def __init__(self, w, h, rows=None):
        self.w, self.h = w, h
        self.g = rows if rows is not None else [["."] * w for _ in range(h)]

    def copy(self):
        return Cv(self.w, self.h, [row[:] for row in self.g])

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.g[y][x]
        return "."

    def put(self, x, y, c):
        x, y = int(x), int(y)
        if c is not None and 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = c

    def pts(self, c, *points):
        for x, y in points:
            self.put(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.put(x, y, c)

    def frame(self, x0, y0, x1, y1, c):
        self.hline(x0, x1, y0, c)
        self.hline(x0, x1, y1, c)
        self.vline(x0, y0, y1, c)
        self.vline(x1, y0, y1, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1):
            self.put(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(int(min(y0, y1)), int(max(y0, y1)) + 1):
            self.put(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        """A filled ellipse; centre and radii in pixel-edge units (a pixel is inside
        when its centre is)."""
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.put(x, y, c)

    def disc(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def ring(self, cx, cy, r, width, c, keep=None):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r - width < d <= r and (keep is None or keep(x, y)):
                    self.put(x, y, c)

    def poly(self, points, c):
        mask = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(mask).polygon([(int(round(x)), int(round(y))) for x, y in points], fill=255, outline=255)
        m = mask.load()
        for y in range(self.h):
            for x in range(self.w):
                if m[x, y]:
                    self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c, width=1):
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            if width <= 1:
                self.put(math.floor(x + 0.5), math.floor(y + 0.5), c)
            else:
                self.disc(x + 0.5, y + 0.5, width / 2, c)

    def path(self, points, c, width=1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.line(x0, y0, x1, y1, c, width)

    def taper(self, points, radii, c):
        """A thick line through `points` whose radius runs along `radii`."""
        for (p0, r0), (p1, r1) in zip(zip(points, radii), zip(points[1:], radii[1:])):
            n = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 2))
            for i in range(n + 1):
                t = i / n
                self.disc(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, r0 + (r1 - r0) * t, c)

    def art(self, text, x=0, y=0, swap=None):
        """Stamps ASCII art ('.' clear, '_' erases) with its top-left at (x, y)."""
        rows = [r.strip() for r in text.strip("\n").split("\n") if r.strip()]
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == ".":
                    continue
                if ch == "_":
                    self.put(x + xx, y + yy, ".")
                    continue
                self.put(x + xx, y + yy, swap.get(ch, ch) if swap else ch)
        return self

    def stamp(self, other, x=0, y=0):
        for yy in range(other.h):
            for xx in range(other.w):
                if other.g[yy][xx] != ".":
                    self.put(x + xx, y + yy, other.g[yy][xx])
        return self

    def under(self, other, x=0, y=0):
        """Stamps `other` only where this canvas is still clear (behind it)."""
        for yy in range(other.h):
            for xx in range(other.w):
                if other.g[yy][xx] != "." and self.get(x + xx, y + yy) == ".":
                    self.put(x + xx, y + yy, other.g[yy][xx])
        return self

    def outline(self, c="K", diagonal=False, skip=""):
        """Closes the silhouette: clear pixels touching an opaque one become c. Pixels of
        the letters in `skip` grow no outline (sparks, spray)."""
        nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonal:
            nb += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.g[y][x] != ".":
                    continue
                for dx, dy in nb:
                    v = self.get(x + dx, y + dy)
                    if v != "." and v != c and v not in skip:
                        add.append((x, y))
                        break
        for x, y in add:
            self.g[y][x] = c
        return self

    def flip(self):
        return Cv(self.w, self.h, [row[::-1] for row in self.g])

    def shift(self, dx, dy):
        out = Cv(self.w, self.h)
        for y in range(self.h):
            for x in range(self.w):
                if 0 <= x - dx < self.w and 0 <= y - dy < self.h:
                    out.g[y][x] = self.g[y - dy][x - dx]
        return out

    def swap(self, table):
        return Cv(self.w, self.h, [[table.get(v, v) for v in row] for row in self.g])

    def rim(self, ink, light=None, dark=None):
        """Cel shading inside a silhouette of `ink`: its top-left edge pixels turn
        `light`, its bottom-right ones `dark`."""
        src = [row[:] for row in self.g]

        def at(x, y):
            return src[y][x] if 0 <= x < self.w and 0 <= y < self.h else "."

        for y in range(self.h):
            for x in range(self.w):
                if src[y][x] != ink:
                    continue
                if dark and (at(x + 1, y + 1) != ink or at(x, y + 2) != ink or at(x + 2, y) != ink):
                    self.g[y][x] = dark
                if light and (at(x - 1, y - 1) != ink or at(x, y - 2) != ink):
                    self.g[y][x] = light
        return self


def art(text, w, h, x=0, y=0, swap=None):
    return Cv(w, h).art(text, x, y, swap)


def to_image(cv, palette):
    colours = colour_map(palette)
    out = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    px = out.load()
    for y in range(cv.h):
        for x in range(cv.w):
            v = cv.g[y][x]
            if v != ".":
                px[x, y] = (*colours[v], 255)
    return out


def palette_image(palette):
    im = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    for i, (_, h) in enumerate(PALETTES[palette], start=1):
        im.putpixel((i % 4, i // 4), (*rgb(h), 255))
    return im


# --------------------------------------------------------------------------------------
# Animations, as the sprite documents spell them.

def anim(name, frames, durations, loop=True):
    if isinstance(durations, int):
        durations = [durations] * len(frames)
    assert len(durations) == len(frames), name
    return {"name": name, "frames": [{"index": i, "duration": d} for i, d in zip(frames, durations)], "loop": loop}


def hash01(a, b, seed=0):
    n = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


# A 3x5 face for small lettering.
FONT3 = {k: v.split() for k, v in {
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##",
    "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "G": ".## #.. #.# #.# .##", "I": "### .#. .#. .#. ###", "J": "..# ..# ..# #.# .#.",
    "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###", "M": "#.# ### ### #.# #.#",
    "N": "##. #.# #.# #.# #.#", "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..",
    "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.", "W": "#.# #.# ### ### #.#",
    "Y": "#.# #.# .#. .#. .#.", "Z": "### ..# .#. #.. ###", "!": ".#. .#. .#. ... .#.",
    " ": ".. .. .. .. ..",
}.items()}

# A 5x7 face for banners.
FONT5 = {k: v.split() for k, v in {
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    " ": ".. .. .. .. .. .. ..",
}.items()}


def text(cv, x, y, s, c, font=FONT3, gap=1):
    for ch in s:
        glyph = font[ch]
        for gy, row in enumerate(glyph):
            for gx, v in enumerate(row):
                if v == "#":
                    cv.put(x + gx, y + gy, c)
        x += len(glyph[0]) + gap
    return x - gap
