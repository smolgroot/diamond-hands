"""Gameplay sprites of Sol City, all on sol-life: the six depth doors, the two gear
pickups and their HUD icons, the cracked and chrome blocks, lever, lift, boat, iron
shutter, the bass ring and the slam's shockwave."""

import math

from sprite_kit import Cv, art, text

# --------------------------------------------------------------------------------------
# Doors, 16x32: frames per look are closed, closed (its light blinking), open.

LOOKS = ["deco", "club", "glass", "metal", "hatch", "pipe"]


def beam(c, x0, y0, spread, colour):
    """A thin cone of light falling inside an open doorway, from (x0, y0) down."""
    for y in range(y0, 31):
        k = (y - y0) / max(1, 30 - y0)
        x = x0 + spread * k
        c.put(round(x), y, colour)
        if y % 2:
            c.put(round(x) + 1, y, colour)


def door_deco(blink, is_open):
    c = Cv(16, 32)
    # The stepped crown with its rising sun.
    c.rect(5, 0, 10, 2, "P")
    c.rect(3, 2, 12, 4, "P")
    c.rect(1, 4, 14, 31, "S")
    c.hline(6, 9, 1, "W")
    c.hline(4, 11, 3, "W")
    c.rect(0, 9, 15, 10, "P")
    c.rect(3, 5, 12, 8, "M")
    # Sun rays fanning from the middle of the lintel.
    rays = [(3, 6), (4, 5), (5, 6), (7, 5), (8, 5), (10, 6), (11, 5), (12, 6)]
    for x, y in rays:
        c.put(x, y, "Y" if not blink else "W")
    c.rect(6, 7, 9, 8, "O")
    c.rect(7, 6, 8, 7, "Y")
    c.pts("W", (7, 7))
    c.hline(1, 14, 9, "W")
    if not is_open:
        # Two mint leaves, fluted, with gold handles.
        c.rect(3, 11, 12, 30, "G")
        for x in (4, 10):
            c.vline(x, 12, 29, "W")
            c.vline(x + 1, 12, 29, "T")
        c.vline(7, 11, 30, "K")
        c.vline(8, 11, 30, "K")
        c.pts("Y", (6, 20), (6, 21), (6, 22), (9, 20), (9, 21), (9, 22))
        c.pts("W", (6, 19), (9, 19))
        c.hline(3, 12, 11, "T")
        if blink:
            c.pts("W", (5, 13), (6, 12), (11, 25), (12, 24))
        c.vline(2, 11, 30, "M")
        c.vline(13, 11, 30, "M")
    else:
        c.rect(3, 11, 12, 30, "K")
        c.rect(4, 22, 11, 30, "M")
        c.rect(6, 13, 9, 14, "Y")
        c.pts("W", (7, 13), (8, 13))
        c.pts("O", (5, 15), (10, 15), (7, 15), (8, 15))
        # The red carpet running in.
        c.poly([(7, 23), (8, 23), (11, 30), (4, 30)], "R")
        c.vline(7, 24, 30, "O")
        # The leaves, folded back.
        for x in (2, 13):
            c.vline(x, 11, 30, "G")
        c.vline(3, 12, 29, "T")
        c.vline(12, 12, 29, "T")
    c.hline(1, 14, 31, "M")
    c.outline("K")
    if is_open:
        c.hline(2, 13, 10, "K")
    return c


