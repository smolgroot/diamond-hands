"""The Jurassic Zoo (cols 210-299, rows 0-39): the timber park gate with its flames, the
plaza, two dino paddocks fenced by posts (dead until the power is back) with canopy
walkways over them, the feeding pit between them (a cracked tile down to the breaker's
alcove) and the great exit gate to the marina (shut until the power is back).

The way on is the walkways: gate -> steps -> walkway 1 (cols 240-259) -> the pit's
platform -> walkway 2 (266-283) -> the antechamber by the exit gate (284-287).
"""
import rooms_talk as T
from rooms_street import grate, shaft

FLOOR = 36


def tree(W, x, floor, height=9):
    W.stamp("jungle-palm", x, floor - height)


def walkway(W, x0, x1, row, posts_every=8):
    """A canopy walkway of log planks (one-way) with posts down to the ground."""
    W.ledge("log-walkway", x0, x1, row)
    for x in range(x0 + 2, x1 - 1, posts_every):
        W.stamp("walk-post", x, row + 1, height=FLOOR - row - 1, layer="back")


def zoo(W):
    W.air(212, 0, 299, 35)
    W.fill(210, 36, 299, 39)
    W.air(210, 0, 211, 35)
    # -- the park gate: two pillars, a sign, two timber leaves that swing open -------------
    W.assembly("park-entrance", 212, 22)
    W.decor("park-gate", 218 * 8, FLOOR * 8, side=-1, span=64)
    W.decor("park-gate", 222 * 8, FLOOR * 8, side=1, span=64)
    W.deco("tiki-torch", 210, FLOOR)
    W.deco("tiki-torch", 229, FLOOR)
    W.decor("pterodactyl", 226 * 8, 7 * 8, span=160, speed=1)
    W.decor("pterodactyl", 262 * 8, 11 * 8, span=120, speed=1)
    # -- the plaza -------------------------------------------------------------------------
    W.stamp("ticket-booth", 231, 31)
    W.stamp("info-board", 237, 33)
    W.stamp("monstera", 226, 33)
    W.stamp("fern-small", 235, 34)
    W.ent("checkpoint", 229, FLOOR)
    W.pickup("heal", 236, 35)
    W.deco("tour-jeep", 234, FLOOR, span=0)
    W.deco("brazier", 214, FLOOR)
    W.deco("brazier", 226, FLOOR)
    W.deco("compy", 238, FLOOR, span=48)
    W.decor("bronto", 256 * 8, FLOOR * 8)
    # steps up to the first walkway, a tree to climb
    W.ledge("canopy-deck", 238, 241, 32)
    walkway(W, 240, 259, 28)
    W.gems(26, 243, 250, 257)
    # -- paddock A (cols 244-257): two dinos, a wrecked jeep, the fences ------------------
    W.ent("zoo-fence", 243, FLOOR)
    W.ent("zoo-fence", 258, FLOOR)
    W.ent("dino", 249, FLOOR)
    W.ent("dino", 254, FLOOR)
    W.stamp("jeep-wreck", 246, 32)
    W.stamp("ribcage", 253, 33)
    # -- the feeding pit (cols 259-267): the cracked tile down to the breaker's alcove ---
    shaft(W, 261, 36, 39, back=None)
    W.stamp("sign-service", 259, 32)
    W.stamp("dino-skull", 264, 33)
    W.pickup("heal", 266, 35)
    W.ledge("canopy-deck", 264, 267, 32)
    walkway(W, 266, 283, 28)
    W.hang("coconut", 268, 29)
    W.gems(26, 270, 275, 281)
    # -- paddock B (cols 269-280) ------------------------------------------------------------
    W.ent("zoo-fence", 268, FLOOR)
    W.ent("zoo-fence", 281, FLOOR)
    W.ent("dino", 272, FLOOR)
    W.ent("dino", 277, FLOOR)
    W.stamp("rock-big", 273, 34)
    W.stamp("egg-nest", 278, 34)
    W.ent("drone", 275, 22)
    W.gems(31, 274)
    # -- the antechamber: a hatch down to the tunnels, then the exit gate -----------------
    grate(W, 283, 286, FLOOR, 39, back=None)
    W.ent("checkpoint", 287, FLOOR)
    # the cliff over the exit gate, the great gate in it, the corridor to the marina
    W.fill(288, 0, 299, 31)
    W.assembly("park-exit", 288, 25, layer="front")
    W.solidify(288, 25, 299, 31, True)
    W.solidify(288, 32, 299, 35, False)
    W.add("power-gate", 293 * 8, FLOOR * 8)
    W.deco("tiki-torch", 286, FLOOR)
    W.deco("tiki-torch", 298, FLOOR)
    # the jungle: foliage and rocks along the way
