"""Miami street, beach and water life, all on sol-life."""

import math

from sprite_kit import FONT5, Cv, art, text

# --------------------------------------------------------------------------------------
# Seagull, 16x16: strutting and pecking, then off in a flurry.

GULL_STAND = """
................
................
................
................
................
.........KKKK...
........KWWWWK..
........KWKWWKK.
........KWWWWYYK
.KK.....KWWWKOK.
KDDKKKKKWWWWK...
KDLLLLLLLWWWK...
.KKDDLLLLWWWK...
...KKKWWWWWK....
.....KOKKOK.....
....KOOKKOOK....
"""

GULL_PECK = """
................
................
................
................
................
................
................
................
.KK.............
KDDKKKKKKK......
KDLLLLLLWWKKK...
.KKDDLLLWWWWWK..
...KKKWWWWKWWWK.
.....KWWWKKWWWKK
.....KOKKOKKYYOK
....KOOKKOOK.KK.
"""

GULL_UP = """
...KK...........
..KDLKK.........
..KDLLLKK.......
...KDLWWLK......
....KDLWWLKKKK..
.....KLWWWKWWWK.
......KWWWWKWWYK
.KKKKKKWWWWWWKOK
KWWWWWWWWWWWKKK.
.KKKWWWWWWWK....
....KKWWWKK.....
......KKK.......
................
................
................
................
"""

GULL_DOWN = """
................
................
................
................
.........KKKK...
........KWWWWK..
.......KWWWKWWKK
.KKKKKKWWWWWWYYK
KWWWWWWWWWWWKOK.
.KKKWWWWWWWKKK..
....KWWWLLK.....
...KDLWWLK......
..KDLLLLK.......
..KDDLKK........
...KKK..........
................
"""


def seagull():
    return [art(t, 16, 16) for t in (GULL_STAND, GULL_PECK, GULL_UP, GULL_DOWN)]


# --------------------------------------------------------------------------------------
# Flamingo, 16x32: posing on one leg, then strutting off.

def flamingo_frame(pose):
    c = Cv(16, 32)
    legs = Cv(16, 32)
    run = pose >= 2
    if not run:
        # One leg straight, the other tucked.
        legs.vline(7, 19, 30, "P")
        legs.hline(7, 9, 31, "M")
        legs.path([(9, 19), (12, 23), (8, 24)], "M", 1)
    elif pose == 2:
        legs.path([(7, 19), (4, 24), (1, 29)], "M", 1)
        legs.path([(9, 19), (12, 23), (12, 31)], "P", 1)
        legs.hline(12, 14, 31, "P")
        legs.hline(0, 1, 30, "M")
    else:
        legs.path([(7, 19), (9, 25), (6, 31)], "M", 1)
        legs.path([(9, 19), (13, 22), (10, 26)], "P", 1)
        legs.hline(6, 8, 31, "M")
    legs.outline("K")
    c.stamp(legs)
    b = Cv(16, 32)
    bob = 1 if pose == 3 else 0
    # The teardrop body with its tail.
    b.ellipse(7.0, 15.5 + bob, 5.0, 3.8, "P")
    b.poly([(2, 14 + bob), (0, 19 + bob), (5, 18 + bob)], "P")
    b.pts("K", (1, 18 + bob))
    # The S of the neck; the head turns down to preen on pose 1.
    if pose == 1:
        neck = [(9.5, 13.0), (13.0, 11.0), (12.5, 7.0), (9.5, 6.5), (8.0, 9.0)]
        hx, hy = 7.5, 10.0
    elif run:
        neck = [(10.0, 13.0 + bob), (12.0, 10.0 + bob), (10.0, 7.0 + bob), (11.0, 4.0 + bob)]
        hx, hy = 11.5, 4.0 + bob
    else:
        neck = [(10.0, 13.0), (12.0, 10.0), (9.0, 7.0), (9.5, 3.5)]
        hx, hy = 10.0, 3.5
    b.taper(neck, [1.5] * len(neck), "P")
    b.disc(hx, hy, 2.3, "P")
    b.rim("P", dark="M")
    b.pts("W", (4, 13 + bob), (5, 12 + bob))
    # The wing.
    b.ellipse(6.0, 15.5 + bob, 3.4, 2.2, "R")
    b.hline(4, 8, 14 + bob, "P")
    b.pts("M", (3, 17 + bob), (5, 17 + bob), (7, 17 + bob))
    b.outline("K")
    c.stamp(b)
    # The bent beak, black tipped, and the eye.
    head = Cv(16, 32)
    if pose == 1:
        head.art("""
        .SS
        SS.
        K..
        K..
        """, 4, 10)
    else:
        head.art("""
        SS..
        .SS.
        ..KK
        ...K
        """, int(hx) + 2, int(hy) - 1)
    head.outline("K")
    c.stamp(head)
    c.pts("Y", (int(hx), int(hy) - 1))
    c.pts("K", (int(hx) + 1, int(hy) - 1))
    return c


