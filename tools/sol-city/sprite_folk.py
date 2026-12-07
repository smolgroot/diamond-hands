"""Sol City's wassies, all on sol-life: the three who talk (lifeguard, DJ, surfer) with
their portraits, the street folk, the sunbather, the volleyball match and the dancer.
The head, bill, half-lidded eye and white feet are the series' wassie."""

from sprite_kit import Cv, art

# --------------------------------------------------------------------------------------
# The wassie's head, facing right, rows 0-14 of a 32 px frame. T/G/g are its coat,
# Y the sunlit stripe down its back.

HEAD = """
..............KKKKK.............
............KKGGGGGGK...........
...........KYYGGTTTGGK..........
..........KYYGGTTTTTGGK.........
.........KYYgTTTTTTTTGGK........
.........KYYgTTKKKKKKTTK........
........KYYgTTKKKKKKKKTK.KKK....
........KYYgTTKWWWWWWKTKKWWK....
........KYYgTTTKKKKKKKKKKKKK....
........KYTTTTTTTTKKWWWWWKK.....
........KYTTTTTTKKKWWWWWWWWK....
........KYTTTTTTKKWWWWWWWWWWWK..
........KYTTTTTTKKLWWWWWWWWLLK..
........KgTTTTTTKKKKLLLLLLLKK...
.........KgggTTTTTKKKKKKKK......
"""

OPEN_BILL = """
........KYTTTTTTKKWWWWWWWWWWWK..
........KYTTTTTTKKKLLLLLLLLLKK..
........KgTTTTTTKMMMMRRMMKKK....
.........KgggTTTTKWWWWWWWK......
..................KKKKKKK.......
"""

COATS = {
    "teal": {},
    "pink": {"g": "M", "T": "P", "G": "S", "Y": "W"},
    "gold": {"g": "O", "T": "Y", "G": "S", "Y": "W"},
    "aqua": {"g": "B", "T": "C", "G": "W", "Y": "W"},
    "lilac": {"g": "D", "T": "L", "G": "W", "Y": "P"},
}

FEET = """
...KLLLK...KLLLK....
..KWWWWLK.KLWWWWK...
..KWWWWWK.KWWWWWK...
...KKKKK...KKKKK....
"""


def head(c, x=0, y=0, coat="teal", talk=False):
    swap = COATS[coat]
    c.art(HEAD, x, y, swap)
    if talk:
        c.art(OPEN_BILL, x, y + 11, swap)


# --------------------------------------------------------------------------------------
# The three who talk: 32x32, four frames each (two breathing, two talking).

def lifeguard(bob, talk, gesture):
    c = Cv(32, 32)
    # The red rescue tube slung behind, nose down.
    c.taper([(5.0, 13.0), (5.0, 27.0)], [2.4, 2.9], "R")
    c.vline(4, 13, 26, "P")
    c.hline(3, 7, 17, "W")
    c.hline(3, 7, 23, "W")
    c.outline("K")
    body = Cv(32, 32)
    # Legs, red trunks, white vest with the red cross.
    body.art(FEET, 8, 28)
    for x in (12, 19):
        body.rect(x, 25, x + 2, 27, "T")
        body.vline(x, 25, 27, "g")
        body.pts("K", (x - 1, 25), (x - 1, 26), (x - 1, 27), (x + 3, 25), (x + 3, 26), (x + 3, 27))
    body.art("""
    .KWWWWWWWWWK..
    KWWWWRRWWWWWK.
    KWWWWRRWWWWWK.
    KWWRRRRRRWWWK.
    KLWRRRRRRWWLK.
    KLLWWRRWWWLLK.
    KLLWWRRWWLLLK.
    KYYYYYYYYYYYK.
    KRRRRRRRRRRRK.
    KRRRRRRRRRRRK.
    KRRMKKKKKRRMK.
    KMMMK...KMMMK.
    """, 9, 14 + bob)
    c.stamp(body)
    head(c, 0, bob, "teal", talk)
    # The red visor, and zinc on the bill.
    c.art("""
    .....KKKKKKK.....
    ...KKRRRRRRRKK...
    ..KRPPRRRRRRRRK..
    ..KMMMMMMMMMMMKKKKK
    ..KKKKKKKKKKKRRRRRK
    ..............KKKKK
    """, 9, bob - 0)
    c.pts("W", (15, 2 + bob), (16, 2 + bob), (14, 2 + bob))
    c.pts("C", (23, 9 + bob), (24, 9 + bob), (25, 10 + bob))
    # The whistle on its cord.
    c.line(18, 15 + bob, 20, 17 + bob, "K")
    c.art("""
    KKK.
    KYWK
    KOOK
    .KK.
    """, 19, 17 + bob)
    # The near arm: resting on the hip, or waving while it talks.
    if gesture:
        c.art("""
        ......KKK.
        .....KGTTK
        .....KTTTK
        ....KTTKK.
        ...KTTK...
        .KKTTK....
        KTTTK.....
        KgTK......
        .KK.......
        """, 20, 13 + bob)
    else:
        c.art("""
        KKK....
        KTTK...
        .KTTK..
        ..KTTK.
        ..KTTGK
        .KTTGGK
        .KgGKK.
        ..KK...
        """, 19, 17 + bob)
    return c


