"""The aquarium tunnels under Sol City's streets, and the crab lair under the beach.

- beach-tunnels (cols 0-89, rows 40-59): in by the beach's cracked patch (cols 40-42), out
  by the planks up to the beach's grate (80-83); in the west the floor over the crab lair
  is two cracked tiles deep: one slam breaks both (P8).
- storm-drain (90-209): in by Ocean Drive's manhole (145-147), out by the plaza's grate
  (161-164); fish, a gallery above the tunnel.
- service-tunnels (210-299): the breaker's alcove (under the zoo's feeding pit, plugged
  with sand towards the tunnel), the hatch up to the zoo by its exit gate (283-286).
- crab-lair (cols 0-59, rows 60-79): down from the tunnels' floor, a zigzag to a beacon,
  the arena of the Big Crab Bot, a sand wall and Smolsnip's cell with a pipe door (7).
"""
import rooms_talk as T
from rooms_street import shaft

FLOOR = 56  # the tunnels' floor: its top row; a wassie stands on row 55


def climb(W, x0, x1, floor):
    """A service shaft up through the ceiling (rows 40-43): walls of rock either side of cols
    x0..x1 from the ceiling down to four rows over the floor (the tunnel runs on under
    them), and planks in it every four rows, one above the other; at the top a grate
    (planks in the street's floor) holds only from above, so it is a way up and no way
    down."""
    W.air(x0, 40, x1, 43)
    W.fill(x0 - 1, 44, x0 - 1, floor - 5)
    W.fill(x1 + 1, 44, x1 + 1, floor - 5)
    for row in range(floor - 4, 37, -4):
        W.plank(x0, x1, row)


def glass(W, x0, x1, top=46, depth=8):
    """Aquarium glass along the back wall: frames in a row, the sea showing through."""
    for x in range(x0, x1 - 1, depth):
        W.stamp("tank-frame-v", x, top, height=8, layer="back")
        W.stamp("tank-frame-h", x + 1, top, width=depth - 2, layer="back")
        W.stamp("tank-frame-h", x + 1, top + 7, width=depth - 2, layer="back")
    W.stamp("tank-frame-v", x1 - 1, top, height=8, layer="back")


def tank_pipes(W, x, y0, y1):
    W.stamp("pipe-v", x, y0, height=y1 - y0 + 1, layer="back")


def tunnel_set(W, x0, x1, floor=FLOOR):
    """A tunnel from x0 to x1: its ceiling slab (rows 40-43), the open run."""
    W.fill(x0, 40, x1, 43)
    W.air(x0, 44, x1, floor - 1)


# =========================================================================== beach tunnels
def beach_tunnels(W):
    fb = 54  # this tunnel's floor is two rows higher: the lair's cracked chain needs the room
    W.fill(0, 40, 89, 43)
    W.air(2, 44, 88, fb - 1)
    W.fill(0, 44, 1, fb - 1)
    W.air(89, 44, 89, fb - 1)
    W.air(89, fb, 89, 55)
    # the beach's cracked patch (cols 39-42) drops in; planks climb to its grate (77-80)
    W.air(34, 40, 36, 43)
    W.air(80, 40, 83, 43)
    glass(W, 4, 32, top=45, depth=8)
    glass(W, 40, 76, top=45, depth=8)
    for y in range(40, 44, 2):
        W.stamp("pipe-v", 34, y, layer="back")
    # west: the floor over the crab lair is two tiles deep (cols 4-5), on the lair's plank
    shaft(W, 4, fb, 59, back="tech-wall", n=2)
    W.ent("checkpoint", 12, fb)
    W.stamp("coral-pink", 16, fb - 3)
    W.stamp("seaweed", 21, fb - 2)
    W.stamp("coral-orange", 25, fb - 2)
    # the gallery above the tunnel
    W.plank(26, 38, fb - 6)
    W.gems(fb - 8, 28, 33)
    for x in (30, 52, 66):
        W.deco("fish", x, fb - 3, span=48)
    W.ent("crab-bot", 48, fb)
    W.ent("crab-bot", 58, fb)
    W.stamp("reef-rock", 55, fb - 2)
    W.stamp("anemone", 70, fb - 2)
    W.gems(fb - 2, 58, 64)
    climb(W, 80, 83, fb)
    # the pipe from the crab lair's cell comes out here, by the way up
    W.door(7, "pipe", 66, fb)