def flamingo():
    return [flamingo_frame(i) for i in range(4)]


# --------------------------------------------------------------------------------------
# Beach ball, 16x16: at rest (a little squash), and spinning through the air.

def ball(cx, cy, rx, ry, turn):
    c = Cv(16, 16)
    stripes = ["R", "W", "Y", "W", "C", "W"]
    px, py = cx - rx * 0.25 * math.cos(turn * 0.8), cy - ry * 0.35
    if turn:
        px = cx + rx * 0.45 * math.cos(turn)
        py = cy + ry * 0.45 * math.sin(turn)
    for y in range(16):
        for x in range(16):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy <= 1:
                a = math.atan2(y + 0.5 - py, x + 0.5 - px) - turn
                c.put(x, y, stripes[int((a % (2 * math.pi)) / (math.pi / 3)) % 6])
    c.disc(px, py, 1.4, "B")
    # The glint and the shaded side.
    for y in range(16):
        for x in range(16):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if 0.68 < dx * dx + dy * dy <= 1 and dx + dy > 0.35:
                c.put(x, y, {"R": "M", "W": "L", "Y": "O", "C": "B"}.get(c.get(x, y), c.get(x, y)))
    c.pts("W", (int(cx - rx * 0.55), int(cy - ry * 0.5)), (int(cx - rx * 0.55) + 1, int(cy - ry * 0.6)))
    c.outline("K")
    return c


def beach_ball():
    rest = ball(8.0, 9.0, 6.4, 6.4, 0)
    squash = ball(8.0, 10.0, 6.9, 5.4, 0)
    return [rest, squash] + [ball(8.0, 8.0, 6.4, 6.4, 0.01 + k * math.pi / 2) for k in range(4)]


# --------------------------------------------------------------------------------------
# Sand crab, 16x16: scuttling sideways, claws up.

CRAB_TOP = """
................
................
................
................
................
.....KK..KK.....
....KWWKKWWK....
....KWKKKWKK....
.....KRKKRK.....
....KOOOOOOK....
...KRRRRRRRRK...
...KRYRRRRYRK...
....KMMMMMMK....
"""

CRAB_CLAW = """
..K..
.KOK.
KOORK
KRRRK
.KRMK
..KRK
...KR
"""

CRAB_SNAP = """
.K.K.
KOKOK
KRKRK
KRRRK
.KRMK
..KRK
...KR
"""

CRAB_LEGS = [
    """
    .KOKKKOKKOKKKOK.
    KOK.KOK..KOK.KOK
    KK..KK....KK..KK
    """,
    """
    .KOKKOKKKKOKKOK.
    .KOKOK....KOKOK.
    ..KK.KK..KK.KK..
    """,
]


def sand_crab():
    frames = []
    for f in range(4):
        c = Cv(16, 16)
        bob = f % 2
        c.art(CRAB_LEGS[bob], 0, 13)
        c.art(CRAB_TOP, 0, bob)
        for side, snap in ((0, f == 1), (1, f == 3)):
            claw = art(CRAB_SNAP if snap else CRAB_CLAW, 5, 8)
            if side:
                claw = claw.flip()
            c.stamp(claw, 11 if side else 0, 4 + bob - (1 if f == 2 * side else 0))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# Tropical fish, 16x16, swimming right.