def dj(bob, talk, gesture):
    c = Cv(32, 32)
    c.art(FEET, 8, 28)
    # Pink high-tops over the feet.
    c.art("""
    .KPPPK.....KPPPK
    KWPPPPK...KWPPPPK
    """, 9, 28)
    # Wide dark trousers and the violet bomber with aqua trim.
    c.art("""
    ..KKKKKKKKKK...
    .KMMMMCWMMMMK..
    KMMMMMCWMMMMMK.
    KMPMMMCWMMMMPK.
    KMPMMMCWMMMPPK.
    KMMMMMCWMMMMMK.
    .KMMMMCWMMMMK..
    .KCCCCCCCCCCK..
    .KDDDDDDDDDDK..
    .KDDDDKKDDDDK..
    .KDDDK..KDDDK..
    .KDDDK..KDDDK..
    .KKKK....KKKK..
    """, 9, 15 + bob)
    head(c, 0, bob, "teal", talk)
    # A gold chain.
    for i, (x, y) in enumerate([(12, 15), (13, 16), (14, 17), (15, 18), (16, 19), (17, 18), (18, 17), (19, 16), (20, 15)]):
        c.put(x, y + bob, "Y" if i % 2 == 0 else "O")
    c.rect(15, 19 + bob, 17, 20 + bob, "Y")
    c.put(16, 19 + bob, "W")
    # Snapback and the big headphones.
    c.art("""
    ......KKKKKK......
    ....KKBBBBBBKK....
    ...KBCCBBBBBBBK...
    ..KBBBBBBBBBBBBK..
    ..KKKKKKKKKKKKKK..
    """, 9, bob)
    c.pts("Y", (18, 2 + bob), (19, 2 + bob), (18, 3 + bob))
    c.art("""
    ...KKKKKK.
    ..KPPPPPPK
    .KKKKKKKKK
    .KCCK.....
    KPPPPK....
    KPCCPPK...
    KPCWCPK...
    KPCCCPK...
    KMPPPMK...
    .KMMMK....
    ..KKK.....
    """, 8, 2 + bob)
    if gesture:
        # One wing up, pumping.
        c.art("""
        ....KKK
        ...KGTTK
        ...KTTKK
        ..KMMK..
        .KMMK...
        KMMK....
        KMK.....
        """, 21, 12 + bob)
        c.pts("Y", (29, 9 + bob), (27, 8 + bob), (30, 12 + bob))
    # The record in the other wing.
    c.disc(25.5, 21.5 + bob, 5.8, "L")
    c.disc(25.5, 21.5 + bob, 5.0, "K")
    c.ring(25.5, 21.5 + bob, 3.9, 0.8, "D")
    c.disc(25.5, 21.5 + bob, 2.2, "Y" if not gesture else "P")
    c.put(25, 21 + bob, "K")
    c.pts("W", (22, 18 + bob), (23, 17 + bob), (28, 25 + bob))
    c.art("""
    .KKKK.
    KMGTTK
    KMTTgK
    .KKKK.
    """, 18, 21 + bob)
    return c


