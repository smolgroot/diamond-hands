"""Wormhole HQ (cols 300-359, rows 40-99): three halls on top of each other.

- the top hall (rows 44-55): the lobby in the east, with door 8 (the tower's front door) and
  the chute from the roof's skylight (cols 356-358); the lift gate (power) at col 330; in
  the west a gallery whose floor has a pit (cols 304-310) down to the middle hall;
- the middle hall (rows 60-75): a lab; at its east end a cracked tile (cols 340-342) in the
  floor over the lower hall;
- the lower hall (rows 80-95): the landing, a wall of chrome (cols 346-349) that one Bass
  beam shatters whole, and beyond it the portal, and beside it the cosmonaut wassie, the portal's keeper.
Planks climb back up through every hole, so no hall is a trap.
"""
import rooms_talk as T
from rooms_street import shaft


def wormhole(W):
    W.air(302, 44, 358, 55)
    W.air(302, 60, 358, 75)
    W.air(302, 80, 358, 95)
    W.back("tech-wall", 302, 44, 358, 55)
    W.back("tech-wall", 302, 60, 358, 75)
    W.back("tech-wall", 302, 80, 358, 95)
    # -- the top hall --------------------------------------------------------------------------
    # the chute from the skylight lands here: open from the marina through the ceiling
    W.air(356, 40, 358, 43)
    W.door(8, "glass", 346, 56)
    W.ent("checkpoint", 338, 56)
    W.stamp("console", 350, 53)
    W.stamp("server-rack", 333, 52)
    W.gems(52, 352)
    W.pickup("heal", 354, 55)
    # the lift gate: a wall with a gate in it, rock above it to the ceiling
    W.fill(329, 44, 330, 51)
    W.add("power-gate", 330 * 8, 56 * 8)
    # the gallery in the west, and the pit down to the middle hall
    W.air(304, 56, 310, 59)
    W.back("tech-wall", 304, 56, 310, 59)
    W.stamp("crab-tank", 315, 50)
    W.stamp("lab-bench", 322, 54)
    W.ent("sentry", 319, 56)
    W.ledge("ledge-gold", 313, 320, 50)
    W.gems(48, 317)
    # -- the middle hall -------------------------------------------------------------------------
    for x0, x1, row in ((304, 310, (72, 68, 64, 60)),):
        mid = (x0 + x1 + 1) // 2
        for n, r in enumerate(row):
            W.plank(*((x0, mid - 1) if n % 2 == 0 else (mid, x1)), r)
    W.ent("checkpoint", 314, 76)
    W.ledge("ledge-gold", 318, 331, 68)
    W.gems(66, 324)
    W.stamp("generator", 324, 73)
    W.stamp("glass-tube", 334, 71)
    W.stamp("glass-tube", 337, 71)
    W.stamp("server-rack", 345, 72)
    W.stamp("console", 350, 73)
    W.ent("drone", 330, 63)
    shaft(W, 340, 76, 79, back="tech-wall")
    # -- the lower hall: the way back up is a shaft of planks under a grate (a floor of
    # planks, which only holds from above) in the middle hall's floor, in the west
    W.air(308, 77, 311, 79)
    W.back("tech-wall", 308, 77, 311, 79)
    W.plank(308, 311, 76)
    for n, r in enumerate((92, 88, 84, 80)):
        W.plank(*((308, 309) if n % 2 == 0 else (310, 311)), r)
    W.stamp("generator", 331, 93)
    W.stamp("console", 336, 93)
    W.gems(94, 316, value=3)
    # the vault wall: chrome, two blocks wide and three high, rock above it; one Bass beam
    # shatters it whole. Behind it the portal.
    W.fill(346, 80, 349, 89)
    for col in (346, 348):
        for top in (90, 92, 94):
            W.block("chrome-block", col, top)
    W.stamp("portal-ring", 352, 90, layer="back")
    W.add("portal", 355 * 8 + 4, 96 * 8)
    W.npc("cosmo-wassie", 350, 96, T.COSMO)
