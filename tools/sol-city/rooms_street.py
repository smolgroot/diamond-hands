"""The beach, Ocean Drive (the hub) and the marina, in level tiles. Floors are given by the
row of their top: the street is row 36, so a wassie stands on row 35.

Locks drawn here (see tools/sol-city/design-notes in the task folder):
- the beach's sandcastle arcade (a plain sand plug) and the roof tower whose support
  (a sand prop) holds a crate high: shoot the prop and the crate drops into a step;
- the cracked patch over the beach tunnels, the cracked manhole in Ocean Drive and the
  cracked roof tile over the hotel's pool deck, where the Cannonball waits;
- the chrome cabana and the chrome kiosk, diamond safes for the Bass Cannon.
"""
import rooms_talk as T


def posts(W, x0, x1, y0, y1):
    """Pier piles on the back wall."""
    for x in range(x0, x1 + 1, 4):
        W.stamp("pier-post", x, y0, height=y1 - y0 + 1)


def shaft(W, col, top, mouth, back="brick-wall", n=1):
    """`n` cracked tiles stacked in the ground over a way down: the tiles at cols col..col+1
    over rows top..top+2n-1 rest on a lip of rock under their left column; beside them a
    slot (col+2), and under them the shaft at cols col+1..col+3 down to row `mouth`. A
    slam goes through them all (or lands on the lip and walks off it into the shaft)."""
    h = 2 * n
    W.air(col, top, col + 2, top + h - 1)
    W.air(col + 1, top + h, col + 3, mouth)
    if back:
        for y in range(top, mouth + 1, 2):
            W.stamp(back, col + 1, y, width=2, layer="back")
            W.stamp(back, col + 2, y, width=2, layer="back")
    for k in range(n):
        W.block("cracked-block", col, top + 2 * k)


def grate(W, x0, x1, row, mouth, back="brick-wall"):
    """Planks in the ground over a shaft: a way up from below, and nothing but a floor
    from above (planks hold)."""
    W.air(x0, row, x1, mouth)
    if back:
        for y in range(row + 1, mouth + 1, 2):
            for x in range(x0, x1 + 1, 2):
                W.stamp(back, x, y, layer="back")
    W.plank(x0, x1, row)


# =============================================================================== beach
def beach(W):
    W.air(0, 0, 89, 35)
    # The ocean in the west, then the sand.
    W.fill(0, 37, 6, 39, "~")
    W.air(0, 36, 6, 36)
    W.fill(7, 36, 87, 39, "s")
    W.fill(88, 36, 89, 39)
    W.stamp("sand-left", 7, 36, height=4)

    # -- screen 1: the pier over the water, the lifeguard's tower, the start -------------
    posts(W, 2, 9, 34, 39)
    W.ledge("boardwalk", 1, 9, 33)
    W.stamp("pier-rope", 1, 31, width=8)
    W.stamp("buoy", 0, 36)
    W.gems(30, 2, 4, 6)
    W.deco("pelican", 9, 33)
    W.decor("water-glint", 2 * 8 + 4, 37 * 8 + 6)
    W.decor("water-glint", 5 * 8, 38 * 8 + 2)
    W.decor("blimp", 40 * 8, 5 * 8, span=240, speed=1)

    W.stamp("lifeguard-legs", 14, 29, height=7, layer="back")
    W.ledge("boardwalk", 12, 21, 28)
    W.stamp("lifeguard-hut", 13, 24)
    W.stamp("life-ring", 19, 30, layer="back")
    W.deco("sol-flag", 12, 28)
    W.npc("lifeguard-wassie", 19, 28, T.LIFEGUARD)
    W.ledge("boardwalk", 22, 25, 32)
    W.stamp("palm-tall", 24, 27)
    W.stamp("shell", 18, 35)
    W.stamp("starfish", 10, 35)
    W.stamp("surfboard", 27, 33)
    W.ent("player-start", 11, 36)
    W.ent("checkpoint", 29, 36)
    W.deco("seagull", 16, 36)
    W.deco("seagull", 7, 33)

    # -- screen 2: the cracked patch, the beach club and its sandcastle arcade -------------
    W.stamp("lounger", 38, 34)
    W.decor("sunbather", 39 * 8 + 6, 36 * 8 - 3)
    W.stamp("umbrella-pink", 41, 33)
    shaft(W, 33, 36, 39)
    W.stamp("sign-post", 31, 34, down=2)
    W.stamp("sandcastle", 43, 34)
    W.deco("beach-ball", 48, 36, span=56, speed=2)
    W.ent("crab-bot", 36, 36)

    # The beach club: a stone arcade whose passage is plugged with sandcastle blocks.
    W.wall(50, 27, 67, 31, "mint", windows=(3, 1, 1, 0))
    W.stamp("parapet-mint", 50, 26, width=18)
    W.stamp("sign-wagmi", 55, 28, layer="front", solid="solid")
    W.back("wall-mint", 50, 32, 67, 35)
    W.stamp("wall-pink-porthole", 52, 32, layer="back")
    W.stamp("wall-pink-porthole", 64, 32, layer="back")
    for top in (32, 34):
        W.block("sand-block", 58, top)
    W.gems(34, 60, 63)
    W.pickup("heal", 66, 35)
    # Up its west end: awnings to the roof (the high road).
    W.stamp("awning-teal", 43, 32, width=6)
    W.ledge("ledge-mint", 45, 48, 28)
    W.gems(25, 54, 57)
    W.deco("parrot", 52, 26)
    W.deco("sol-flag", 51, 26)
    W.deco("seagull", 64, 26)
    # P2 on the roof: the tower's top is out of reach, but its prop is not.
    W.fill(64, 18, 67, 25)
    W.front_solid("wall-pink-porthole", 66, 22)
    W.front_solid("parapet-mint", 64, 18, width=4)
    W.fill(63, 20, 63, 20)
    W.block("sand-block", 62, 18)
    W.block("dock-crate", 61, 16)
    W.gems(16, 64, 66)
    W.pickup("heal", 65, 17)


    # -- screen 3: the chrome cabana (over its awning), the tunnels' grate, the hut ---------
    W.stamp("cabana", 72, 32, layer="back")
    W.stamp("awning-yellow", 70, 31, width=8)
    for top in (32, 34):
        W.block("chrome-block", 70, top)
        W.block("chrome-block", 76, top)
    W.pickup("diamond", 73, 35, value=3)
    W.pickup("diamond", 74, 35, value=3)
    W.pickup("diamond", 73, 33, value=3)
    W.ent("checkpoint", 79, 36)
    grate(W, 80, 83, 36, 39)
    W.deco("seagull", 73, 29)
    # the east end: a beach bar's back, palms, the ice-cream cart
    W.facade(84, 30, 89, 35, "peach", windows=(2, 2, 0, 0), crown=True, edges=False)
    W.deco("ice-cart", 86, 36)