def fish():
    frames = []
    for f in range(4):
        c = Cv(16, 16)
        bob = [0, 0, 1, 1][f]
        wag = [-1, 0, 1, 0][f]
        tail = Cv(16, 16)
        narrow = 1 if f in (1, 3) else 0
        tail.poly([(5, 10 + bob), (1 + narrow, 6 + bob + wag), (2 + narrow, 10 + bob), (1 + narrow, 14 + bob + wag)], "Y")
        tail.pts("O", (2 + narrow, 8 + bob + wag), (2 + narrow, 12 + bob + wag), (3, 10 + bob))
        tail.outline("K")
        c.stamp(tail)
        b = Cv(16, 16)
        b.ellipse(10.2, 10.0 + bob, 4.8, 3.6, "O")
        b.poly([(7, 7 + bob), (8, 4 + bob), (12, 6 + bob)], "Y")
        b.poly([(9, 13 + bob), (8, 15 + bob), (11, 13 + bob)], "Y")
        for x in (8, 11):
            for y in range(16):
                if b.get(x, y) == "O":
                    b.put(x, y, "W")
                    if b.get(x - 1, y) == "O":
                        b.put(x - 1, y, "K")
        b.hline(8, 10, 7 + bob, "Y")
        b.outline("K")
        c.stamp(b)
        c.art("""
        WW
        WK
        """, 12, 8 + bob)
        c.pts("R", (14, 11 + bob), (13, 11 + bob))
        c.pts("Y", (8 - wag, 11 + bob), (9 - wag, 12 + bob))
        # A bubble now and then.
        if f == 2:
            c.art("""
            .C.
            C.W
            .C.
            """, 13, 2)
        if f == 3:
            c.pts("C", (14, 1), (15, 2))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The convertible, 64x32, facing right, two wassies out cruising.

def wheel(c, cx, cy, spin):
    c.disc(cx, cy, 6.6, "K")
    c.disc(cx, cy, 4.8, "W")
    c.disc(cx, cy, 3.4, "D")
    c.disc(cx, cy, 2.4, "L")
    spokes = [(0, -2), (0, 1), (-2, 0), (1, 0)] if spin == 0 else [(-2, -2), (1, 1), (-2, 1), (1, -2)]
    for dx, dy in spokes:
        c.put(int(cx) + dx, int(cy) + dy, "W")
    c.rect(cx - 1, cy - 1, cx, cy, "P")


def rider(c, x, y, coat, shades):
    from sprite_folk import COATS, MINI
    h = art(MINI, 14, 9, 0, 0, COATS[coat])
    if shades:
        h.rect(5, 3, 9, 4, "K")
        h.pts("C", (6, 3), (8, 3))
    c.stamp(h, x, y)
    c.rect(x + 2, y + 9, x + 9, y + 12, COATS[coat].get("g", "g"))


def convertible():
    frames = []
    for f in range(2):
        c = Cv(64, 32)
        b = f
        top = Cv(64, 32)
        rider(top, 15, 4 + b, "pink", False)
        rider(top, 29, 3 + b, "teal", True)
        # The driver's scarf streaming.
        top.line(17, 12 + b, 10, 10 + b + (2 if f else 0), "Y", 2)
        top.line(10, 10 + b + (2 if f else 0), 5, 11 + b - (1 if f else 0), "Y", 1)
        top.outline("K")
        c.stamp(top)
        body = Cv(64, 32)
        # Tail fin, trunk, doors, long hood.
        body.poly([(1, 11), (9, 15), (13, 15), (13, 17), (2, 17)], "P")
        body.poly([(2, 15), (14, 15), (16, 14), (40, 14), (43, 16), (57, 16), (62, 19), (62, 24), (2, 24)], "P")
        body.hline(15, 40, 15, "W")
        body.hline(43, 56, 17, "S")
        body.pts("S", (3, 13), (4, 13), (5, 14))
        body.rect(2, 22, 62, 24, "M")
        # Chrome stripe, seats, door line, handles.
        body.hline(2, 61, 20, "W")
        body.hline(2, 61, 21, "L")
        body.rect(14, 13, 15, 14, "W")
        body.vline(26, 16, 23, "M")
        body.vline(41, 17, 23, "M")
        body.hline(28, 31, 18, "Y")
        body.rect(1, 14, 2, 18, "R")
        body.pts("W", (1, 14))
        body.rect(59, 18, 62, 20, "Y")
        body.pts("W", (61, 18), (62, 18))
        for x in range(58, 63, 2):
            body.vline(x, 22, 23, "W")
        # Bumpers.
        body.rect(0, 23, 5, 25, "L")
        body.rect(58, 23, 63, 25, "L")
        body.hline(0, 5, 23, "W")
        body.hline(58, 63, 23, "W")
        # The windscreen, raked.
        body.poly([(42, 8), (44, 8), (49, 15), (45, 15)], "C")
        body.line(41, 7, 45, 15, "L")
        body.line(44, 7, 50, 15, "W")
        body.pts("W", (44, 10), (45, 11))
        body.outline("K")
        for cx in (16, 49):
            body.ellipse(cx, 24.5, 9.0, 7.6, "K")
            body.ellipse(cx, 24.5, 8.0, 6.6, "M")
            body.rect(cx - 9, 26, cx + 9, 31, ".")
        c.stamp(body.shift(0, b))
        for cx in (16, 49):
            wheel(c, cx, 25.0, f)
        # Music from the radio.
        nx, ny = (52, 2) if f == 0 else (56, 5)
        c.art("""
        ...WW
        ...W.
        .WWW.
        .WW..
        """, nx, ny)
        if f == 1:
            c.pts("Y", (50, 8), (51, 7), (51, 8))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# A wassie on a jetski, 32x16, with its spray.

