"""The Jurassic zoo, all on sol-zoo: the towering park gate and the great exit gate,
the tiki torches and braziers, the tour jeep, pterodactyls, compys, the bronto, a
macaw and the falling coconuts."""

import math

from sprite_kit import Cv, art, hash01, text

# --------------------------------------------------------------------------------------
# The park gate: one 32x64 leaf, the left one (hinge on the left); the ROM mirrors it
# for the right. Closed, six steps of swinging away into the park, open.


def arch_top(x):
    """The top of a closed leaf: the two leaves meet in a tall arch."""
    return 5 + round(9 * ((31 - x) / 31) ** 2)


def iron_band(c, y, x0=0, x1=31):
    c.hline(x0, x1, y - 1, "K")
    c.hline(x0, x1, y, "L")
    c.rect(x0, y + 1, x1, y + 2, "D")
    c.hline(x0, x1, y + 3, "K")
    for x in range(x0 + 3, x1, 6):
        c.put(x, y + 1, "W")
        c.put(x + 1, y + 2, "K")


def leaf_closed():
    c = Cv(32, 64)
    # Heavy vertical planks, each lit on its left, shaded on its right, with grain.
    edges = [0, 4, 10, 16, 22, 27, 32]
    for i in range(len(edges) - 1):
        a, b = edges[i], edges[i + 1] - 1
        for x in range(a, b + 1):
            for y in range(arch_top(x), 64):
                if x == a:
                    v = "K"
                elif x == a + 1:
                    v = "S"
                elif x == b:
                    v = "n"
                else:
                    v = "N"
                    h = hash01(x, y // 5, i + 3)
                    if h < 0.16:
                        v = "n"
                    elif h > 0.93:
                        v = "S"
                c.put(x, y, v)
        # A knot in some planks.
        if i in (1, 3, 4):
            ky = [0, 47, 0, 25, 49][i]
            c.disc((a + b) / 2 + 0.5, ky, 2.0, "n")
            c.put((a + b) // 2, ky - 1, "K")
    # The hinge post.
    for y in range(arch_top(0), 64):
        c.put(1, y, "n")
        c.put(2, y, "n")
    for x in range(32):
        c.put(x, arch_top(x), "S")
        c.put(x, arch_top(x) - 1, "K")
    # Iron spikes along the crown.
    for x in (3, 9, 15, 21, 27):
        top = arch_top(x) - 2
        for k in range(5):
            y = top - k
            half = 2 - (k + 1) // 2
            if half < 0:
                break
            c.hline(x - half, x + half, y, "D")
            c.put(x - half, y, "L")
            c.pts("K", (x - half - 1, y), (x + half + 1, y))
        c.put(x, top - 4, "L")
        c.put(x, top - 5, "K")
    # Bands, and the strap hinges that carry them.
    for y in (18, 40, 55):
        iron_band(c, y)
        c.art("""
        KKKKKKKK
        LLLLLLKK
        DWDDDDDLK
        DKDDDDDDK
        KKKKKKKK
        """, 0, y - 1)
        c.art("""
        K.
        LK
        DK
        K.
        """, 8, y - 1)
        c.vline(0, y - 2, y + 4, "K")
        c.pts("W", (3, y + 1), (6, y + 1))
    # Half of the amber crest: mirrored, the two leaves make a whole three-toed track.
    c.disc(32, 30, 10.4, "K")
    c.disc(32, 30, 9.4, "O")
    c.disc(32, 30, 8.0, "Y")
    c.ring(32, 30, 9.4, 1.0, "W", keep=lambda x, y: y < 28)
    toes = """
    .........M
    ........MM
    ........MM
    .M......MM
    .MM.....MM
    ..MMM...MM
    ..MMMM..MM
    ...MMMM.MM
    .....M..MM
    ....MMMMMM
    ...MMMMMMM
    ....MMMMMM
    ......MMMM
    """
    c.art(toes, 22, 23)
    c.pts("R", (31, 33), (31, 34), (30, 33))
    # A knocker ring.
    c.ring(26.5, 48.5, 3.8, 1.4, "K")
    c.ring(26.5, 48.5, 3.2, 1.0, "L")
    c.rect(25, 44, 27, 45, "D")
    c.put(25, 44, "W")
    # Iron shoe at the foot.
    c.rect(0, 61, 31, 63, "D")
    c.hline(0, 31, 60, "K")
    c.hline(0, 31, 61, "L")
    for x in range(2, 31, 5):
        c.put(x, 62, "K")
    c.hline(0, 31, 63, "K")
    c.vline(31, arch_top(31), 21, "K")
    c.vline(31, 40, 63, "K")
    c.vline(0, arch_top(0), 63, "K")
    return c


DARKER1 = {"S": "N", "N": "n", "W": "L", "L": "D", "Y": "O", "O": "R"}
DARKER2 = {"S": "N", "N": "n", "n": "n", "W": "S", "L": "D", "D": "K", "Y": "O", "O": "M", "R": "M"}


def swing(leaf, degrees):
    """The leaf turned about its hinge, away into the park: narrower, its far edge
    shorter, darker as it turns from the sun, and its thick end coming into view."""
    a = math.radians(degrees)
    cos, sin = math.cos(a), math.sin(a)
    horizon = 44.0
    out = Cv(32, 64)

    def project(u):
        depth = u / 32 * sin
        s = 1 / (1 + 0.28 * depth)
        return u * cos * s, s

    far_x, far_s = project(32)
    width = max(3, int(round(far_x)))
    shade = DARKER2 if degrees > 52 else DARKER1 if degrees > 24 else {}
    for x in range(width):
        # The source column that lands here.
        lo, hi = 0.0, 32.0
        for _ in range(20):
            mid = (lo + hi) / 2
            if project(mid)[0] < x + 0.5:
                lo = mid
            else:
                hi = mid
        u = min(31, int(lo))
        s = project(lo)[1]
        for y in range(64):
            sy = int(math.floor(horizon + (y + 0.5 - horizon) / s))
            v = leaf.get(u, sy)
            if v != ".":
                out.put(x, y, v if v == "K" else shade.get(v, v))
    # The end grain of the free edge.
    thick = int(round(6 * sin))
    if thick:
        top = horizon + (arch_top(31) - horizon) * far_s
        bottom = horizon + (64 - horizon) * far_s - 1
        for k in range(thick):
            x = width + k
            for y in range(int(round(top)) + k // 3, int(round(bottom)) - k // 3 + 1):
                v = "N" if k == 0 else "n"
                for band in (18, 40, 55):
                    by = horizon + (band - horizon) * far_s
                    if by - 1 <= y <= by + 2:
                        v = "L" if k == 0 else "D"
                if (y + k * 3) % 11 == 0:
                    v = "K"
                out.put(x, y, v)
            out.put(x, int(round(top)) + k // 3 - 1, "K")
            out.put(x, int(round(bottom)) - k // 3 + 1, "K")
        out.vline(width + thick, int(round(top)) + thick // 3, int(round(bottom)) - thick // 3, "K")
    return out


def dust(c, seed, amount, width):
    """Grit shaken loose as the hinges groan."""
    for i in range(amount):
        x = int(hash01(i, seed, 11) * width)
        y = 6 + int(hash01(seed, i, 17) * 30) + seed * 4
        v = "L" if i % 3 else "S"
        c.put(x, y, v)
        if i % 2 == 0:
            c.put(x, y - 1, v)
        if i % 4 == 0:
            c.pts("W", (x + 1, y))
    # Puffs at the foot.
    for k in range(amount // 4):
        x = int(hash01(k, seed, 23) * max(4, width))
        c.disc(x + 0.5, 62.5, 1.8, "L")
        c.put(x, 61, "W")


def park_gate():
    closed = leaf_closed()
    frames = [closed]
    for i, angle in enumerate((10, 22, 36, 50, 64, 74)):
        f = swing(closed, angle)
        dust(f, i + 1, [12, 16, 14, 12, 9, 6][i], 22 - i * 3)
        frames.append(f)
    frames.append(swing(closed, 82))
    return frames


# --------------------------------------------------------------------------------------
# The great exit gate, 16x32: a timber portcullis winched up into its beam.

def zoo_gate_frame(raised, lamp):
    c = Cv(16, 32)
    body = Cv(16, 32)
    for i, x0 in enumerate((2, 6, 10)):
        for y in range(2, 29):
            body.put(x0, y, "S")
            body.put(x0 + 1, y, "N")
            body.put(x0 + 2, y, "N" if hash01(i, y // 3, 5) > 0.3 else "n")
            body.put(x0 + 3, y, "n")
        # Pointed iron shoes.
        body.art("""
        LDDK
        LDDK
        .LK.
        .LK.
        """, x0, 28)
    for y in (7, 19):
        iron_band(body, y, 2, 13)
    body.vline(2, 2, 27, "S")
    c.stamp(body.shift(0, -raised))
    # Iron guide rails.
    for x in (0, 15):
        c.vline(x, 5, 31, "K")
    for x in (1, 14):
        c.vline(x, 5, 31, "D")
        for y in range(8, 31, 5):
            c.put(x, y, "L")
    # The log beam it winds into, with its signal lamp.
    c.rect(0, 0, 15, 5, "N")
    c.hline(0, 15, 1, "S")
    c.hline(0, 15, 4, "n")
    c.frame(0, 0, 15, 5, "K")
    for x in (0, 13):
        c.rect(x, 1, x + 2, 4, "D")
        c.put(x + 1, 2, "L")
    c.frame(5, 0, 10, 5, "K")
    core = {"red": "R", "green": "G", "amber": "O"}[lamp]
    c.rect(6, 1, 9, 4, core)
    c.pts("W", (6, 1), (7, 1))
    c.pts("Y" if lamp != "green" else "G", (8, 3))
    if raised:
        c.hline(2, 13, 6, "K")
    return c


def zoo_gate():
    return [zoo_gate_frame(0, "red"), zoo_gate_frame(11, "amber"), zoo_gate_frame(25, "green"),
            zoo_gate_frame(4, "amber"), zoo_gate_frame(19, "amber")]


# --------------------------------------------------------------------------------------
# Fire.

def heat(field, cx, base, width, height, t, steps=6, seed=0.0):
    """Adds one tongue of a roaring fire rooted at (cx, base) to a heat field (the
    hottest tongue wins each pixel). Frame t of a loop of `steps`."""
    ph = 2 * math.pi * t / steps
    for y in range(max(0, int(base - height - 1)), int(base) + 1):
        h = (base - y - 0.2) / height
        if h < -0.05:
            continue
        sway = math.sin(h * 5.0 - ph + seed) * 1.8 * h
        ripple = 0.9 * math.sin(h * 10.0 - ph * 2 + seed * 2.3) * h
        shape = max(0.0, 1 - h) ** 0.65 * (0.78 + 0.3 * math.sin(math.pi * min(1.0, h * 1.5)))
        hw = width / 2 * shape + ripple
        if hw <= 0.25:
            continue
        for x in range(24):
            d = abs(x + 0.5 - cx - sway)
            if d <= hw:
                v = 1 - d / hw - h * 0.55
                field[x, y] = max(v, field.get((x, y), -9))


def burn(c, tongues, t, steps=6):
    """Paints the fire: a white-hot heart, yellow, orange and a red skin, with licks
    torn free above each tongue. `tongues` are (cx, base, width, height, phase, seed)."""
    field = {}
    for cx, base, width, height, shift, seed in tongues:
        heat(field, cx, base, width, height, (t + shift) % steps, steps, seed)
    for (x, y), v in field.items():
        colour = "W" if v > 0.48 else "Y" if v > 0.2 else "O" if v > -0.12 else "R"
        c.put(x, y, colour)
    cx, base, width, height, shift, seed = max(tongues, key=lambda f: f[3])
    for k in range(2):
        a = ((t + k * steps // 2) % steps) / steps
        y = base - height * (0.72 + 0.36 * a)
        x = cx + (2.6 if k else -2.2) * math.cos(seed + k * 2 + a * 3)
        if y >= 0:
            if a < 0.45:
                c.disc(x, y + 1, 1.2, "O")
                c.put(int(x), int(y), "Y")
            else:
                c.put(int(x), int(y), "O" if a < 0.75 else "R")
                if a < 0.75:
                    c.put(int(x), int(y) + 1, "R")


def embers(c, t, spots):
    for k, (x, y) in enumerate(spots):
        step = (t * 2 + k * 3) % 8
        yy = y - step
        if yy >= 0 and c.get(x + (step // 3) % 2, yy) == ".":
            c.put(x + (step // 3) % 2, yy, "Y" if step < 3 else "O" if step < 6 else "R")


def tiki_torch():
    frames = []
    for t in range(6):
        c = Cv(16, 32)
        # The bamboo pole with its bindings.
        pole = Cv(16, 32)
        for y in range(19, 32):
            pole.put(6, y, "S")
            pole.put(7, y, "N")
            pole.put(8, y, "N")
            pole.put(9, y, "n")
        for y in (22, 28):
            pole.hline(6, 9, y, "n")
            pole.hline(6, 8, y - 1, "S")
        pole.rect(5, 30, 10, 31, "n")
        pole.outline("K")
        c.stamp(pole)
        # The woven basket with an iron rim.
        c.art("""
        KKKKKKKKKKKK
        KLLDDDDDDDDK
        KKKKKKKKKKKK
        .KSNSNSNSNK.
        .KNnNnNnNnK.
        ..KSNSNSNK..
        ..KNnNnNnK..
        ...KKKKKK...
        """, 2, 13)
        fire = Cv(16, 32)
        burn(fire, [(8.0, 14, 11.5, 14.0, 0, 0.7)], t)
        fire.outline("M", skip="YOW")
        embers(fire, t, [(3, 7), (12, 9), (10, 4)])
        c.stamp(fire.shift(0, 0))
        c.hline(3, 12, 14, "L")
        c.pts("O", (5, 14), (9, 14))
        c.pts("Y", (7, 14), (8, 14))
        frames.append(c)
    return frames


def brazier():
    frames = []
    for t in range(6):
        c = Cv(16, 16)
        fire = Cv(16, 16)
        burn(fire, [(4.8, 10, 7.0, 7.0, 0, 2.1), (11.2, 10, 7.0, 6.5, 3, 4.4), (8.0, 10, 9.5, 10.5, 1, 0.3)], t)
        fire.outline("M", skip="YOW")
        embers(fire, t, [(2, 6), (13, 5)])
        c.stamp(fire)
        c.art("""
        KKKKKKKKKKKKKKKK
        KLLLLLLDDDDDDDDK
        .KDOODDYYDDOODK.
        .KDDDDDDDDDDDDK.
        ..KKDDDDDDDDKK..
        ...KDKKKKKKDK...
        ..KDK......KDK..
        ..KK........KK..
        """, 0, 8)
        glow = ["O", "Y", "O", "R", "O", "Y"][t]
        c.pts(glow, (3, 10), (4, 10), (11, 10), (12, 10))
        c.pts("W" if t % 2 else "Y", (7, 10), (8, 10))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The tour jeep, 64x32, facing right: two frames rolling, two parked with its hazards.

def jeep_wheel(c, cx, cy, spin):
    c.disc(cx, cy, 7.6, "K")
    c.disc(cx, cy, 6.6, "D")
    c.disc(cx, cy, 5.4, "K")
    c.disc(cx, cy, 3.6, "L")
    c.disc(cx + 0.3, cy + 0.3, 2.6, "D")
    spokes = [(0, -3), (0, 2), (-3, 0), (2, 0)] if spin == 0 else [(-2, -2), (1, 1), (-2, 1), (1, -2)]
    for dx, dy in spokes:
        c.put(int(cx) + dx, int(cy) + dy, "W")
    c.rect(cx - 1, cy - 1, cx, cy, "Y")
    # Tread.
    for k in range(8):
        a = k * math.pi / 4 + spin * math.pi / 8
        c.put(int(cx + math.cos(a) * 6.2), int(cy + math.sin(a) * 6.2), "L" if k % 2 else "K")


def jeep(spin, bob, lamps):
    c = Cv(64, 32)
    b = Cv(64, 32)
    # The spare on the tailgate.
    b.ellipse(4.5, 15.5, 3.8, 6.6, "D")
    b.ellipse(4.5, 15.5, 1.8, 3.6, "L")
    # The tub and the long bonnet.
    b.poly([(7, 13), (40, 13), (42, 15), (55, 15), (60, 17), (61, 24), (7, 24)], "Y")
    b.rect(7, 22, 61, 24, "O")
    b.hline(8, 39, 14, "W")
    b.hline(43, 55, 16, "W")
    b.hline(7, 61, 25, "n")
    # Jungle stripes.
    for x0 in (12, 17, 46):
        for k in range(8):
            b.pts("g", (x0 + k // 2, 15 + k), (x0 + k // 2 + 1, 15 + k))
    b.poly([(33, 15), (37, 15), (35, 19)], "g")
    # The door and its badge.
    b.vline(24, 14, 23, "n")
    b.vline(40, 14, 23, "n")
    b.rect(25, 16, 39, 22, "g")
    b.frame(25, 16, 39, 22, "G")
    b.art("""
    WWWWW
    ...W.
    ..W..
    .W...
    WWWWW
    """, 26, 17)
    text(b, 32, 17, "OO", "W")
    b.pts("K", (38, 15), (37, 15))
    # Grille, headlight, bumpers, tail lamp.
    for y in (18, 20, 22):
        b.hline(57, 60, y, "n")
    b.rect(58, 15, 61, 17, "W")
    b.pts("L", (61, 17), (60, 17))
    b.rect(60, 23, 63, 25, "D")
    b.hline(60, 63, 23, "L")
    b.rect(5, 23, 7, 25, "D")
    b.rect(7, 16, 8, 18, "R")
    # Seats and the wheel.
    for x in (15, 29):
        b.rect(x, 8, x + 4, 12, "M")
        b.hline(x + 1, x + 3, 8, "R")
    b.line(38, 12, 36, 9, "K", 1)
    b.pts("D", (35, 8), (36, 8), (37, 9), (34, 9))
    # The roll cage.
    b.path([(10, 13), (13, 3), (33, 3), (39, 13)], "D", 2)
    b.line(23, 4, 23, 12, "D", 2)
    b.hline(13, 33, 2, "L")
    # The windscreen.
    b.poly([(41, 5), (44, 5), (47, 13), (42, 13)], "C")
    b.line(41, 4, 42, 13, "D")
    b.line(45, 4, 48, 13, "D")
    b.hline(41, 45, 4, "L")
    b.pts("W", (43, 7), (44, 8), (43, 8))
    # The lamp bar.
    for x, v in ((16, "O"), (21, "R"), (26, "O")):
        lit = lamps and v
        b.rect(x, 0, x + 2, 1, v)
        if lamps:
            b.put(x + 1, 0, "W" if v == "O" else "Y")
    b.outline("K")
    # Mudguards.
    for cx in (17, 49):
        b.ellipse(cx, 24.5, 10.0, 8.6, "K")
        b.ellipse(cx, 24.5, 9.0, 7.6, "n")
        b.rect(cx - 10, 26, cx + 10, 31, ".")
    c.stamp(b.shift(0, bob))
    for cx in (17, 49):
        jeep_wheel(c, cx, 24.5, spin)
    if lamps:
        c.pts("Y", (62, 14), (63, 13), (63, 16), (62, 18))
    return c


def tour_jeep():
    return [jeep(0, 0, False), jeep(1, 1, False), jeep(0, 0, False), jeep(0, 0, True)]


# --------------------------------------------------------------------------------------
# Pterodactyl, 32x16, facing right: glide, wings up, wings down.

def ptero(pose):
    """A slate-winged pterosaur: red crest swept back, long gold beak."""
    c = Cv(32, 16)
    far = Cv(32, 16)
    wing = Cv(32, 16)
    if pose == 0:
        far.poly([(18, 7), (21, 3), (28, 0), (26, 3), (27, 3), (23, 5), (22, 8)], "D")
        shape = [(18, 7), (11, 4), (1, 3), (4, 5), (5, 8), (8, 7), (10, 11), (13, 9), (16, 12), (19, 9)]
        bone = [(18, 7), (11, 4), (1, 3)]
        ribs = [((11, 5), (10, 10)), ((7, 5), (5, 7))]
    elif pose == 1:
        far.poly([(19, 7), (20, 2), (26, 0), (24, 2), (25, 3), (22, 4), (22, 7)], "D")
        shape = [(18, 7), (14, 2), (6, 0), (8, 3), (6, 5), (10, 6), (9, 9), (13, 8), (16, 11), (19, 9)]
        bone = [(18, 7), (14, 2), (6, 0)]
        ribs = [((14, 3), (10, 8)), ((10, 2), (8, 4))]
    else:
        far.poly([(19, 8), (24, 11), (29, 12), (25, 10), (23, 7)], "D")
        shape = [(18, 8), (11, 10), (4, 15), (8, 13), (9, 15), (12, 12), (15, 14), (16, 11), (19, 10)]
        bone = [(18, 8), (11, 10), (4, 15)]
        ribs = [((12, 10), (12, 11)), ((8, 12), (8, 13))]
    far.outline("K")
    c.stamp(far)
    wing.poly(shape, "D")
    for a, b in ribs:
        wing.line(a[0], a[1], b[0], b[1], "L")
    wing.path(bone, "L", 1)
    wing.outline("K")
    c.stamp(wing)
    body = Cv(32, 16)
    # Tail, body, neck, crest and beak.
    body.line(9, 11, 13, 9, "N")
    body.pts("R", (8, 12), (8, 11))
    body.ellipse(17.0, 9.0, 4.4, 2.2, "N")
    body.hline(15, 20, 10, "S")
    body.taper([(19.5, 8.5), (22.5, 7.0)], [1.7, 1.3], "N")
    body.ellipse(23.5, 6.5, 2.7, 2.3, "N")
    body.poly([(22, 4), (16, 1), (21, 5), (23, 5)], "R")
    body.pts("O", (19, 3), (20, 3), (21, 4))
    body.poly([(25, 6), (27, 6), (31, 9), (25, 8)], "Y")
    body.hline(25, 29, 8, "O")
    body.pts("W", (23, 5))
    body.pts("K", (24, 5), (24, 6))
    body.outline("K")
    c.stamp(body)
    # Talons.
    c.pts("S", (14, 12), (17, 12))
    c.pts("K", (13, 12), (14, 13), (16, 12), (17, 13))
    return c


def pterodactyl():
    return [ptero(0), ptero(1), ptero(2)]


# --------------------------------------------------------------------------------------
# Compy, 16x16: a snappy little biped, four-step run.

COMPY_UPPER = """
.........KKKK...
........KOGGGKK.
........KGGWKGGK
K.......KGGGGGGK
GK......KGGKKKK.
KGK....KgGSK....
.KGK..KgGGSKK...
..KGKKGGGSSKGK..
...KGGgGgSSK.K..
....KGGGGSSK....
.....KKGGKK.....
"""

COMPY_LEGS = [
    """
    ....KggKKGK.....
    ...KgK...KGK....
    ..KgK.....KGK...
    ..KKK.....KSSK..
    """,
    """
    ......KgGK......
    ......KgGK......
    .....KgKGGK.....
    .....KK.KSSK....
    """,
    """
    ....KGGKKgK.....
    ...KGK...KgK....
    ..KGK.....KgK...
    ..KSSK....KKK...
    """,
    """
    ......KGgK......
    .....KGKgK......
    .....KGKKgK.....
    .....KSSKKK.....
    """,
]


def compy():
    frames = []
    for f in range(4):
        c = Cv(16, 16)
        bob = f % 2
        c.art(COMPY_LEGS[f], 0, 12)
        upper = art(COMPY_UPPER, 16, 11)
        if f in (1, 3):
            # Jaws snapping.
            upper.hline(12, 14, 4, "R")
            upper.pts("K", (12, 5), (13, 5), (14, 5), (15, 4))
        if f in (2, 3):
            # The tail whipping up.
            for x, y in ((0, 3), (0, 4), (1, 4), (0, 5), (1, 5), (2, 5)):
                upper.put(x, y, ".")
            upper.art("""
            K...
            GK..
            KGK.
            """, 0, 4)
        c.stamp(upper, 0, 1 + bob)
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# The bronto, 64x64, facing right, feet on the floor: munching at a high branch, then
# swinging its neck down to graze.

def bronto_frame(head, mouth, sprig, sway):
    c = Cv(64, 64)
    hx, hy = head
    far = Cv(64, 64)
    for x in (16, 34):
        far.rect(x, 50, x + 5, 62, "g")
        far.rect(x - 1, 61, x + 6, 63, "g")
    far.outline("K")
    c.stamp(far)
    b = Cv(64, 64)
    # Tail, trailing to the ground and flicking.
    b.taper([(1.0, 60.0 - sway * 3), (6.0, 58.0 - sway), (10.0, 50.0), (18.0, 45.0)], [0.6, 1.8, 3.6, 7.0], "G")
    # The great round back.
    b.ellipse(26.0, 45.0, 17.5, 11.5, "G")
    # The neck from the shoulders to the head.
    sx, sy = 38.0, 43.0
    mx = (sx + hx) / 2 + (8.0 if hy > 34 else 3.0)
    my = (sy + hy) / 2 + (-9.0 if hy > 34 else 2.0)
    pts, radii = [], []
    for i in range(13):
        t = i / 12
        x = (1 - t) ** 2 * sx + 2 * (1 - t) * t * mx + t ** 2 * hx
        y = (1 - t) ** 2 * sy + 2 * (1 - t) * t * my + t ** 2 * hy
        pts.append((x, y))
        radii.append(6.4 - 3.9 * min(1.0, t * 1.25))
    neck = Cv(64, 64)
    neck.taper(pts, radii, "G")
    # The legs.
    for x in (22, 40):
        b.rect(x, 48, x + 6, 62, "G")
        b.rect(x - 1, 61, x + 7, 63, "G")
    # Shading: dark underside and legs' far edge, pale belly.
    b.rim("G", dark="g")
    neck.rim("G", dark="g")
    for y in range(50, 56):
        for x in range(14, 40):
            if b.get(x, y) in ("G", "g") and y >= 52 + ((x - 27) ** 2) // 40 and not (22 <= x <= 28):
                b.put(x, y, "S")
    # Pale throat along the neck.
    for (x, y), r in zip(pts[2:], radii[2:]):
        ox, oy = (r * 0.55, r * 0.35) if hy <= 34 else (r * 0.1, r * 0.75)
        if neck.get(int(x + ox), int(y + oy)) != ".":
            neck.put(int(x + ox), int(y + oy), "S")
    # Back spots.
    for x, y, r in ((18, 38, 2.2), (26, 36, 2.8), (34, 39, 1.8), (12, 45, 1.4), (22, 43, 1.2), (30, 43, 1.1)):
        b.disc(x, y, r, "g")
    for x, y in ((19, 35), (25, 34), (28, 34), (15, 39), (32, 37)):
        b.put(x, y, "S")
    for (x, y), r in zip(pts[2:-2:3], radii[2:-2:3]):
        neck.disc(x - r * 0.5, y - r * 0.2, 1.1, "g")
    # Toenails.
    for x in (22, 40):
        for k in (0, 3, 6):
            b.pts("S", (x + k, 62), (x + k + 1, 62))
    b.outline("K")
    c.stamp(b)
    # The neck: edged where it crosses the body, grown out of the shoulder.
    edged = neck.copy().outline("K")
    for y in range(64):
        for x in range(64):
            v = edged.g[y][x]
            near = math.hypot(x - sx, y - sy)
            over = c.g[y][x] not in (".", "K")
            if v == "." or (v == "K" and near < 11.5 and over):
                continue
            c.g[y][x] = "G" if v == "g" and near < 10.0 and over else v
    # The head: a blunt snout, a happy eye, the chewing jaw.
    h = Cv(64, 64)
    h.ellipse(hx + 1.0, hy - 0.5, 5.0, 3.8, "G")
    h.ellipse(hx + 5.0, hy + 0.5, 4.2, 2.8, "G")
    h.rim("G", dark="g")
    drop = {0: 0, 1: 2, 2: 3}[mouth]
    if mouth:
        h.poly([(hx, hy + 2), (hx + 8, hy + 2), (hx + 7, hy + 2 + drop), (hx + 2, hy + 3 + drop)], "M")
        h.hline(hx + 1, hx + 6, hy + 3 + drop, "S")
    else:
        h.hline(hx + 2, hx + 8, hy + 2, "g")
    h.pts("W", (hx, hy - 3), (hx + 1, hy - 3), (hx, hy - 2))
    h.pts("K", (hx + 1, hy - 2), (hx + 1, hy - 1))
    h.pts("K", (hx + 7, hy - 1))
    h.pts("S", (hx - 2, hy - 3), (hx + 5, hy - 2))
    h.outline("K")
    c.stamp(h)
    # A frond in its jaws, hanging and wagging as it chews.
    if sprig:
        s = Cv(64, 64)
        lx, ly = hx + 6, hy + 2
        tip = (lx + 5, ly + 5 + sprig * 2)
        s.line(lx, ly, tip[0], tip[1], "N")
        for k, (dx, dy) in enumerate(((1, 1), (3, 3), (5, 5 + sprig * 2 - 2))):
            x, y = lx + dx, ly + dy + (sprig - 1) * k // 2
            s.poly([(x, y), (x + 3, y - 2), (x + 4, y - 1), (x + 1, y + 1)], "g")
            s.poly([(x, y), (x - 2, y + 3), (x - 1, y + 4), (x + 1, y + 1)], "g")
            s.pts("Y", (x + 2, y - 1))
        s.outline("K")
        c.stamp(s)
        c.hline(hx + 4, hx + 7, hy + 2, "N")
    if mouth and hy < 40:
        c.pts("g", (hx + 9, hy + 12), (hx + 6, hy + 14))
        c.pts("Y", (hx + 10, hy + 10))
    if hy > 40:
        # Grazing: a tuft of grass under its nose.
        g = Cv(64, 64)
        for x, h in ((54, 5), (57, 8), (60, 6), (62, 3)):
            g.line(x, 63, x + (1 if x % 2 else -1), 63 - h + (mouth > 0), "g")
        g.outline("K")
        c.under(g)
    return c


def bronto():
    return [
        bronto_frame((48, 9), 0, 1, 0),
        bronto_frame((48, 9), 1, 2, 0),
        bronto_frame((49, 13), 0, 1, 1),
        bronto_frame((51, 27), 0, 0, 1),
        bronto_frame((50, 52), 2, 0, 0),
        bronto_frame((50, 51), 0, 1, 1),
        bronto_frame((51, 35), 1, 2, 0),
        bronto_frame((49, 18), 0, 1, 0),
    ]


# --------------------------------------------------------------------------------------
# A macaw on its branch, 16x16.

def parrot():
    frames = []
    for f in range(4):
        c = Cv(16, 16)
        branch = Cv(16, 16)
        branch.rect(0, 13, 15, 14, "N")
        branch.hline(0, 15, 13, "S")
        branch.pts("G", (1, 12), (2, 11), (1, 11), (14, 15), (13, 15))
        branch.outline("K")
        c.stamp(branch)
        p = Cv(16, 16)
        bob = 1 if f == 1 else 0
        # The long tail.
        p.taper([(2.5, 15.0), (5.5, 11.0)], [0.5, 1.4], "B")
        p.line(2, 15, 5, 11, "R")
        p.ellipse(7.5, 8.5, 2.9, 4.0, "R")
        p.ellipse(9.0, 4.5 + bob, 3.0, 2.8, "R")
        p.pts("W", (10, 3 + bob), (11, 4 + bob), (10, 4 + bob), (9, 4 + bob))
        p.pts("K", (10, 4 + bob))
        # The hooked beak.
        p.art("""
        YY.
        SSY
        .SS
        .K.
        """, 12, 3 + bob)
        if f < 2:
            p.ellipse(6.3, 9.3, 2.0, 3.2, "B")
            p.line(5, 8, 7, 8, "Y")
            p.pts("C", (6, 10), (5, 11))
        p.outline("K")
        c.stamp(p)
        if f >= 2:
            w = Cv(16, 16)
            if f == 2:
                w.poly([(7, 8), (1, 0), (2, 5), (4, 9)], "B")
                w.line(6, 7, 2, 2, "Y")
                w.line(3, 5, 1, 1, "C")
            else:
                w.poly([(7, 8), (0, 9), (3, 12), (7, 11)], "B")
                w.line(6, 9, 2, 10, "Y")
                w.line(4, 12, 1, 10, "C")
            w.outline("K")
            c.stamp(w)
        c.pts("D", (7, 13), (9, 13))
        frames.append(c)
    return frames


# --------------------------------------------------------------------------------------
# Coconuts, 16x32, anchor at the stalk: hanging, and shaken loose.

def nut(c, cx, cy, r=4.2):
    c.disc(cx, cy, r + 1, "K")
    c.disc(cx, cy, r, "n")
    c.disc(cx - 0.6, cy - 0.7, r - 1.1, "N")
    c.disc(cx - r * 0.4, cy - r * 0.45, 1.1, "S")
    c.put(int(cx - r * 0.5), int(cy - r * 0.55), "W")
    c.pts("K", (int(cx + 1), int(cy)), (int(cx + 2), int(cy + 1)), (int(cx), int(cy + 2)))


def frond(c, points, colour, light):
    leaf = Cv(16, 32)
    leaf.taper(points, [1.9] * (len(points) - 1) + [0.4], colour)
    leaf.path(points, light, 1)
    leaf.outline("K")
    c.stamp(leaf)


def coconut():
    hang = Cv(16, 32)
    frond(hang, [(8, 3), (3, 3), (0, 8)], "g", "G")
    frond(hang, [(8, 3), (13, 3), (15.5, 9)], "g", "G")
    frond(hang, [(8, 2), (4, 7), (3, 12)], "g", "G")
    stem = Cv(16, 32)
    stem.rect(7, 0, 8, 9, "N")
    stem.vline(7, 0, 9, "S")
    stem.outline("K")
    hang.stamp(stem)
    nut(hang, 4.8, 14.0)
    nut(hang, 11.4, 14.5)
    nut(hang, 8.2, 20.6, 5.0)
    hang.rect(5, 7, 11, 9, "g")
    hang.hline(5, 11, 7, "G")
    hang.frame(4, 6, 12, 10, "K")
    hang.pts("G", (6, 10), (10, 10))
    shaken = Cv(16, 32)
    frond(shaken, [(8, 2), (3, 1), (0, 3)], "g", "G")
    frond(shaken, [(8, 2), (13, 1), (15.5, 4)], "g", "G")
    stub = Cv(16, 32)
    stub.rect(7, 0, 8, 4, "N")
    stub.vline(7, 0, 4, "S")
    stub.outline("K")
    shaken.stamp(stub)
    # The stalk snapped, the bunch dropping apart.
    shaken.pts("S", (6, 5), (9, 6), (7, 7), (8, 6))
    nut(shaken, 4.2, 15.5)
    nut(shaken, 11.8, 14.0)
    nut(shaken, 8.4, 23.0, 5.0)
    for x, y in ((6, 20), (7, 21), (8, 22), (7, 23), (9, 24), (9, 25)):
        shaken.put(x, y, "W" if y % 2 else "S")
    for x, y0, y1 in ((2, 8, 10), (13, 7, 9), (10, 9, 11), (6, 9, 10)):
        shaken.vline(x, y0, y1, "S")
        shaken.put(x, y0 - 1, "W")
    shaken.pts("N", (1, 22), (14, 21), (2, 27), (14, 27))
    shaken.pts("S", (0, 24), (15, 24))
    return [hang, shaken]
