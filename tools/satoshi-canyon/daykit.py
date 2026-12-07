"""Shared helpers for the daytime Satoshi Canyon art (level 5's redesign): GBA colour
snapping, pixel primitives, the sign fonts, the build's palette packer, the decor-stamp
sheet writer and the part-shaded sprite canvas. Pillow only; nothing here is random
without a seed.

Used by draw-day-tiles.py, draw-day-backgrounds.py and draw-day-sprites.py.
"""

from PIL import Image, ImageDraw

T = 8
COLS = 16
CLEAR = (0, 0, 0, 0)


def snap(v):
    """A channel rounded down to the GBA's 5 bits and spread back over 8."""
    v5 = v >> 3
    return (v5 << 3) | (v5 >> 2)


def C(h):
    """'#rrggbb' as an opaque RGBA tuple, snapped to 15-bit colour."""
    h = h.lstrip("#")
    return (snap(int(h[0:2], 16)), snap(int(h[2:4], 16)), snap(int(h[4:6], 16)), 255)


def bgr(c):
    return (c[0] >> 3) | ((c[1] >> 3) << 5) | ((c[2] >> 3) << 10)


# --------------------------------------------------------------------------------------
# Pixel helpers on RGBA images.

def canvas(w, h):
    """A transparent stamp of w x h tiles."""
    return Image.new("RGBA", (w * T, h * T), CLEAR)


def new(w, h, c=CLEAR):
    return Image.new("RGBA", (w, h), c)


def rect(img, x0, y0, x1, y1, c):
    if x1 < x0 or y1 < y0:
        return
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.width - 1, x1), min(img.height - 1, y1)
    if x1 < x0 or y1 < y0:
        return
    img.paste(c, (x0, y0, x1 + 1, y1 + 1))


def dot(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), c)


def get(img, x, y):
    if 0 <= x < img.width and 0 <= y < img.height:
        return img.getpixel((x, y))
    return CLEAR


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


def oval(img, cx, cy, rx, ry, c):
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                dot(img, x, y, c)