def surfer(bob, talk, gesture):
    c = Cv(32, 32)
    # The board stood on its tail behind it.
    board = Cv(32, 32)
    board.taper([(5.5, 4.0), (5.0, 10.0), (4.8, 17.0), (5.0, 24.0), (5.5, 29.0)], [1.0, 3.2, 4.0, 3.4, 1.8], "Y")
    for y in range(32):
        for x in range(32):
            if board.g[y][x] == "Y":
                if 11 <= y <= 13 or 21 <= y <= 22:
                    board.g[y][x] = "P"
                elif y in (14, 20):
                    board.g[y][x] = "W"
                elif 15 <= y <= 19:
                    board.g[y][x] = "C"
    board.vline(5, 4, 30, "W")
    board.pts("R", (1, 27), (1, 28), (2, 28), (2, 29))
    board.outline("K")
    c.stamp(board)
    # Bare chest, floral board shorts.
    c.art(FEET, 8, 28)
    for x in (12, 19):
        c.rect(x, 25, x + 2, 27, "T")
        c.vline(x, 25, 27, "g")
        c.pts("K", (x - 1, 25), (x - 1, 26), (x - 1, 27), (x + 3, 25), (x + 3, 26), (x + 3, 27))
    c.art("""
    ..KKKKKKKKKK..
    .KTTTGGGGTTTK.
    KTTTGGGGGGTTTK
    KgTTGGWGGGTTTK
    KgTTTGGGGTTTgK
    .KgTTTTTTTTgK.
    .KgTTTTTTTTgK.
    .KOOOOOOOOOOK.
    .KCCPCCCCWCCK.
    .KCPWPCCWPWCK.
    .KCCPCKKCWCBK.
    .KBBBK..KBBBK.
    .KKKK....KKKK.
    """, 9, 15 + bob)
    head(c, 0, bob, "teal", talk)
    # A sun-bleached mop.
    c.art("""
    ..K.....K..K....
    .KYK.KKKYKKYK...
    .KYYKYYWYYYYKK..
    KOYYYYWWYYYYYYK.
    KOYYYYYYYYOYYOYK
    KOOYYOOOOOOKOKOK
    .KOOKKKKKKK.K.K.
    ..KOK...........
    ...K............
    """, 7, bob - 0)
    # Shell necklace.
    c.pts("W", (13, 16 + bob), (15, 17 + bob), (17, 18 + bob), (19, 17 + bob))
    c.pts("S", (14, 17 + bob), (16, 18 + bob), (18, 18 + bob))
    if gesture:
        # The shaka.
        c.art("""
        .K....K.
        KGK..KGK
        KTKKKKTK
        .KTTTTK.
        .KTTTgK.
        ..KTTK..
        ..KTTK..
        .KTTK...
        KTTK....
        KKK.....
        """, 22, 11 + bob)
        c.pts("Y", (30, 8 + bob), (21, 9 + bob))
    else:
        c.art("""
        KKK....
        KTTK...
        .KTTK..
        ..KTTK.
        ..KTTTK
        ...KGGK
        ...KKK.
        """, 20, 17 + bob)
    return c


def npc():
    frames = []
    for who in (lifeguard, dj, surfer):
        frames += [who(0, False, False), who(1, False, False), who(0, True, True), who(0, False, True)]
    return frames


# --------------------------------------------------------------------------------------
# Portraits, 32x32, facing left into the dialogue box: shut, talking.

def portrait_head(talk):
    c = Cv(32, 32)
    # The dome over its shoulders.
    c.ellipse(19.0, 15.0, 11.0, 12.5, "T")
    c.rect(10, 15, 27, 23, "T")
    c.poly([(11, 22), (27, 22), (31, 27), (31, 31), (8, 31), (8, 27)], "T")
    c.rim("T", light="G", dark="g")
    # The sunlit stripe down the back of the head.
    for y in range(5, 23):
        x = 31
        while x > 8 and c.get(x, y) == ".":
            x -= 1
        c.put(x - (1 if y > 8 else 0), y, "Y")
        if 7 < y < 21:
            c.put(x - 2, y, "Y")
    c.pts("G", (16, 5), (17, 4), (18, 4), (19, 4), (15, 6))
    c.pts("W", (17, 5))
    c.outline("K")
    # The half-lidded eye: a heavy black lid over a sliver of white.
    c.art("""
        ..KKKKKKKKK..
        .KKKKKKKKKKK.
        KKKKKKKKKKKKK
        KKWWWKKWWWWKK
        .KWWWKKWWWKK.
        ..KKKKKKKKK..
    """, 9, 10)
    c.hline(11, 20, 8, "g")
    # The bill, sticking out to the left.
    if not talk:
        c.art("""
        .....KKKKKKKKKKKK.
        ..KKKWWWWWWWWWWWKK
        .KWWWWWKWWWWWWWWWK
        KWWWWWWWWWWWWWWWWK
        KWWWWWWWWWWWWWWWLK
        KLLLLLLLLLLLLLLLLK
        .KKKKKKKKKKKKKKKK.
        ...KLLLLLLLLLLLK..
        ....KKKKKKKKKKK...
        """, 1, 17)
    else:
        c.art("""
        .....KKKKKKKKKKKK.
        ..KKKWWWWWWWWWWWKK
        .KWWWWWKWWWWWWWWWK
        KWWWWWWWWWWWWWWWLK
        KLLLLLLLLLLLLLLLLK
        .KKKKKKKKKKKKKKKK.
        ..KMMMMMMMMMMMMMK.
        ..KMMMMRRRRMMMMMK.
        ...KMRRRPPRRRMMK..
        ...KWWWWWWWWWWWK..
        ....KWWWWWWWLLK...
        .....KKKKKKKKK....
        """, 1, 16)
    return c


