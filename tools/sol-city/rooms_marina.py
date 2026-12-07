"""The marina (cols 300-359, rows 0-39): a quay below the zoo's cliff, a channel crossed by
the speedboat (a lever calls it), the east pier with a crane that climbs to the Wormhole
tower's roof, and the tower itself: a lobby arcade at its foot with the front door, and on its roof a blockade bot
(a slam breaks it), and the skylight, capped by a
cracked tile, over a chute that drops into the HQ (cols 356-358).
"""
import rooms_talk as T
from rooms_street import posts

FLOOR = 36


def marina(W):
    W.air(300, 0, 359, 35)
    W.fill(300, 36, 359, 39)
    # the channel: water from 311 to 335, the boat's lane above it
    W.fill(311, 37, 335, 39, "~")
    W.air(311, 36, 335, 36)
    for x in (311, 335):
        W.stamp("pier-post", x, 34, height=6, layer="back")
    # -- west quay ------------------------------------------------------------------------
    W.ent("checkpoint", 304, FLOOR)
    W.npc("surfer-wassie", 307, FLOOR, T.SURFER)
    W.lever(1, 309, 35)
    W.stamp("palm-short", 301, 31)
    W.deco("sol-folk", 303, FLOOR, look=1, span=40)
    # -- the speedboat, parked at the quay, and the sea -------------------------------------
    W.wagon("boat", 1, 311, FLOOR, 332, FLOOR)
    W.stamp("sailboat", 320, 32, layer="back")
    W.decor("water-glint", 322 * 8, 37 * 8 + 6)
    W.decor("water-glint", 330 * 8, 38 * 8)
    W.decor("blimp", 320 * 8, 6 * 8, span=240, speed=1)
    W.gems(32, 316, 320, 324)
    # -- east pier: the lever, the crane ---------------------------------------------------------
    W.lever(1, 337, 35)
    W.stamp("crane-lattice", 335, 18, down=9, layer="back")
    W.ledge("crane-arm", 336, 339, 32)
    W.ledge("crane-arm", 332, 335, 28)
    W.ledge("crane-arm", 336, 339, 24)
    W.ledge("crane-arm", 332, 335, 20)
    W.ledge("crane-arm", 336, 339, 16)
    W.gems(30, 337)
    W.gems(26, 333)
    W.gems(18, 333)
    W.deco("seagull", 332, 28)
    # -- the Wormhole tower -----------------------------------------------------------------------
    W.fill(340, 14, 359, 29)
    W.fill(355, 30, 359, 35)
    W.paint(340, 14, 359, 29, lambda x, y: None)
    # facade: ring, windows, stripes, the name
    W.stamp("wormhole-wall", 340, 16, width=20, height=14, layer="front", solid="solid")
    for x in (342, 346, 350, 354):
        W.stamp("wormhole-window", x, 17, layer="front", solid="solid")
        W.stamp("wormhole-window", x, 21, layer="front", solid="solid")
    W.stamp("wormhole-stripe", 340, 25, width=20, layer="front", solid="solid")
    W.stamp("sign-wormhole", 343, 26, layer="front", solid="solid")
    W.stamp("parapet-pink", 340, 14, width=20)
    W.stamp("wormhole-crown", 344, 12, layer="back")
    W.stamp("wormhole-crown", 352, 12, layer="back")
    W.deco("sol-flag", 341, 14)
    W.gems(12, 346)
    W.pickup("heal", 351, 13)
    W.ent("bot-blockade", 349, 14)
    # the skylight: a cracked tile over the chute (cols 356-358) down into the HQ
    W.air(355, 14, 357, 15)
    W.air(356, 16, 358, 39)
    W.block("cracked-block", 355, 14)
    # the lobby arcade at the tower's foot: back wall, the door, two blockade bots
    W.air(340, 30, 354, 35)
    W.back("wormhole-wall", 340, 30, 354, 35)
    W.stamp("wormhole-stripe", 340, 34, width=15, layer="back")
    W.door(8, "glass", 347, 36)