def jetski():
    frames = []
    for f in range(2):
        c = Cv(32, 16)
        rider_cv = Cv(32, 16)
        from sprite_folk import MINI
        rider_cv.stamp(art(MINI, 14, 9), 9, 0 + f)
        rider_cv.rect(12, 8 + f, 17, 10, "R")
        rider_cv.line(16, 9 + f, 21, 8 + f, "T", 1)
        rider_cv.outline("K")
        c.stamp(rider_cv)
        hull = Cv(32, 16)
        hull.poly([(6, 10), (19, 10), (22, 7), (24, 8), (30, 10), (31, 11), (27, 13), (8, 13), (6, 12)], "C")
        hull.hline(8, 27, 12, "B")
        hull.hline(7, 19, 10, "W")
        hull.line(22, 8, 29, 10, "W")
        hull.rect(13, 11, 20, 11, "Y")
        hull.pts("P", (24, 11), (25, 11), (26, 11))
        hull.line(21, 7, 22, 5, "D", 1)
        hull.outline("K")
        c.stamp(hull.shift(0, 0))
        # The rooster tail behind and the bow wave.
        spray = [[(5, 11), (4, 10), (3, 9), (2, 9), (1, 10), (0, 11), (3, 12), (4, 12), (2, 13), (1, 8), (4, 7)],
                 [(5, 10), (4, 9), (3, 8), (1, 7), (0, 9), (2, 11), (4, 13), (1, 12), (0, 6), (3, 5), (5, 12)]][f]
        for i, (x, y) in enumerate(spray):
            c.put(x, y, "W" if i % 3 else "C")
            if i % 2 == 0:
                c.put(x + 1, y + 1, "C")
        for x in range(1, 32):
            if (x + f * 2) % 4 < 2:
                c.put(x, 14, "W")
            else:
                c.put(x, 14, "C")
            if (x + f * 2) % 4 == 0:
                c.put(x, 15, "C")
        c.pts("W", (30, 12 - f), (31, 13), (29, 13))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The blimp, 64x32: GM SOL, propeller turning.

def blimp():
    frames = []
    for f in range(2):
        c = Cv(64, 32)
        fins = Cv(64, 32)
        fins.poly([(3, 2), (13, 3), (17, 9), (7, 10)], "P")
        fins.poly([(3, 24), (13, 23), (17, 17), (7, 16)], "M")
        fins.line(4, 3, 12, 4, "S")
        fins.outline("K")
        c.stamp(fins)
        hull = Cv(64, 32)
        hull.ellipse(34.0, 13.0, 28.5, 12.0, "L")
        for y in range(32):
            for x in range(64):
                if hull.g[y][x] == "L":
                    d = ((x + 0.5 - 34) / 28.5) ** 2 + ((y + 0.5 - 8.5) / 9.0) ** 2
                    if d < 0.8:
                        hull.g[y][x] = "W"
                    if y >= 21:
                        hull.g[y][x] = "D"
                    elif y >= 19:
                        hull.g[y][x] = "P" if y == 19 else "M"
        # The banner panel.
        hull.rect(17, 8, 50, 17, "B")
        hull.hline(17, 50, 7, "C")
        hull.hline(17, 50, 18, "C")
        hull.outline("K")
        c.stamp(hull)
        text(c, 19, 10, "GM", "Y", FONT5)
        text(c, 32, 10, "SOL", "W", FONT5)
        # A sun on the nose.
        c.disc(56.0, 12.5, 3.0, "Y")
        c.pts("W", (55, 11))
        c.pts("O", (57, 14), (58, 13), (56, 14))
        # The gondola and its windows.
        c.art("""
        ..KKKKKKKKKKKK..
        .KPPPPPPPPPPPPK.
        .KPCCPCCPCCPCCK.
        ..KMMMMMMMMMMK..
        ...KKKKKKKKKK...
        """, 25, 24)
        # The propeller at the back of it.
        c.hline(23, 25, 27, "K")
        if f == 0:
            c.vline(22, 24, 30, "L")
            c.pts("W", (22, 24), (22, 25))
        else:
            c.vline(22, 26, 28, "W")
            c.pts("L", (21, 26), (21, 28), (23, 26), (23, 28))
        # Tail lamp.
        c.pts("R" if f == 0 else "Y", (6, 13), (5, 13))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# Dolphin, 32x32, anchored at its middle: rising, at the top, diving, then the splash
