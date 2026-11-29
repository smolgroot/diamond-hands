#!/usr/bin/env python3
"""First-pass sprites for Ethereum City by day (level 4, v2), drawn by script until the
author redraws them.

Everything goes to project/generated/, never to project/assets/; same script, same pixels
(nothing here is random). Pillow only. A sheet redrawn at the same size and frame layout
drops straight in. Frames are numbered row by row from 0 at the top-left; characters face
right with their feet on the bottom row unless a sheet says otherwise.

Palettes (GBA sprite palettes are the scarce thing: 16 for everything on screen):

- assets/palettes/sprite.png (the author's shared palette, always loaded for the font and
  pickups, so a sheet drawn in it costs no palette): laser-grid, gas-pump, gpu-rig-sheen,
  plasma-crate-sheen, pigeon, taxi, rat, bat, eth-flag, steam-puff.
- generated/palettes/eth-citizens.png (written here): the city's wassies, their dialogue
  portraits and the pedestrians: one palette for all of them.
- generated/palettes/shield-green.png (written here): exactly the colours of the emerald,
  shield-hud and plasma-shield sheets (unchanged pixels), so those three share one.

Sprites (project/generated/sprites/):

- laser-grid.png: BORED KONG's plasma laser grid, 16x16 frames, anchor (8,16); the
  curtain the logic uses is the middle 8 px (x 4-11):
    0 emitter, 1 emitter flare, 2 emitter dead (the floor post: feet on row 15, rows
      0-2 clear so the beam shows through behind its lens)
    3 cap, 4 cap flare, 5 cap dead (the ceiling mount: its top on row 0)
    6-9 beam: 16 px curtain segments; every frame starts and ends on the centre line,
      so any of them stack on any other.
  A curtain from a ceiling at y=top down to a floor at y=feet: beam segments from
  top+8 down to feet-8 (the last one may overlap the one above it, or tuck behind the
  emitter), then the cap with its top at y=top and the emitter with its feet at y=feet,
  both drawn in front of the beam.
- gas-pump.png: a retro gas pump, an ETH globe on top, GAS on its front, the hose and
  nozzle at its right; 16x32, anchor (8,32): 0-1 idle (the price display blinks), 2-3
  fill (globe lit, the display counting, plasma pulsing down the hose)
- gpu-rig.png, plasma-crate.png: the two new breakable blocks, 16x16; their sheen sheets
  gpu-rig-sheen.png and plasma-crate-sheen.png (frame 0 the block, 1-8 the band of light)
  come from tools/block-sheen.py's routine, choosing only sprite.png's colours.
- eth-citizens.png: 32x32 frames, anchor (16,32), 8 a row:
    0-1 vendor idle, 2-3 vendor talk (the HOT DOG WASSIE)
    4-5 doorman idle, 6-7 doorman talk (the DOORMAN, pointing the way down)
    8-9 degen idle, 10-11 degen talk (the DEGEN WASSIE, sitting: his seat is 8 px above
        his feet, so a bench tile behind him carries him)
    12-13 miner idle, 14-15 miner talk (the OLD MINER)
    16-19 walk0 (businessman), 20-23 walk1 (jogger), 24-27 walk2 (tourist),
    28-31 walk3 (skater)
- eth-citizens-portrait.png: their faces for the dialogue box, 32x32, anchor (0,0), facing
  left (they speak from the right): 0-1 vendor shut/talking, 2-3 doorman, 4-5 degen,
  6-7 miner.
- pigeon.png 16x16: 0-1 peck, 2-3 fly. taxi.png 64x32: 0-1 drive. rat.png 16x16: 0-1 run.
  bat.png 16x16 (anchor at the top, it hangs): 0 hang, 1-2 flap (with its ultrasound).
  eth-flag.png 16x32 (anchor at the pole's foot): 0-1 wave. steam-puff.png 16x16: 0-3 rise.

    python3 tools/eth-city-day/draw-sprites.py --contact out.png   # preview, writes nothing
    python3 tools/eth-city-day/draw-sprites.py [--force]   # needs Pillow

Like tools/block-sheen.py it leaves a file that is already there alone unless given
--force, so a sheet the author has repainted stays.
"""

import importlib.util
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
SPRITES = PROJECT / "generated/sprites"
PALETTES = PROJECT / "generated/palettes"
FORCE = "--force" in sys.argv[1:]


