#!/usr/bin/env python3
"""Lays out Satoshi Canyon (level 5) and saves its six rooms through GBA-Studio's MCP
server, like tools/eth-city-day/build-rooms.py does for Ethereum City.

Running it again REPLACES the rooms below, so once they have been edited by hand in the
studio, edit them there instead.

Satoshi Canyon is a metroidvania: from the town of Satoshi Gulch, three areas can be
done in any order, each ending at a signer's key console. The vault door at the bottom of
the mine opens only when all three are signed ("3 of 3 multisig"):

- Eagle Mesa (west, up): mesas, a chasm crossed by mine cart, a prop to shoot that drops
  a step of ore, a pink-crate arch, a laser grid and a gondola to the eagle's summit;
- the jail (east): across the gorge by cart, or over the rooftops by the saloon's lift
  and two aerial tramways, to beat the Bad Cops and free the Bitcoin Puppet;
- the Deep (below): three levels of mine, lifts and lava carts down to the far west.

Everything is drawn in LEVEL tiles (col, row) of the stitched 360x120 map that
logic/build.rs makes, so seams between rooms line up by construction:

    room             box (cols x rows)     tileset
    btc-canyon       0-119   x 0-59        satoshi-day
    btc-town         120-239 x 0-59        satoshi-day
    btc-gorge        240-329 x 0-59        satoshi-day
    satoshi-mine     0-179   x 60-119      satoshi-deep
    satoshi-deep     180-329 x 60-119      satoshi-deep
    inscriber-vault  330-359 x 100-119     satoshi-deep

A room is a plan of one character a tile (`#` rock, `=` a one-way plank, `.` air),
autotiled from the tilegen block layout, plus decor stamps from
project/generated/tilesets/satoshi-day-manifest.json, a back wall and entities.

Wagons (carts, lifts, gondolas) ride from where they stand (their platform's left column
and surface row) to a destination while their channel's lever is on. A wassie's level
shot flies two tiles above the row it stands on, so a lever `bottom` row of floor-1 (or
floor-2 beside a wagon, whose deck is a tile up) is hit from both.

    python3 tools/satoshi-canyon/build-rooms.py                  # write (studio open)
    python3 tools/satoshi-canyon/build-rooms.py --preview DIR    # only draw PNGs + ASCII

STUDIO_PORT picks the studio's port (default 4519).
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJECT = os.path.join(ROOT, "project")
PORT = os.environ.get("STUDIO_PORT", "4519")
URL = f"http://127.0.0.1:{PORT}/mcp"

LAYOUT = [
    ["tl", "t", "tr", "pillar-top", "inner-tl", "inner-tr", "single", "t-alt"],
    ["l", "c", "r", "pillar", "inner-bl", "inner-br", "c-alt", "c-alt2"],
    ["bl", "b", "br", "pillar-bottom", "platform-l", "platform", "platform-r", "spikes"],
    ["tuft", "flower", "rock", "torch", "back", "back-alt", "window", "back-shadow"],
    ["slope-up", "slope-down", "gentle-up-1", "gentle-up-2", "gentle-down-1", "gentle-down-2", "stalactite", "vine"],
]
BLOCK = {name: (col, row) for row, names in enumerate(LAYOUT) for col, name in enumerate(names)}
CLASSES = ["empty", "solid", "oneway", "slope-up", "slope-down", "hazard",
           "slope-up-low", "slope-up-high", "slope-down-high", "slope-down-low"]
OVR = {name: i + 1 for i, name in enumerate(CLASSES)}

COLS, ROWS = 360, 120

SKY = [
    {"image": "generated/backgrounds/satoshi-day-sky.png", "parallax": {"x": 0, "y": 0}},
    {"image": "generated/backgrounds/satoshi-day-mesas.png", "parallax": {"x": 20, "y": 0}},
]
CAVE = [{"image": "generated/backgrounds/satoshi-deep-back.png", "parallax": {"x": 30, "y": 30}}]

#           id                name                          tileset         ox   oy  sw sh dim backgrounds
ROOMS = [
    ("btc-canyon",      "Satoshi Canyon: Eagle Mesa", "satoshi-day",    0,   0,  4, 3, 1, SKY),
    ("btc-town",        "Satoshi Gulch",              "satoshi-day",    120, 0,  4, 3, 1, SKY),
    ("btc-gorge",       "The gorge and the jail",     "satoshi-day",    240, 0,  3, 3, 1, SKY),
    ("satoshi-mine",    "Satoshi mines: west",        "satoshi-deep",   0,   60, 6, 3, 3, CAVE),
    ("satoshi-deep",    "Satoshi mines: east",        "satoshi-deep",   180, 60, 5, 3, 3, CAVE),
    ("inscriber-vault", "Inscriber's vault (boss arena)", "satoshi-deep", 330, 100, 1, 1, 3, CAVE),
]
# The level's top-left screen on the studio's world map.
WORLD_AT = (0, 21)

WARNINGS = []


def block_tile(name, qx, qy):
    c, r = BLOCK[name]
    return (r * 2 + qy) * 16 + c * 2 + qx


def hash01(x, y, seed):
    h = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967296


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        if default is None:
            raise
        return default


def base_collision():
    out = {}
    for rng, cls in [((0, 71), "solid"), ((80, 87), "solid"), ((72, 77), "oneway")]:
        for t in range(rng[0], rng[1] + 1):
            out[t] = cls
    for t in (145, 146, 150, 151, 152, 153):
        out[t] = "solid"
    for t in (78, 79, 94, 95):
        out[t] = "hazard"
    return out


MANIFEST = load_json(os.path.join(PROJECT, "generated/tilesets/satoshi-day-manifest.json"), {"tilesets": {}})


class Room:
    def __init__(self, rid, name, tileset, ox, oy, sw, sh, dim, backgrounds):
        self.id, self.name, self.tileset = rid, name, tileset
        self.ox, self.oy, self.sw, self.sh = ox, oy, sw, sh
        self.w, self.h = sw * 30, sh * 20
        self.dim, self.backgrounds = dim, backgrounds
        self.plan = [["#"] * self.w for _ in range(self.h)]
        self.front = [[None] * self.w for _ in range(self.h)]
        self.back = [[None] * self.w for _ in range(self.h)]
        self.ovr = [[0] * self.w for _ in range(self.h)]
        self.entities = []
        doc = load_json(os.path.join(PROJECT, "studio/tilesets", tileset + ".json"), {})
        self.coll = {int(k): v for k, v in doc.get("collision", {}).items()} or base_collision()
        ts = MANIFEST["tilesets"].get(tileset, {})
        self.stamps = {s["name"]: s for s in ts.get("stamps", [])}

    def has(self, x, y):
        return self.ox <= x < self.ox + self.w and self.oy <= y < self.oy + self.h


class World:
    def __init__(self):
        self.rooms = [Room(*r) for r in ROOMS]
        self.count = {}
        self.posts = []

    def room(self, x, y):
        for r in self.rooms:
            if r.has(x, y):
                return r
        return None

    def cell(self, x, y):
        r = self.room(x, y)
        return (r, x - r.ox, y - r.oy) if r else (None, 0, 0)

    def get(self, x, y):
        r, lx, ly = self.cell(x, y)
        return r.plan[ly][lx] if r else "#"

    def set(self, x, y, c):
        r, lx, ly = self.cell(x, y)
        if r:
            r.plan[ly][lx] = c
            r.front[ly][lx] = None
            r.ovr[ly][lx] = 0

    # -- terrain ---------------------------------------------------------------------
    def fill(self, x0, y0, x1, y1, c="#"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def air(self, x0, y0, x1, y1):
        self.fill(x0, y0, x1, y1, ".")

    def plank(self, x0, x1, y):
        self.fill(x0, y, x1, y, "=")

    # -- art -------------------------------------------------------------------------
    def stamp(self, name, x, y, n=1, down=1):
        """Stamp `name` with its top-left at (x, y), `n` times across and `down` times
        down. Art over rock keeps the rock; over air, its collision joins the plan."""
        r0 = self.room(x, y)
        e = r0.stamps.get(name) if r0 else None
        if e is None:
            WARNINGS.append(f"no stamp {name} for {r0.tileset if r0 else '?'}")
            return
        back = e.get("layer") == "Back wall"
        for k in range(n):
            for j in range(down):
                for sr in range(e["h"]):
                    for sc in range(e["w"]):
                        t = e["tile"] + sr * 16 + sc
                        if t in e.get("blank", []):
                            continue
                        xx, yy = x + sc + k * e["w"], y + sr + j * e["h"]
                        r, lx, ly = self.cell(xx, yy)
                        if not r or r.tileset != r0.tileset:
                            continue
                        cls = r.coll.get(t, "empty")
                        p = r.plan[ly][lx]
                        if back:
                            if p != "#":
                                r.back[ly][lx] = t
                            continue
                        if p == "#":
                            continue  # decor never covers rock
                        if p == "=" and cls == "empty":
                            continue  # nor a plank
                        r.front[ly][lx] = t
                        if cls == "hazard":
                            r.plan[ly][lx] = "~"

    def back_rect(self, x0, y0, x1, y1, windows=None, alt=0.2, shadow_top=False, seed=7):
        """A back wall of 16 px blocks over the open cells of the rectangle."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r, lx, ly = self.cell(x, y)
                if not r:
                    continue
                bx, by = x // 2, y // 2
                name = "back-alt" if hash01(bx, by, seed) < alt else "back"
                if windows:
                    ex, ey, offx, offy = windows
                    if (bx - x0 // 2 - offx) % ex == 0 and (by - y0 // 2 - offy) % ey == 0 and y < y1 - 1:
                        name = "window"
                if shadow_top and by == y0 // 2:
                    name = "back-shadow"
                r.back[ly][lx] = block_tile(name, x % 2, y % 2)

    def facade(self, x0, y0, x1, y1, paint, windows, seed=7):
        """A painted plank front over the rectangle, in 16 px blocks: `paint` names the
        wall stamps (`red`, `teal`), `windows` = (every x, every y, x offset, y offset)."""
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                bx, by = (x - x0) // 2, (y - y0) // 2
                ex, ey, ox, oy = windows
                if (bx - ox) % ex == 0 and (by - oy) % ey == 0:
                    name = f"wall-{paint}-window"
                else:
                    name = f"wall-{paint}-alt" if hash01(x, y, seed) < 0.2 else f"wall-{paint}"
                self.stamp(name, x, y)

    # -- entities --------------------------------------------------------------------
    def _add(self, kind, px, py, props=None):
        r = self.room(px // 8, (py - 1) // 8)
        assert r, (kind, px // 8, (py - 1) // 8)
        r.entities.append({"type": kind, "x": px - r.ox * 8, "y": py - r.oy * 8, "props": props or {}})
        self.count[kind] = self.count.get(kind, 0) + 1

    def ent(self, kind, col, floor, **props):
        """An entity standing in column `col` on the floor whose top is row `floor`."""
        self._add(kind, col * 8 + 4, floor * 8, props)

    def block(self, kind, col, bottom):
        """A 16x16 block over cols col..col+1, rows bottom-1..bottom."""
        self._add(kind, (col + 1) * 8, (bottom + 1) * 8)

    def stack(self, kind, col, floor, n):
        """`n` blocks stacked on the floor whose top is row `floor`."""
        for i in range(n):
            self.block(kind, col, floor - 1 - 2 * i)

    def ent_px(self, kind, px, py, **props):
        self._add(kind, px, py, props)

    def pickup(self, kind, col, row, **props):
        self._add(kind, col * 8 + 4, (row + 1) * 8, props)

    def row_of(self, kind, row, *cols):
        """A row of pickups. The level holds at most 240 actors, so coins and diamonds
        are placed every other spot, worth two each."""
        if kind in ("coin", "diamond"):
            cols = cols[::2]
            for c in cols:
                self.pickup(kind, c, row, value=2)
            return
        for c in cols:
            self.pickup(kind, c, row)

    def hang(self, kind, col, ceil):
        """Hanging from the ceiling whose underside is the top of row `ceil`."""
        self._add(kind, col * 8 + 4, ceil * 8 + 8)

    def cable(self, left, surface, to_left, to_surface):
        """The tram cable a gondola's pulley runs along, three rows over its deck: the
        slope must be a whole number of tiles a row, one the art has pieces for."""
        (x0, y0), (x1, y1) = sorted([(left, surface), (to_left, to_surface)])
        run, rise = (x1 - x0) // abs(y1 - y0), y0 - y1
        assert run * abs(rise) == x1 - x0, (x0, y0, x1, y1)
        step = 1 if rise < 0 else -1
        name = f"cable-{'d' if rise < 0 else 'u'}{run}"
        self.stamp("cable", x0 - 2, y0 - 3)
        for i in range(abs(rise)):
            self.stamp(name, x0 + 2 + i * run, y0 - 3 + i * step)
        self.stamp("cable", x1 + 2, y1 - 3)

    def wagon(self, look, channel, left, surface, to_left, to_surface):
        """A wagon whose 4-tile deck starts at column `left` with its surface at the top
        of row `surface`, riding to (`to_left`, `to_surface`) while `channel` is on."""
        self._add("wagon", (left + 1) * 8 + 4, (surface + 1) * 8,
                  {"channel": channel, "dx": to_left - left, "dy": to_surface - surface, "look": look})

    def lever(self, channel, col, bottom):
        """A lever whose bottom is the bottom of row `bottom`; one a tile or two over
        the floor (beside a wagon) stands on a post."""
        self._add("lever", col * 8 + 4, (bottom + 1) * 8, {"channel": channel})
        floor = next((y for y in range(bottom + 1, bottom + 4) if self.get(col, y) in "#="), None)
        if floor and floor > bottom + 1:
            self.posts.append((col, bottom + 1, floor))

    def stand_posts(self):
        """The posts under raised levers, drawn once the terrain is laid."""
        for col, top, floor in self.posts:
            r, lx, ly = self.cell(col, top)
            name = "porch-post" if r.tileset == "satoshi-day" else "support-post"
            e = r.stamps.get(name)
            if e is None:
                WARNINGS.append(f"no stamp {name}")
                continue
            for y in range(top, floor):
                rr, x2, y2 = self.cell(col, y)
                rr.back[y2][x2] = e["tile"] + ((e["h"] - (floor - y)) % e["h"]) * 16

    def npc(self, kind, col, floor, text):
        self.ent(kind, col, floor, talk=text)

    def decor(self, kind, col, floor, **props):
        self.ent(kind, col, floor, **props)


# ---------------------------------------------------------------------------- autotile
def solidish(c):
    return c == "#"


def run(world, x, y, dx, dy, limit=3):
    n = 0
    while n < limit:
        x, y = x + dx, y + dy
        if not solidish(world.get(x, y)):
            return n
        n += 1
    return limit


def block_tile_at(world, x, y, c):
    if c == "#":
        dt, db = run(world, x, y, 0, -1), run(world, x, y, 0, 1)
        dl, dr = run(world, x, y, -1, 0), run(world, x, y, 1, 0)
        if dt == 0:
            v, qy = "t", 0
        elif db == 0:
            v, qy = "b", 1
        elif dt == 1:
            v, qy = "t", 1
        elif db == 1:
            v, qy = "b", 0
        else:
            v, qy = "m", y % 2
        if dl == 0 and dr == 0:
            h, qx = "p", x % 2
        elif dl == 0:
            h, qx = "l", 0
        elif dr == 0:
            h, qx = "r", 1
        elif dl == 1:
            h, qx = "l", 1
        elif dr == 1:
            h, qx = "r", 0
        else:
            h, qx = "m", x % 2
        if h == "p":
            name = {"t": "pillar-top", "m": "pillar", "b": "pillar-bottom"}[v]
        else:
            name = {("t", "l"): "tl", ("t", "m"): "t", ("t", "r"): "tr", ("m", "l"): "l", ("m", "m"): "c",
                    ("m", "r"): "r", ("b", "l"): "bl", ("b", "m"): "b", ("b", "r"): "br"}[(v, h)]
        if name == "c":
            if not solidish(world.get(x - 1, y - 1)):
                return block_tile("inner-tl", 0, 0)
            if not solidish(world.get(x + 1, y - 1)):
                return block_tile("inner-tr", 1, 0)
            if not solidish(world.get(x - 1, y + 1)):
                return block_tile("inner-bl", 0, 1)
            if not solidish(world.get(x + 1, y + 1)):
                return block_tile("inner-br", 1, 1)
            roll = hash01(x // 2, y // 2, 5)
            name = "c-alt" if roll < 0.12 else "c-alt2" if roll < 0.22 else "c"
        if name == "t" and hash01(x // 2, y // 2, 3) < 0.25:
            name = "t-alt"
        return block_tile(name, qx, qy)
    if c == "=":
        left, right = world.get(x - 1, y) == "=", world.get(x + 1, y) == "="
        name = "platform" if left and right else "platform-l" if right else "platform-r" if left else "platform"
        qx = 0 if name == "platform-l" else 1 if name == "platform-r" else x % 2
        return block_tile(name, qx, 0)
    return None


def resolve(world):
    for r in world.rooms:
        for ly in range(r.h):
            for lx in range(r.w):
                if r.front[ly][lx] is not None:
                    continue
                x, y = lx + r.ox, ly + r.oy
                c = r.plan[ly][lx]
                t = block_tile_at(world, x, y, c)
                if c == "." and world.get(x, y - 1) == "=" and r.back[ly][lx] is None:
                    # The plank's brace under it.
                    t = block_tile("platform", x % 2, 1)
                r.front[ly][lx] = t


# ------------------------------------------------------------------------------- talk
def talk(*pages):
    ok = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!:/-+.<>,'? ")
    for p in pages:
        rows = p.lstrip(">").split("\n")
        assert 1 <= len(rows) <= 3, p
        assert sum(len(r.replace(" ", "")) for r in rows) <= 72, p
        for row in rows:
            assert len(row) <= 22 and set(row) <= ok, row
    return "|".join(pages)


CL207 = talk(
    "GM! I RODE IN BEHIND\nYOU, STRAIGHT OUT OF\nTHE WORMHOLE.",
    "PINK CRATES SHATTER\nON YOUR SHIELD.\nPUMPS REFILL IT.",
    "SHOOT LEVERS TO RUN\nTHE CARTS AND LIFTS.\nASK THE SHERIFF!",
)
SHERIFF = talk(
    "HOWDY! THE VAULT\nDOWN THERE IS A\n3 OF 3 MULTISIG.",
    "THREE KEY CONSOLES.\nSHOOT EACH ONE\nTO SIGN IT.",
    "WEST: EAGLE MESA.\nEAST: MY OLD JAIL.\nDOWN: THE DEEP MINE.",
    ">ANY ORDER?",
    "ANY ORDER, PARTNER.\nBRING THEM SATS HOME!",
)
BARKEEP = talk(
    "WELCOME TO THE\nSATOSHI SALOON!",
    "SHOOT THE LEVER OUT\nBACK AND THE LIFT\nGOES TO THE ROOF.",
    "UP THERE, A TRAM\nRIDES TO THE WATER\nTOWER AND THE JAIL.",
)
COWGIRL = talk(
    "YEEHAW! BEST VIEW\nIN THE WHOLE GULCH.",
    "THE JAIL LINE LEAVES\nFROM THE TOWER.\nSKYLIGHT'S OPEN.",
    ">THANKS, PARDNER.",
)
PROSPECTOR = talk(
    "FORTY YEARS I DUG\nHERE. NEVER SOLD\nA SINGLE SAT.",
    "THE DEEP KEY IS FAR\nWEST ON LEVEL 3.\nMIND THE LAVA.",
    "LASERS STOP YOU BUT\nNOT YOUR BOLTS.\nTHINK ON THAT.",
)
PUPPET = talk(
    "OH MY GOD! THE BAD\nCOPS ARE DOWN!",
    "THEY LOCKED ME UP\nFOR HODLING. CAN\nYOU IMAGINE?",
    ">WHO ARE YOU?",
    "A BITCOIN PUPPET.\nI GUARD KEY TWO.",
    "I OPENED THE GATE.\nGO SIGN IT! HERE,\nTAKE THESE COINS.",
)


# ============================================================================ surface
def sky(W):
    """The open air over the surface, the ground under it, and the far cliffs."""
    W.air(0, 0, 329, 51)
    W.fill(0, 52, 329, 59)
    W.fill(326, 20, 329, 59)


def mesa(W):
    """Eagle Mesa and the ranch (cols 0-119)."""
    W.fill(0, 46, 79, 51)          # the mesa's foot: T1 on its east end
    W.fill(46, 40, 61, 45)         # T2, east of the chasm
    W.fill(0, 40, 23, 45)          # T3, west of it
    W.fill(0, 29, 7, 39)           # T4, the cliff the prop's ore reaches
    W.air(24, 28, 45, 59)          # the chasm, and the river at its bottom
    W.stamp("river", 24, 56, n=5)
    W.stamp("river", 42, 56)
    W.stamp("river-deep", 24, 58, n=5)
    W.stamp("river-deep", 42, 58)
    W.fill(66, 10, 76, 40)         # the eagle's butte, overhanging T1
    # A cave through the mesa's foot to the mine's west shaft.
    W.air(66, 48, 79, 51)
    W.air(66, 52, 71, 59)
    W.back_rect(66, 48, 79, 51, seed=11)
    W.back_rect(66, 52, 71, 59, seed=11)
    W.plank(70, 71, 56)
    W.plank(80, 83, 49)            # a step up onto T1
    # T5's planks, the crate arch and T6, a rock shelf over the chasm.
    W.plank(12, 25, 23)
    W.fill(19, 14, 25, 18)
    W.fill(26, 23, 44, 25)
    # The prop puzzle's single plank.
    W.plank(10, 10, 32)

    # Rails over the chasm and the gondola's cable.
    W.stamp("rail", 20, 39, n=8)
    W.stamp("trestle", 24, 40, n=5)
    W.stamp("sign-eagle", 112, 48)
    W.stamp("sign-mine", 80, 43)
    W.stamp("windmill-tower", 96, 44)
    W.stamp("fence", 100, 50, n=2)
    W.stamp("hitch-post", 108, 50)
    W.stamp("eagle-nest", 70, 7)
    W.stamp("rope-rail", 12, 21, n=2)
    for x in (2, 19, 33, 60, 94, 105, 111):
        W.stamp("grass", x, 39 if x < 24 else 45 if x > 61 and x < 80 else 51)
    for x, y in [(86, 46), (117, 46), (57, 34)]:
        W.stamp("cactus-tall", x, y)
    for x, y in [(2, 27), (93, 49), (63, 43), (30, 20), (118, 49)]:
        W.stamp("cactus-small", x, y)
    for x, y in [(89, 50), (104, 50), (2, 38), (50, 38), (40, 21)]:
        W.stamp("dry-bush", x, y)
    for x, y in [(87, 51), (95, 51), (116, 51), (48, 39), (14, 39), (73, 9), (63, 45)]:
        W.stamp("flowers", x, y)
    W.stamp("cow-skull", 91, 50)
    W.stamp("rock-spire", 44, 50)

    # -- the ranch ---------------------------------------------------------------
    W.ent_px("windmill", 96 * 8 + 16, 44 * 8 + 6)
    W.decor("horse", 109, 52)
    W.decor("horse", 114, 52)
    W.decor("chicken", 101, 52, span=48)
    W.decor("chicken", 104, 52, span=40)
    W.decor("campfire", 94, 52)
    W.decor("cowfolk", 106, 52, look=2, span=64)
    W.decor("tumbleweed", 116, 52, span=240, speed=2)
    W.decor("lizard", 86, 52, span=48)
    W.decor("butterfly", 99, 47, span=32)
    W.decor("btc-flag", 119, 52)
    W.row_of("coin", 49, 100, 102, 104, 106)
    W.row_of("coin", 46, 81, 82)
    W.ent("sentry", 88, 52)

    # -- T1 and the cave -------------------------------------------------------------
    W.row_of("coin", 50, 74, 76, 78)
    W.row_of("diamond", 44, 69, 71, 73)
    W.decor("bat", 70, 48)
    W.ent("drone", 84, 36)

    # -- T2: the chasm cart -------------------------------------------------------------
    W.ent("checkpoint", 59, 40)
    W.wagon("cart", 6, 46, 39, 20, 39)
    W.lever(6, 53, 38)
    W.row_of("diamond", 36, 30, 33, 36, 39)
    W.row_of("coin", 37, 55, 57)
    W.decor("prairie-dog", 51, 40)
    W.decor("lizard", 57, 40, span=24)

    # -- T3: shoot the prop, and the ore drops into a step --------------------------------
    W.ent("checkpoint", 15, 40)
    W.lever(6, 12, 38)
    # Hung too high to jump onto, even from the cart's deck.
    W.block("ore-block", 9, 31)    # the prop, on the plank at col 10
    W.block("ore-block", 8, 29)    # resting half on the prop
    W.block("ore-block", 8, 27)
    W.row_of("coin", 37, 10, 11)
    W.decor("roadrunner", 18, 40, span=40)

    # -- T4 and T5: the pump, the arch of pink crates -----------------------------------
    W.ent("gas-pump", 2, 29)
    W.ent("checkpoint", 5, 29)
    W.row_of("diamond", 20, 13, 15, 17)
    W.block("plasma-crate", 21, 22)
    W.block("plasma-crate", 21, 20)
    W.decor("butterfly", 6, 22, span=24)

    # -- T6: the grid and the gondola -----------------------------------------------------
    W.ent("checkpoint", 27, 23)
    W.ent("gas-pump", 29, 23)
    W.ent("laser-grid", 32, 23)
    W.ent("gas-pump", 34, 23)
    W.wagon("bucket", 7, 38, 22, 62, 10)
    W.cable(38, 22, 62, 10)
    W.lever(7, 43, 21)
    W.row_of("diamond", 19, 26, 28)
    W.row_of("coin", 13, 48, 52, 56)
    W.decor("prairie-dog", 41, 23, every=150)

    # -- the summit: signer one -------------------------------------------------------
    W.lever(7, 68, 9)
    W.ent("checkpoint", 70, 10)
    W.ent("signer", 74, 10)
    W.pickup("heal", 76, 7)
    W.row_of("coin", 6, 68, 70, 72)
    W.decor("btc-flag", 66, 10)
    W.decor("vulture", 60, 6, span=200)
    W.decor("vulture", 22, 8, span=160, speed=2)
    W.decor("vulture", 90, 24, span=120)
    W.decor("balloon", 100, 12, span=320)


def town(W):
    """Satoshi Gulch, the hub (cols 120-239)."""
    # The sheriff's office and its flat roof.
    W.facade(142, 46, 151, 51, "teal", (3, 2, 0, 1), seed=2)
    W.plank(141, 150, 46)
    W.stamp("sheriff-sign", 141, 43)
    W.stamp("wanted", 142, 48)

    # The saloon: porch, storeroom, upper floor and roof.
    W.facade(155, 38, 174, 51, "red", (3, 3, 1, 0), seed=3)
    W.plank(152, 153, 49)
    W.plank(154, 175, 46)
    W.fill(156, 37, 176, 37)
    W.fill(155, 46, 162, 46)
    W.fill(155, 47, 155, 51)
    W.stamp("saloon-sign", 160, 39)
    W.stamp("swing-doors", 165, 48)
    W.stamp("window-lit", 156, 40)
    W.stamp("window-lit", 173, 40)
    W.stamp("window-shutter", 170, 48)
    W.stamp("railing", 164, 44, n=3)
    W.stamp("roof-trim", 156, 38, n=5)
    W.stamp("awning", 163, 47, n=3)
    for x in (154, 175):
        W.stamp("porch-post", x, 47)
    W.stamp("chimney", 163, 34)
    W.stamp("barrel", 152, 50)
    W.stamp("hitch-post", 171, 50)

    # The mine's headframe over its lift, and a plank up toward the bank.
    W.air(190, 52, 193, 59)
    W.back_rect(190, 52, 193, 59, seed=5)
    W.stamp("headframe", 186, 40)
    W.stamp("sign-mine", 183, 43)
    W.plank(195, 197, 46)

    # The bank, with a safe on its roof behind pink crates.
    W.back_rect(199, 43, 213, 51, windows=(3, 2, 1, 0), seed=4)
    W.stamp("roof-trim", 199, 43, n=4)
    W.fill(198, 42, 214, 42)
    W.stamp("bank-sign", 202, 44)
    W.fill(209, 37, 215, 37)
    W.fill(214, 38, 215, 41)

    # The store, and the water tower beside it.
    W.facade(216, 44, 227, 51, "teal", (3, 2, 1, 1), seed=6)
    W.stamp("awning", 218, 47, n=2)
    W.stamp("store-sign", 216, 44)
    W.stamp("tower-legs", 223, 29, down=6)
    W.stamp("water-tank", 223, 21)
    W.plank(221, 233, 28)

    # Street dressing.
    for x in (126, 141, 178, 197, 230):
        W.stamp("grass", x, 51)
    W.stamp("sign-eagle", 121, 48)
    W.stamp("sign-jail-way", 228, 48)
    W.stamp("sign-town", 124, 43)
    W.stamp("banner", 131, 44)
    W.stamp("crate-pile", 137, 49)
    W.stamp("wagon-wheel", 180, 49)
    W.stamp("cactus-tall", 128, 46)
    W.stamp("cactus-small", 214, 49)
    for x in (129, 150, 182, 213, 231):
        W.stamp("flowers", x, 51)
    W.stamp("dry-bush", 126, 50)
    W.stamp("rail", 232, 51, n=2)

    W.ent("player-start", 131, 52)
    W.ent("checkpoint", 135, 52)
    W.npc("cl207", 140, 52, CL207)
    W.npc("sheriff-wassie", 147, 52, SHERIFF)

    # The saloon's storeroom: shield your way in.
    W.stack("plasma-crate", 161, 52, 2)
    W.row_of("diamond", 49, 157, 159)
    W.pickup("emerald", 157, 51)
    W.pickup("heal", 159, 51)
    W.npc("barkeep-wassie", 167, 52, BARKEEP)
    W.row_of("coin", 44, 156, 158, 160, 162)

    # The lift to the roof, and the roof itself.
    W.wagon("lift", 1, 177, 51, 177, 37)
    W.lever(1, 183, 50)
    W.lever(1, 175, 36)
    W.ent("gas-pump", 157, 37)
    W.npc("cowgirl-wassie", 160, 37, COWGIRL)
    W.row_of("diamond", 31, 158, 161, 164)
    W.lever(2, 167, 35)
    W.wagon("bucket", 2, 169, 36, 217, 28)
    W.cable(169, 36, 217, 28)

    # The mine lift under the headframe.
    W.wagon("lift", 13, 190, 52, 190, 75)
    W.lever(13, 187, 50)
    W.ent("gas-pump", 199, 52)

    # The bank's roof and its safe.
    W.ent("gas-pump", 201, 42)
    W.row_of("coin", 40, 203, 205, 207)
    W.stack("plasma-crate", 209, 42, 2)
    W.pickup("emerald", 212, 40)
    W.pickup("heal", 213, 40)
    W.row_of("diamond", 39, 212, 213)

    # The water tower: its levers and the two tramways.
    W.lever(2, 222, 26)
    W.ent("checkpoint", 226, 28)
    W.lever(3, 231, 26)
    W.wagon("bucket", 3, 234, 28, 270, 40)
    W.cable(234, 28, 270, 40)
    W.row_of("diamond", 20, 224, 227, 230)
    W.row_of("emerald", 20, 222, 232)

    # The cart across the gorge, west side.
    W.ent("checkpoint", 229, 52)
    W.wagon("cart", 4, 236, 51, 265, 51)
    W.lever(4, 233, 50)
    W.row_of("coin", 49, 217, 219, 221)

    # Townsfolk and critters.
    W.decor("btc-flag", 143, 46)
    W.decor("btc-flag", 176, 37)
    W.decor("btc-flag", 198, 42)
    W.decor("horse", 150, 52)
    W.decor("horse", 172, 52)
    W.decor("cowfolk", 128, 52, look=0, span=48)
    W.decor("cowfolk", 158, 46, look=1, span=96)
    W.decor("cowfolk", 205, 52, look=2, span=72, speed=2)
    W.decor("cowfolk", 218, 52, look=1, span=56)
    W.decor("cowfolk", 168, 37, look=0, span=32)
    W.decor("chicken", 123, 52, span=32)
    W.decor("chicken", 211, 52, span=48)
    W.decor("campfire", 215, 52)
    W.decor("tumbleweed", 150, 52, span=320)
    W.decor("tumbleweed", 205, 52, span=200, speed=2)
    W.decor("butterfly", 124, 47, span=40)
    W.decor("butterfly", 206, 38, span=32)
    W.decor("steam-vent", 164, 34, every=100)
    W.decor("balloon", 140, 14, span=400)
    W.decor("balloon", 225, 8, span=240, speed=2)
    W.decor("vulture", 190, 20, span=240)


def gorge(W):
    """The gorge, the jail and Boot Hill (cols 240-329)."""
    W.air(240, 52, 264, 59)
    W.stamp("river", 240, 56, n=6)
    W.stamp("river", 261, 56)
    W.stamp("river-deep", 240, 58, n=6)
    W.stamp("river-deep", 261, 58)
    W.stamp("rail", 240, 51, n=8)
    W.stamp("trestle", 240, 52, n=6)

    # The jail: a roof with a skylight, the lobby, the cell and the signer's room.
    W.fill(274, 40, 312, 40)
    W.back_rect(278, 41, 312, 51, windows=(4, 3, 2, 1), seed=8)
    W.fill(278, 41, 279, 47)
    W.air(287, 40, 290, 40)
    W.plank(284, 292, 46)
    W.fill(298, 41, 312, 45)
    W.fill(305, 46, 306, 47)
    W.fill(311, 46, 312, 51)
    W.stamp("jail-sign", 281, 37)
    W.stamp("jail-bars", 300, 46)
    W.stamp("wanted", 281, 42)
    W.stamp("sign-jail-way", 266, 47)
    W.stamp("barrel", 276, 50)

    # Boot Hill, behind the jail, and the mine's east shaft.
    W.plank(313, 315, 46)
    W.air(318, 52, 323, 59)
    W.back_rect(318, 52, 323, 59, seed=9)
    W.plank(322, 323, 56)
    for x, y in [(314, 50), (316, 50), (324, 50)]:
        W.stamp("tombstone", x, y)
    W.stamp("grave-cross", 313, 49)
    W.stamp("rock-spire", 322, 20)
    W.stamp("cactus-small", 267, 49)
    W.stamp("flowers", 270, 51)

    W.lever(4, 271, 50)
    W.ent("checkpoint", 275, 52)
    W.ent("gas-pump", 273, 52)
    W.stack("plasma-crate", 278, 52, 2)

    W.lever(3, 281, 38)
    W.row_of("coin", 37, 294, 297, 300)
    W.row_of("diamond", 34, 304, 307, 310)
    W.pickup("emerald", 309, 38)

    W.ent("gas-pump", 282, 52)
    W.ent("checkpoint", 292, 46)
    W.ent("bad-cop", 285, 52)
    W.ent("bad-cop", 294, 52)
    W.row_of("coin", 44, 285, 287, 289, 291)
    W.pickup("heal", 291, 44)
    W.stack("brick-block", 298, 52, 3)
    W.npc("btc-puppet", 302, 52, PUPPET)
    W.ent_px("power-gate", 306 * 8, 52 * 8)
    W.ent("signer", 308, 52)
    W.row_of("coin", 47, 307, 310)

    W.ent("checkpoint", 316, 52)
    W.row_of("diamond", 48, 314, 316, 324)
    W.decor("roadrunner", 270, 52, span=40)
    W.decor("roadrunner", 324, 52, span=24)
    W.decor("lizard", 315, 46, span=16)
    W.decor("vulture", 316, 28, span=96)
    W.decor("vulture", 252, 40, span=180, speed=2)
    W.decor("tumbleweed", 272, 40, span=120)
    W.decor("btc-flag", 312, 40)
    W.decor("butterfly", 250, 45, span=64)


# =============================================================================== mine
def mine(W):
    """Three levels of mine (rows 60-119) and the Inscriber's vault."""
    # Level 1, the rail yard: floor 76.
    W.air(14, 66, 325, 75)
    # Shafts from above: the west cave, the town's lift, Boot Hill.
    W.air(66, 60, 71, 65)
    W.air(190, 60, 193, 65)
    W.air(318, 60, 323, 65)
    for y, x in [(71, 66), (66, 70), (61, 66)]:
        W.plank(x, x + 1, y)
        W.plank(x + 252, x + 253, y)
    # Level 2, the crystal caverns: floor 96.
    W.air(56, 86, 297, 95)
    # Level 3, the Deep: floor 116; headroom over the signer's ledge.
    W.air(8, 104, 325, 115)
    W.air(8, 100, 36, 103)
    # West shaft between levels 1 and 2, and the east one.
    for x0 in (100, 280):
        W.air(x0, 76, x0 + 5, 85)
        W.plank(x0, x0 + 1, 91)
        W.plank(x0 + 4, x0 + 5, 86)
        W.plank(x0, x0 + 1, 81)
    # The express lift's shaft (west), clear of level 2; the middle lift's, 2 to 3.
    W.air(44, 76, 47, 103)
    W.air(150, 96, 153, 103)

    # Level 1's lava: crossed by cart.
    W.air(205, 76, 232, 82)
    W.stamp("lava", 205, 79, n=7)
    W.stamp("lava-deep", 205, 81, n=7)
    # Level 3's lava lake.
    W.air(70, 116, 100, 119)
    W.stamp("lava", 70, 116, n=7)
    W.stamp("lava", 97, 116)
    W.stamp("lava-deep", 70, 118, n=7)
    W.stamp("lava-deep", 97, 118)
    # Level 2's pool in the grotto.
    W.air(62, 96, 72, 97)
    W.stamp("pool", 62, 96, n=2)
    W.stamp("pool", 69, 96)

    # Levels 2 and 3: low ceilings that make the crate doors doors.
    W.fill(266, 86, 273, 91)
    W.fill(121, 104, 127, 111)
    # Level 3: the signer's ledge, the lever's niche in its pillar, the vault's approach.
    W.fill(8, 106, 19, 115)
    W.fill(32, 110, 37, 115)
    W.air(32, 112, 35, 115)
    W.fill(300, 104, 325, 107)
    W.fill(326, 100, 329, 107)
    W.air(326, 108, 329, 115)

    # The vault.
    W.air(330, 102, 357, 115)
    W.fill(330, 100, 359, 101)
    W.fill(330, 102, 330, 107)
    W.fill(358, 102, 359, 119)
    W.fill(330, 116, 357, 119)
    W.plank(331, 335, 111)
    W.plank(352, 357, 111)

    mine_art(W)
    level1(W)
    level2(W)
    level3(W)
    vault(W)


def mine_art(W):
    """Timbering, rails, lanterns, crystals and signs."""
    for x in range(24, 320, 22):
        for y, h in ((66, 10), (86, 10), (104, 12)):
            if (y == 86 and not 60 <= x <= 294) or (y == 66 and (44 <= x <= 47 or 205 <= x <= 232)):
                continue
            W.stamp("support-post", x, y, down=h // 4 + (1 if h % 4 else 0))
            W.stamp("support-beam", x - 1, y)
    for x in range(34, 320, 22):
        for y in (68, 88, 106):
            if (y == 88 and not 60 <= x <= 294):
                continue
            W.stamp("lantern", x, y)
    W.stamp("rail", 198, 75, n=11)
    W.stamp("rail", 64, 115, n=12)
    W.stamp("trestle", 205, 76, n=7)
    W.stamp("lift-cable", 191, 60, down=4)
    W.stamp("lift-cable", 45, 76, down=7)
    W.stamp("lift-cable", 151, 96, down=2)
    W.stamp("sign-up", 185, 68)
    W.stamp("sign-exit", 193, 68)
    W.stamp("sign-l1", 74, 68)
    W.stamp("sign-l1", 250, 68)
    W.stamp("sign-l2", 110, 88)
    W.stamp("sign-l2", 290, 88)
    W.stamp("sign-l3", 160, 106)
    W.stamp("sign-l3", 54, 106)
    W.stamp("sign-lift", 26, 108)
    W.stamp("sign-vault", 292, 106)
    W.stamp("vault-wall", 308, 108, n=1)
    W.stamp("vault-wall", 336, 104, n=3)
    W.stamp("ladder", 102, 76, down=4)
    W.stamp("ladder", 282, 76, down=4)
    W.stamp("pickaxe-rack", 28, 73)
    W.stamp("cart-wreck", 56, 74)
    W.stamp("cart-wreck", 246, 114)
    for x, y in [(60, 93), (80, 93), (118, 93), (246, 93), (294, 93), (140, 113), (262, 113), (86, 73), (306, 73)]:
        W.stamp("crystal-blue", x, y)
    for x, y in [(57, 87), (94, 93), (176, 87), (232, 93), (124, 105), (200, 113), (12, 100)]:
        W.stamp("crystal-pink", x, y)
    for x, y in [(75, 94), (130, 94), (215, 94), (172, 114), (33, 74), (270, 74), (16, 104)]:
        W.stamp("crystal-small", x, y)
    for x, y in [(138, 70), (270, 68), (200, 88), (96, 108), (214, 108)]:
        W.stamp("gold-vein", x, y)
    for x, y in [(90, 94), (190, 94), (116, 114), (36, 94), (256, 94), (150 + 30, 114)]:
        W.stamp("mushrooms", x, y)
    for x, y in [(52, 73), (120, 73), (228, 93), (106, 113)]:
        W.stamp("stalagmite", x, y)
    for x, y in [(30, 66), (170, 66), (84, 86), (226, 86), (182, 104), (270, 104)]:
        W.stamp("roots", x, y)
    W.stamp("pipe", 156, 68, n=4)
    W.stamp("pipe", 262, 106, n=3)
    W.stamp("coin-pile", 350, 113)
    W.stamp("coin-pile", 332, 113)
    W.stamp("skull", 60, 114)


def level1(W):
    # West camp.
    W.pickup("heal", 16, 73)
    W.row_of("coin", 73, 20, 23, 26, 29)
    W.decor("miner-worker", 36, 76)
    W.decor("rat", 52, 76, span=64)
    W.decor("glowfly", 18, 69, span=24)
    # The express lift, parked flush with the floor.
    W.wagon("lift", 10, 44, 76, 44, 115)
    # The west cave shaft.
    W.ent("checkpoint", 74, 76)
    W.row_of("diamond", 70, 80, 83, 86)
    W.ent("crawler", 88, 76)
    W.stack("ore-block", 118, 76, 2)
    W.row_of("coin", 73, 112, 114, 124, 126)
    W.ent("sentry", 136, 76)
    W.hang("stalactite", 128, 66)
    W.row_of("diamond", 70, 150, 153, 156)
    W.pickup("emerald", 162, 70)
    W.decor("mole", 168, 76)
    # By the town lift.
    W.npc("prospector-wassie", 181, 76, PROSPECTOR)
    W.lever(13, 195, 74)
    W.ent("checkpoint", 197, 76)
    # The lava crossing.
    W.lever(8, 199, 74)
    W.wagon("cart", 8, 201, 75, 233, 75)
    W.lever(8, 239, 74)
    W.hang("stalactite", 213, 66)
    W.hang("stalactite", 223, 66)
    W.row_of("diamond", 70, 214, 218, 222)
    W.ent("checkpoint", 241, 76)
    # East.
    W.stack("ore-block", 254, 76, 2)
    W.row_of("coin", 73, 246, 249, 260)
    W.ent("sentry", 266, 76)
    W.ent("crawler", 298, 76)
    W.row_of("coin", 73, 290, 306)
    for x in (60, 110, 172, 258, 302):
        W.decor("bat", x, 66)
    W.decor("rat", 130, 76, span=80)
    W.decor("rat", 276, 76, span=48)
    W.decor("drip", 92, 67, every=90)
    W.decor("drip", 166, 67, every=140)
    W.decor("drip", 286, 67, every=110)
    for x, y in [(212, 74), (228, 73), (120, 69)]:
        W.decor("glowfly", x, y, span=32)


def level2(W):
    # The crystal grotto, past the pool.
    W.pickup("emerald", 58, 92)
    W.row_of("diamond", 91, 63, 66, 69)
    W.row_of("diamond", 94, 76, 78, 80)
    W.stack("ore-block", 84, 96, 2)
    W.ent("checkpoint", 108, 96)
    W.row_of("coin", 93, 114, 117, 120)
    W.ent("crawler", 128, 96)
    W.hang("stalactite", 122, 86)
    W.hang("stalactite", 136, 86)
    # The lift to the Deep, its lever behind the grid: shoot through it.
    W.ent("checkpoint", 144, 96)
    W.wagon("lift", 9, 150, 96, 150, 115)
    W.ent("gas-pump", 156, 96)
    W.ent("laser-grid", 159, 96)
    W.lever(9, 164, 94)
    W.ent("gas-pump", 169, 96)
    W.row_of("diamond", 91, 174, 177, 180)
    # The vein gallery east.
    W.stack("ore-block", 188, 96, 2)
    W.ent("sentry", 204, 96)
    W.stack("ore-block", 218, 96, 3)
    W.row_of("coin", 93, 196, 199, 210, 213)
    W.ent("crawler", 236, 96)
    W.pickup("heal", 252, 93)
    W.row_of("diamond", 89, 224, 227, 230)
    W.ent("gas-pump", 262, 96)
    W.stack("plasma-crate", 270, 96, 2)
    W.ent("checkpoint", 290, 96)
    for x in (70, 142, 208, 258):
        W.decor("bat", x, 86)
    W.decor("rat", 190, 96, span=64)
    W.decor("mole", 296, 96, every=160)
    W.decor("mole", 94, 96, every=130)
    W.decor("drip", 67, 87, every=70)
    W.decor("drip", 246, 87, every=120)
    for x, y in [(62, 89), (74, 91), (88, 88), (132, 90), (188, 89), (232, 90)]:
        W.decor("glowfly", x, y, span=40)


def level3(W):
    # The signer's chamber, far west.
    W.ent("signer", 11, 106)
    W.row_of("diamond", 102, 14, 17)
    W.pickup("heal", 9, 103)
    W.wagon("lift", 11, 20, 115, 20, 106)
    W.stack("ore-block", 32, 116, 2)
    W.lever(11, 34, 114)
    W.row_of("coin", 113, 25, 27, 29)
    # The express lift's lever.
    W.ent("checkpoint", 58, 116)
    W.lever(10, 52, 114)
    # The lava lake.
    W.lever(12, 63, 114)
    W.wagon("cart", 12, 101, 115, 66, 115)
    W.lever(12, 108, 114)
    W.row_of("diamond", 110, 76, 80, 84, 88, 92)
    W.hang("stalactite", 82, 104)
    W.hang("stalactite", 94, 104)
    W.row_of("coin", 113, 112, 115, 118)
    # Pink crates across the way west: the shield's key to the Deep.
    W.ent("gas-pump", 117, 116)
    W.stack("plasma-crate", 123, 116, 2)
    W.ent("gas-pump", 131, 116)
    W.ent("crawler", 138, 116)
    W.pickup("emerald", 134, 110)
    # The foot of the middle lift.
    W.lever(9, 157, 114)
    # East: toward the vault.
    W.ent("sentry", 190, 116)
    W.stack("ore-block", 204, 116, 2)
    W.hang("stalactite", 214, 104)
    W.ent("crawler", 228, 116)
    W.row_of("coin", 113, 176, 179, 182, 220, 223)
    W.stack("ore-block", 240, 116, 2)
    W.ent("sentry", 266, 116)
    W.hang("stalactite", 268, 104)
    W.row_of("diamond", 110, 256, 259, 262)
    W.pickup("heal", 288, 113)
    W.ent("gas-pump", 296, 116)
    W.ent("checkpoint", 304, 116)
    W.ent("vault-door", 316, 116)
    for x in (64, 138, 210, 284):
        W.decor("bat", x, 104)
    W.decor("miner-worker", 150 + 24, 116)
    W.decor("rat", 120, 116, span=48)
    W.decor("rat", 244, 116, span=64)
    W.decor("drip", 112, 105, every=80)
    W.decor("drip", 196, 105, every=130)
    for x, y in [(30, 103), (76, 112), (92, 109), (232, 107), (274, 109)]:
        W.decor("glowfly", x, y, span=40)


def vault(W):
    W.ent("arena-edge", 330, 116)
    W.ent("inscriber", 349, 116)
    W.row_of("coin", 110, 332, 333, 334, 353, 354, 355)
    W.pickup("diamond", 333, 108)
    W.pickup("diamond", 354, 108)


def make_world():
    W = World()
    sky(W)
    mesa(W)
    town(W)
    gorge(W)
    mine(W)
    W.stand_posts()
    resolve(W)
    return W


# ----------------------------------------------------------------------------- output
def rle(cells):
    out, run_, value = [], 0, None
    for c in cells:
        if c == value:
            run_ += 1
        else:
            if value is not None:
                out += [run_, value]
            run_, value = 1, c
    out += [run_, value]
    return out


def room_doc(r):
    # The art maps repeated tiles onto one copy each (the manifest's `duplicates`), which
    # keeps a room within the console's background tiles.
    same = {int(k): v for k, v in MANIFEST["tilesets"].get(r.tileset, {}).get("duplicates", {}).items()}
    front = [0 if t is None else same.get(t, t) + 1 for row in r.front for t in row]
    back = [0 if t is None else same.get(t, t) + 1 for row in r.back for t in row]
    return {
        "version": 1,
        "name": r.name,
        "width": r.sw,
        "height": r.sh,
        "tileset": r.tileset,
        "layers": [
            {"name": "Back wall", "dim": True, "data": rle(back)},
            {"name": "Ground", "data": rle(front)},
        ],
        "backgrounds": r.backgrounds,
        "entities": r.entities,
        "dimLevel": r.dim,
    }


def rpc(name, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        text = resp.read().decode()
    if "data:" in text:
        text = [line[5:] for line in text.splitlines() if line.startswith("data:")][-1]
    res = json.loads(text)
    if "error" in res:
        raise SystemExit(f"{name}: {res['error']}")
    out = "\n".join(c["text"] for c in res["result"].get("content", []) if c["type"] == "text")
    if res["result"].get("isError"):
        raise SystemExit(f"{name}: {out}")
    return out


# ----------------------------------------------------------------------------- preview
def collision_of(r, lx, ly):
    for layer in (r.front, r.back):
        t = layer[ly][lx]
        if t is not None:
            c = r.coll.get(t, "empty")
            if c != "empty":
                return c
    return "empty"


MARKS = {"player-start": "P", "checkpoint": "C", "diamond": "o", "heal": "+", "sentry": "b", "crawler": "s",
         "drone": "v", "coin": "$", "power-gate": "h", "arena-edge": "X", "inscriber": "B", "bad-cop": "z",
         "emerald": "i", "cl207": "I", "stalactite": "3", "btc-puppet": "5", "laser-grid": "7",
         "gas-pump": "8", "sheriff-wassie": "c", "barkeep-wassie": "c", "prospector-wassie": "c",
         "cowgirl-wassie": "c", "lever": "!", "wagon": "_", "signer": "?", "vault-door": "]",
         "iron-gate": "[", "brick-block": "1", "ore-block": "2", "plasma-crate": "0"}


def preview(w, out):
    from PIL import Image, ImageDraw
    os.makedirs(out, exist_ok=True)
    big = Image.new("RGBA", (COLS * 8, ROWS * 8), (20, 20, 30, 255))
    grid = [["#"] * COLS for _ in range(ROWS)]
    col = {"diamond": (80, 220, 255), "emerald": (40, 230, 90), "heal": (255, 90, 120), "coin": (255, 220, 40),
           "checkpoint": (255, 255, 255), "player-start": (255, 160, 0), "lever": (255, 0, 0),
           "wagon": (0, 80, 255), "signer": (255, 200, 0)}
    marks = []
    for r in w.rooms:
        img = Image.new("RGBA", (r.w * 8, r.h * 8), (90, 160, 230, 255) if r.tileset == "satoshi-day" else (24, 16, 24, 255))
        for bg in r.backgrounds:
            path = os.path.join(PROJECT, bg["image"])
            if os.path.exists(path):
                b = Image.open(path).convert("RGBA")
                ys = range(0, r.h * 8, b.height) if bg["parallax"]["y"] else [r.h * 8 - b.height]
                for ox in range(0, r.w * 8, b.width):
                    for oy in ys:
                        img.alpha_composite(b, (ox, max(0, oy)))
        sheet_path = os.path.join(PROJECT, "generated/tilesets", r.tileset + ".png")
        sheet = Image.open(sheet_path).convert("RGBA") if os.path.exists(sheet_path) else None
        tiles = {}
        for grid_ in (r.back, r.front):
            for y in range(r.h):
                for x in range(r.w):
                    t = grid_[y][x]
                    if t is None or sheet is None:
                        continue
                    if t not in tiles:
                        tiles[t] = sheet.crop(((t % 16) * 8, (t // 16) * 8, (t % 16) * 8 + 8, (t // 16) * 8 + 8))
                    img.alpha_composite(tiles[t], (x * 8, y * 8))
        d = ImageDraw.Draw(img)
        if sheet is None:
            for y in range(r.h):
                for x in range(r.w):
                    c = r.plan[y][x]
                    if c != ".":
                        d.rectangle((x * 8, y * 8, x * 8 + 7, y * 8 + (7 if c == "#" else 2)),
                                    fill={"#": (150, 80, 50), "=": (200, 160, 90), "~": (40, 90, 220)}[c])
        for e in r.entities:
            x, y, k = e["x"], e["y"], e["type"]
            c = col.get(k, (255, 140, 0))
            if k in ("brick-block", "ore-block", "plasma-crate"):
                d.rectangle((x - 8, y - 16, x + 7, y - 1), outline=(255, 90, 220), fill=(200, 60, 180))
            elif k == "wagon":
                left, top = (x // 8 - 1) * 8, y - 8
                d.rectangle((left, top, left + 31, top + 7), fill=c)
                dx, dy = e["props"]["dx"] * 8, e["props"]["dy"] * 8
                d.line((left + 16, top, left + 16 + dx, top + dy), fill=c)
                d.rectangle((left + dx, top + dy, left + dx + 31, top + dy + 7), outline=c)
                d.text((left + 4, top - 10), str(e["props"]["channel"]), fill=c)
            elif k == "lever":
                d.rectangle((x - 6, y - 16, x + 5, y - 1), outline=c)
                d.text((x - 2, y - 14), str(e["props"]["channel"]), fill=c)
            elif k == "vault-door":
                d.rectangle((x - 8, y - 64, x + 7, y - 1), outline=(255, 200, 0), width=2)
            elif k in ("diamond", "emerald", "heal", "coin"):
                d.rectangle((x - 2, y - 6, x + 1, y - 3), fill=c)
            else:
                d.rectangle((x - 5, y - 24, x + 4, y - 1), outline=c)
                d.text((x - 3, y - 20), MARKS.get(k, k[0]), fill=c)
            mx, my = x // 8 + r.ox, (y - 1) // 8 + r.oy
            if k in ("brick-block", "ore-block", "plasma-crate"):
                mx = (x - 8) // 8 + r.ox
            if k in MARKS:
                marks.append((mx, my, MARKS[k]))
        img.save(os.path.join(out, r.id + ".png"))
        big.alpha_composite(img, (r.ox * 8, r.oy * 8))
        for y in range(r.h):
            for x in range(r.w):
                cls = collision_of(r, x, y) if sheet is not None else {"#": "solid", "=": "oneway", ".": "empty", "~": "hazard"}[r.plan[y][x]]
                grid[y + r.oy][x + r.ox] = {"solid": "#", "oneway": "=", "hazard": "~", "empty": "."}.get(cls, "/")
    problems = []
    for mx, my, ch in marks:
        if grid[my][mx] not in "." and not (len(grid[my][mx]) and grid[my][mx] in MARKS.values()):
            problems.append(f"{ch} at ({mx},{my}) stands in '{grid[my][mx]}'")
        grid[my][mx] = ch
    big.save(os.path.join(out, "overview.png"))
    big.resize((big.width // 2, big.height // 2), Image.NEAREST).save(os.path.join(out, "overview-half.png"))
    open(os.path.join(out, "collision.txt"), "w").write("\n".join("".join(r) for r in grid) + "\n")
    return problems


# The most actors a level holds (`logic/src/enemy.rs` MAX_ACTORS): the rest are lost.
MAX_ACTORS = 240


def report(w):
    blocks = sum(w.count.get(k, 0) for k in ("brick-block", "ore-block", "plasma-crate"))
    decor = ("vulture", "tumbleweed", "roadrunner", "lizard", "prairie-dog", "chicken", "horse", "cowfolk",
             "windmill", "campfire", "butterfly", "balloon", "glowfly", "mole", "btc-flag", "miner-worker",
             "drip", "steam-vent", "bat", "rat")
    deco = sum(w.count.get(k, 0) for k in decor)
    actors = sum(w.count.values()) - deco - sum(w.count.get(k, 0) for k in ("arena-edge", "inscriber", "player-start"))
    print(f"actors {actors} of {MAX_ACTORS}, decor {deco}, blocks {blocks}, wagons {w.count.get('wagon', 0)},"
          f" levers {w.count.get('lever', 0)}, signers {w.count.get('signer', 0)}")
    if actors > MAX_ACTORS:
        raise SystemExit("too many actors")
    for msg in sorted(set(WARNINGS)):
        print("warning:", msg)


def main():
    w = make_world()
    report(w)
    if "--preview" in sys.argv:
        for p in preview(w, sys.argv[sys.argv.index("--preview") + 1]):
            print("problem:", p)
        return
    if WARNINGS:
        raise SystemExit("missing stamps: not writing the rooms")
    for r in w.rooms:
        print(rpc("write_document", {"kind": "room", "id": r.id, "document": room_doc(r)}))
    world = json.loads(rpc("read_document", {"kind": "world"}))
    places = {r.id: (WORLD_AT[0] + r.ox // 30, WORLD_AT[1] + r.oy // 20) for r in w.rooms}
    have = {p["room"] for p in world["rooms"]}
    for p in world["rooms"]:
        if p["room"] in places:
            p["x"], p["y"] = places[p["room"]]
    for room, (x, y) in places.items():
        if room not in have:
            world["rooms"].append({"room": room, "x": x, "y": y})
    world["size"]["height"] = max(world["size"]["height"], max(WORLD_AT[1] + (r.oy // 20) + r.sh for r in w.rooms))
    print(rpc("write_document", {"kind": "world", "document": world}))


if __name__ == "__main__":
    main()