# ========================================================================= ocean drive
def ocean_drive(W):
    W.air(90, 0, 209, 35)
    W.fill(90, 36, 209, 39)
    hotel_front(W)
    cafe_row(W)
    plaza(W)
    club_end(W)


def hotel_front(W):
    """The Solana Sands, a pink front; on its roof the pool deck, walled in, with the
    Cannonball. The way up is through the hotel (door 1 below, door 2 on the roof)."""
    W.facade(90, 16, 117, 35, "pink", windows=(3, 3, 1, 0), crown=False, edges=False)
    W.stamp("wall-pink-band", 91, 28, width=26, layer="back")
    W.stamp("wall-pink-pilaster", 90, 16, height=20, layer="back")
    W.stamp("wall-pink-pilaster", 117, 16, height=20, layer="back")
    # The deck's slab and the two towers round it.
    W.wall(90, 4, 93, 16, "pink")
    W.wall(114, 4, 117, 16, "pink")
    W.wall(94, 15, 113, 16, "pink")
    W.stamp("parapet-pink", 94, 14, width=20)
    W.stamp("parapet-pink", 90, 4, width=4)
    W.stamp("parapet-pink", 114, 4, width=4)
    W.front_solid("wall-pink-porthole", 91, 7)
    W.front_solid("wall-pink-porthole", 115, 7)
    W.front_solid("wall-pink-porthole", 91, 11)
    W.front_solid("wall-pink-porthole", 115, 11)
    W.stamp("sign-solana-sands", 97, 19)
    # The deck: a pool in front of a back wall, loungers, the door, the gear.
    W.back("wall-lav", 94, 5, 113, 13)
    W.stamp("water", 98, 12, width=8, height=2, layer="back", solid="empty")
    W.door(2, "glass", 95, 14)
    W.add("gear-cannonball", 109 * 8 + 4, 14 * 8)
    W.decor("sunbather", 100 * 8, 14 * 8 - 2)
    W.decor("neon-sign", 104 * 8, 14 * 8)
    W.decor("water-glint", 99 * 8, 12 * 8 + 4)
    W.decor("water-glint", 104 * 8 + 4, 13 * 8)
    W.deco("sol-flag", 93, 4)
    W.deco("seagull", 116, 4)
    W.gems(9, 99, 102, 105)
    # The way out: a cracked tile in the slab, over the hotel's balcony.
    W.air(111, 14, 113, 15)
    W.air(112, 16, 114, 23)
    W.block("cracked-block", 111, 14)
    W.stamp("balcony", 110, 24, width=6)
    W.stamp("railing", 110, 22, width=6)
    W.gems(21, 111, 114)

    # Street level: the lobby door, awnings, and a stair of balconies.
    W.door(1, "deco", 101, 36)
    W.stamp("awning-pink", 92, 32, width=6)
    W.stamp("awning-teal", 106, 32, width=6)
    W.stamp("balcony", 94, 28, width=4)
    W.gems(26, 95, 97)
    W.stamp("balcony", 108, 28, width=4)
    W.stamp("planter", 91, 34)
    W.stamp("planter", 103, 34)
    W.stamp("car-pink", 108, 34)
    W.stamp("palm-short", 113, 31)
    W.ent("checkpoint", 98, 36)
    W.deco("sol-folk", 113, 36, look=2, span=72, speed=1)