def door_club(blink, is_open):
    c = Cv(16, 32)
    # A black arch edged in neon.
    c.ellipse(8, 8, 8, 8, "K")
    c.rect(0, 8, 15, 31, "K")
    neon, glow = ("P", "C") if not blink else ("C", "P")
    c.ring(8, 8, 7, 1.1, neon, keep=lambda x, y: y < 8)
    c.vline(1, 8, 30, neon)
    c.vline(14, 8, 30, neon)
    for y in range(10, 30, 5):
        c.put(1, y, "W")
        c.put(14, y + 2, "W")
    # The note over the door.
    c.art("""
    ..YYY
    ..Y.Y
    ..Y..
    YYY..
    YY...
    """, 5, 2)
    c.rect(3, 10, 12, 30, "D")
    if not is_open:
        c.rect(3, 10, 12, 10, "L")
        c.vline(3, 10, 30, "L")
        c.disc(8, 17, 3.6, "K")
        c.disc(8, 17, 2.6, glow)
        c.disc(8, 17, 1.2, "W")
        c.rect(4, 23, 11, 24, "Y")
        c.hline(4, 11, 25, "O")
        for x in (5, 8, 11):
            c.put(x, 28, neon)
        c.vline(12, 11, 30, "K")
    else:
        c.rect(3, 10, 12, 30, "K")
        beam(c, 6, 11, -3, "P")
        beam(c, 9, 11, 2, "C")
        c.rect(5, 27, 10, 30, "M")
        for x, y, v in ((5, 14, "W"), (10, 18, "Y"), (7, 21, "C"), (9, 24, "P"), (4, 25, "Y"), (11, 13, "G")):
            c.put(x, y, v)
        c.rect(7, 11, 8, 12, "L")
        c.put(7, 11, "W")
        c.vline(2, 10, 30, "D")
    c.hline(0, 15, 31, "K")
    return c


def door_glass(blink, is_open):
    c = Cv(16, 32)
    c.rect(0, 0, 15, 31, "L")
    # The header with the Wormhole's ring.
    c.rect(1, 1, 14, 8, "M")
    c.hline(1, 14, 1, "P")
    c.ring(8, 5, 3.4, 1.4, "P" if not blink else "W")
    c.ring(8, 5, 2.0, 0.9, "C")
    c.pts("W", (2, 3), (13, 6))
    c.hline(1, 14, 9, "W")
    c.hline(1, 14, 10, "D")
    if not is_open:
        c.rect(2, 11, 13, 30, "C")
        c.vline(7, 11, 30, "D")
        c.vline(8, 11, 30, "L")
        for x0, y0 in ((3, 17), (9, 24)) if not blink else ((3, 24), (9, 17)):
            for i in range(5):
                c.put(x0 + i, y0 - i, "W")
            for i in range(3):
                c.put(x0 + i + 1, y0 - i + 2, "W")
        c.hline(2, 13, 29, "B")
        c.hline(2, 13, 30, "B")
        c.pts("W", (6, 20), (9, 20))
        c.pts("B", (6, 21), (9, 21), (6, 22), (9, 22))
    else:
        c.rect(2, 11, 13, 30, "K")
        c.ellipse(8, 19.5, 4.5, 7.5, "M")
        c.ring(8, 19.5, 4.2, 1.0, "D")
        c.ellipse(8, 19.5, 2.2, 4.2, "P")
        c.ellipse(8, 19.5, 1.0, 1.8, "W")
        c.rect(4, 29, 11, 30, "D")
        for x in (2, 13):
            c.vline(x, 11, 30, "C")
        c.vline(3, 11, 30, "B")
        c.vline(12, 11, 30, "B")
    c.vline(1, 11, 30, "W")
    c.vline(14, 11, 30, "D")
    c.frame(0, 0, 15, 31, "K")
    return c


