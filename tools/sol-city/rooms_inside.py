"""The hotel's climb, the pool party club and the neon arcade, in level tiles.

- hotel (cols 90-119, rows 60-99): lobby -> slab E2 by lowering the luggage tower (P3),
  plank A and slab W3 on, then slab E4 by shooting the prop that holds a trunk high (P4);
  E4 has door 2 out onto the roof pool deck, where the Cannonball waits.
- club (120-179, rows 60-79): the dance floor, the DJ's stage eight rows up, reached by
  shooting the prop under a speaker crate so it drops against the stage (P6); the DJ gives
  the Bass Cannon; the stage door steps out on the club tower's roof terrace.
- arcade (120-179, rows 80-99): cabinets, and a stash behind a wall of chrome that one
  charged Bass beam shatters whole (P10).
"""
import rooms_talk as T


def column(W, x, top, floor):
    """A gilded marble column from the floor up to row `top` (back wall)."""
    W.stamp("column-capital", x, top, layer="back")
    W.stamp("column-shaft", x, top + 2, down=floor - top - 4, layer="back")
    W.stamp("column-base", x, floor - 2, layer="back")


# =============================================================================== hotel
def hotel(W):
    W.air(92, 64, 117, 95)
    # Pink panelling up each floor's lower rows; above it the deco wallpaper and its arched
    # windows show.
    for x0, x1, y0, y1 in ((92, 117, 91, 95), (108, 117, 83, 87), (92, 107, 75, 79), (108, 117, 67, 71)):
        W.back("panel-pink", x0, y0, x1, y1)
        W.back("dado-pink", x0, y0, x1, y0)
    # -- the lobby (floor row 96) -------------------------------------------------------
    W.door(1, "deco", 93, 96)
    W.ent("checkpoint", 96, 96)
    W.stamp("checkin-desk", 98, 93)
    W.stamp("painting", 99, 91, layer="back")
    W.stamp("potted-palm", 105, 92)
    W.stamp("elevator-doors", 115, 92, layer="back")
    W.stamp("sofa-red", 109, 94)
    W.gems(91, 99, 103)
    # E2: the first floor's balcony, over the lobby's east end.
    W.fill(108, 88, 117, 89)
    # P3: the luggage tower, flush with the balcony, too tall to climb. Shoot its top
    # trunk from afar (up and across) and it is a step.
    for top in (88, 90, 92, 94):
        W.block("dock-crate", 106, top)

    # -- E2 (stand 87): plank A to the second floor --------------------------------------
    W.back("dado-pink", 108, 87, 117, 87)
    W.stamp("sofa-red", 112, 86)
    W.stamp("potted-palm", 115, 84)
    W.gems(85, 110)
    W.ledge("ledge-gold", 110, 113, 84)
    W.gems(82, 111, value=3)
    # W3: the second floor, west of the shaft (stand 79); the tower's plank A leads on.
    W.fill(92, 80, 107, 81)
    W.stamp("aquarium-wall", 94, 75, layer="back")
    W.stamp("potted-palm", 101, 76)
    W.gems(77, 97, 100)
    W.pickup("heal", 94, 79)
    # E4: the third floor's deck (stand 71), where door 2 goes out to the roof. Its west
    # end holds a prop (sand) and, hung half over the edge on it, a trunk (P4).
    W.fill(108, 72, 117, 73)
    W.block("sand-block", 107, 70)
    W.block("dock-crate", 106, 68)
    W.door(2, "glass", 113, 72)
    W.gems(68, 115)
    # Decoration: columns on the back wall, lamps, the pool sign.
    column(W, 92, 66, 80)
    W.stamp("hang-lamp", 97, 64)


# ================================================================================ club
def club(W):
    W.air(122, 62, 177, 75)
    # A daytime party: the deco wallpaper and its arched windows above, neon panelling below.
    W.back("clubwall", 122, 70, 177, 75)
    W.back("clubwall-dots", 136, 66, 177, 69)
    W.back("clubwall-diamond", 140, 68, 163, 69)
    # The dance floor (stand 75), tiled.
    # The stage (stand 67), eight rows up.
    W.fill(122, 68, 135, 75)
    W.stamp("dj-booth", 124, 65)
    W.npc("dj-wassie", 129, 68, T.DJ)
    W.add("gear-bass", 126 * 8 + 4, 68 * 8)
    W.door(5, "club", 132, 68)
    W.deco("speaker-stack", 122, 68)
    W.decor("disco-ball", 139 * 8, 64 * 8)
    W.gems(66, 127, 134, value=3)
    # P6: a sand prop on the stage's edge, a speaker crate hung off it.
    W.block("sand-block", 135, 66)
    W.block("dock-crate", 136, 64)
    # The floor: bar at the east, a ledge of gems over the dancers.
    W.stamp("bar", 166, 73)
    W.stamp("bottle-shelf", 164, 69, layer="back")
    W.door(4, "club", 172, 76)
    W.ent("checkpoint", 168, 76)
    W.deco("dancer", 141, 76)
    W.deco("dancer", 145, 76)
    W.deco("dancer", 150, 76)
    W.deco("dancer", 154, 76)
    W.deco("speaker-stack", 158, 76)
    W.ledge("ledge-gold", 146, 153, 70)
    W.gems(68, 148, 150)
    W.gems(73, 148)
    W.pickup("heal", 160, 75)


# ============================================================================== arcade
def arcade(W):
    W.air(122, 84, 177, 95)
    W.back("clubwall-dots", 122, 84, 177, 95)
    W.back("arcade-carpet", 122, 94, 177, 95)
    W.door(6, "club", 123, 96)
    for x in (131, 135, 139):
        W.stamp("cabinet-pink" if x % 8 else "cabinet-teal", x, 92)
    W.stamp("score-board", 133, 85)
    W.door(11, "metal", 172, 96)
    W.stamp("cabinet-teal", 165, 92)
    W.stamp("cabinet-pink", 168, 92)
    W.stamp("cabinet-pink", 127, 92)
    W.stamp("cabinet-teal", 143, 92)
    W.stamp("sign-arcade", 150, 85, layer="back")
    W.stamp("sign-arcade", 160, 85, layer="back")
    W.ledge("ledge-gold", 131, 136, 90)
    W.gems(88, 133)
    # P10: the stash, behind a wall of chrome (two blocks wide, three high): one charged
    # Bass beam shatters it whole.
    W.fill(144, 84, 157, 89)
    W.fill(156, 90, 157, 95)
    for col in (146, 148):
        for top in (90, 92, 94):
            W.block("chrome-block", col, top)
    W.gems(94, 150, 152, 154, value=5)
    W.gems(92, 151, 153, value=5)
    W.pickup("heal", 154, 95)