def portrait_lifeguard(talk):
    c = portrait_head(talk)
    # The red visor and its white cross, zinc on the bill, the whistle strap.
    c.art("""
    ..........KKKKKKKKK.....
    ........KKRRRRRRRRRKK...
    ......KKRPPPRRRRRRRRRK..
    .....KRRPPRRRRWWRRRRRRK.
    .....KRRRRRRWWWWWWRRRRRK
    .....KRRRRRRRRWWRRRRRRRK
    ....KKMMMMMMMMMMMMMMMMMK
    KKKKRRRRRRRRRRRKKKKKKKKK
    KRRRRRRRRRRRRRK.........
    .KKKKKKKKKKKKK..........
    """, 5, 0)
    c.hline(4, 8, 19, "P")
    c.hline(5, 9, 20, "P")
    c.pts("W", (5, 19))
    c.art("""
    ..KKKKKKKKKKKKKKKKKKKKKK
    .KWWWWWWWWWWWWWWWWWWWWWW
    KWWWWWWWWWWRRRWWWWWWWWWW
    KWWWWWWWWRRRRRRRWWWWWWLL
    KWWWWWWWWRRRRRRRWWWWWLLL
    KLWWWWWWWWWRRRWWWWWWLLLL
    """, 8, 26)
    c.line(24, 25, 28, 27, "Y")
    c.art("""
    KKKKK
    KYWYK
    KYOOK
    KKKKK
    """, 27, 27)
    return c


def portrait_dj(talk):
    c = portrait_head(talk)
    c.art("""
    .........KKKKKKKKK....
    .......KKBBBBBBBBBKK..
    .....KKBCCCBBBBBBBBBK.
    ....KBBCCBBBBYYBBBBBBK
    ....KBBBBBBBYYYYBBBBBK
    ....KBBBBBBBBYYBBBBBBK
    ....KKKKKKKKKKKKKKKKKK
    """, 7, 0)
    # The headphones over its ear.
    c.art("""
    ..KKKKKKKK..
    .KPPPPPPPPK.
    .KKKKKKKKKK.
    ....KCCK....
    ..KKPPPPKK..
    .KPPCCCCPPK.
    KPPCWWCCCPPK
    KPCWWCCCCCPK
    KPCCCCBBCCPK
    KPCCCBBBCCPK
    KMPCCCCCCPMK
    .KMPPPPPPMK.
    ..KKMMMMKK..
    ....KKKK....
    """, 19, 4)
    # The bomber's collar and the chain.
    c.art("""
    ..KKKKK.........KKKKKKKK
    .KMMMMMKK.....KKMMMMMMMM
    KMPMMMMMCKKKKKCMMMMMMMMM
    KMPMMMMMCWWWWWCMMMMMMMMM
    KMMMMMMMMCWWWCMMMMMMMMMM
    """, 8, 27)
    for x, y in ((14, 27), (15, 28), (16, 29), (17, 30), (18, 31), (19, 30), (20, 29), (21, 28), (22, 27)):
        c.put(x, y, "Y")
    c.pts("O", (15, 29), (17, 31), (19, 31), (21, 29))
    return c


def portrait_surfer(talk):
    c = portrait_head(talk)
    c.art("""
    ....K....K.....K........
    ...KYK..KYK...KYK..K....
    ...KYYKKYYYKKKYYYKKYK...
    ..KOYYYYWWYYYYYYYYYYYKK.
    .KOYYYWWWYYYYYYYYYYYYYYK
    .KOYYYWYYYYYYYYOYYYYYYYK
    KOYYYYYYYOYYYYOOYYYYYOYK
    KOYYOYYOOKOOOOOKOOYYOOYK
    KOOOKOOKK.KKKKKKKOOOOOOK
    .KKK.KK..........KOOKOOK
    ..................KK.KOK
    ......................K.
    """, 6, 0)
    # A shell necklace and a stripe of zinc.
    for i, (x, y) in enumerate(((12, 26), (15, 28), (19, 29), (23, 28), (26, 26))):
        c.line(x - 2, y - 1, x + 3, y, "O")
        c.art("""
        KKKK
        KWWK
        KSSK
        .KK.
        """, x - 1, y - 1)
    c.hline(5, 8, 19, "P")
    c.hline(6, 9, 20, "P")
    return c


def portraits():
    return [make(talk) for make in (portrait_lifeguard, portrait_dj, portrait_surfer) for talk in (False, True)]


# --------------------------------------------------------------------------------------
# The street folk, 32x32 walk cycles facing right.

def leg(c, hip, foot, coat, shade=False):
    swap = COATS[coat]
    base = swap.get("g" if shade else "T", "g" if shade else "T")
    c.taper([hip, ((hip[0] + foot[0]) / 2 + 0.8, (hip[1] + foot[1]) / 2), foot], [1.6, 1.4, 1.3], base)


def foot(c, x, y, fill="W", shade="L"):
    c.art("""
    .XXX..
    XXXXX.
    zzXXXX
    """.replace("X", fill).replace("z", shade), x - 2, y - 2)


