"""The back alley (cols 180-299, rows 60-99): Ocean Drive seen from behind, every door at
the spot of its twin out front (alley column = street column + 90). Fire escapes climb
the backs of the buildings to roofs that link to the street's roofs by door 10; the
middle block must be gone over; it hides a cracked vault, and the dock in the east a
chrome nook. Door 3 is the café's back door, door 11 the arcade's, door 4 the club's.
"""
import rooms_talk as T


def fire_escape(W, x, floor, n=1, flip=False):
    """A fire escape 4 wide (its floor on row `floor`), the ladder beside it."""
    for i in range(n):
        W.stamp("fire-escape", x + i * 4, floor - 1)


def back_alley(W):
    W.air(182, 60, 297, 95)
    W.fill(180, 60, 181, 99)
    W.fill(298, 60, 299, 99)
    sky = W.rooms_sky = None

    # -- the backs, west to east --------------------------------------------------------
    W.back("brick-wall", 182, 74, 207, 95)
    W.facade(182, 74, 207, 95, "pink", windows=(3, 3, 0, 1), crown=True, edges=False)
    W.back("brick-wall", 182, 86, 207, 95)
    W.back("brick-wall", 208, 80, 227, 95)
    W.facade(208, 80, 227, 95, "mint", windows=(3, 2, 0, 1), crown=True, edges=False)
    W.back("brick-wall", 228, 84, 237, 95)
    W.back("brick-wall", 254, 78, 274, 95)
    W.facade(254, 78, 274, 95, "lav", windows=(3, 3, 1, 0), crown=True, edges=False)
    W.back("brick-wall", 275, 82, 297, 95)
    W.facade(275, 82, 297, 95, "peach", windows=(3, 3, 0, 0), crown=True, edges=False)
    for x in (206, 226, 236, 254, 274):
        W.stamp("pipe-v", x, 78, height=18, layer="back")
    W.stamp("graffiti-gm", 192, 91, layer="back")
    W.stamp("graffiti-gm", 286, 91, layer="back")

    # -- hotel back: a cul-de-sac with a fire escape to its roof -----------------------
    W.stamp("dumpster", 186, 94)
    W.stamp("ac-unit", 198, 92)
    W.stamp("laundry", 189, 86, layer="back")
    fire_escape(W, 200, 88)
    fire_escape(W, 196, 84)
    fire_escape(W, 200, 80)
    W.ledge("ledge-pink", 196, 205, 76)
    W.gems(74, 200)
    W.deco("sol-folk", 192, 96, look=2, span=32)
    W.decor("neon-sign", 190 * 8, 82 * 8)
    W.ent("crawler", 194, 96)

    # -- café back: its door, the beacon, the fire escape to the roof door ---------------
    W.door(3, "metal", 213, 96)
    W.ent("checkpoint", 219, 96)
    W.stamp("sign-cafe", 214, 87, layer="back")
    W.stamp("water-tank", 222, 74)
    fire_escape(W, 220, 92)
    fire_escape(W, 224, 88)
    fire_escape(W, 220, 84)
    W.ledge("ledge-mint", 212, 226, 80)
    W.door(10, "deco", 217, 80)
    W.gems(78, 224)
    W.deco("seagull", 212, 80)
    W.stamp("dumpster", 208, 94)
    W.deco("beach-ball", 225, 96, span=40)

    # -- the middle block: over its dumpster-and-AC steps, and a cracked vault in it -----
    W.fill(238, 80, 253, 95)
    W.front_solid("brick-window", 241, 88)
    W.ledge("ledge-pink", 229, 235, 82)
    W.stamp("laundry", 229, 84, layer="back")
    W.deco("seagull", 233, 82)
    W.stamp("dumpster", 230, 94)
    W.stamp("ac-unit", 234, 92)
    W.stamp("water-tank", 249, 77)
    W.stamp("parapet-pink", 238, 80, width=16)
    W.gems(78, 252)
    W.deco("seagull", 251, 80)
    W.ent("crawler", 241, 80)
    # The vault: a cracked tile in the roof (rows 80-81), a hideout under it, and a shaft of
    # planks under a grate in the roof (cols 248-251) the way out.
    W.air(244, 80, 246, 81)
    W.air(244, 82, 246, 83)
    W.fill(244, 82, 244, 83)
    W.air(240, 84, 251, 95)
    W.back("brick-wall", 240, 84, 251, 95)
    W.block("cracked-block", 244, 80)
    W.air(248, 81, 251, 83)
    W.plank(248, 251, 80)
    W.plank(249, 251, 84)
    W.plank(248, 250, 88)
    W.plank(249, 251, 92)
    W.gems(94, 242, 244, value=3)
    W.pickup("heal", 240, 95)
    # A way out of the hideout into the street without a gear: the vault's east door.

    # -- east: the arcade's back door, the dock and its chrome nook, the club's door ------
    W.door(11, "metal", 268, 96)
    W.stamp("sign-arcade", 262, 87, layer="back")
    W.ent("sentry", 262, 78)
    W.ledge("ledge-pink", 256, 272, 78)
    W.stamp("ac-unit", 276, 92)
    W.stamp("dumpster", 278, 94)
    W.door(4, "club", 284, 96)
    W.stamp("sign-club", 288, 87, layer="back")
    W.stamp("dumpster", 290, 94)
    W.stamp("laundry", 292, 86, layer="back")
    W.stamp("ac-unit", 294, 92)
    W.decor("neon-sign", 295 * 8, 88 * 8)
    W.deco("sol-folk", 288, 96, look=3, span=32)