# ============================================================================ storm drain
def storm_drain(W):
    tunnel_set(W, 90, 209)
    W.air(90, 50, 90, 55)
    W.air(209, 50, 209, 55)
    # the manhole's shaft (145-147) and the grate's (161-164)
    W.air(145, 40, 147, 43)
    W.air(161, 40, 164, 43)
    glass(W, 94, 140, depth=8)
    glass(W, 150, 160, depth=10)
    glass(W, 168, 204, depth=9)
    W.ent("checkpoint", 152, FLOOR)
    W.stamp("coral-tubes", 100, 53)
    W.stamp("seaweed", 108, 54)
    W.stamp("reef-rock", 116, 54)
    W.gems(52, 104)
    W.plank(104, 124, 49)
    W.gems(47, 108, 114)
    for x in (96, 112, 128, 136, 172, 188):
        W.deco("fish", x, 53, span=48)
    W.ent("crab-bot", 122, FLOOR)
    W.ent("crab-bot", 176, FLOOR)
    climb(W, 161, 164, FLOOR)
    W.stamp("anemone", 168, 54)
    W.stamp("coral-orange", 184, 54)
    W.stamp("coral-pink", 192, 53)
    W.plank(176, 196, 49)
    W.gems(47, 180, 188)
    W.pickup("heal", 140, 55)


# ========================================================================= service tunnels
def service_tunnels(W):
    tunnel_set(W, 210, 299)
    W.air(210, 50, 210, 55)
    W.fill(296, 44, 299, 55)
    glass(W, 214, 252, depth=8)
    W.stamp("coral-tubes", 224, 53)
    W.stamp("seaweed", 232, 54)
    W.gems(52, 228)
    W.ent("crab-bot", 240, FLOOR)
    # the breaker's alcove (cols 259-272), plugged with sand towards the tunnel; the
    # zoo's feeding pit comes down into it (cols 262-266)
    W.fill(256, 44, 258, 55)
    W.air(259, 44, 272, FLOOR - 1)
    W.air(262, 40, 266, 43)
    W.back("tech-wall", 259, 44, 272, FLOOR - 1)
    W.air(256, 52, 258, 55)
    for top in (52, 54):
        W.block("sand-block", 257, top)
    W.stamp("breaker-alcove", 264, 51, layer="back")
    W.stamp("sign-breaker", 246, 47)
    W.add("zoo-breaker", 267 * 8 + 4, FLOOR * 8)
    W.stamp("generator", 261, 53)
    W.stamp("console", 269, 53)
    W.gems(52, 261)
    W.pickup("heal", 272, 55)
    # a hatch up to the zoo
    climb(W, 283, 286, FLOOR)
    W.ent("checkpoint", 279, FLOOR)
    for x in (246, 252, 276, 292):
        W.deco("fish", x, 53, span=40)
    W.ent("crab-bot", 290, FLOOR)
    W.gems(52, 281)


# ============================================================================== crab lair
def crab_lair(W):
    """Rows 60-79. Down from the tunnels' floor through the cracked chain (cols 4-7), a zigzag of
    planks (and a shaft up to a grate at cols 9-12) to the foot (beacon), the arena (30 tiles from its edge at col 12), a sand wall at
    cols 42-43 and the cell with Smolsnip (46) and the pipe door (7)."""
    W.air(3, 60, 12, 63)
    W.air(3, 64, 41, 69)
    W.air(3, 70, 47, 75)
    # the way up: a shaft of planks (cols 9-12) under a grate in the tunnels' floor
    W.air(9, 55, 12, 59)
    W.plank(9, 12, 54)
    W.plank(3, 6, 72)
    W.plank(6, 9, 68)
    W.plank(9, 12, 64)
    W.plank(9, 12, 60)
    W.plank(9, 12, 56)
    W.back("tech-wall", 3, 60, 47, 75)
    W.ent("checkpoint", 5, 76)
    W.ent("arena-edge", 12, 76)
    W.ent("crab-boss", 35, 76)
    for top in (70, 72, 74):
        W.block("sand-block", 42, top)
    W.npc("smolsnip", 46, 76, T.SMOLSNIP)
    W.door(7, "pipe", 44, 76)
    # the lab: tanks, benches, a console
    W.stamp("crab-tank", 4, 70, layer="front")
    W.stamp("lab-bench", 14, 74, layer="front")
    W.stamp("server-rack", 22, 72, layer="front")
    W.stamp("console", 26, 73, layer="front")
    W.plank(17, 20, 72)
    W.plank(33, 36, 72)
    W.gems(63, 9)
    W.gems(70, 19)
    W.gems(73, 18, 35)
    W.pickup("heal", 24, 75)