def limbs(c, phase, coat, shoe="W", sole="L", stride=5, lift=3):
    """The far leg then the near one of a four-step walk; returns the body's bob."""
    steps = [((-stride, 0), (stride, 0)), ((-1, -lift), (1, 0)), ((stride, 0), (-stride, 0)), ((1, 0), (-1, -lift))]
    far, near = steps[phase]
    back = Cv(32, 32)
    leg(back, (14.5, 23.5), (14.5 + far[0], 29 + far[1]), coat, True)
    foot(back, int(14 + far[0]), 31 + far[1], "L" if shoe == "W" else sole, sole if shoe == "W" else "K")
    back.outline("K")
    c.stamp(back)
    front = Cv(32, 32)
    leg(front, (17.5, 23.5), (17.5 + near[0], 29 + near[1]), coat)
    foot(front, int(17 + near[0]), 31 + near[1], shoe, sole)
    front.outline("K")
    return front, (1 if phase in (0, 2) else 0)


def arm(c, shoulder, hand, coat, sleeve=None):
    swap = COATS[coat]
    a = Cv(32, 32)
    mid = ((shoulder[0] + hand[0]) / 2 - 0.5, (shoulder[1] + hand[1]) / 2 + 1.0)
    a.taper([shoulder, mid, hand], [1.3, 1.2, 1.4], swap.get("T", "T"))
    if sleeve:
        a.disc(shoulder[0], shoulder[1], 1.8, sleeve)
    a.disc(hand[0], hand[1], 1.2, swap.get("G", "G"))
    a.outline("K")
    c.stamp(a)


def torso(c, bob, top, trim, bottom):
    c.art("""
    ..KKKKKKKK..
    .KAAAAAAAAK.
    KAAAAAAAAAAK
    KAAAAAAAAAAK
    KAAAAAAAAAAK
    .KAAAAAAAAK.
    .KBBBBBBBBK.
    .KZZZZZZZZK.
    .KZZZZZZZZK.
    ..KKKKKKKK..
    """.replace("A", top).replace("B", trim).replace("Z", bottom), 10, 15 + bob)