def load_palette(path):
    """A 4x4 palette file's 16 colours, row by row; slot 0 is transparency."""
    im = Image.open(path).convert("RGBA")
    return [None] + [im.getpixel((i % im.width, i // im.width))[:3] for i in range(1, im.width * im.height)]


# The author's shared sprite palette, read from the file so every colour is exactly its.
SPRITE_PAL = load_palette(PROJECT / "assets/palettes/sprite.png")
# Letters for its slots in the ASCII drawings below.
SPRITE_KEY = {
    ".": 0, "K": 1, "W": 2, "R": 3, "r": 4, "O": 5, "Y": 6, "b": 7,
    "g": 8, "d": 9, "B": 10, "C": 11, "V": 12, "v": 13, "M": 14, "P": 15,
}

# The plasma shield's greens: exactly the colours the emerald, shield-hud and
# plasma-shield sheets (tools/satoshi-canyon/draw-art.py's) are drawn in, so the three can
# point at one palette file without a pixel changing, and use one OBJ palette, not three.
SHIELD_GREEN_PAL = [
    None,
    (0x0B, 0x2E, 0x22),  # 1 green outline
    (0x1D, 0x55, 0x3A),  # 2 spent green
    (0x14, 0x7A, 0x48),  # 3 green shade
    (0x2F, 0xCF, 0x78),  # 4 green
    (0x8D, 0xF5, 0xB9),  # 5 mint
    (0xF0, 0xFF, 0xF6),  # 6 white
    (0x7F, 0xD8, 0xFF),  # 7 sky (the bubble's hit flash)
]
SHIELD_GREEN_SHEETS = ["emerald-gem.png", "shield-icons.png", "plasma-shield.png"]

# The citizens: four ramps for four wassie bodies (yellow, blue, pink, old grey), with
# outfits in the same colours.
CITIZEN_PAL = [
    None,
    (16, 16, 48),  # 1 K outline navy
    (248, 248, 248),  # 2 W white
    (192, 184, 232),  # 3 L lavender (bills' undersides, light greys)
    (120, 112, 160),  # 4 G grey
    (56, 48, 88),  # 5 D charcoal
    (248, 208, 64),  # 6 Y yellow
    (240, 128, 40),  # 7 O orange
    (144, 72, 40),  # 8 N brown
    (232, 48, 64),  # 9 R red
    (128, 24, 56),  # 10 r maroon
    (72, 136, 240),  # 11 B blue
    (40, 56, 144),  # 12 b dark blue
    (248, 136, 184),  # 13 P pink
    (192, 48, 128),  # 14 M deep pink
    (40, 192, 168),  # 15 T teal
]
CITIZEN_KEY = {
    ".": 0, "K": 1, "W": 2, "L": 3, "G": 4, "D": 5, "Y": 6, "O": 7,
    "N": 8, "R": 9, "r": 10, "B": 11, "b": 12, "P": 13, "M": 14, "T": 15,
}


def rgb15(c):
    return tuple(v >> 3 for v in c)


# --------------------------------------------------------------------------------------
# Index canvases. A drawing is a list of rows of palette indices; 0 is transparent.


def blank(w, h):
    return [[0] * w for _ in range(h)]


def ascii_art(text, key):
    rows = [r.strip() for r in text.split("\n") if r.strip()]
    width = max(len(r) for r in rows)
    return [[key[ch] for ch in r.ljust(width, ".")] for r in rows]


def stamp(dst, src, x0, y0, clear=False):
    """Copies src's opaque pixels (or all of them, with clear) onto dst at (x0, y0)."""
    for y, row in enumerate(src):
        for x, v in enumerate(row):
            yy, xx = y0 + y, x0 + x
            if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]) and (v or clear):
                dst[yy][xx] = v
    return dst


def stamp_text(dst, text, key, x0, y0):
    return stamp(dst, ascii_art(text, key), x0, y0)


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


def outline(img, k=1):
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


def to_image(img, pal):
    h, w = len(img), len(img[0])
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = out.load()
    for y in range(h):
        for x in range(w):
            v = img[y][x]
            if v:
                px[x, y] = (*pal[v], 255)
    return out


def sheet(frames, w, h, cols):
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGBA", (cols * w, rows * h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.paste(f, ((i % cols) * w, (i // cols) * h))
    return out


class Canvas:
    """Parts drawn back to front with PIL into a palette-index canvas and a part map; each
    part is outlined where it lies on what was drawn before, `shade` lights its top-left
    edge and darkens its bottom-right one, and `close` outlines the silhouette.
    `ramps` maps a name to (dark, base, light) indices."""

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
        ImageDraw.Draw(self.parts).polygon(points, fill=pid)

    def limb(self, points, width, ramp):
        """A thick bent line, rounded at the joints, outlined."""
        pid = self._part(ramp)
        d, p = ImageDraw.Draw(self.img), ImageDraw.Draw(self.parts)
        for w, col, target in [(width + 2, self.out, None), (width, self._base(ramp), pid)]:
            d.line(points, fill=col, width=w, joint="curve")
            r = w / 2
            for x, y in points:
                d.ellipse([x - r + 0.5, y - r + 0.5, x + r - 0.5, y + r - 0.5], fill=col)
            if target:
                p.line(points, fill=target, width=w, joint="curve")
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


def render(frames, pal):
    return [to_image(f, pal) for f in frames]


# --------------------------------------------------------------------------------------
# Writing, and checking every colour is one its palette file holds (as the build does,
# after rounding to the GBA's 15-bit colour).

WRITTEN = []


def save(image, name, pal):
    allowed = {rgb15(c) for c in pal[1:]}
    used = set()
    for r, g, b, a in image.get_flattened_data():
        if a >= 128:
            used.add(rgb15((r, g, b)))
    stray = used - allowed
    assert not stray, f"{name}: colours outside its palette: {sorted(stray)}"
    assert len(used) <= 15, f"{name}: {len(used)} colours"
    out = SPRITES / name
    if out.exists() and not FORCE:
        print(f"{out.relative_to(PROJECT)}: already there, left as it is")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    WRITTEN.append(out)
    print(f"{out.relative_to(PROJECT)}: {image.width}x{image.height}, {len(used)} colours")


def save_palette(pal, name):
    out = PALETTES / name
    if out.exists() and not FORCE:
        print(f"{out.relative_to(PROJECT)}: already there, left as it is")
        return
    im = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    for i, c in enumerate(pal):
        if c is not None:
            im.putpixel((i % 4, i // 4), (*c, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    WRITTEN.append(out)
    print(f"{out.relative_to(PROJECT)}: 4x4, {len(pal) - 1} colours")


# --------------------------------------------------------------------------------------
# Street life, in the shared sprite palette (sprite.png): K navy, W white, R red,
# r maroon, O orange, Y yellow, b pale blue, g blue-grey, d slate, B blue, C cyan,
# V violet, v dark violet, M magenta, P pink.

S = SPRITE_KEY


def art(text, w=16, h=16):
    """A w x h drawing in the shared palette; rows past the frame's edge are cut."""
    return stamp(blank(w, h), ascii_art(text, S), 0, 0)


PIGEON_PECK = [
    """
    ................
    ................
    ................
    ................
    ................
    ...........KKK..
    ..........KbggK.
    ..........KgKgKK
    ..........KgggbYK
    .........KVCgKKK.
    ..KKK...KVCVgK..
    .KdddKKKgCVggK..
    .KddgbbbbbbgggK.
    ..KddgbbbbggggK.
    ...KKddddggggK..
    .....KKKKKKKK...
    """,
]


def pigeon():
    # Standing: tail out left, iridescent neck, orange-ringed eye, pink feet.
    stand = art("""
    ................
    ................
    ................
    ................
    ...........KKK..
    ..........KgggK.
    ..........KgKgKK
    ..........KggbYK
    .........KVCgKK.
    .........KCVgK..
    ..KKK...KVCVggK.
    .KddgKKKgCVgggK.
    .KdgbbbbbgggggK.
    ..KKdgbbggggdK..
    ....KKddddddK...
    ......KPK.KPK...
    """)
    peck = art("""
    ................
    ................
    ................
    ................
    ................
    ................
    ..KKK...........
    .KddgKKKKKK.....
    .KdgbbbbbggK....
    ..KKdgbbgggVKKK.
    ....KddgggCVggK.
    .....KKddKCgKgKK
    ........KKKgggbK
    ...........KKYK.
    ......KPK.KPK...
    ......KPK.KPK...
    """)
    up = art("""
    ...KK...........
    ..KbbK..........
    ..KbgbK.........
    ...KbgbK.....KK.
    ....KbggK...KggK
    .KK..KbggK.KgKgK
    KddKKKgggKKKggbY
    .KdgbbbggggCVKK.
    ..KKdgbbggVCgK..
    ....KddggggggK..
    .....KKddddKK...
    .......KK.......
    ................
    ................
    ................
    ................
    """)
    down = art("""
    ................
    ................
    ................
    ................
    .............KK.
    ............KggK
    ...........KgKgK
    .KK.KKKKKKKKKggbY
    KddKgggggggCVKK.
    .KdgbbbggggVCK..
    ..KKdbbbbgggggK.
    ...KbbgggKKddK..
    ..KbgbKKK..KK...
    ..KbbK..........
    ...KK...........
    ................
    """)
    return [stand, peck, up, down]


def rat():
    a = art("""
    ................
    ................
    ................
    ................
    ................
    ................
    ..........KK....
    .........KPPK...
    ....KKKKKKPKKK..
    ...KgggggKgggKK.
    ..KdgggggggKgRgK
    KKdddggggggggggP
    PKKddddddgggdKK.
    .....KKKKKKKKK..
    .....KPK..KPK...
    ................
    """)
    b = art("""
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ..........KK....
    ....KKKKKKPPK...
    ...KgggggKKPKK..
    ..KdggggggKgggKK
    .KdddgggggggKgRK
    PKdddddgggggggggP
    .PKKKddddddddKK.
    ...KPKKKKKKPK...
    ....K.....K.....
    """)
    return [a, b]


def bat():
    hang = art("""
    ......K..K......
    ......KKKK......
    .....KvVVvK.....
    ....KvVVVVvK....
    ....KvVPVVvK....
    ...KvVVPVVVvK...
    ...KvVVVVVVvK...
    ...KvVVVVVVvK...
    ....KvVVVVvK....
    ....KVKYYKVK....
    ....KVVVVVVK....
    .....KVKKVK.....
    .....KK..KK.....
    ................
    ................
    ................
    """)
    up = art("""
    ................
    .K..........K...
    KvK...KK...KvK..
    KvvK.KVVK.KvvK..
    KvvvKVYVYKvvvK.C
    .KvvvVVVVvvvK.C.
    .KvvvvVPVvvvK.C.
    ..KvvKVVVKvvK..C
    ..KvK.KVVK.KvK..
    ...K...KK...K...
    ................
    ................
    ................
    ................
    ................
    ................
    """)
    down = art("""
    ................
    ................
    ................
    ......K..K......
    ......KVVK.....C
    .....KVYVYK...C.
    ...KKVVVVVVKK.C.
    ..KvvVVPVVVvvK.C
    .KvvvKVVVVKvvvK.
    KvvvK.KVVK.KvvvK
    KvvK...KK...KvvK
    KvK..........KvK
    .K............K.
    ................
    ................
    ................
    """)
    return [hang, up, down]


ETH_DIAMOND = """
..W..
.WWb.
WWWbb
.WWb.
W...b
.W.b.
..W..
"""


def eth_flag():
    frames = []
    for phase in range(2):
        img = blank(16, 32)
        # The cloth: rows 3-14 between the pole and x=15, its edges rippling.
        for x in range(3, 16):
            wave = [0, 1, 1, 0, -1, -1][(x + phase * 3) // 2 % 6] if x > 4 else 0
            top, bottom = 3 + wave, 14 + wave
            if x == 15:
                top, bottom = top + 1, bottom - 1
            for y in range(top, bottom + 1):
                dark = (x + phase * 3) // 2 % 6 in (4, 5) and x > 4
                img[y][x] = S["v"] if dark or y == bottom else S["V"]
            img[top][x] = S["M"]
        # The ETH diamond in the middle of the cloth.
        d = ascii_art(ETH_DIAMOND, S)
        off = [0, 1, 1, 0, -1, -1][(9 + phase * 3) // 2 % 6]
        stamp(img, d, 7, 5 + off)
        img = outline(img)
        # The pole, its gold knob and its foot.
        for y in range(3, 31):
            img[y][1] = S["K"]
            img[y][2] = S["b"] if y % 6 else S["W"]
            img[y][3] = S["g"] if img[y][3] in (0, S["K"]) else img[y][3]
            img[y][4] = img[y][4] or S["K"]
        stamp_text(img, """
        .KK.
        KYWK
        KOYK
        .KK.
        """, S, 0, 0)
        stamp_text(img, """
        .KKK.
        KgddK
        KKKKK
        """, S, 0, 29)
        frames.append(img)
    return frames


def steam_puff():
    frames = []
    sizes = [
        [(5, 10, 10, 15)],
        [(3, 6, 11, 14), (7, 9, 13, 15)],
        [(2, 2, 10, 10), (6, 4, 14, 12), (4, 8, 12, 14)],
        [(1, 0, 7, 6), (8, 1, 14, 7), (4, 5, 11, 11)],
    ]
    for i, blobs in enumerate(sizes):
        c = Canvas(16, 16, {"steam": (S["b"], S["W"], S["W"])}, out=S["g"])
        for b in blobs:
            c.ellipse(b, "steam")
        c.shade()
        img = c.grid()
        if i == 3:
            # Thinning out: a checkerboard of holes eats the last puff.
            for y in range(16):
                for x in range(16):
                    if (x + y) % 2 == 0 and img[y][x] == S["W"]:
                        img[y][x] = S["b"]
                    elif (x + y) % 4 == 1 and img[y][x] in (S["b"], S["g"]):
                        img[y][x] = 0
        frames.append(img)
    return frames


def taxi():
    """A yellow New York cab with a checker stripe and an ETH roof sign, facing right."""
    frames = []
    for f in range(2):
        bob = f  # the body rides 1 px lower on the second frame
        c = Canvas(64, 32, {
            "cab": (S["O"], S["Y"], S["W"]),
            "glass": (S["g"], S["b"], S["W"]),
            "tyre": (S["K"], S["d"], S["g"]),
            "chrome": (S["g"], S["b"], S["W"]),
            "sign": (S["b"], S["W"], S["W"]),
        })
        # Cabin, then the body over it.
        c.poly([(13, 8 + bob), (42, 8 + bob), (50, 16 + bob), (8, 16 + bob)], "cab")
        c.rect((2, 15 + bob, 61, 25 + bob), "cab")
        # Windows: rear, back door, front door (the windscreen slopes).
        c.poly([(12, 10 + bob), (20, 10 + bob), (20, 15 + bob), (9, 15 + bob)], "glass")
        c.rect((23, 10 + bob, 31, 15 + bob), "glass")
        c.poly([(34, 10 + bob), (41, 10 + bob), (46, 15 + bob), (34, 15 + bob)], "glass")
        # Bumpers.
        c.rect((0, 22 + bob, 3, 25 + bob), "chrome")
        c.rect((60, 22 + bob, 63, 25 + bob), "chrome")
        # Roof sign.
        c.rect((24, 3 + bob, 36, 6 + bob), "sign")
        c.shade()
        img = c.grid()
        # The checker stripe along the doors.
        for x in range(4, 60):
            for y in (19 + bob, 20 + bob):
                if img[y][x] in (S["Y"], S["O"], S["W"]):
                    img[y][x] = S["K"] if ((x // 2) + y) % 2 == 0 else S["W"]
        # Door seams and handles.
        for x in (22, 33, 45):
            for y in range(16 + bob, 25 + bob):
                if img[y][x] in (S["Y"], S["O"], S["W"]):
                    img[y][x] = S["O"]
        for x in (25, 36):
            img[17 + bob][x] = S["K"]
            img[17 + bob][x + 1] = S["K"]
        # Lights: head lamp at the front, tail lamp at the back.
        for y in (16 + bob, 17 + bob):
            img[y][60] = S["W"]
            img[y][61] = S["Y"]
            img[y][2] = S["R"]
            img[y][3] = S["r"]
        # A wassie passenger's head in the back window, and the driver's.
        stamp_text(img, """
        .KK.
        KddK
        KdKKK
        """, S, 14, 11 + bob)
        stamp_text(img, """
        .KK.
        KddK
        KdKKK
        """, S, 36, 11 + bob)
        # The roof sign: a violet ETH diamond between two pink dots.
        stamp_text(img, """
        .V.
        VVv
        .V.
        """, S, 29, 3 + bob)
        img[4 + bob][26] = S["M"]
        img[4 + bob][34] = S["M"]
        # Wheels, with a spoke that turns between frames.
        for cx in (14, 50):
            wheel = Canvas(64, 32, {"tyre": (S["K"], S["d"], S["d"])})
            wheel.ellipse((cx - 5, 21, cx + 5, 31), "tyre", line=False)
            w = wheel.grid()
            for y in range(21, 32):
                for x in range(cx - 5, cx + 6):
                    if w[y][x]:
                        img[y][x] = S["K"] if abs(x - cx) + abs(y - 26) > 3 else S["g"]
            img[26][cx] = S["W"]
            spoke = [(-2, 0), (2, 0)] if f == 0 else [(0, -2), (0, 2)]
            for dx, dy in spoke:
                img[26 + dy][cx + dx] = S["b"]
                img[26 + dy // 2][cx + dx // 2] = S["b"]
        frames.append(outline(img))
    return frames


# --------------------------------------------------------------------------------------
# BORED KONG's plasma laser grid, in the shared palette. 16x16 frames, anchor (8,16); the
# curtain the logic uses is the middle 8 px (x 4-11 of a frame).

LASER_FRAMES = {
    "emitter": 0, "emitter_flare": 1, "emitter_dead": 2,
    "cap": 3, "cap_flare": 4, "cap_dead": 5,
    "beam": 6,  # 6-9
}


def laser_emitter(state):
    """The floor post: a hazard-striped housing on a base plate, a lens on top. state is
    'on', 'flare' or 'dead'. Rows 0-3 are clear so the beam shows through above it."""
    lens = {"on": ("M", "P", "W"), "flare": ("P", "W", "W"), "dead": ("v", "d", "g")}[state]
    img = blank(16, 16)
    c = Canvas(16, 16, {
        "steel": (S["d"], S["g"], S["b"]),
        "plate": (S["K"], S["d"], S["g"]),
        "lens": (S[lens[0]], S[lens[1]], S[lens[2]]),
    })
    c.rect((1, 13, 14, 14), "plate")
    c.rect((3, 7, 12, 12), "steel")
    c.ellipse((4, 3, 11, 8), "lens")
    c.shade()
    img = c.grid()
    # Yellow-and-navy hazard stripes across the housing.
    for y in (10, 11):
        for x in range(4, 12):
            img[y][x] = S["Y"] if (x + y) // 2 % 2 else S["K"]
    # Bolts on the plate, and the lens's hot centre.
    img[13][2] = img[13][13] = S["b"]
    if state != "dead":
        img[5][7] = img[5][8] = S["W"]
        img[4][7] = img[4][8] = S["W"]
    else:
        img[5][7] = S["g"]
    return outline(img)


def laser_cap(state):
    """The ceiling mount: the emitter turned upside down, a bracket instead of a plate."""
    img = [row[:] for row in laser_emitter(state)[::-1]]
    # The bracket's bolts read as screws into the ceiling: keep them, add a navy edge.
    for x in range(1, 15):
        if img[0][x] == 0 and img[1][x]:
            img[0][x] = S["K"]
    return img


def put_px(img, x, y, v):
    if 0 <= y < len(img) and 0 <= x < len(img[0]):
        img[y][x] = v


def laser_beam(frame):
    """One 16 px stretch of the curtain. Every frame starts and ends its crackle on the
    centre line, so any frames stack seamlessly in any order."""
    import random

    rnd = random.Random(207 + frame * 31)
    img = blank(16, 16)
    # The core's sideways wander, row by row: 0 at both ends.
    wander = [0] * 16
    pos = 0
    for y in range(2, 14):
        if rnd.random() < 0.35:
            pos = max(-1, min(1, pos + rnd.choice((-1, 1))))
        wander[y] = pos
    wander[13] = wander[14] = wander[15] = 0
    if wander[12] != 0:
        wander[12] = 0
    for y in range(16):
        cx = 8 + wander[y]
        # violet fringe, magenta, pink, white core (2 px), pink, magenta, violet fringe
        bands = [(-4, "v"), (-3, "M"), (-2, "P"), (-1, "W"), (0, "W"), (1, "P"), (2, "M"), (3, "v")]
        for dx, col in bands:
            img[y][cx + dx] = S[col]
        # The fringe flickers: some rows it is missing, some rows magenta flares out.
        if rnd.random() < 0.3:
            img[y][cx - 4] = 0 if rnd.random() < 0.5 else S["M"]
        if rnd.random() < 0.3:
            img[y][cx + 3] = 0 if rnd.random() < 0.5 else S["M"]
    # A few rows where the core flashes white across the whole beam.
    for _ in range(2):
        y = rnd.randrange(1, 15)
        cx = 8 + wander[y]
        for dx in range(-3, 3):
            img[y][cx + dx] = S["W"] if abs(dx + 0.5) < 2 else S["P"]
    # Cyan sparks jumping off it, on the frame's outer columns.
    for _ in range(4):
        y = rnd.randrange(0, 16)
        side = rnd.choice((-1, 1))
        x = 8 + (side * rnd.randrange(5, 8)) - (1 if side < 0 else 0)
        put_px(img, x, y, S["C"])
        if rnd.random() < 0.6:
            put_px(img, x + side, y + 1, S["C"])
        if rnd.random() < 0.4:
            put_px(img, x - side, y, S["W"])
    return img


def laser_grid():
    return [
        laser_emitter("on"), laser_emitter("flare"), laser_emitter("dead"),
        laser_cap("on"), laser_cap("flare"), laser_cap("dead"),
    ] + [laser_beam(f) for f in range(4)]


# --------------------------------------------------------------------------------------
# The gas pump, in the shared palette: 16x32, anchor (8,32).

FONT3 = {
    "G": ["KKK", "K..", "K.K", "K.K", "KKK"],
    "A": [".K.", "K.K", "KKK", "K.K", "K.K"],
    "S": ["KKK", "K..", "KKK", "..K", "KKK"],
}

ETH_SMALL = """
..V..
.VVv.
VVVvv
.VVv.
V.V.v
.VVv.
..V..
"""


def gas_pump(frame):
    """frame 0-1: idle (the price display blinks); 2-3: fill (the globe lit, plasma gas
    pulsing down the hose)."""
    fill = frame >= 2
    c = Canvas(16, 32, {
        "red": (S["r"], S["R"], S["P"]),
        "steel": (S["d"], S["g"], S["b"]),
        "globe": (S["P"] if fill else S["b"], S["W"], S["W"]),
        "hose": (S["K"], S["d"], S["d"]),
        "plate": (S["K"], S["d"], S["g"]),
    })
    # The hose loops down the right side, from the holster back into the body.
    c.limb([(14, 18), (15, 22), (15, 26), (13, 27)], 1, "hose")
    c.rect((1, 9, 12, 28), "red")  # the body
    c.rect((0, 29, 15, 30), "plate")  # the plinth
    c.ellipse((2, 0, 11, 8), "globe")
    c.rect((13, 12, 14, 17), "steel")  # the nozzle in its holster
    c.shade()
    img = c.grid()
    # Yellow trim along the body's top, a maroon kick plate at the bottom.
    for x in range(1, 13):
        img[9][x] = S["Y"]
        img[10][x] = S["O"] if img[10][x] != S["K"] else S["K"]
        img[27][x] = img[28][x] = S["r"]
    # The price display: a navy screen with cyan digits.
    for y in range(12, 16):
        for x in range(3, 11):
            img[y][x] = S["K"] if y in (12, 15) or x in (3, 10) else S["v"]
    digits = {0: "880", 1: None, 2: "127", 3: "207"}[frame]
    for i in range(3):
        x = 4 + i * 2
        if digits:
            img[13][x] = img[14][x] = S["C"]
            if (int(digits[i]) + frame) % 2:
                img[13][x + 1] = S["C"]
        else:
            img[14][x] = S["d"]
    # GAS in navy on a white band.
    for y in range(18, 25):
        for x in range(1, 13):
            img[y][x] = S["W"] if 18 < y < 24 else S["b"]
    for i, ch in enumerate("GAS"):
        for yy, row in enumerate(FONT3[ch]):
            for xx, v in enumerate(row):
                if v == "K":
                    img[19 + yy][2 + i * 4 + xx] = S["K"]
    # The ETH diamond in the globe.
    stamp(img, ascii_art(ETH_SMALL, S), 4, 1)
    if fill:
        # The globe glows: pink rim inside the outline.
        rim = [(y, x) for y in range(0, 8) for x in range(1, 13)
               if img[y][x] == S["W"] and (img[y - 1][x] == S["K"] or img[y][x - 1] in (0, S["K"]) or img[y][x + 1] in (0, S["K"]))]
        for y, x in rim:
            img[y][x] = S["P"]
    # The nozzle's spout, pointing down.
    img[18][13] = S["K"]
    img = outline(img)
    if fill:
        # Glowing plasma gas pulses down the hose.
        path = [(14, 19), (15, 21), (15, 23), (15, 25), (14, 27)]
        for i, (x, y) in enumerate(path):
            if (i + frame) % 2 == 0:
                img[y][x] = S["M"]
        # Sparkles off the lit globe.
        for x, y in ((0, 1), (13, 3)) if frame == 2 else ((13, 0), (0, 4)):
            img[y][x] = S["P"]
    return img


# --------------------------------------------------------------------------------------
# The two new breakable blocks, 16x16 in the shared palette, and their sheen sheets
# (tools/block-sheen.py's band of light, its routine loaded from that file, but only
# ever choosing colours sprite.png holds, since these sheets have no palette of their own).


def gpu_rig():
    """An old GPU mining rig: a slate chassis, two fans, a blue board with gold contacts,
    a red LED and an ETH sticker."""
    c = Canvas(16, 16, {
        "steel": (S["d"], S["g"], S["b"]),
        "fan": (S["g"], S["b"], S["W"]),
        "board": (S["d"], S["B"], S["C"]),
    })
    c.rect((1, 1, 14, 14), "steel")
    c.rect((2, 10, 13, 13), "board")
    c.ellipse((2, 2, 7, 8), "fan")
    c.ellipse((8, 2, 13, 8), "fan")
    c.shade()
    img = c.grid()
    for cx in (5, 11):
        # Fan blades: a pinwheel around a navy hub.
        img[5][cx - 1] = img[5][cx] = S["K"]
        img[4][cx - 1] = S["d"]
        img[6][cx] = S["d"]
        img[5][cx - 2] = S["d"]
        img[4][cx + 1] = S["d"]
        img[6][cx - 2] = S["g"]
        img[3][cx] = S["g"]
    # Gold edge contacts along the board's bottom and a trace.
    for x in range(3, 13, 2):
        img[13][x] = S["Y"]
    img[11][3] = img[11][4] = img[11][5] = S["C"]
    img[12][6] = S["C"]
    # The ETH sticker and the LED.
    stamp_text(img, """
    .V.
    VVv
    .v.
    """, S, 9, 10)
    img[11][13] = S["R"]
    # Screws in the corners.
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        img[y][x] = S["b"]
    return outline(img)


def plasma_crate():
    """A crate of pink plasma glass in a violet frame: a white-hot core you can see the
    plasma swirling round, riveted corners, a crack ready to give. Bolts bounce off the
    frame; the shield's own plasma shatters the glass."""
    c = Canvas(16, 16, {
        "frame": (S["v"], S["V"], S["P"]),
        "glass": (S["V"], S["M"], S["P"]),
    })
    c.rect((0, 0, 15, 15), "frame", line=False)
    c.rect((3, 3, 12, 12), "glass")
    c.shade()
    img = c.grid()
    # Outer navy edge.
    for i in range(16):
        img[0][i] = img[15][i] = img[i][0] = img[i][15] = S["K"]
    # The glowing core: a diamond, white in the middle.
    core = ascii_art("""
    ..P..
    .PWP.
    PWWWP
    .PWP.
    ..P..
    """, S)
    stamp(img, core, 5, 5)
    # A glint across the glass, and a crack.
    img[4][4] = img[4][5] = S["W"]
    img[5][4] = S["W"]
    img[11][9] = img[10][10] = img[10][11] = S["W"]
    # Corner rivets.
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        img[y][x] = S["W"]
    # Cross straps of the frame between the rivets.
    for x in range(5, 11):
        if img[1][x] != S["K"]:
            img[1][x] = S["P"]
        if img[14][x] != S["K"]:
            img[14][x] = S["v"]
    return img


def _load_block_sheen():
    sys.dont_write_bytecode = True  # leave no __pycache__ in tools/
    spec = importlib.util.spec_from_file_location("block_sheen", ROOT / "tools/block-sheen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sheen_strip(block, pal):
    """tools/block-sheen.py's sweep over a 16x16 block image, choosing each lighter shade
    among the palette file's colours only (the file can't grow)."""
    bs = _load_block_sheen()
    colours = [c for c in pal[1:]]
    outline_c = pal[1]

    def lighter(colour, amount, reach):
        target = bs.lift(colour, amount)
        brighter = [p for p in colours if bs.luma(p) > bs.luma(colour)]
        best = min(brighter, key=lambda p: bs.distance(p, target), default=None)
        if best is not None and bs.distance(best, target) <= reach * reach:
            return best
        return None

    size, frames = bs.SIZE, bs.FRAMES
    strip = Image.new("RGBA", (size * (frames + 1), size), (0, 0, 0, 0))
    strip.paste(block, (0, 0))
    span = 2 * (size - 1)
    for f in range(frames):
        centre = -bs.EDGE + (span + 2 * bs.EDGE) * (f + 0.5) / frames
        img = block.copy()
        px = img.load()
        for y in range(size):
            for x in range(size):
                r, g, b, a = px[x, y]
                if a == 0 or (r, g, b) == outline_c:
                    continue
                d = abs(x + y - centre)
                if d <= bs.CORE:
                    shade = lighter((r, g, b), bs.CORE_LIFT, 90)
                elif d <= bs.EDGE:
                    shade = lighter((r, g, b), bs.EDGE_LIFT, 60)
                else:
                    shade = None
                if shade is not None:
                    px[x, y] = (*shade, a)
        strip.paste(img, (size * (f + 1), 0))
    return strip


# --------------------------------------------------------------------------------------
# The city's wassies, in generated/palettes/eth-citizens.png. Same species as the hero
# (a round head that is most of the wassie, half-lidded eyes, a flat white bill), but
# never his teal and red.

C = CITIZEN_KEY
CR = {
    "white": (C["L"], C["W"], C["W"]),
    "lav": (C["G"], C["L"], C["W"]),
    "grey": (C["D"], C["G"], C["L"]),
    "char": (C["K"], C["D"], C["G"]),
    "yellow": (C["O"], C["Y"], C["W"]),
    "orange": (C["N"], C["O"], C["Y"]),
    "brown": (C["D"], C["N"], C["O"]),
    "red": (C["r"], C["R"], C["P"]),
    "maroon": (C["K"], C["r"], C["R"]),
    "blue": (C["b"], C["B"], C["L"]),
    "navy": (C["K"], C["b"], C["B"]),
    "pink": (C["M"], C["P"], C["W"]),
    "magenta": (C["r"], C["M"], C["P"]),
    "teal": (C["b"], C["T"], C["W"]),
    "gold": (C["O"], C["Y"], C["Y"]),
}


BILL = """
.KKKKKKKKK.
KWWWWWWWLWK
KWWWWWWWWWK
KLLLLLLLLLK
.KKKKKKKKK.
"""
BILL_OPEN = """
.KKKKKKKKK.
KWWWWWWWLWK
KLLLLLLLLLK
KrrrrrrKKK.
KrrrrrK....
KLLLLLK....
.KKKKK.....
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
KrrrrrrrrrKKK.
KrrrrrrrrK....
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


HOT_DOG = """
.KKKKKKKKKK.
KRRYRRYRRYRK
KWYYYYYYYYOK
.KOOOOOOOOK.
..KKKKKKKK..
"""


def face_stamp(img, text, x, y, lid):
    """Stamps a bill or an eye; 'd' is the eyelid, drawn in the body's dark shade and
    only over the head (never into the clear around it)."""
    for yy, row in enumerate(r.strip() for r in text.split("\n") if r.strip()):
        for xx, ch in enumerate(row):
            px, py = x + xx, y + yy
            if ch == "." or not (0 <= px < len(img[0]) and 0 <= py < len(img)):
                continue
            if ch == "d":
                if img[py][px] not in (0, C["K"]):
                    img[py][px] = lid
            else:
                img[py][px] = C[ch]


def face(img, ex, ey, lid, bx, by, talking):
    """A citizen's eye (its lid line at row ey) and bill (top-left at bx, by)."""
    face_stamp(img, EYE, ex, ey - 1, lid)
    if talking:
        face_stamp(img, BILL_OPEN, bx, by - 1, lid)
    else:
        face_stamp(img, BILL, bx, by, lid)


def feet(c, positions, y=28, back=None):
    """Two feet at x positions (left, right); the one at index back is the far foot."""
    for i, x in enumerate(positions):
        c.rect((x, y, x + 4, y + 2), "lav" if i == back else "white")


def wassie_npc(npc, pose, f):
    """32x32, facing right, feet on row 30 (row 31 their outline)."""
    talking = pose == "talk" and f == 0
    dy = 1 if (pose == "idle" and f == 1) else 0
    c = Canvas(32, 32, CR)
    if npc == "vendor":
        feet(c, (10, 16))
        c.ellipse((8, 17 + dy, 21, 28), "yellow")  # body
        c.rect((10, 19 + dy, 19, 28), "white")  # apron
        c.ellipse((6, 4 + dy, 22, 20 + dy), "yellow")  # head
        c.rect((9, 1 + dy, 19, 4 + dy), "white")  # paper hat
        # The hot dog, held out; waved up while he talks.
        hy = 18 if pose == "talk" else 21 + dy
        c.limb([(12, 22 + dy), (18, hy + 1)], 3, "yellow")  # arm
        c.shade()
        img = c.grid()
        for x in range(9, 20):
            img[3 + dy][x] = C["R"]  # hat band
        for y in range(19 + dy, 29):
            for x in (12, 15, 18):
                if img[y][x] in (C["W"], C["L"]):
                    img[y][x] = C["R"]  # apron stripes
        face(img, 12, 9 + dy, C["O"], 19, 12 + dy, talking)
        stamp(img, ascii_art(HOT_DOG, C), 17, hy - 2)
    elif npc == "doorman":
        feet(c, (10, 16))
        c.rect((8, 16 + dy, 20, 28), "maroon")  # long coat
        c.ellipse((6, 4 + dy, 22, 20 + dy), "pink")  # head
        c.rect((7, 0 + dy, 19, 4 + dy), "maroon")  # cap crown
        if pose == "talk":
            # Points the way: down, to the sewer.
            c.limb([(14, 20 + dy), (21, 21), (26, 25)], 3, C["r"])
            c.rect((25, 24, 28, 26), "white")  # glove
        else:
            c.limb([(14, 19 + dy), (14, 24)], 3, C["r"])
            c.rect((13, 24, 16, 26), "white")
        c.shade()
        img = c.grid()
        for x in range(7, 20):
            img[4 + dy][x] = C["Y"]  # gold band
        for x in range(15, 24):
            img[5 + dy][x] = C["K"]  # visor
        for y in (18 + dy, 21 + dy, 24 + dy):
            img[y][18] = C["Y"]  # buttons
        img[2 + dy][12] = img[2 + dy][13] = C["Y"]  # cap badge
        face(img, 12, 9 + dy, C["M"], 19, 12 + dy, talking)
    elif npc == "degen":
        # Sitting: his seat is 8 px above his feet (a bench tile behind him carries him).
        c.rect((12, 21, 21, 24), "char")  # thighs, forward
        c.rect((18, 24, 21, 27), "char")  # shins
        c.rect((18, 28, 23, 30), "white")  # foot
        c.ellipse((4, 1 + dy, 21, 20 + dy), "char")  # hood
        c.ellipse((6, 13 + dy, 19, 24), "char")  # hoodie
        c.ellipse((8, 4 + dy, 23, 19 + dy), "blue")  # head, in the hood
        # The phone, in both hands at his lap; held up while he talks.
        py = 17 if pose == "talk" else 19
        c.limb([(12, 17 + dy), (19, py + 1)], 3, "char")
        c.rect((20, py - 2, 22, py + 2), C["D"])
        c.shade()
        img = c.grid()
        glow = C["W"] if (f == 1 and pose == "idle") else C["T"]
        for y in range(py - 1, py + 2):
            img[y][21] = glow
        # The ETH logo on his hoodie.
        for x, y in ((11, 18), (10, 19), (12, 19), (11, 20)):
            img[y + dy][x] = C["M"]
        face(img, 13, 8 + dy, C["b"], 20, 11 + dy, talking)
        # Laser eyes: the pupil burns red.
        img[9 + dy][18] = img[9 + dy][19] = C["R"]
        img[10 + dy][18] = C["R"]
    elif npc == "miner":
        feet(c, (10, 16))
        c.rect((8, 17 + dy, 19, 28), "blue")  # overalls
        c.ellipse((6, 5 + dy, 21, 20 + dy), "lav")  # old grey head
        c.ellipse((16, 15 + dy, 24, 22 + dy), "white")  # beard under the bill
        c.ellipse((7, 1 + dy, 19, 9 + dy), "gold")  # hard hat dome
        c.rect((5, 7 + dy, 21, 8 + dy), "gold")  # brim
        c.rect((17, 3 + dy, 19, 5 + dy), "white")  # lamp
        c.limb([(12, 20 + dy), (23, 22)], 3, "lav")  # arm on the cane
        c.limb([(24, 22), (25, 30)], 1, "brown")  # cane
        c.shade()
        img = c.grid()
        if talking:
            for x, y in ((20, 3), (21, 2), (20, 5), (21, 6)):
                img[y + dy][x] = C["Y"]  # the lamp flashes as he talks
        img[24 + dy][10] = img[24 + dy][17] = C["Y"]  # overall buttons
        face(img, 11, 11 + dy, C["G"], 18, 13 + dy, talking)
        for x in range(12, 18):
            img[9 + dy][x] = C["W"]  # bushy white brow
    return outline(img)


def pedestrian(look, f):
    """The four passers-by, walk frames 0-3, facing right, feet on row 30."""
    stride = [(7, 17), (11, 13), (17, 7), (13, 11)][f]
    back = [0, 0, 1, 1][f]
    up = f % 2  # up a pixel while the feet pass each other
    dy = -up
    c = Canvas(32, 32, CR)
    if look == 0:  # businessman: grey suit, red tie, briefcase
        feet(c, stride, back=back)
        c.rect((9, 17 + dy, 19, 27), "char")  # suit
        c.ellipse((6, 4 + dy, 22, 20 + dy), "lav")  # head
        sw = [1, 0, -1, 0][f]
        c.limb([(12, 19 + dy), (10 + sw, 24 + dy)], 3, "char")  # arm
        c.rect((6 + sw, 24 + dy, 13 + sw, 28 + dy), "brown")  # briefcase
        c.shade()
        img = c.grid()
        img[17 + dy][17] = img[17 + dy][18] = C["W"]  # collar
        for y in range(18 + dy, 23 + dy):
            img[y][17] = C["B"]  # tie
        img[23 + dy][17] = C["b"]
        img[24 + dy][9 + sw] = img[24 + dy][10 + sw] = C["Y"]  # clasp
        face(img, 12, 9 + dy, C["G"], 19, 12 + dy, False)
    elif look == 1:  # jogger: pink tank, teal headband, pumping arms
        stride = [(5, 19), (11, 14), (19, 5), (14, 11)][f]
        dy = -2 * up
        feet(c, stride, back=back)
        c.ellipse((8, 16 + dy, 21, 27 + dy), "yellow")
        c.rect((10, 18 + dy, 19, 25 + dy), "magenta")  # tank top
        c.ellipse((6, 4 + dy, 22, 20 + dy), "yellow")
        swing = [(19, 17), (16, 21), (10, 23), (16, 21)][f]
        c.limb([(14, 20 + dy), (swing[0], swing[1] + dy)], 3, "yellow")
        c.shade()
        img = c.grid()
        for x in range(6, 23):
            for y in (6 + dy, 7 + dy):
                if img[y][x] not in (0, C["K"]):
                    img[y][x] = C["T"]  # headband
        # Its ends fly out behind.
        img[6 + dy][4] = img[7 + dy][3] = img[6 + dy][3] = C["T"]
        face(img, 12, 10 + dy, C["O"], 19, 13 + dy, False)
        img[22 + dy][14] = C["W"]  # the number tag on the tank
    elif look == 2:  # tourist: loud shirt, bucket hat, camera
        feet(c, stride, back=back)
        c.ellipse((8, 17 + dy, 21, 28 + dy), "orange")
        c.rect((9, 18 + dy, 20, 25 + dy), "teal")  # aloha shirt
        c.ellipse((6, 5 + dy, 22, 20 + dy), "orange")
        c.ellipse((6, 1 + dy, 19, 7 + dy), "blue")  # bucket hat
        c.rect((4, 6 + dy, 21, 7 + dy), "blue")
        c.limb([(13, 20 + dy), (19, 22 + dy)], 3, "orange")
        c.rect((18, 19 + dy, 23, 23 + dy), C["D"])  # camera
        c.shade()
        img = c.grid()
        for y, x in ((19, 11), (21, 14), (23, 10), (24, 16), (20, 16), (22, 12)):
            if img[y + dy][x] in (C["T"], C["b"], C["W"]):
                img[y + dy][x] = C["Y"]  # flowers
        img[20 + dy][21] = img[21 + dy][22] = C["L"]  # lens
        img[21 + dy][21] = C["W"]
        img[19 + dy][19] = C["R"]  # record light
        img[17 + dy][14] = img[18 + dy][15] = img[19 + dy][16] = C["K"]  # strap
        face(img, 12, 10 + dy, C["N"], 19, 13 + dy, False)
    elif look == 3:  # skater: backwards red cap, white tee, on a board
        push = f == 2
        dy = [0, -1, 0, -1][f]
        c.ellipse((8, 27, 11, 30), C["L"])  # wheels
        c.ellipse((20, 27, 23, 30), C["L"])
        c.rect((5, 26, 26, 27), "magenta")  # deck
        if push:
            c.rect((3, 28, 7, 30), "white")  # pushing on the street
            c.rect((15, 23, 19, 25), "white")
        else:
            c.rect((9, 23, 13, 25), "lav")
            c.rect((16, 23, 20, 25), "white")
        c.ellipse((8, 13 + dy, 21, 24 + dy), "blue")
        c.rect((10, 15 + dy, 19, 21 + dy), "white")  # tee
        c.ellipse((6, 2 + dy, 22, 18 + dy), "blue")
        c.ellipse((7, 0 + dy, 19, 5 + dy), "red")  # cap, worn backwards
        c.rect((2, 4 + dy, 8, 5 + dy), "red")  # its peak behind
        c.limb([(11, 16 + dy), (5, 13 + dy)], 3, "blue")  # arms out for balance
        c.limb([(17, 16 + dy), (23, 19 + dy)], 3, "blue")
        c.shade()
        img = c.grid()
        for x, y in ((14, 16), (13, 17), (15, 17), (14, 18)):
            img[y + dy][x] = C["M"]  # tee print
        img[26][6] = img[26][25] = C["Y"]  # grip tape ends
        face(img, 12, 7 + dy, C["b"], 19, 10 + dy, False)
    return outline(img)


def citizens():
    frames = []
    for npc in ("vendor", "doorman", "degen", "miner"):
        for pose in ("idle", "talk"):
            for f in range(2):
                frames.append(wassie_npc(npc, pose, f))
    for look in range(4):
        for f in range(4):
            frames.append(pedestrian(look, f))
    return frames


def portrait(npc, talking):
    """A dialogue portrait, 32x32, drawn facing right and flipped: the city's wassies
    speak from the box's right side, so they face the words."""
    c = Canvas(32, 32, CR)
    body = {"vendor": "yellow", "doorman": "pink", "degen": "blue", "miner": "lav"}[npc]
    # The degen's hoodie is a shade lighter than on his sprite: the dialogue box is dark.
    outfit = {"vendor": "white", "doorman": "maroon", "degen": "grey", "miner": "blue"}[npc]
    if npc == "degen":
        c.ellipse((0, 2, 24, 42), "grey")  # the hood behind the head
    c.rect((1, 28, 22, 33), outfit)  # shoulders
    c.ellipse((3, 6, 25, 36), body)
    if npc == "miner":
        c.ellipse((14, 22, 27, 34), "white")  # beard
    if npc == "vendor":
        c.rect((6, 1, 21, 6), "white")
    elif npc == "doorman":
        c.rect((4, 0, 21, 7), "maroon")
    elif npc == "degen":
        c.limb([(3, 28), (2, 13), (8, 3), (18, 2)], 3, "grey")
    elif npc == "miner":
        c.ellipse((5, -2, 22, 11), "gold")
        c.rect((2, 8, 25, 10), "gold")
        c.rect((17, 2, 20, 6), "white")
    c.shade()
    img = c.grid()
    lid = CR[body][0]
    ey = 12 if npc != "miner" else 14
    face_stamp(img, EYE_BIG, 9, ey - 1, lid)
    by = 18 if npc != "miner" else 19
    if talking:
        face_stamp(img, BILL_BIG_OPEN, 18, by - 1, lid)
    else:
        face_stamp(img, BILL_BIG, 18, by, lid)
    if npc == "vendor":
        for x in range(6, 22):
            img[5][x] = C["R"]
        for x in (6, 12, 18):
            for y in range(28, 32):
                if img[y][x] in (C["W"], C["L"]):
                    img[y][x] = C["R"]
    elif npc == "doorman":
        for x in range(4, 22):
            img[6][x] = C["Y"]
        for x in range(14, 27):
            img[7][x] = img[8][x] = C["K"]  # visor
        img[3][12] = img[3][13] = img[2][12] = img[2][13] = C["Y"]
        img[30][19] = C["Y"]
    elif npc == "degen":
        # Laser eyes: the pupil burns and a beam shoots off the side.
        for y in (ey + 1, ey + 2):
            for x in (17, 18, 19):
                img[y][x] = C["R"]
        for x in range(23, 32):
            img[ey + 1][x] = C["W"] if x % 3 else C["P"]
            img[ey][x] = img[ey + 2][x] = C["R"] if x % 2 else C["P"]
        for x, y in ((9, 29), (8, 30), (10, 30), (9, 31)):
            img[y][x] = C["M"]
    elif npc == "miner":
        for x in range(10, 21):
            img[ey - 2][x] = C["W"]  # bushy brow
        if talking:
            img[1][21] = img[3][22] = img[5][21] = C["Y"]
        img[30][6] = img[30][15] = C["Y"]
    return flip(outline(img))


def portraits():
    return [portrait(npc, t) for npc in ("vendor", "doorman", "degen", "miner") for t in (False, True)]


# --------------------------------------------------------------------------------------


def taxi_tidy(frames):
    """Keeps the cab yellow: the shade's orange only on its lowest body row."""
    out = []
    for f, img in enumerate(frames):
        img = copy(img)
        for y in range(17 + f, 23 + f):
            for x in range(4, 60):
                if img[y][x] == S["O"] and y < 23 + f:
                    img[y][x] = S["Y"]
        out.append(img)
    return out


def sheets():
    """Every sheet, as (file name, image, palette)."""
    sp = SPRITE_PAL
    rig, crate = to_image(gpu_rig(), sp), to_image(plasma_crate(), sp)
    return [
        ("laser-grid.png", sheet(render(laser_grid(), sp), 16, 16, 10), sp),
        ("gas-pump.png", sheet(render([gas_pump(f) for f in range(4)], sp), 16, 32, 4), sp),
        ("gpu-rig.png", rig, sp),
        ("plasma-crate.png", crate, sp),
        ("gpu-rig-sheen.png", sheen_strip(rig, sp), sp),
        ("plasma-crate-sheen.png", sheen_strip(crate, sp), sp),
        ("eth-citizens.png", sheet(render(citizens(), CITIZEN_PAL), 32, 32, 8), CITIZEN_PAL),
        ("eth-citizens-portrait.png", sheet(render(portraits(), CITIZEN_PAL), 32, 32, 8), CITIZEN_PAL),
        ("pigeon.png", sheet(render(pigeon(), sp), 16, 16, 4), sp),
        ("taxi.png", sheet(render(taxi_tidy(taxi()), sp), 64, 32, 2), sp),
        ("rat.png", sheet(render(rat(), sp), 16, 16, 2), sp),
        ("bat.png", sheet(render(bat(), sp), 16, 16, 3), sp),
        ("eth-flag.png", sheet(render(eth_flag(), sp), 16, 32, 2), sp),
        ("steam-puff.png", sheet(render(steam_puff(), sp), 16, 16, 4), sp),
    ]


def check_shield_greens():
    """The three shield sheets' colours must all be in SHIELD_GREEN_PAL (15-bit)."""
    allowed = {rgb15(c) for c in SHIELD_GREEN_PAL[1:]}
    for name in SHIELD_GREEN_SHEETS:
        im = Image.open(SPRITES / name).convert("RGBA")
        used = {rgb15(p[:3]) for p in im.get_flattened_data() if p[3] >= 128}
        assert used <= allowed, f"{name}: {sorted(used - allowed)} not in the shield palette"


def contact(path, scale=3):
    """A contact sheet of every sheet, on a daylight-blue backdrop, frames boxed."""
    items = sheets()
    pad = 6
    width = max(im.width for _, im, _ in items) + 2 * pad
    height = sum(im.height + pad for _, im, _ in items) + pad
    out = Image.new("RGBA", (width, height), (120, 190, 235, 255))
    y = pad
    for _, im, _ in items:
        out.alpha_composite(im, (pad, y))
        y += im.height + pad
    out = out.resize((width * scale, height * scale), Image.NEAREST)
    out.save(path)
    print(f"contact sheet: {path}")


def main():
    if "--contact" in sys.argv[1:]:
        contact(sys.argv[sys.argv.index("--contact") + 1])
        return
    check_shield_greens()
    save_palette(CITIZEN_PAL, "eth-citizens.png")
    save_palette(SHIELD_GREEN_PAL, "shield-green.png")
    for name, image, pal in sheets():
        save(image, name, pal)


if __name__ == "__main__":
    main()