# (whose waterline is the anchor's row, 16).

# The dolphin facing right, as outlines about its middle (y down).
DOLPHIN = [(14.5, 2.2), (9.5, 0.4), (7.5, -2.6), (3.5, -4.6), (0.0, -4.8), (-4.2, -9.6), (-5.2, -8.8), (-4.6, -4.4),
           (-8.5, -2.4), (-11.0, -0.4), (-15.0, -3.8), (-14.2, 0.8), (-15.2, 5.4), (-10.5, 2.0), (-6.0, 2.8),
           (-1.0, 4.2), (4.0, 4.6), (8.0, 3.8), (11.0, 3.2)]
BELLY = [(14.0, 2.4), (9.0, 1.4), (3.0, 1.6), (-4.0, 1.4), (-10.0, 1.2), (-6.0, 2.8), (-1.0, 4.4), (4.0, 4.8),
         (8.0, 4.0), (11.0, 3.4)]
BACK = [(8.0, -1.8), (3.5, -4.4), (-0.5, -4.6), (-4.0, -8.4), (-3.2, -4.0), (-8.0, -2.2), (-3.0, -2.6), (2.0, -3.0),
        (6.0, -1.4)]
FLIPPER = [(3.0, 2.4), (-1.0, 8.6), (-3.4, 8.2), (-0.6, 2.8)]