def line(img, x0, y0, x1, y1, c, width=1):
    """A Bresenham line (width grows downwards and rightwards)."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = 1 if x0 < x1 else -1, 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for w in range(width):
            if dx >= -dy:
                dot(img, x0, y0 + w, c)
            else:
                dot(img, x0 + w, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def poly(img, pts, c):
    ImageDraw.Draw(img).polygon([(int(x), int(y)) for x, y in pts], fill=c)


def outline(img, c, diagonal=False, keep=()):
    """Draws c on every clear pixel that touches the shape (4-way, or 8-way). Pixels in
    `keep` colours do not grow an outline."""
    w, h = img.size
    px = img.load()
    out = []
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        nb += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    for y in range(h):
        for x in range(w):
            if px[x, y][3]:
                continue
            for dx, dy in nb:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] and px[nx, ny] != c and px[nx, ny] not in keep:
                    out.append((x, y))
                    break
    for p in out:
        px[p] = c
    return img


def art(img, text, key, x0=0, y0=0):
    """Stamps ASCII art ('.' and ' ' clear) using `key` letters -> colours."""
    rows = [r.strip() for r in text.strip("\n").split("\n") if r.strip()]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ". ":
                continue
            dot(img, x0 + x, y0 + y, key[ch])
    return img


def colours_of(img):
    return {p for p in img.get_flattened_data() if p[3]}


def blit(dst, src, x, y):
    """Alpha-composites src onto dst at (x, y), clipping."""
    for yy in range(src.height):
        for xx in range(src.width):
            p = src.getpixel((xx, yy))
            if p[3]:
                dot(dst, x + xx, y + yy, p)
    return dst


def bayer(x, y):
    return [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]][y % 4][x % 4]


def hash01(a, b, seed=0):
    n = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


# --------------------------------------------------------------------------------------
# Fonts. FONT5 is 5x7, FONT3 3x5 (small print), WEST a bold slab-serif 'western' face
# 9 rows tall for painted signs, BIG a 10x13 face for the saloon's board.

def _glyphs(spec):
    return {k: v.split() for k, v in spec.items()}


FONT5 = _glyphs({
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# #...# ##..# #.#.# #..## #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# #.#.# .#.#.",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    " ": "... ... ... ... ... ... ...",
})

FONT3 = _glyphs({
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##",
    "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###",
    "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###", "M": "#.# ### ### #.# #.#",
    "N": "##. #.# #.# #.# #.#", "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..",
    "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "W": "#.# #.# ### ### #.#", "Y": "#.# #.# .#. .#. .#.",
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###",
    "!": ".#. .#. .#. ... .#.", "$": ".## ##. .#. .## ##.", " ": ".. .. .. .. ..",
})

WEST = _glyphs({
    "A": "..###.. .##.##. ##...## ##...## ####### ##...## ##...## ##...## ###.###",
    "B": "######. .##..## .##..## .##..## .#####. .##..## .##..## .##..## ######.",
    "C": ".#####. ##...## ##....# ##..... ##..... ##..... ##....# ##...## .#####.",
    "D": "#####.. .##.##. .##..## .##..## .##..## .##..## .##..## .##.##. #####..",
    "E": "####### .##...# .##.... .##.#.. .####.. .##.#.. .##.... .##...# #######",
    "F": "####### .##...# .##.... .##.#.. .####.. .##.#.. .##.... .##.... ####...",
    "G": ".#####. ##...## ##....# ##..... ##.#### ##...## ##...## ##...## .#####.",
    "H": "###.### .##.##. .##.##. .##.##. .#####. .##.##. .##.##. .##.##. ###.###",
    "I": "#### .##. .##. .##. .##. .##. .##. .##. ####",
    "J": "..#### ...##. ...##. ...##. ...##. ##.##. ##.##. ##.##. .###..",
    "K": "###.### .##.##. .##.#.. .####.. .###... .####.. .##.#.. .##.##. ###.###",
    "L": "####.. .##... .##... .##... .##... .##... .##..# .##.## ######",
    "M": "##...## ###.### ####### ##.#.## ##...## ##...## ##...## ##...## ###.###",
    "N": "##...## ###..## ###..## ####.## ##.#### ##..### ##..### ##...## ##...##",
    "O": ".#####. ##...## ##...## ##...## ##...## ##...## ##...## ##...## .#####.",
    "P": "######. .##..## .##..## .##..## .#####. .##.... .##.... .##.... ####...",
    "R": "######. .##..## .##..## .##..## .#####. .####.. .##.##. .##..## ###..##",
    "S": ".#####. ##...## ##....# ###.... .#####. ....### #....## ##...## .#####.",
    "T": "###### #.##.# ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. .####.",
    "U": "###.### ##...## ##...## ##...## ##...## ##...## ##...## ##...## .#####.",
    "V": "###.### ##...## ##...## ##...## ##...## .##.##. .##.##. ..###.. ...#...",
    "W": "###.### ##...## ##...## ##.#.## ##.#.## ####### ###.### ##...## ##...##",
    "Y": "##..## ##..## ##..## .####. ..##.. ..##.. ..##.. ..##.. .####.",
    "1": "..##.. .###.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. .####.",
    "2": ".####. ##..## ....## ....## ...##. ..##.. .##... ##...# ######",
    "3": ".####. ##..## ....## ....## ..###. ....## ....## ##..## .####.",
    " ": ".... .... .... .... .... .... .... .... ....",
})

BIG = _glyphs({
    "S": "..#######. .######### ###....### ###.....## ###....... .#######.. ..#######. "
         ".......### ##......## ##.....### ###....### #########. .#######..",
    "A": "...####... ..######.. .###..###. .##....##. ###....### ###....### ########## "
         "########## ###....### ###....### ###....### ###....### ####..####",
    "L": "#####..... .###...... .###...... .###...... .###...... .###...... .###...... "
         ".###...... .###...... .###....## .###....## .######### ##########",
    "O": "..######.. .########. ###....### ###....### ##......## ##......## ##......## "
         "##......## ##......## ###....### ###....### .########. ..######..",
    "N": "###....### ####...### ####....## #####...## ##.##...## ##.###..## ##..##..## "
         "##..###.## ##...##.## ##...##### ##....#### ###...#### ###....###",
})


def text_width(s, font=WEST, gap=1):
    return sum(len(font[ch][0]) + gap for ch in s) - gap


def text(img, x, y, s, c, font=WEST, shadow=None, gap=1, shadow_d=(1, 1)):
    """Draws s with its top-left at (x, y), a drop shadow first if given."""
    for pass_c, dx, dy in ([(shadow, *shadow_d)] if shadow else []) + [(c, 0, 0)]:
        cx = x
        for ch in s:
            glyph = font[ch]
            for gy, row in enumerate(glyph):
                for gx, v in enumerate(row):
                    if v == "#":
                        dot(img, cx + gx + dx, y + gy + dy, pass_c)
            cx += len(glyph[0]) + gap
    return text_width(s, font, gap)


def banded_text(img, x, y, s, colours, font=WEST, outline_c=None, gap=1):
    """Letters filled with horizontal colour bands (colours[row]), optionally outlined."""
    w = text_width(s, font, gap)
    h = len(font[s[0]])
    layer = new(w + 2, h + 3)
    text(layer, 1, 1, s, (255, 255, 255, 255), font, gap=gap)
    px = layer.load()
    for yy in range(layer.height):
        for xx in range(layer.width):
            if px[xx, yy] == (255, 255, 255, 255):
                px[xx, yy] = colours[min(len(colours) - 1, max(0, yy - 1))]
    if outline_c:
        # A one-pixel outline plus a drop shadow below it.
        outline(layer, outline_c, diagonal=True)
        for yy in range(layer.height - 1, 0, -1):
            for xx in range(layer.width):
                if not px[xx, yy][3] and px[xx, yy - 1] == outline_c:
                    px[xx, yy] = outline_c
    blit(img, layer, x - 1, y - 1)
    return w


# --------------------------------------------------------------------------------------
# The build's palette packer (gba-studio codegen/src/image.rs `tileset` and
# `background`): greedy, in row-major tile order, into the palette needing the fewest
# new colours that stays within 15.

def pack(img):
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
    """(distinct tiles, palettes) of an image used as a room background."""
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
# Decor stamps and the tileset sheets they are packed into (the eth-day manifest format).

class Stamp:
    def __init__(self, name, img, pal, notes="", layer="Ground", coll=None, repeat=None, allowed=None):
        assert img.width % T == 0 and img.height % T == 0, name
        self.name, self.img, self.pal, self.notes, self.layer = name, img, pal, notes, layer
        self.w, self.h = img.width // T, img.height // T
        self.coll = coll or {}  # (row, col) -> class
        self.repeat = repeat
        if allowed is not None:
            extra = colours_of(img) - set(allowed)
            assert not extra, f"{name}: colours outside palette {pal}: {sorted(extra)}"


class Sheet:
    def __init__(self, tid, name, base, coll, palettes):
        self.id, self.name = tid, name
        self.img = base.copy()
        self.coll = dict(coll)  # tile index -> class
        self.used = set()  # (row, col) taken below row 10
        self.stamps = []
        self.pending = []
        self.palettes = palettes

    @property
    def rows(self):
        return self.img.height // T

    def grow(self, rows):
        if rows > self.rows:
            big = Image.new("RGBA", (COLS * T, rows * T), CLEAR)
            big.paste(self.img, (0, 0))
            self.img = big

    def add(self, name, img, pal, notes="", **kw):
        self.pending.append(Stamp(name, img, pal, notes, allowed=self.palettes[pal], **kw))

    def layout(self, first_row=10):
        """First-fit packing, the big stamps first; the manifest keeps the given order."""
        order = sorted(range(len(self.pending)), key=lambda i: (-self.pending[i].h, -self.pending[i].w, i))
        entries = {}
        for i in order:
            st = self.pending[i]
            r = first_row
            while True:
                spot = next((c for c in range(0, COLS - st.w + 1)
                             if all((r + dr, c + dc) not in self.used for dr in range(st.h) for dc in range(st.w))), None)
                if spot is not None:
                    entries[i] = self._put(st, r, spot)
                    break
                r += 1
        self.stamps = [entries[i] for i in range(len(self.pending))]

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
                if not any(p[3] for p in cell.get_flattened_data()):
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
        return entry


# --------------------------------------------------------------------------------------
# The sprite canvas: parts drawn back to front into palette indices with a part map, so
# that each part gets an outline where it overlaps, a top-left light and a bottom-right
# shade.

class Parts:
    def __init__(self, w, h, ramps, out=1):
        self.w, self.h = w, h
        self.ramps = ramps
        self.out = out
        self.img = Image.new("L", (w, h), 0)
        self.parts = Image.new("L", (w, h), 0)
        self.ramp = {}
        self.next = 1

    def _part(self, ramp):
        pid = self.next
        self.next += 1
        self.ramp[pid] = ramp
        return pid

    def _base(self, ramp):
        return self.ramps[ramp][1] if isinstance(ramp, str) else ramp

    def ellipse(self, box, ramp, line=True):
        x0, y0, x1, y1 = box
        pid = self._part(ramp)
        d = ImageDraw.Draw(self.img)
        if line:
            d.ellipse([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=self.out)
        d.ellipse([x0, y0, x1, y1], fill=self._base(ramp))
        ImageDraw.Draw(self.parts).ellipse([x0, y0, x1, y1], fill=pid)

    def rect(self, box, ramp, line=True):
        x0, y0, x1, y1 = box
        pid = self._part(ramp)
        d = ImageDraw.Draw(self.img)
        if line:
            d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=self.out)
        d.rectangle([x0, y0, x1, y1], fill=self._base(ramp))
        ImageDraw.Draw(self.parts).rectangle([x0, y0, x1, y1], fill=pid)

    def poly(self, points, ramp, line=True):
        pid = self._part(ramp)
        d = ImageDraw.Draw(self.img)
        d.polygon(points, fill=self._base(ramp), outline=self.out if line else None)
        d2 = ImageDraw.Draw(self.parts)
        d2.polygon(points, fill=pid)

    def limb(self, points, width, ramp, line=True):
        """A thick bent line, rounded at the joints, outlined."""
        pid = self._part(ramp)
        d, p = ImageDraw.Draw(self.img), ImageDraw.Draw(self.parts)
        passes = [(width + 2, self.out, None)] if line else []
        passes.append((width, self._base(ramp), pid))
        for w, col, target in passes:
            d.line(points, fill=col, width=w, joint="curve")
            r = w / 2
            if w > 2:
                for x, y in points:
                    d.ellipse([x - r + 0.5, y - r + 0.5, x + r - 0.5, y + r - 0.5], fill=col)
            if target:
                p.line(points, fill=target, width=w, joint="curve")
                if w > 2:
                    for x, y in points:
                        p.ellipse([x - r + 0.5, y - r + 0.5, x + r - 0.5, y + r - 0.5], fill=target)

    def px(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), col)

    def shade(self):
        w, h = self.w, self.h
        img, parts = self.img.load(), self.parts.load()
        out = self.img.copy()
        o = out.load()
        for y in range(h):
            for x in range(w):
                pid = parts[x, y]
                if pid == 0 or img[x, y] == self.out:
                    continue
                ramp = self.ramp[pid]
                if not isinstance(ramp, str):
                    continue
                dark, base, light = self.ramps[ramp]
                if img[x, y] != base:
                    continue

                def other(dx, dy):
                    xx, yy = x + dx, y + dy
                    return not (0 <= xx < w and 0 <= yy < h) or parts[xx, yy] != pid

                if light is not None and (other(-1, -1) or other(0, -2)):
                    o[x, y] = light
                elif dark is not None and (other(2, 2) or other(1, 3) or other(3, 1)):
                    o[x, y] = dark
        self.img = out

    def grid(self):
        im = self.img.load()
        return [[im[x, y] for x in range(self.w)] for y in range(self.h)]


def contact_sheet(items, scale=3, bg=(118, 190, 245, 255), pad=6, width=1100):
    """A labelled sheet of (label, RGBA image) pairs, scaled up, flowed left to right."""
    boxes = []
    x, y, row_h = pad, pad, 0
    for label, im in items:
        w, h = im.width * scale, im.height * scale
        bw = max(w, len(label) * 6 + 2)
        if x + bw + pad > width and x > pad:
            x, y, row_h = pad, y + row_h + pad, 0
        boxes.append((label, im, x, y))
        x += bw + pad
        row_h = max(row_h, h + 12)
    out = Image.new("RGBA", (width, y + row_h + pad), (52, 48, 70, 255))
    d = ImageDraw.Draw(out)
    for label, im, x, y in boxes:
        d.text((x, y), label, fill=(255, 255, 255, 255))
        back = Image.new("RGBA", (im.width * scale, im.height * scale), bg)
        back.alpha_composite(im.resize(back.size, Image.NEAREST))
        out.paste(back, (x, y + 12))
    return out