def skater(phase):
    c = Cv(32, 32)
    # A long gliding stride on inline skates.
    poses = [((-5, -1), (4, 0)), ((-2, -3), (2, 0)), ((5, 0), (-6, -2)), ((2, 0), (-3, -4))]
    far, near = poses[phase]
    bob = 1 if phase in (0, 2) else 0
    arm(c, (13, 18 + bob), (13 + (6 if phase < 2 else -7), 21 + bob), "pink")
    for (dx, dy), x0, near_leg in ((far, 14.0, False), (near, 18.0, True)):
        l = Cv(32, 32)
        leg(l, (x0, 23.5), (x0 + dx, 27.5 + dy), "pink", not near_leg)
        fx, fy = int(x0 + dx), 29 + dy
        l.rect(fx - 2, fy - 2, fx + 2, fy, "C" if near_leg else "B")
        l.pts("W", (fx - 1, fy - 2), (fx + 3, fy))
        l.hline(fx - 2, fx + 3, fy + 1, "D")
        for wx in (fx - 2, fx, fx + 2):
            l.put(wx, fy + 2, "Y" if (wx + phase) % 2 else "O")
        l.outline("K")
        if near_leg:
            torso(c, bob, "Y", "O", "B")
            c.rect(14, 18 + bob, 17, 19 + bob, "P")
        c.stamp(l)
        if near_leg:
            c.rect(int((x0 + x0 + dx) / 2), 26 + dy // 2, int((x0 + x0 + dx) / 2) + 1, 27 + dy // 2, "D")
    head(c, 0, bob, "pink")
    # Helmet and speed lines.
    c.art("""
    ......KKKKKKK....
    ....KKCCCCCCCKK..
    ...KCWWCCCCCCCCK.
    ..KCWCCCCCCCCCCCK
    ..KYYYYYYYYYYYYYK
    ..KBBKKKKKKKKKKK.
    ...KK............
    """, 8, bob - 0)
    arm(c, (17, 18 + bob), (17 + (-7 if phase < 2 else 6), 21 + bob + (phase % 2)), "pink", "Y")
    for k, y in enumerate((17, 21, 25)):
        x = 1 + (phase + k * 2) % 4
        c.hline(x, x + 3 - k % 2, y, "W")
    return c


def board_carrier(phase):
    c = Cv(32, 32)
    front, bob = limbs(c, phase, "gold")
    arm(c, (13, 18 + bob), (10, 22 + bob), "gold")
    torso(c, bob, "T", "g", "R")
    c.pts("Y", (12, 22 + bob), (18, 23 + bob))
    c.stamp(front)
    head(c, 0, bob, "gold")
    c.pts("W", (13, 3), (14, 2))
    # Sunglasses pushed up.
    c.art("""
    KKKKKKKKK
    KCCKKCCKK
    .KK..KK..
    """, 13, 2 + bob)
    # The board under its arm, level.
    b = Cv(32, 32)
    b.taper([(2.0, 22.0), (9.0, 21.5), (18.0, 21.5), (26.0, 21.0), (30.5, 19.5)], [0.8, 2.6, 3.0, 2.4, 0.7], "W")
    for y in range(32):
        for x in range(32):
            if b.g[y][x] == "W":
                if 12 <= x <= 14 or 20 <= x <= 21:
                    b.g[y][x] = "P"
                elif 15 <= x <= 16:
                    b.g[y][x] = "C"
                elif y >= 23:
                    b.g[y][x] = "L"
    b.hline(3, 29, 21, "C")
    b.pts("R", (4, 24), (5, 25), (4, 25))
    b.outline("K")
    c.stamp(b.shift(0, bob))
    arm(c, (17, 17 + bob), (19, 24 + bob), "gold", "T")
    return c


def influencer(phase):
    c = Cv(32, 32)
    front, bob = limbs(c, phase, "lilac", "P", "M", 4, 2)
    arm(c, (13, 18 + bob), (9 - (phase == 1), 23 + bob), "lilac")
    # A glossy shopping bag.
    sway = [0, 1, 0, -1][phase]
    c.art("""
    ..KKKK..
    .K....K.
    KKKKKKKK
    KPPWPPMK
    KPWPPPMK
    KPPPPPMK
    KKKKKKKK
    """, 3 + sway, 21 + bob)
    torso(c, bob, "P", "W", "W")
    c.pts("Y", (14, 17 + bob), (15, 18 + bob), (16, 19 + bob), (17, 18 + bob))
    c.stamp(front)
    head(c, 0, bob, "lilac")
    # A bow, and enormous heart shades.
    c.art("""
    KK...KK
    KPK.KPK
    KPPKPPK
    KPWPPPK
    KMKKKMK
    KK...KK
    """, 8, 0 + bob)
    c.art("""
    KKKKKKKKKKKK
    KPPPKKKPPPK.
    KPWPPKPWPPPK
    KPPPPKPPPPPK
    .KPPK.KPPPK.
    ..KK...KKK..
    """, 12, 4 + bob)
    # The selfie stick, held out and up, the phone flashing.
    c.line(21, 20 + bob, 28, 13 + bob, "K", 1)
    c.line(21, 21 + bob, 28, 14 + bob, "L", 1)
    c.art("""
    KKKKK
    KDDDK
    KCWCK
    KCCCK
    KCCCK
    KDDDK
    KKKKK
    """, 27, 6 + bob)
    arm(c, (17, 18 + bob), (22, 21 + bob), "lilac", "P")
    if phase == 2:
        c.pts("W", (26, 4), (31, 4), (29, 3), (25, 8), (29, 4))
        c.pts("Y", (29, 2), (25, 3), (31, 15))
    return c


def jogger(phase):
    c = Cv(32, 32)
    front, bob = limbs(c, phase, "teal", "Y", "O", 6, 5)
    swing = [7, 1, -6, 1][phase]
    arm(c, (13, 18 + bob), (13 + swing, 19 + bob + abs(swing) // 4), "teal")
    torso(c, bob, "W", "C", "R")
    c.rect(13, 18 + bob, 18, 19 + bob, "C")
    c.pts("R", (15, 18 + bob), (16, 19 + bob))
    c.vline(19, 22 + bob, 23 + bob, "W")
    c.stamp(front)
    head(c, 0, bob, "teal")
    # Sweatband and headphones wire.
    c.art("""
    KKKKKKKKKKKKKKKK
    RRRWRRRRRRRRRRRK
    MMMMMMMMMMMMMMKK
    """, 9, 3 + bob)
    c.pts("R", (7, 5 + bob), (6, 6 + bob), (5, 6 + bob + phase % 2), (8, 4 + bob))
    c.pts("W", (12, 10 + bob), (12, 11 + bob), (12, 12 + bob), (13, 13 + bob))
    arm(c, (17, 18 + bob), (17 - swing, 20 + bob - (abs(swing) // 4)), "teal", "W")
    # Sweat flying off.
    drops = [[(6, 9)], [(4, 11), (5, 8)], [(2, 13)], [(6, 12), (3, 10)]][phase]
    for x, y in drops:
        c.pts("C", (x, y), (x, y + 1))
        c.put(x, y, "W")
    return c


def folk():
    return [make(p) for make in (skater, board_carrier, influencer, jogger) for p in range(4)]


# --------------------------------------------------------------------------------------
# A small wassie for the beach and the dance floor (12x9 head).

MINI = """
...KKKKK....
..KYGGGGK...
.KYTTTTTTK..
.KYTKKKKTK..
.KYTKWWKKKKK
.KgTTKKWWWWK
.KgTTKWWWWWWK
..KgTKKLLLLK.
...KKKKKKKK..
"""


def mini(c, x, y, coat="teal", left=False):
    h = art(MINI, 14, 9, 0, 0, COATS[coat])
    if left:
        h = h.flip()
        x -= 1
    c.stamp(h, x, y)


def sunbather():
    """Stretched out on a striped lounger with shades on and a drink in reach."""
    frames = []
    for f in range(3):
        c = Cv(32, 16)
        # The lounger: its raised back, the seat, two legs.
        lounger = Cv(32, 16)
        lounger.line(1, 6, 7, 12, "W", 2)
        lounger.rect(6, 12, 26, 13, "W")
        for x in range(1, 27):
            for y in range(5, 14):
                if lounger.g[y][x] == "W" and (x // 2) % 2:
                    lounger.g[y][x] = "P"
        for x in (5, 23):
            lounger.vline(x, 14, 14, "L")
            lounger.hline(x - 1, x + 1, 15, "D")
        lounger.outline("K")
        c.stamp(lounger)
        # Chest, trunks and legs stretched out, toes up.
        body = Cv(32, 16)
        body.taper([(7.0, 8.5), (12.5, 10.5)], [2.2, 2.0], "T")
        body.hline(8, 12, 9, "G")
        body.rect(12, 9, 16, 11, "Y")
        body.pts("O", (13, 10), (15, 9), (16, 11))
        wiggle = 1 if f == 1 else 0
        body.taper([(17.0, 10.8), (23.5, 11.0)], [1.2, 1.1], "g")
        body.taper([(16.5, 10.0), (20.5, 8.6), (24.0, 10.0 - wiggle)], [1.3, 1.2, 1.1], "T")
        body.rect(24, 6 - wiggle * 2, 25, 10 - wiggle, "W")
        body.pts("W", (26, 6 - wiggle * 2))
        body.vline(25, 8 - wiggle * 2, 9 - wiggle, "L")
        body.outline("K")
        c.stamp(body)
        # The head, relaxed, in pink-framed shades.
        h = art(MINI, 14, 9)
        h.rect(5, 3, 9, 4, "K")
        h.pts("C", (6, 4), (8, 4))
        h.pts("P", (5, 3), (6, 3), (7, 3), (8, 3), (9, 3))
        c.stamp(h, 0, 0)
        arm = Cv(32, 16)
        if f == 2:
            arm.path([(9, 10), (13, 9), (15, 6)], "G", 1)
        else:
            arm.line(9, 10, 13, 11, "G", 1)
        arm.outline("K")
        c.stamp(arm)
        # A coconut drink with a straw and a tiny parasol, on the sand or in hand.
        dx, dy = (14, 0) if f == 2 else (26, 7)
        c.art("""
        .RRR..
        RWRWR.
        ..K...
        KKKKK.
        KOOOK.
        KSSOK.
        .KKK..
        """, dx, dy)
        if f != 2:
            c.hline(26, 31, 14, "O")
            c.hline(28, 29, 15, "M")
        else:
            c.pts("Y", (21, 1), (22, 3))
        frames.append(c)
    return frames


def small_player(c, x, ground, coat, shorts, facing_left, jump, arms_up):
    y = ground - 21 - jump
    legs = Cv(c.w, c.h)
    for dx, spread in ((3, -1), (8, 1)):
        fx = x + dx + (spread if jump else 0)
        legs.rect(fx, y + 16, fx + 1, y + 19 - (1 if jump and spread > 0 else 0), COATS[coat].get("T", "T"))
        legs.hline(fx - (1 if facing_left else 0), fx + (1 if facing_left else 2), y + 20 - (1 if jump and spread > 0 else 0), "W")
    legs.rect(x + 3, y + 7, x + 9, y + 12, COATS[coat].get("T", "T"))
    legs.rect(x + 2, y + 13, x + 10, y + 16, shorts)
    legs.hline(x + 4, x + 8, y + 10, COATS[coat].get("G", "G"))
    legs.outline("K")
    c.stamp(legs)
    mini(c, x, y, coat, facing_left)
    a = Cv(c.w, c.h)
    col = COATS[coat].get("T", "T") if coat != "teal" else "G"
    front = x + (1 if facing_left else 11)
    out = -1 if facing_left else 1
    if arms_up:
        a.line(x + 6, y + 11, front + out * 2, y + 4, col, 1)
        a.line(x + 7, y + 12, front + out * 2 + out, y + 5, col, 1)
        a.rect(front + out * 2, y + 2, front + out * 2 + 1, y + 3, "S" if coat == "pink" else "W")
    else:
        a.line(x + 6, y + 12, front + out, y + 14, col, 1)
        a.line(x + 6, y + 13, front + out, y + 15, col, 1)
    a.outline("K")
    c.stamp(a)


def volleyball():
    frames = []
    ball = [(17, 7), (22, 3), (30, 1), (39, 3), (45, 7), (40, 4), (31, 2), (22, 4)]
    for f in range(8):
        c = Cv(64, 32)
        # The net between two striped poles.
        for y in range(14, 25):
            for x in range(28, 37):
                if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                    c.put(x, y, "L")
        c.hline(27, 37, 12, "K")
        c.hline(27, 37, 13, "W")
        c.hline(27, 37, 14, "K")
        c.hline(28, 36, 25, "D")
        for px in (27, 37):
            for y in range(11, 32):
                c.put(px, y, "R" if (y // 3) % 2 else "W")
            c.vline(px - 1, 11, 31, "K")
            c.vline(px + 1, 11, 31, "K")
            c.put(px, 10, "K")
        lj = {7: 3, 0: 7, 1: 4, 2: 1}.get(f, 0)
        rj = {3: 3, 4: 7, 5: 4, 6: 1}.get(f, 0)
        small_player(c, 4, 32, "teal", "R", False, lj, f in (7, 0, 1))
        small_player(c, 47, 32, "pink", "B", True, rj, f in (3, 4, 5))
        bx, by = ball[f]
        b = Cv(64, 32)
        b.disc(bx + 0.5, by + 2.5, 2.6, "W")
        spin = f % 4
        b.pts("Y", *[[(bx - 1, by + 2), (bx, by + 2)], [(bx, by + 1), (bx, by + 2)], [(bx + 1, by + 2), (bx, by + 2)], [(bx, by + 3), (bx, by + 2)]][spin])
        b.pts("B", *[[(bx + 1, by + 4), (bx + 2, by + 3)], [(bx - 1, by + 4), (bx - 2, by + 3)], [(bx - 1, by + 1), (bx - 2, by + 2)], [(bx + 1, by + 1), (bx + 2, by + 2)]][spin])
        b.outline("K")
        c.stamp(b)
        if f in (0, 4):
            sx = bx + (-5 if f == 0 else 5)
            c.pts("Y", (sx, by), (sx, by + 5), (sx - (1 if f == 0 else -1), by + 2))
        frames.append(c)
    return frames


def dancer():
    frames = []
    for f in range(4):
        c = Cv(16, 32)
        sway = [-1, 0, 1, 0][f]
        bob = [0, 1, 0, 1][f]
        flip = f >= 2
        # Legs, one kicking out on the off beats.
        legs = Cv(16, 32)
        if f in (0, 2):
            for x0, x1 in ((6, 4), (9, 11)):
                legs.line(x0 + sway, 24, x1, 29, "T", 1)
                legs.line(x0 + sway + 1, 24, x1 + 1, 29, "T", 1)
                legs.hline(x1 - 1, x1 + 2, 30, "W")
        else:
            side = 1 if f == 1 else -1
            legs.rect(7 - side * 2, 24 + bob, 8 - side * 2, 29, "g")
            legs.hline(6 - side * 2, 9 - side * 2, 30, "W")
            legs.line(8, 24, 8 + side * 5, 27, "T", 1)
            legs.line(8, 25, 8 + side * 5, 28, "T", 1)
            legs.rect(7 + side * 5, 27, 9 + side * 5, 28, "W")
        legs.outline("K")
        c.stamp(legs)
        # A sparkly dress.
        d = Cv(16, 32)
        d.poly([(6 + sway, 15 + bob), (9 + sway, 15 + bob), (12 + sway * 2, 24 + bob), (3 + sway * 2, 24 + bob)], "P")
        d.hline(6 + sway, 9 + sway, 15 + bob, "C")
        d.hline(4 + sway * 2, 11 + sway * 2, 23 + bob, "M")
        for k, (x, y) in enumerate(((6, 18), (9, 21), (5, 22), (8, 17), (10, 19), (7, 20))):
            if (k + f) % 3 == 0:
                d.put(x + sway, y + bob, "W")
            elif (k + f) % 3 == 1:
                d.put(x + sway, y + bob, "Y")
        d.outline("K")
        c.stamp(d)
        mini(c, 2 + sway, 6 + bob, "teal", flip)
        # A flower tucked by its ear.
        fx = (3 if not flip else 11) + sway
        c.pts("Y", (fx, 7 + bob))
        c.pts("P", (fx - 1, 7 + bob), (fx + 1, 7 + bob), (fx, 6 + bob), (fx, 8 + bob))
        # Arms: up, out, up the other way.
        a = Cv(16, 32)
        poses = [((2, 9), (14, 19)), ((1, 17), (14, 14)), ((2, 19), (14, 8)), ((1, 12), (14, 17))]
        left, right = poses[f]
        a.line(6 + sway, 16 + bob, left[0], left[1], "T", 1)
        a.line(9 + sway, 16 + bob, right[0], right[1], "T", 1)
        a.rect(left[0] - 1 + (left[0] < 2), left[1] - 1, left[0] + (left[0] < 2), left[1], "G")
        a.rect(right[0] - (right[0] > 13), right[1] - 1, right[0] + 1 - (right[0] > 13), right[1], "G")
        a.outline("K")
        c.stamp(a)
        # Notes in the air.
        nx, ny = [(12, 2), (2, 3), (1, 1), (12, 4)][f]
        c.art("""
        .CC
        .C.
        CC.
        """, nx, ny)
        frames.append(c)
    return frames