def inside(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def dolphin_frame(angle):
    """The dolphin turned nose toward `angle` degrees (up positive)."""
    c = Cv(32, 32)
    a = math.radians(angle)
    for py in range(32):
        for px in range(32):
            dx, dy = px + 0.5 - 16, py + 0.5 - 16
            x = dx * math.cos(a) - dy * math.sin(a)
            y = dx * math.sin(a) + dy * math.cos(a)
            v = None
            if inside(DOLPHIN, x, y):
                v = "W" if inside(BELLY, x, y) else "C" if inside(BACK, x, y) else "B"
            if inside(FLIPPER, x, y):
                v = "B"
            if v:
                c.put(px, py, v)
    c.outline("K")

    def turn(x, y):
        return (int(16 + x * math.cos(a) + y * math.sin(a)), int(16 - x * math.sin(a) + y * math.cos(a)))

    ex, ey = turn(6.6, -0.4)
    c.put(ex, ey, "K")
    c.put(ex, ey - 1, "W")
    for t in (9.0, 10.5, 12.0):
        c.put(*turn(t, 1.9), "D")
    # Drops flung off its tail.
    for k, (dx, dy) in enumerate(((-16.5, 6.5), (-13.5, 9.5), (-10.0, 7.0), (-16.5, -1.0))):
        x, y = turn(dx, dy)
        if c.get(x, y) == ".":
            c.put(x, y, "W" if k % 2 == 0 else "C")
    return c


def splash_frame(f):
    c = Cv(32, 32)
    height = [9, 13, 6][f]
    wide = [6, 10, 14][f]
    s = Cv(32, 32)
    # The crown of water.
    for side in (-1, 1):
        for k, (dx, h) in enumerate(((0.25, 1.0), (0.65, 0.75), (1.0, 0.45))):
            x0 = 16 + side * wide * dx * 0.5
            x1 = 16 + side * wide * dx
            top = 17 - height * h
            s.poly([(x0 - 1.5, 17), (x1, top), (x0 + 1.5, 17)], "C")
            s.line(x0, 16, x1, top + 1, "W")
    if f < 2:
        s.poly([(14, 17), (16, 17 - height - 1), (18, 17)], "W")
    s.ellipse(16, 17, wide * 0.9, 2.2, "W")
    s.hline(int(16 - wide * 0.7), int(16 + wide * 0.7), 18, "C")
    s.outline("B")
    c.stamp(s)
    drops = [[(8, 6), (23, 5), (12, 3), (19, 2)],
             [(4, 5), (27, 4), (10, 1), (22, 1), (1, 10), (30, 9)],
             [(2, 9), (29, 8), (7, 6), (24, 7), (15, 5), (18, 9)]][f]
    for i, (x, y) in enumerate(drops):
        c.pts("W", (x, y))
        c.pts("C", (x, y + 1))
        if i % 2 == 0:
            c.pts("C", (x + 1, y))
    if f == 2:
        c.hline(1, 6, 18, "W")
        c.hline(25, 30, 18, "W")
    return c


def dolphin():
    return [dolphin_frame(42), dolphin_frame(2), dolphin_frame(-48)] + [splash_frame(f) for f in range(3)]


# --------------------------------------------------------------------------------------
# Pelican, 16x16: watching, a look down its bill, then a fish gulped.

PELICAN_BODY = """
................
................
................
................
................
................
................
................
................
..KKKKK.........
.KDLLLLKKKK.....
KDDLLLLLWWWK....
.KDDDLLWWWWK....
..KKDDWWWWK.....
....KOKKOK......
...KOOKKOOK.....
"""


def pelican_frame(pose):
    c = Cv(16, 16)
    c.art(PELICAN_BODY)
    head = Cv(16, 16)
    if pose == 0:
        head.art("""
        ..KKK.....
        .KSWWK....
        .KWKWKKKK.
        .KWWKOOOYK
        .KWWKYYYYK
        .KWWKYYYK.
        KWWKKYYK..
        KWWK.KK...
        """, 6, 3)
    elif pose == 1:
        head.art("""
        ..KKK.....
        .KSWWK....
        .KWKWK....
        .KWWKKK...
        .KWWKOYK..
        KWWKKYOYK.
        KWWK.KYOYK
        KWWK..KKOK
        """, 6, 4)
    elif pose == 2:
        head.art("""
        .....KK...
        ....KOYK..
        ...KOYYK..
        ..KOYYK...
        .KKOYK....
        KSWOK.....
        KWKWK.....
        KWWWK.....
        .KWWK.....
        """, 6, 2)
        head.art("""
        .CC
        CCC
        C.C
        """, 12, 0)
    else:
        head.art("""
        ..KKK.....
        .KSWWK....
        .KKKWKKKK.
        .KWWKOOOYK
        .KWYYYYYYK
        .KWYYYYYK.
        KWWKYYYK..
        KWWK.KK...
        """, 6, 3)
    c.stamp(head)
    return c


def pelican():
    return [pelican_frame(i) for i in range(4)]


# --------------------------------------------------------------------------------------
# Disco ball, 16x16, hung from the top: its facets turning, glints thrown.

def disco_ball():
    frames = []
    for f in range(4):
        c = Cv(16, 16)
        c.vline(7, 0, 3, "L")
        c.vline(8, 0, 3, "K")
        c.pts("K", (6, 0), (6, 1), (6, 2))
        for y in range(3, 16):
            for x in range(16):
                dx, dy = (x + 0.5 - 8) / 6.0, (y + 0.5 - 9.5) / 6.0
                if dx * dx + dy * dy > 1:
                    continue
                # Facets on a sphere, turning.
                u = int((math.asin(max(-1, min(1, dx / max(0.2, math.sqrt(1 - dy * dy))))) / math.pi + 0.5) * 8 + f * 0.25 + 0.01)
                u = int((math.asin(max(-1, min(1, dx / max(0.2, math.sqrt(max(0, 1 - dy * dy)))))) / math.pi * 8) + 8 + f / 4)
                v = (y - 3) // 2
                k = (x + f + (y // 2) * 2) % 4
                shade = ["L", "D", "L", "C"][k] if (y % 2 == 0) else ["W", "L", "D", "P"][(k + u) % 4]
                if dx + dy > 0.7:
                    shade = "D" if (x + y + f) % 2 else "B"
                elif dx + dy < -0.7 and (x + y + f) % 2:
                    shade = "W"
                c.put(x, y, shade)
        c.outline("K")
        spots = [[(4, 6), (11, 11)], [(10, 6), (5, 12)], [(6, 9), (12, 8)], [(9, 12), (4, 8)]][f]
        for x, y in spots:
            c.pts("W", (x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
        rays = [[(1, 3), (14, 13)], [(14, 4), (1, 13)], [(0, 9), (14, 2)], [(15, 10), (2, 5)]][f]
        for (x, y), v in zip(rays, ("P", "C")):
            c.put(x, y, v)
            c.put(x + (1 if x < 8 else -1), y, v)
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# Speaker stack, 16x32: two cabinets thumping.

def speaker_stack():
    frames = []
    for f in range(4):
        c = Cv(16, 32)
        thump = [1, 0, 0, 0][f]
        half = [0, 0, 1, 0][f]
        for top, big in ((5 - thump, False), (17, True)):
            h = 11 + thump if not big else 14
            c.rect(1, top, 14, top + h, "D")
            c.hline(2, 13, top + 1, "L")
            c.vline(2, top + 1, top + h - 1, "L")
            c.vline(13, top + 2, top + h - 1, "M")
            c.frame(1, top, 14, top + h, "K")
            cx, cy = 8.0, top + h / 2 + 0.5
            r = (4.4 if not big else 5.4) + (0.9 if (thump and big) or (half and not big) else 0)
            c.disc(cx, cy, r, "K")
            c.ring(cx, cy, r - 0.8, 1.1, "L")
            c.disc(cx, cy, r - 2.0, "K")
            c.disc(cx, cy, r - 2.8, "P" if (f % 2 == 0) else "C")
            c.put(int(cx) - 1, int(cy) - 1, "W")
            c.pts("Y", (3, top + 2), (12, top + 2))
        c.hline(2, 5, 31, "K")
        c.hline(10, 13, 31, "K")
        # Level lamps on top of the stack.
        levels = [[4, 3, 2], [2, 4, 3], [3, 1, 4], [1, 2, 2]][f]
        for i, n in enumerate(levels):
            for k in range(n):
                c.hline(3 + i * 4, 4 + i * 4, 3 - thump - k, ["G", "G", "Y", "R"][k])
        # Noise lines.
        if f in (0, 2):
            side = 0 if f == 0 else 15
            c.pts("C", (side, 20), (side, 22), (side, 26), (15 - side, 10), (15 - side, 12))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# Neon flamingo sign, 32x32: tubes on a night-blue board; flickers.

def neon_sign():
    frames = []
    for f in range(4):
        c = Cv(32, 32)
        # The board on two posts.
        for x in (7, 23):
            c.rect(x, 27, x + 1, 31, "D")
            c.vline(x - 1, 27, 31, "K")
            c.vline(x + 2, 27, 31, "K")
        c.ellipse(16, 14.5, 15.5, 14.0, "K")
        c.ring(16, 14.5, 15.0, 1.2, "D")
        bird = "P" if f != 1 else "M"
        legs = "P" if f not in (1, 3) else "M"
        ring = "C" if f != 2 else "B"
        for k in range(24):
            a = k * math.pi / 12 + (0.13 if f % 2 else 0)
            c.put(int(16 + math.cos(a) * 13.2), int(14.5 + math.sin(a) * 11.8), ring if k % 3 else "W" if f != 1 else "D")
        tube = Cv(32, 32)
        # Neck and head.
        tube.path([(17, 15), (21, 13), (22, 10), (19, 8), (19, 5), (22, 4), (24, 5), (24, 7)], bird, 1)
        # Body and wing.
        tube.path([(17, 15), (13, 13), (9, 14), (6, 18), (10, 18), (14, 20), (18, 18), (17, 15)], bird, 1)
        tube.path([(10, 16), (13, 17), (16, 16)], bird, 1)
        # Legs.
        tube.path([(12, 20), (12, 25)], legs, 1)
        tube.path([(15, 20), (19, 22), (14, 23)], legs, 1)
        tube.hline(12, 14, 25, legs)
        glow = tube.copy()
        if f in (0, 2):
            for y in range(32):
                for x in range(32):
                    if tube.g[y][x] == "." and any(tube.get(x + dx, y + dy) == "P" for dx, dy in ((1, 0), (0, 1))):
                        glow.g[y][x] = "M"
        c.stamp(glow)
        c.pts("Y", (24, 7), (25, 6), (24, 8))
        c.pts("W", (21, 5), (20, 5) if f != 1 else (21, 5))
        if f in (0, 2):
            c.pts("W", (22, 11), (11, 13), (7, 17))
        # Underline of light.
        c.hline(18, 24, 25, "Y" if f != 3 else "O")
        c.hline(20, 26, 23, "C" if f != 2 else "B")
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The Sol flag, 16x32: a sun setting into the waves, rippling.

def sol_flag():
    frames = []
    for f in range(4):
        c = Cv(16, 32)
        cloth = Cv(16, 32)
        for x in range(3, 16):
            wave = round(1.3 * math.sin((x - 3) * 0.75 - f * math.pi / 2) * min(1.0, (x - 2) / 6))
            for y in range(4, 16):
                row = y - 4
                # A hot pink evening, a big gold sun, the sea across it.
                v = "M" if row < 1 else "P"
                d = math.hypot(x + 0.5 - 9.0, row + 0.5 - 7.0)
                if d <= 5.0:
                    v = "O" if d > 3.9 else "W" if (x, row) in ((7, 4), (8, 3)) else "Y"
                if row >= 8:
                    v = "B"
                    if row == 8:
                        v = "C"
                    elif row == 10 and (x // 2) % 2 == 0:
                        v = "C"
                cloth.put(x, y + wave, v)
        cloth.outline("K")
        c.stamp(cloth)
        c.rect(1, 3, 2, 31, "L")
        c.vline(1, 3, 31, "W")
        c.vline(0, 3, 31, "K")
        c.vline(3, 17, 31, "K")
        c.disc(2.0, 2.0, 2.2, "Y")
        c.pts("W", (1, 1))
        c.pts("K", (1, 0), (2, 0), (3, 0), (4, 1), (4, 2))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The ice cream cart, 32x32, under its striped umbrella, a wassie scooping.

def ice_cart():
    from sprite_folk import MINI
    frames = []
    for f in range(4):
        c = Cv(32, 32)
        flap = f % 2
        # The umbrella.
        u = Cv(32, 32)
        u.ellipse(10, 9.0, 10.0, 7.5, "P")
        u.rect(0, 10, 31, 31, ".")
        for y in range(0, 10):
            for x in range(32):
                if u.g[y][x] == "P" and int((x - 10) / (1.0 + y * 0.36) + 10) % 2:
                    u.g[y][x] = "W"
        for k in range(4):
            x = 1 + k * 5
            u.hline(x, x + 2, 10 + ((k + flap) % 2), "P" if k % 2 == 0 else "W")
        u.outline("K")
        c.vline(10, 10, 20, "L")
        c.vline(9, 10, 20, "K")
        c.vline(11, 10, 20, "K")
        c.stamp(u)
        c.pts("Y", (10, 0), (9, 0))
        # The vendor behind the cart, in a paper hat.
        down = 1 if f in (1, 2) else 0
        v = Cv(32, 32)
        v.rect(18, 17, 25, 18, "W")
        v.stamp(art(MINI, 14, 9), 15, 9 + down)
        v.art("""
        ..KKKK.
        .KWWWWK
        KWPPPPK
        """, 17, 7 + down)
        c.stamp(v)
        # The cart: mint box, pink lid, the painted cone.
        cart = Cv(32, 32)
        cart.rect(2, 19, 28, 27, "G")
        cart.rect(1, 18, 29, 19, "P")
        cart.hline(1, 29, 18, "W")
        cart.hline(3, 27, 27, "T")
        cart.vline(28, 20, 27, "T")
        cart.rect(4, 21, 14, 25, "W")
        cart.line(29, 20, 31, 17, "L", 1)
        cart.outline("K")
        c.stamp(cart)
        c.art("""
        .PP..GG..
        PWPPSSYG.
        .PPSSSSY.
        """, 5, 21)
        text(c, 17, 21, "ICE", "B")
        # Wheels.
        for cx in (7.5, 23.5):
            c.disc(cx, 28.0, 3.9, "K")
            c.disc(cx, 28.0, 2.6, "L")
            c.disc(cx, 28.0, 1.2, "D")
            c.put(int(cx) - 1, 26, "W")
        # A scoop held up, and a sparkle.
        if f in (2, 3):
            c.art("""
            .KK.
            KPWK
            KPPK
            KOYK
            .KK.
            """, 28, 9 + (f == 3))
            c.line(25, 17, 29, 14 + (f == 3), "T")
        spark = [(3, 15), (28, 3), (5, 15), (25, 4)][f]
        x, y = spark
        c.pts("Y", (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
        c.pts("W", (x, y))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# A glint on the water, 8x8.

def water_glint():
    texts = ["""
    ........
    ........
    ........
    ...W....
    ...C....
    ........
    ........
    ........
    """, """
    ........
    ........
    ...C....
    ..CWC...
    ...C....
    ........
    ........
    ........
    """, """
    ...C....
    ...W....
    ...W....
    CWWWWWC.
    ...W....
    ...W....
    ...C....
    ........
    """, """
    ........
    .C...C..
    ..C.C...
    ........
    ..C.C...
    .C...C..
    ........
    ........
    """]
    return [art(t, 8, 8) for t in texts]