def cafe_row(W):
    """The café (a door to the back alley), the taco stand, the roofs above them and the
    cracked manhole."""
    W.facade(120, 26, 134, 35, "mint", windows=(2, 2, 1, 0), crown=True, edges=False)
    W.ledge("ledge-mint", 120, 134, 26)
    W.door(3, "glass", 123, 36)
    W.stamp("awning-pink", 128, 32, width=6)
    W.stamp("balcony", 130, 29, width=4)
    W.stamp("cafe-table", 126, 33)
    W.stamp("water-tank", 121, 23)
    W.door(10, "deco", 127, 26)
    W.deco("parrot", 133, 26)
    W.gems(24, 122, 131)
    W.pickup("heal", 133, 25)

    W.facade(136, 28, 142, 35, "peach", windows=None, crown=True, edges=False)
    W.ledge("ledge-pink", 136, 142, 28)
    W.stamp("taco-stand", 137, 32)
    W.gems(26, 138, 140)
    shaft(W, 144, 36, 39)
    W.deco("sol-folk", 131, 36, look=0, span=96, speed=2)
    W.deco("beach-ball", 141, 36, span=40)
    W.deco("seagull", 140, 28)


def plaza(W):
    """The fountain plaza, with the chrome kiosk and the storm drain's grate, and the
    arcade."""
    W.facade(148, 30, 159, 35, "lav", windows=(3, 1, 0, 0), crown=True, edges=False)
    W.ledge("ledge-pink", 148, 159, 30)
    W.stamp("cabana", 151, 32, layer="back")
    for top in (32, 34):
        W.block("chrome-block", 149, top)
        W.block("chrome-block", 155, top)
    W.pickup("diamond", 152, 35, value=5)
    W.pickup("diamond", 153, 35, value=5)
    W.pickup("heal", 152, 33)
    grate(W, 161, 164, 36, 39)
    W.stamp("fountain", 165, 33)
    W.stamp("lamp-post", 171, 31)
    W.deco("seagull", 168, 33)
    W.decor("water-glint", 167 * 8 + 4, 33 * 8 + 4)
    W.decor("butterfly", 160 * 8, 29 * 8, span=48)

    # The arcade.
    W.facade(174, 24, 185, 35, "lav", windows=(3, 2, 0, 0), crown=True, edges=False)
    W.stamp("sign-arcade", 175, 27)
    W.door(6, "club", 178, 36)
    W.stamp("awning-yellow", 181, 32, width=4)
    W.ledge("ledge-pink", 174, 185, 24)
    W.decor("neon-sign", 183 * 8, 24 * 8)
    W.gems(22, 175, 179)
    W.deco("sol-folk", 170, 36, look=3, span=64, speed=2)


def club_end(W):
    """The club's rooftop terrace (the door out of the club), the zookeeper at the zoo's
    end of the street."""
    W.wall(188, 18, 199, 31, "peach", windows=(2, 3, 0, 1))
    W.back("wall-peach", 188, 32, 199, 35)
    W.stamp("wall-pink-pilaster", 188, 32, height=4, layer="back")
    W.stamp("wall-pink-pilaster", 199, 32, height=4, layer="back")
    W.front_solid("parapet-pink", 188, 18, width=12)
    W.stamp("sign-club", 191, 27, layer="front", solid="solid")
    W.door(5, "club", 192, 18)
    W.gems(14, 190, 196)
    W.deco("sol-flag", 188, 18)
    W.stamp("lamp-post", 201, 31)
    W.npc("zookeeper", 205, 36, T.ZOOKEEPER)
    W.ent("checkpoint", 202, 36)
    W.deco("tiki-torch", 203, 36)
    W.deco("tiki-torch", 207, 36)
    W.stamp("sign-zoo", 203, 30)
    W.stamp("palm-tall", 195, 27)
    W.deco("beach-ball", 186, 36, span=40)


# ============================================================================== marina
def marina(W):
    W.air(300, 0, 359, 35)
    W.fill(300, 36, 359, 39)