def door_metal(blink, is_open):
    c = Cv(16, 32)
    c.rect(0, 3, 15, 31, "D")
    c.rect(1, 4, 14, 30, "L")
    # The lamp over the door.
    lamp = "R" if not blink else "Y"
    c.rect(6, 0, 9, 2, lamp)
    c.put(7, 0, "W")
    c.pts("K", (5, 1), (5, 2), (10, 1), (10, 2))
    if blink:
        c.pts("Y", (3, 1), (12, 1))
    c.rect(2, 5, 13, 30, "K")
    if not is_open:
        c.rect(3, 6, 12, 30, "D")
        c.vline(3, 6, 30, "L")
        c.hline(3, 12, 6, "L")
        # Barred window.
        c.rect(5, 9, 10, 14, "K")
        c.rect(6, 10, 9, 13, "B")
        c.pts("C", (6, 10), (7, 10), (6, 11))
        c.vline(7, 10, 13, "L")
        c.vline(9, 10, 13, "L")
        for x, y in ((4, 7), (11, 7), (4, 17), (11, 17), (4, 24), (11, 24)):
            c.put(x, y, "W")
        c.rect(9, 19, 11, 20, "Y")
        c.put(9, 19, "W")
        text(c, 4, 18, "I", "L")
        # Hazard stripes along the bottom.
        for x in range(3, 13):
            for y in range(26, 31):
                c.put(x, y, "Y" if ((x + y) // 2) % 2 else "K")
        c.hline(3, 12, 25, "K")
    else:
        c.rect(3, 6, 12, 30, "K")
        c.poly([(8, 8), (12, 6), (12, 30), (8, 27)], "D")
        c.vline(12, 7, 29, "L")
        c.pts("L", (9, 18), (9, 19))
        c.rect(3, 28, 7, 30, "D")
        c.pts("Y", (4, 12), (5, 12))
        c.pts("O", (4, 13), (5, 13))
        for x in range(3, 8):
            c.put(x, 30, "Y" if x % 2 else "K")
    c.frame(0, 3, 15, 31, "K")
    return c


def door_hatch(blink, is_open):
    c = Cv(16, 32)
    # The steel bulkhead with a stadium-shaped opening.
    c.rect(0, 2, 15, 31, "D")
    c.rect(1, 1, 14, 2, "D")
    c.vline(1, 3, 30, "L")
    c.hline(2, 13, 2, "L")
    for x, y in ((2, 4), (13, 4), (2, 28), (13, 28), (2, 16), (13, 16)):
        c.put(x, y, "W")
        c.put(x, y + 1, "K")

    def capsule(inset, colour):
        r = 6.5 - inset
        c.ellipse(8, 11, r, r, colour)
        c.rect(8 - r + 0.5, 11, 7 + r - 0.5, 22, colour)
        c.ellipse(8, 22, r, r + 0.5 - inset * 0.3, colour)

    capsule(0, "K")
    if not is_open:
        capsule(1, "O")
        capsule(2, "Y")
        capsule(2.9, "L")
        c.hline(6, 9, 9, "W")
        c.vline(5, 12, 22, "W")
        c.vline(11, 12, 23, "D")
        # The wheel.
        c.ring(8, 17, 4.3, 1.3, "K")
        c.ring(8, 17, 3.6, 1.0, "R")
        spokes = [(0, -1), (0, 1), (-1, 0), (1, 0)] if not blink else [(-1, -1), (1, 1), (-1, 1), (1, -1)]
        for dx, dy in spokes:
            for k in (1, 2):
                c.put(8 + dx * k - (1 if dx < 0 else 0), 17 + dy * k - (1 if dy < 0 else 0), "R")
        c.rect(7, 16, 8, 17, "W")
        c.pts("W", (6, 14))
    else:
        capsule(1, "B")
        capsule(2.4, "K")
        c.ellipse(8, 25, 3, 2.5, "B")
        c.pts("C", (6, 26), (8, 25), (9, 27), (7, 23))
        # A ladder going in.
        for y in range(10, 22, 3):
            c.hline(6, 10, y, "D")
        # The hatch swung open to the right.
        c.ellipse(13.8, 17, 2.2, 10.5, "K")
        c.ellipse(13.8, 17, 1.4, 9.5, "L")
        c.vline(14, 11, 24, "Y")
    c.hline(0, 15, 31, "K")
    c.outline("K")
    return c


def door_pipe(blink, is_open):
    c = Cv(16, 32)
    # A fat teal standpipe with flanges.
    c.rect(2, 3, 13, 28, "T")
    c.vline(3, 3, 28, "G")
    c.vline(4, 3, 28, "G")
    c.vline(5, 3, 28, "W")
    c.vline(11, 3, 28, "g")
    c.vline(12, 3, 28, "g")
    for y0 in (0, 28):
        c.rect(0, y0, 15, y0 + 3, "T")
        c.hline(0, 15, y0, "G")
        c.hline(0, 15, y0 + 3, "g")
        c.vline(2, y0 + 1, y0 + 2, "W")
        for x in (4, 8, 12):
            c.put(x, y0 + 1, "L")
            c.put(x, y0 + 2, "K")
    c.hline(1, 14, 4, "K")
    c.hline(1, 14, 27, "K")
    # The round mouth.
    c.disc(8, 16, 7.4, "K")
    c.disc(8, 16, 6.4, "L")
    c.ring(8, 16, 6.4, 1.0, "D", keep=lambda x, y: x + y > 24)
    c.disc(8, 16, 5.0, "K")
    if not is_open:
        c.disc(8, 16, 4.4, "g")
        for x in (5, 8, 10):
            c.vline(x, 12, 20, "L")
            c.put(x, 12, "W")
            c.put(x, 20, "D")
        c.hline(4, 11, 15, "D")
        if blink:
            c.pts("C", (8, 23), (8, 24))
            c.put(8, 23, "W")
    else:
        c.disc(8, 16.5, 3.2, "B")
        c.disc(8, 17.5, 1.9, "K")
        c.pts("C", (6, 17), (10, 15))
        # The grate flipped up above the mouth, and water trickling out.
        c.rect(4, 6, 11, 9, "K")
        c.hline(5, 10, 7, "L")
        c.hline(5, 10, 8, "D")
        c.pts("K", (6, 7), (9, 7), (6, 8), (9, 8))
        c.vline(7, 21, 26, "C")
        c.vline(8, 22, 26, "C")
        c.pts("W", (7, 21), (8, 24))
    c.outline("K")
    return c


def door():
    makers = {"deco": door_deco, "club": door_club, "glass": door_glass, "metal": door_metal,
              "hatch": door_hatch, "pipe": door_pipe}
    frames = []
    for look in LOOKS:
        make = makers[look]
        frames += [make(False, False), make(True, False), make(False, True)]
    return frames


# --------------------------------------------------------------------------------------
# The gear.

def sparkle(c, x, y, size, core="W", tip="Y"):
    c.put(x, y, core)
    for k in range(1, size + 1):
        v = core if k < size else tip
        c.pts(v, (x - k, y), (x + k, y), (x, y - k), (x, y + k))


def cannonball(step):
    c = Cv(16, 16)
    c.disc(8, 9.5, 6.3, "D")
    c.disc(8.6, 10.2, 5.2, "K")
    c.disc(6.4, 7.6, 2.6, "D")
    c.disc(5.9, 7.0, 1.4, "L")
    c.put(5, 6, "W")
    # The gold belt with the down arrow.
    c.hline(2, 13, 9, "O")
    c.hline(2, 13, 8, "Y")
    c.art("""
    OYYYYO
    OYYYYO
    YYYYYY
    OYYYYO
    .OYYO.
    ..OO..
    """, 5, 8)
    c.vline(7, 8, 12, "W")
    c.outline("K")
    # The fuse and its spark.
    c.pts("L", (10, 3), (11, 2))
    c.pts("K", (9, 2), (10, 1), (12, 3), (11, 4))
    spark = [(12, 1, "Y"), (13, 2, "W"), (12, 0, "O"), (13, 1, "Y")][step]
    c.put(spark[0], spark[1], spark[2])
    if step % 2:
        c.pts("O", (14, 0), (14, 3))
        c.put(12, 1, "W")
    else:
        c.pts("Y", (11, 0), (14, 2))
    if step == 1:
        sparkle(c, 3, 4, 2)
    elif step == 2:
        sparkle(c, 13, 12, 2)
    elif step == 3:
        sparkle(c, 2, 13, 1)
    return c


def bass_pickup(step):
    """The Bass Cannon: a magenta barrel flaring into a speaker horn, thumping."""
    c = Cv(16, 16)
    kick = 1 if step == 1 else 0
    x = 1 - kick
    # The barrel and its vents.
    c.rect(x, 5, x + 6, 11, "M")
    c.hline(x, x + 6, 5, "P")
    c.hline(x, x + 6, 6, "W" if step == 2 else "P")
    c.hline(x, x + 6, 11, "D")
    for vx in (x + 1, x + 3, x + 5):
        c.vline(vx, 7, 9, "K")
        c.put(vx, 8, "C" if step in (1, 2) else "B")
    # The grip.
    c.poly([(x + 2, 12), (x + 4, 12), (x + 3, 15), (x + 1, 15)], "D")
    c.put(x + 2, 13, "L")
    # The horn, flaring, with its cone.
    c.poly([(x + 7, 5), (x + 10, 2), (x + 10, 14), (x + 7, 11)], "Y")
    c.vline(x + 7, 5, 11, "O")
    c.put(x + 9, 4, "W")
    c.ellipse(x + 11, 8.5, 2.6, 6.6, "L")
    c.ellipse(x + 11.2, 8.5, 1.8, 5.2, "K")
    c.ellipse(x + 11.3, 8.5, 1.3, 3.6, "P")
    c.ellipse(x + 11.4, 8.5, 0.9, 1.6, "W")
    c.outline("K")
    waves = {1: [(14, 7), (15, 8), (14, 9)],
             2: [(15, 4), (15, 5), (15, 11), (15, 12), (14, 3), (14, 13)],
             3: [(15, 1), (15, 15), (14, 0)]}
    for wx, wy in waves.get(step, []):
        c.put(wx, wy, "C" if step != 2 else "W")
    if step == 3:
        sparkle(c, 3, 2, 2)
    return c


def gear():
    return [cannonball(i) for i in range(4)] + [bass_pickup(i) for i in range(4)]


def gear_hud():
    ball = art("""
    .....WY.
    ..KKKKO.
    .KDLDDK.
    KDWDDDDK
    KYYYYYYK
    KDYYYYDK
    .KDYYDK.
    ..KKKK..
    """, 8, 8)
    spk = art("""
    ....KKK.
    ...KYLKK
    KKKYKPPK
    KPPYKWPK
    KMMYKPPK
    KKKYKPPK
    .KDKOLKK
    .KK.KKK.
    """, 8, 8)
    empty = art("""
    ..K..K..
    .KDDDDK.
    KD....DK
    .D....D.
    .D....D.
    KD....DK
    .KDDDDK.
    ..K..K..
    """, 8, 8)
    return [ball, spk, empty]


# --------------------------------------------------------------------------------------
# The two new blocks and their sheens.

LIGHTER = {"D": ("W", "L"), "L": ("W", "W"), "M": ("P", "R"), "P": ("W", "S"), "R": ("O", "P"),
           "O": ("Y", "Y"), "Y": ("W", "S"), "S": ("W", "W"), "C": ("W", "W"), "B": ("W", "C"),
           "g": ("G", "T"), "T": ("W", "G"), "G": ("W", "W")}


def sheen_strip(block):
    """tools/block-sheen.py's diagonal band of light over a block, in shared colours."""
    frames = [block]
    core, edge, steps = 1.5, 3.5, 8
    span = 30
    for f in range(steps):
        centre = -edge + (span + 2 * edge) * (f + 0.5) / steps
        c = block.copy()
        for y in range(16):
            for x in range(16):
                v = c.g[y][x]
                if v in (".", "K"):
                    continue
                d = abs(x + y - centre)
                if d <= core:
                    c.g[y][x] = LIGHTER.get(v, (v, v))[0]
                elif d <= edge:
                    c.g[y][x] = LIGHTER.get(v, (v, v))[1]
        frames.append(c)
    return frames


def cracked_block():
    """A pink deco tile split down the middle, a gold down arrow stamped on it."""
    return art("""
    .KKKKKKKKKKKKKK.
    KWWWWWWWKKWWWWPK
    KWPPPPPPPKPPPPMK
    KWPSSPPPKKPPPPMK
    KWPSPPPKKPPPPPMK
    KKKPPPPPKKPPPKKK
    KYYKKPPPPKPPKYYK
    KYYYYKKPPPKKYYYK
    KOOYYYYKKKYYYYOK
    KKKOOYYYYYYOOKKK
    KWPKKOOYYOOKKPMK
    KWPPPKKOOKKPPPMK
    KWPPPPPKKPPPPPMK
    KWPPPPKKPPKPPPMK
    KPMMMKKMMMMKMMMK
    .KKKKKKKKKKKKKK.
    """, 16, 16)


def chrome_block():
    """Mirror steel with bolts and a speaker disc carrying a music note."""
    c = Cv(16, 16)
    c.rect(0, 0, 15, 15, "K")
    for y in range(1, 15):
        for x in range(1, 15):
            d = x + y
            v = "L"
            if d in (6, 7) or d == 22:
                v = "W"
            elif d in (9, 10, 19, 20) or d >= 25:
                v = "D"
            elif d == 24:
                v = "C"
            c.put(x, y, v)
    c.hline(1, 14, 1, "W")
    c.vline(1, 1, 14, "W")
    c.hline(2, 14, 14, "D")
    c.vline(14, 2, 14, "D")
    for x, y in ((0, 0), (15, 0), (0, 15), (15, 15)):
        c.put(x, y, ".")
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "D")
        c.put(x, y, "W")
        c.put(x + 1, y + 1, "K")
    c.disc(8, 8, 5.4, "C")
    c.disc(8.4, 8.4, 4.9, "B")
    c.disc(8, 8, 4.4, "K")
    c.art("""
    ...W..
    ...WW.
    ...WWW
    ...W.W
    .WWW..
    WWWW..
    .WW...
    """, 5, 4)
    return c


def cracked_sheen():
    return sheen_strip(cracked_block())


def chrome_sheen():
    return sheen_strip(chrome_block())


# --------------------------------------------------------------------------------------
# Rigs: lever, lift, boat, iron shutter.

def lever_frame(state):
    c = Cv(16, 16)
    core = {"off": "R", "on": "G", "mid": "Y"}[state]
    knob = {"off": (4.0, 4.0), "on": (12.0, 4.0), "mid": (8.0, 4.0)}[state]
    tx = {"off": 4.5, "on": 10.5, "mid": 7.5}[state]
    for dx in (-1, 2):
        c.line(7.5 + dx, 10, tx + dx, 5, "K")
    c.line(7.5, 10, tx, 5, "W")
    c.line(8.5, 10, tx + 1, 5, "L")
    kx, ky = knob
    c.disc(kx, ky, 4.1, "K")
    c.disc(kx, ky, 3.2, "W")
    c.disc(kx, ky, 2.1, core)
    c.put(int(kx - 0.5), int(ky - 0.5), "Y" if core != "Y" else "W")
    # The deco housing: pink cap, mint body, signal lamps.
    c.art("""
    ..KKKKKKKKKKKK..
    .KPPPPPPPPPPPPK.
    KGWGGKKKKKKGGTTK
    KGWGGKxxxxKGGTTK
    KTTTTKKKKKKTTggK
    KKKKKKKKKKKKKKKK
    """.replace("x", core), 0, 10)
    c.put(6, 13, "W")
    if state != "mid":
        c.pts(core, (2, 13), (13, 13))
    return c


def lever():
    return [lever_frame("off"), lever_frame("on"), lever_frame("mid")]


def lift_frame(phase):
    """A deco hover platform: deck surface at row 8, thruster pods under it."""
    c = Cv(32, 16)
    c.hline(1, 30, 8, "W")
    c.hline(0, 31, 9, "C")
    c.hline(0, 31, 10, "B")
    for x in range(1, 31):
        c.put(x, 11, "P" if ((x + 1) // 3) % 2 == 0 else "W")
    c.pts("K", (0, 8), (31, 8), (0, 11), (31, 11))
    c.hline(1, 30, 12, "K")
    for x in (0, 31):
        c.vline(x, 9, 10, "K")
    for x in (1, 29):
        c.vline(x, 9, 10, "Y")
    c.pts("W", (5, 9), (6, 9), (13, 9))
    for x0 in (4, 22):
        c.art("""
        KDLLDK
        .KDDK.
        """, x0, 12)
        flame = [["..", ".."], ["YY", "CC"], ["WW", "BB"]][phase]
        if phase == 0:
            c.pts("C", (x0 + 2, 14), (x0 + 3, 14))
        else:
            c.hline(x0 + 2, x0 + 3, 14, flame[0][0])
            c.hline(x0 + 2, x0 + 3, 15, flame[1][0])
            c.pts("C", (x0 + 1, 14 + (phase % 2)), (x0 + 4, 15 - (phase % 2)))
    # A lamp under the middle.
    c.art("""
    KYYYYK
    .KOOK.
    """, 13, 12)
    if phase == 2:
        c.pts("W", (15, 12), (16, 12))
    return c


def lift():
    return [lift_frame(0), lift_frame(1), lift_frame(2)]


def boat_frame(phase):
    """A double-ended water taxi: pink hull, white deck with its surface at row 8, so it
    never sails backwards."""
    c = Cv(32, 16)
    # Chrome rail posts at both ends.
    for x in (1, 30):
        c.vline(x, 5, 7, "L")
        c.put(x, 4, "Y")
        c.pts("K", (x - 1, 4), (x - 1, 5), (x - 1, 6), (x - 1, 7), (x + 1, 4), (x + 1, 5), (x + 1, 6), (x + 1, 7), (x, 3))
    c.hline(0, 31, 8, "W")
    c.hline(1, 30, 9, "S")
    c.pts("K", (0, 9), (31, 9))
    for y, inset in ((10, 0), (11, 1), (12, 2), (13, 4)):
        c.hline(inset + 1, 30 - inset, y, "P")
        c.pts("K", (inset, y), (31 - inset, y))
    c.hline(2, 29, 11, "W")
    c.hline(3, 28, 12, "C")
    c.hline(5, 26, 13, "M")
    c.hline(5, 26, 14, "K")
    c.pts("W", (2, 10), (3, 10), (9, 10))
    # The lifebuoy on the side.
    c.art("""
    .KKKK.
    KRWWRK
    KWKKWK
    KRWWRK
    .KKKK.
    """, 13, 9)
    for x in (7, 23):
        c.rect(x, 10, x + 1, 10, "Y")
    # Water line and wake.
    if phase == 0:
        for x in (1, 2, 3, 8, 9, 10, 19, 20, 21, 27, 28, 29):
            c.put(x, 15, "C")
        c.pts("W", (2, 15), (28, 15), (4, 14), (27, 14))
    else:
        off = 0 if phase == 1 else 2
        for x in range(0, 32):
            if (x + off) % 4 < 2:
                c.put(x, 15, "W")
            else:
                c.put(x, 15, "C")
        spray = [(0, 12), (1, 13), (31, 11), (30, 13), (2, 14), (29, 14), (3, 14)] if phase == 1 else \
                [(1, 11), (0, 14), (30, 12), (31, 14), (28, 14), (1, 14), (4, 14)]
        for i, (x, y) in enumerate(spray):
            c.put(x, y, "W" if i % 2 == 0 else "C")
    return c


def boat():
    return [boat_frame(0), boat_frame(1), boat_frame(2)]


def gate_frame(state):
    """An iron shutter that rolls up into a pink box; a lamp says shut or open."""
    c = Cv(16, 32)
    drop = {"shut": 31, "opening": 19, "open": 10}[state]
    for y in range(7, drop + 1):
        v = ["W", "L", "L", "D"][(y - 7) % 4]
        c.hline(2, 13, y, v)
        if (y - 7) % 4 == 3:
            c.hline(2, 13, y, "D")
    for y in range(8, drop - 2, 4):
        c.pts("K", (4, y + 1), (11, y + 1))
    # Guide rails.
    for x in (0, 15):
        c.vline(x, 6, 31, "K")
    for x in (1, 14):
        c.vline(x, 6, 31, "D")
        for y in range(9, 31, 6):
            c.put(x, y, "L")
    # The bottom bar, striped.
    for x in range(1, 15):
        for y in (drop - 2, drop - 1):
            c.put(x, y, "Y" if ((x + y) // 2) % 2 == 0 else "K")
    c.hline(1, 14, drop, "K")
    c.hline(1, 14, drop - 3, "K")
    # The housing.
    c.rect(0, 0, 15, 6, "P")
    c.hline(1, 14, 1, "W")
    c.hline(1, 14, 5, "M")
    c.frame(0, 0, 15, 6, "K")
    lamp = {"shut": "R", "opening": "Y", "open": "G"}[state]
    c.rect(6, 2, 9, 4, lamp)
    c.put(6, 2, "W")
    c.frame(5, 1, 10, 5, "K")
    c.pts("Y", (2, 3), (13, 3))
    return c


def gate():
    return [gate_frame("shut"), gate_frame("opening"), gate_frame("open")]


# --------------------------------------------------------------------------------------
# Effects.

def bass_ring():
    frames = []
    for f, (r, w, colours) in enumerate([
        (3.0, 3.0, ("W", "W")), (4.6, 2.4, ("W", "C")), (6.0, 2.0, ("C", "P")),
        (7.0, 1.6, ("P", "C")), (7.6, 1.2, ("P", "M")), (8.0, 1.0, ("M", "D"))]):
        c = Cv(16, 16)
        for y in range(16):
            for x in range(16):
                d = math.hypot(x + 0.5 - 8, y + 0.5 - 8)
                if r - w < d <= r:
                    a = math.atan2(y + 0.5 - 8, x + 0.5 - 8)
                    if f >= 4 and int((a + math.pi) / (math.pi / 8)) % 2 == f % 2:
                        continue
                    c.put(x, y, colours[0] if d > r - w / 2 else colours[1])
        if f == 0:
            c.disc(8, 8, 1.6, "Y")
            for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
                c.put(x, y, "C")
        if f == 2:
            c.ring(8, 8, 2.6, 0.9, "W")
        if f == 3:
            c.ring(8, 8, 4.2, 0.9, "C", keep=lambda x, y: (x + y) % 2 == 0)
        frames.append(c)
    return frames


def shock():
    """Two bursts of dust racing out along the floor from where the slam landed."""
    frames = []
    for f, (dist, r) in enumerate([(2, 3.0), (6, 3.4), (9, 3.0), (11.5, 2.3), (13.5, 1.4)]):
        c = Cv(32, 8)
        for side in (-1, 1):
            cx = 16 + side * dist
            c.ellipse(cx, 7.2 - r * 0.5, r, r * 0.9, "L")
            c.ellipse(cx - side * r * 0.9, 8 - r * 0.35, r * 0.6, r * 0.55, "L")
            c.ellipse(cx - 0.4, 6.8 - r * 0.6, r * 0.65, r * 0.55, "W")
            if f < 3:
                lead = cx + side * (r + 1)
                c.pts("Y", (int(lead), 6 - f), (int(lead + side), 5 - f))
                c.pts("W", (int(lead), 7), (int(lead + side * 1.5), 7))
        if f == 0:
            c.hline(12, 19, 7, "Y")
            c.pts("W", (15, 3), (16, 3), (15, 4), (16, 4), (14, 5), (17, 5), (15, 6), (16, 6))
            c.pts("Y", (13, 2), (18, 2), (12, 4), (19, 4))
        if f == 1:
            c.pts("Y", (14, 4), (17, 4), (15, 6), (16, 6))
        if f < 3:
            c.outline("D")
        else:
            for x in range(32):
                for y in range(8):
                    if c.g[y][x] != "." and (x + y + f) % (6 - f) == 0:
                        c.g[y][x] = "."
        frames.append(c)
    return frames
