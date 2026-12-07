"""The block-level planning kit behind tools/sol-city/build-rooms.py: rooms drawn in
LEVEL tiles, autotiled terrain, stamps from the Sol City tileset manifest, entities, the
checks on them, and the studio documents (see build-rooms.py).

A room is a plan of one character a tile (`#` ground, `=` a one-way ledge, `s` beach
sand, `~` water, `.` air, `X` a stamp that brings its own collision), two tile layers
("Back wall" and "Ground") and collision overrides. Everything is addressed in tiles of
the stitched level, the same ones the game, the tests and the route bot use.
"""
import json
import os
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

DAY = [
    {"image": "generated/backgrounds/sol-sky.png", "parallax": {"x": 0, "y": 0}},
    {"image": "generated/backgrounds/sol-skyline.png", "parallax": {"x": 20, "y": 0}},
]
JUNGLE = [
    {"image": "generated/backgrounds/zoo-sky.png", "parallax": {"x": 0, "y": 0}},
    {"image": "generated/backgrounds/zoo-jungle-far.png", "parallax": {"x": 25, "y": 0}},
]
DECO = [{"image": "generated/backgrounds/sol-deco.png", "parallax": {"x": 30, "y": 0}}]
AQUA = [{"image": "generated/backgrounds/sol-aqua.png", "parallax": {"x": 30, "y": 0}}]

#     id                 name                            tileset         sx  sy  sw sh  backgrounds
ROOMS = [
    ("beach", "Sol City: the beach", "sol-day", 0, 0, 3, 2, DAY),
    ("ocean-drive", "Sol City: Ocean Drive", "sol-day", 3, 0, 4, 2, DAY),
    ("jurassic-zoo", "Jurassic Zoo", "sol-jungle", 7, 0, 3, 2, JUNGLE),
    ("marina", "Sol City: the marina", "sol-day", 10, 0, 2, 2, DAY),
    ("beach-tunnels", "Beach Tunnels", "sol-interior", 0, 2, 3, 1, AQUA),
    ("storm-drain", "Storm Drain", "sol-interior", 3, 2, 4, 1, AQUA),
    ("service-tunnels", "Service Tunnels", "sol-interior", 7, 2, 3, 1, AQUA),
    ("crab-lair", "Crab Lair", "sol-interior", 0, 3, 2, 1, AQUA),
    ("hotel", "Hotel Solana Sands", "sol-interior", 3, 3, 1, 2, DECO),
    ("club", "Pool Party Club", "sol-interior", 4, 3, 2, 1, DECO),
    ("arcade", "Neon Arcade", "sol-interior", 4, 4, 2, 1, DECO),
    ("back-alley", "Back Alley", "sol-day", 6, 3, 4, 2, DAY),
    ("wormhole-hq", "Wormhole HQ", "sol-interior", 10, 2, 2, 3, DECO),
]
# The level's top-left screen on the studio's world map.
WORLD_AT = (0, 10)
COLS, ROWS = 360, 100

# Entity types the game's rules see, and what a map marker they leave (logic/build.rs).
MARKERS = {
    "player-start": "P", "checkpoint": "C", "diamond": "o", "heal": "+", "sentry": "b", "crawler": "s",
    "drone": "v", "dino": "x", "zookeeper": "e", "cosmo-wassie": "c", "portal": "w", "power-gate": "h",
    "bot-blockade": "m", "crab-bot": "a", "arena-edge": "X", "crab-boss": "B", "smolsnip": "f",
    "zoo-breaker": "E", "zoo-fence": "6", "coconut": "3", "lever": "!", "wagon": "_", "door": "@",
    "gear-cannonball": "<", "gear-bass": ">", "lifeguard-wassie": "c", "dj-wassie": "c", "surfer-wassie": "c",
}
BLOCKS = {"sand-block": "n", "dock-crate": "u", "soil-block": "y", "cracked-block": "(", "chrome-block": ")"}
# Markers that are actors in the game (all but the start and the arena's edge/boss).
NOT_ACTORS = {"player-start", "arena-edge", "crab-boss"}
GROUNDED = {"player-start", "checkpoint", "sentry", "crawler", "dino", "zookeeper", "cosmo-wassie", "portal",
            "power-gate", "bot-blockade", "crab-bot", "smolsnip", "crab-boss", "door", "lifeguard-wassie",
            "dj-wassie", "surfer-wassie"}
DECOR = ["seagull", "flamingo", "beach-ball", "sand-crab", "fish", "compy", "convertible", "tour-jeep", "jetski",
         "sol-folk", "pterodactyl", "blimp", "dolphin", "park-gate", "pelican", "parrot", "sunbather",
         "volleyball", "dancer", "disco-ball", "speaker-stack", "neon-sign", "sol-flag", "tiki-torch", "brazier",
         "bronto", "ice-cart", "water-glint", "butterfly"]


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        if default is None:
            raise
        return default


MANIFEST = load_json(os.path.join(PROJECT, "generated/tilesets/sol-city-manifest.json"))


def block_tile(name, qx, qy):
    c, r = BLOCK[name]
    return (r * 2 + qy) * 16 + c * 2 + qx


def hash01(x, y, seed):
    h = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967296


def base_collision():
    out = {}
    for rng, cls in [((0, 71), "solid"), ((80, 87), "solid"), ((72, 77), "oneway")]:
        for t in range(rng[0], rng[1] + 1):
            out[t] = cls
    for t in (145, 146, 150, 151, 152, 153):
        out[t] = "solid"
    for t in (78, 79, 94, 95):
        out[t] = "hazard"
    for t, c in [(129, "slope-up"), (144, "slope-up"), (130, "slope-down"), (147, "slope-down")]:
        out[t] = c
    return out


class Room:
    def __init__(self, rid, name, tileset, sx, sy, sw, sh, backgrounds):
        self.id, self.name, self.tileset = rid, name, tileset
        self.sx, self.sy, self.sw, self.sh = sx, sy, sw, sh
        self.ox, self.oy = sx * 30, sy * 20
        self.w, self.h = sw * 30, sh * 20
        self.backgrounds = backgrounds
        self.plan = [["#"] * self.w for _ in range(self.h)]
        self.front = [[None] * self.w for _ in range(self.h)]
        self.back = [[None] * self.w for _ in range(self.h)]
        self.ovr = [[0] * self.w for _ in range(self.h)]
        self.entities = []
        doc = load_json(os.path.join(PROJECT, "studio/tilesets", tileset + ".json"), {})
        self.coll = {int(k): v for k, v in doc.get("collision", {}).items()} or base_collision()
        self.stamps = {s["name"]: s for s in MANIFEST["tilesets"][tileset]["stamps"]}

    def has(self, x, y):
        return self.ox <= x < self.ox + self.w and self.oy <= y < self.oy + self.h


class World:
    def __init__(self):
        self.rooms = [Room(*r) for r in ROOMS]
        self.by_id = {r.id: r for r in self.rooms}
        self.warnings = []
        self.count = {}
        self.passages = []

    # -- addressing ---------------------------------------------------------------------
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

    # -- terrain ------------------------------------------------------------------------
    def fill(self, x0, y0, x1, y1, c="#"):
        """Cells x0..x1 by y0..y1, both ends included."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def air(self, x0, y0, x1, y1):
        self.fill(x0, y0, x1, y1, ".")

    def plank(self, x0, x1, y):
        self.fill(x0, y, x1, y, "=")

    def ledge(self, name, x0, x1, y):
        """A one-way ledge drawn with a stamp (2 wide), repeated over x0..x1."""
        self.air(x0, y, x1, y)
        for x in range(x0, x1 + 1, 2):
            self.stamp(name, x, y, width=min(2, x1 - x + 1))

    # -- art ------------------------------------------------------------------------------
    def entry(self, name, x, y):
        r = self.room(x, y)
        e = r.stamps.get(name) if r else None
        if e is None:
            self.warnings.append(f"no stamp {name} for {r.tileset if r else '?'} at ({x},{y})")
        return e

    def stamp(self, name, x, y, n=1, down=1, layer=None, width=None, height=None, flip_rows=None, solid=None):
        """Stamp `name` with its top-left at (x, y), `n` times across and `down` down.

        Art goes on the manifest's layer unless `layer` ("back"/"front") says otherwise.
        A front stamp's collision joins the plan; see-through (empty collision) front art
        never replaces terrain or a ledge, it goes on the back wall instead. `solid`
        forces the painted cells' collision class (an override).
        """
        e = self.entry(name, x, y)
        if e is None:
            return
        where = layer or ("back" if e.get("layer") == "Back wall" else "front")
        tw, th = width or e["w"] * n, height or e["h"] * down
        blank = set(e.get("blank", []))
        for j in range(th):
            for i in range(tw):
                t = e["tile"] + (j % e["h"]) * 16 + (i % e["w"])
                if t in blank:
                    continue
                self.put(x + i, y + j, t, where, solid)

    def put(self, x, y, t, where, solid=None):
        r, lx, ly = self.cell(x, y)
        if not r:
            return
        cls = r.coll.get(t, "empty")
        p = r.plan[ly][lx]
        if where == "back":
            r.back[ly][lx] = t
            if cls != "empty" and r.ovr[ly][lx] == 0 and p == ".":
                # Scenery on the back wall must not collide.
                r.ovr[ly][lx] = OVR["empty"]
        else:
            if solid is None and cls == "empty" and p != ".":
                # See-through art in front of terrain would cut a hole in it.
                if p == "=":
                    r.back[ly][lx] = t
                    return
                if p in "#sX":
                    return
                if p == "~":
                    return
            r.front[ly][lx] = t
            if solid is None:
                if cls != "empty":
                    r.plan[ly][lx] = {"solid": "X", "oneway": "=", "hazard": "~"}.get(cls, "X")
        if solid is not None:
            r.ovr[ly][lx] = OVR[solid]
            r.plan[ly][lx] = {"solid": "X", "oneway": "=", "hazard": "~", "empty": "."}[solid]

    def facade(self, x0, y0, x1, y1, paint, windows=None, crown=True, edges=True):
        """A painted art-deco front on the back wall over x0..x1 by y0..y1: `paint` is
        pink, mint, lav or peach; `windows` = (every x, every y, x offset, y offset) in
        2x2 blocks; a stepped crown on top and pilasters down the edges (pink and lav)."""
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                bx, by = (x - x0) // 2, (y - y0) // 2
                name = f"wall-{paint}"
                if windows:
                    ex, ey, ox, oy = windows
                    if bx >= ox and (bx - ox) % ex == 0 and (by - oy) % ey == 0 and by >= oy:
                        name = f"wall-{paint}-window"
                self.stamp(name, x, y, width=min(2, x1 - x + 1), height=min(2, y1 - y + 1))
        if crown:
            self.stamp(f"wall-{paint}-crown", x0, y0 - 2, width=x1 - x0 + 1)
        if edges and paint in ("pink", "lav"):
            self.stamp(f"wall-{paint}-pilaster", x0, y0, height=y1 - y0 + 1)
            self.stamp(f"wall-{paint}-pilaster", x1, y0, height=y1 - y0 + 1)

    def back(self, name, x0, y0, x1, y1):
        """A back-wall stamp tiled over x0..x1 by y0..y1."""
        self.stamp(name, x0, y0, width=x1 - x0 + 1, height=y1 - y0 + 1, layer="back")

    def back_block(self, name, x0, y0, x1, y1):
        """The base block `name` (back, back-alt, window, back-shadow) as a back wall
        over the open cells of the rectangle."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r, lx, ly = self.cell(x, y)
                if r and r.plan[ly][lx] != "#":
                    r.back[ly][lx] = block_tile(name, (x - x0) % 2, (y - y0) % 2)

    def front_solid(self, name, x, y, **kw):
        """A stamp painted in front as solid rock (a building's face, a sign in it)."""
        self.stamp(name, x, y, layer="front", solid="solid", **kw)


    def wall(self, x0, y0, x1, y1, paint, windows=None):
        """A solid pastel building face over x0..x1 by y0..y1 (2x2 blocks of `paint`),
        windows as in `facade`."""
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                bx, by = (x - x0) // 2, (y - y0) // 2
                name = f"wall-{paint}"
                if windows:
                    ex, ey, ox, oy = windows
                    if bx >= ox and (bx - ox) % ex == 0 and by >= oy and (by - oy) % ey == 0:
                        name = f"wall-{paint}-window"
                self.front_solid(name, x, y, width=min(2, x1 - x + 1), height=min(2, y1 - y + 1))


    def solidify(self, x0, y0, x1, y1, solid=True):
        """Makes the cells x0..x1 by y0..y1 solid (or air) for the game without touching the
        art there: the picture of a gate's pillars over a wall the wassie cannot pass."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r, lx, ly = self.cell(x, y)
                if r:
                    r.ovr[ly][lx] = OVR["solid" if solid else "empty"]
                    r.plan[ly][lx] = "X" if solid else "."

    def paint(self, x0, y0, x1, y1, tile_of):
        """Paints the cells x0..x1 by y0..y1 in front with `tile_of(x, y)` (a tile number or
        None to skip), leaving their collision alone."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r, lx, ly = self.cell(x, y)
                t = tile_of(x, y) if r else None
                if t is not None:
                    r.front[ly][lx] = t

    def assembly(self, name, x, y, layer=None):
        for part in MANIFEST["assemblies"][name]["parts"]:
            self.stamp(part["stamp"], x + part["x"], y + part["y"], layer=layer)

    # -- entities -------------------------------------------------------------------------
    def add(self, kind, px, py, props=None):
        r = self.room(px // 8, (py - 1) // 8)
        assert r, (kind, px // 8, (py - 1) // 8)
        e = {"type": kind, "x": px - r.ox * 8, "y": py - r.oy * 8, "props": props or {}}
        r.entities.append(e)
        self.count[kind] = self.count.get(kind, 0) + 1
        return e

    def ent(self, kind, col, floor, dx=0, **props):
        """Standing in column `col` on the floor whose top is row `floor`."""
        return self.add(kind, col * 8 + 4 + dx, floor * 8, props)

    def pickup(self, kind, col, row, value=None):
        return self.add(kind, col * 8 + 4, (row + 1) * 8, {} if value is None else {"value": value})

    def gems(self, row, *cols, value=2):
        for c in cols:
            self.pickup("diamond", c, row, value=value)

    def block(self, kind, col, top):
        """A 16x16 block over cols col..col+1 and rows top..top+1."""
        for dy in (0, 1):
            for dx in (0, 1):
                assert self.get(col + dx, top + dy) == ".", (kind, col, top, self.get(col + dx, top + dy))
        return self.add(kind, (col + 1) * 8, (top + 2) * 8)

    def door(self, link, look, col, floor, crown=True):
        """A doorway over cols col..col+1 standing on the floor whose top is row `floor`,
        framed by its crown."""
        if crown:
            self.stamp(f"doorway-{look}", col - 1, floor - 6)
        return self.add("door", (col + 1) * 8, floor * 8, {"link": link, "look": look})

    def npc(self, kind, col, floor, text):
        return self.ent(kind, col, floor, talk=text)

    def wagon(self, look, channel, left, surface, to_left, to_surface):
        """A wagon whose 4-tile deck starts at column `left` with its top at the top of
        row `surface`, riding to (`to_left`, `to_surface`) while `channel` is on."""
        return self.add("wagon", (left + 1) * 8 + 4, (surface + 1) * 8,
                        {"channel": channel, "dx": to_left - left, "dy": to_surface - surface, "look": look})

    def lever(self, channel, col, bottom):
        return self.add("lever", col * 8 + 4, (bottom + 1) * 8, {"channel": channel})

    def hang(self, kind, col, row):
        """Hanging with its top at the top of row `row` (its marker's cell)."""
        return self.add(kind, col * 8 + 4, (row + 1) * 8)

    def decor(self, kind, px, py, **props):
        assert kind in DECOR, kind
        return self.add(kind, px, py, props)

    def deco(self, kind, col, floor, dx=0, **props):
        """Decor standing in column `col` on the floor whose top is row `floor`."""
        return self.decor(kind, col * 8 + 4 + dx, floor * 8, **props)

    def passage(self, name, cells):
        """Declares an intended opening between rooms: `cells` as (x, y) of the side
        in the first room, checked against what the maps leave open."""
        self.passages.append((name, cells))


# ---------------------------------------------------------------------------- autotile
def run(world, x, y, dx, dy, limit=3):
    n = 0
    while n < limit:
        x, y = x + dx, y + dy
        if world.get(x, y) != "#":
            return n
        n += 1
    return limit


def terrain_tile(world, x, y):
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
        if world.get(x - 1, y - 1) != "#":
            return block_tile("inner-tl", 0, 0)
        if world.get(x + 1, y - 1) != "#":
            return block_tile("inner-tr", 1, 0)
        if world.get(x - 1, y + 1) != "#":
            return block_tile("inner-bl", 0, 1)
        if world.get(x + 1, y + 1) != "#":
            return block_tile("inner-br", 1, 1)
        roll = hash01(x // 2, y // 2, 5)
        name = "c-alt" if roll < 0.07 else "c-alt2" if roll < 0.12 else "c"
    if name == "t" and hash01(x // 2, y // 2, 3) < 0.2:
        name = "t-alt"
    return block_tile(name, qx, qy)


def sand_tile(world, r, x, y):
    top = 0
    while world.get(x, y - top - 1) == "s" and top < 4:
        top += 1
    if top < 2:
        s = r.stamps["sand-top"]
        return s["tile"] + top * 16 + x % 2
    s = r.stamps["sand-fill"]
    return s["tile"] + (y % 2) * 16 + x % 2


def water_tile(world, r, x, y):
    depth = 0
    while world.get(x, y - depth - 1) == "~" and depth < 6:
        depth += 1
    if depth < 2:
        return r.stamps["water"]["tile"] + depth * 16 + x % 2
    return r.stamps["water-deep"]["tile"] + (y % 2) * 16 + x % 2


def resolve(world):
    for r in world.rooms:
        for ly in range(r.h):
            for lx in range(r.w):
                if r.front[ly][lx] is not None:
                    continue
                x, y = lx + r.ox, ly + r.oy
                c = r.plan[ly][lx]
                if c == "#":
                    r.front[ly][lx] = terrain_tile(world, x, y)
                elif c == "=":
                    left, right = world.get(x - 1, y) == "=", world.get(x + 1, y) == "="
                    name = "platform" if left and right else "platform-l" if right else "platform-r" if left else "platform"
                    qx = 0 if name == "platform-l" else 1 if name == "platform-r" else x % 2
                    r.front[ly][lx] = block_tile(name, qx, 0)
                elif c == "s":
                    r.front[ly][lx] = sand_tile(world, r, x, y)
                elif c == "~":
                    r.front[ly][lx] = water_tile(world, r, x, y)
                elif c == "X":
                    r.front[ly][lx] = block_tile("c", x % 2, y % 2)
        # Braces under ledges that hang over nothing.
        for ly in range(1, r.h):
            for lx in range(r.w):
                x, y = lx + r.ox, ly + r.oy
                if (r.plan[ly][lx] == "." and r.plan[ly - 1][lx] == "=" and r.back[ly][lx] is None
                        and r.front[ly][lx] is None and r.front[ly - 1][lx] is not None
                        and 64 <= r.front[ly - 1][lx] < 80):
                    ends = (world.get(x - 1, y - 1) != "=", world.get(x + 1, y - 1) != "=")
                    if any(ends):
                        name = "platform-l" if ends[0] else "platform-r"
                        r.back[ly][lx] = block_tile(name, 0 if ends[0] else 1, 1)


def collision_of(r, lx, ly):
    if r.ovr[ly][lx]:
        return CLASSES[r.ovr[ly][lx] - 1]
    for layer in (r.front, r.back):
        t = layer[ly][lx]
        if t is not None:
            c = r.coll.get(t, "empty")
            if c != "empty":
                return c
    return "empty"


CHAR = {"empty": ".", "solid": "#", "oneway": "=", "hazard": "~", "slope-up": "/", "slope-down": "\\",
        "slope-up-low": "{", "slope-up-high": "{", "slope-down-high": "}", "slope-down-low": "}"}


def collision_map(world, markers=True):
    """The level as logic/build.rs will see it: rows of the level.rs legend."""
    grid = [["#"] * COLS for _ in range(ROWS)]
    for r in world.rooms:
        for ly in range(r.h):
            for lx in range(r.w):
                grid[r.oy + ly][r.ox + lx] = CHAR[collision_of(r, lx, ly)]
    problems = []
    if markers:
        for r in world.rooms:
            for e in r.entities:
                k = e["type"]
                x, y = e["x"] // 8 + r.ox, (e["y"] - 1) // 8 + r.oy
                if k in BLOCKS:
                    x, top = (e["x"] - 8) // 8 + r.ox, (e["y"] - 16) // 8 + r.oy
                    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                        if grid[top + dy][x + dx] != "." and not (dy == 1 and dx == 0 and grid[top + dy][x + dx] == "."):
                            problems.append(f"{k} at ({x},{top}) overlaps '{grid[top + dy][x + dx]}' at ({x + dx},{top + dy})")
                    grid[top + 1][x] = BLOCKS[k]
                elif k in MARKERS:
                    if grid[y][x] != ".":
                        problems.append(f"{k} at ({x},{y}) stands in '{grid[y][x]}'")
                    grid[y][x] = MARKERS[k]
    return ["".join(row) for row in grid], problems


def floor_at(rows, x, y):
    return 0 <= x < COLS and 0 <= y < ROWS and rows[y][x] in "#=/\\{}"


def check_world(world):
    """Mistakes the map would hide: floating people and doors, blocks with nothing under
    them, rooms open to each other where no passage was meant."""
    rows, problems = collision_map(world)
    tiles, _ = collision_map(world, markers=False)
    blocks = []
    for r in world.rooms:
        for e in r.entities:
            k = e["type"]
            if k in GROUNDED:
                x, y = e["x"] // 8 + r.ox, (e["y"] - 1) // 8 + r.oy
                cols = [x]
                if k == "door":
                    cols = range((e["x"] - 8) // 8 + r.ox, (e["x"] + 7) // 8 + r.ox + 1)
                    for cx in cols:
                        for up in range(4):
                            if tiles[y - up][cx] == "#":
                                problems.append(f"door at ({x},{y}) is in rock at ({cx},{y - up})")
                for cx in cols:
                    if not floor_at(tiles, cx, y + 1):
                        problems.append(f"{k} at ({x},{y}) floats: no floor at ({cx},{y + 1})")
            if k in BLOCKS:
                blocks.append(((e["x"] - 8) // 8 + r.ox, (e["y"] - 16) // 8 + r.oy, k))
    for x, top, k in blocks:
        below = top + 2
        held = any(floor_at(tiles, x + dx, below) for dx in (0, 1))
        held = held or any(t2 == below and abs(x2 - x) < 2 for x2, t2, _ in blocks)
        if not held:
            problems.append(f"{k} at ({x},{top}) has nothing under it")
    for i, (x, top, k) in enumerate(blocks):
        for x2, t2, k2 in blocks[i + 1:]:
            if abs(x - x2) < 2 and abs(top - t2) < 2:
                problems.append(f"blocks overlap at ({x},{top}) and ({x2},{t2})")
    return problems


def interfaces(world):
    """Every open pair of cells across the edge of two rooms, grouped into spans."""
    rows, _ = collision_map(world, markers=False)
    found = {}
    for r in world.rooms:
        for ly in range(r.h):
            for lx in range(r.w):
                x, y = r.ox + lx, r.oy + ly
                if rows[y][x] == "#":
                    continue
                for dx, dy in ((1, 0), (0, 1)):
                    nx, ny = x + dx, y + dy
                    o = world.room(nx, ny)
                    if o and o is not r and rows[ny][nx] != "#":
                        found.setdefault((r.id, o.id, "col" if dx else "row", x if dx else y), []).append(y if dx else x)
    out = []
    for key, cells in sorted(found.items()):
        cells.sort()
        spans = []
        for c in cells:
            if spans and spans[-1][1] + 1 == c:
                spans[-1][1] = c
            else:
                spans.append([c, c])
        out.append((key, spans))
    return out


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
    # The art maps repeated tiles onto one copy each (the manifest's `duplicates`),
    # which keeps a room within the console's background tiles.
    same = {int(k): v for k, v in MANIFEST["tilesets"][r.tileset].get("duplicates", {}).items()}
    front = [0 if t is None else same.get(t, t) + 1 for row in r.front for t in row]
    back = [0 if t is None else same.get(t, t) + 1 for row in r.back for t in row]
    doc = {
        "version": 1,
        "name": r.name,
        "width": r.sw,
        "height": r.sh,
        "tileset": r.tileset,
        "layers": [
            {"name": "Back wall", "data": rle(back)},
            {"name": "Ground", "data": rle(front)},
        ],
        "backgrounds": r.backgrounds,
        "entities": r.entities,
        "dimLevel": 0,
    }
    # Overrides only where the tiles' own classes would say otherwise.
    ovr = []
    for ly in range(r.h):
        for lx in range(r.w):
            o = r.ovr[ly][lx]
            if o:
                saved, r.ovr[ly][lx] = o, 0
                if collision_of(r, lx, ly) == CLASSES[o - 1]:
                    o = 0
                r.ovr[ly][lx] = saved
            ovr.append(o)
    if any(ovr):
        doc["collision"] = rle(ovr)
    return doc


def rpc(name, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        text = resp.read().decode()
    if text.startswith("event:") or text.startswith("data:"):
        text = [line[5:] for line in text.splitlines() if line.startswith("data:")][-1]
    res = json.loads(text)
    if "error" in res:
        raise SystemExit(f"{name}: {res['error']}")
    out = "\n".join(c["text"] for c in res["result"].get("content", []) if c["type"] == "text")
    if res["result"].get("isError"):
        raise SystemExit(f"{name}: {out}")
    return out


# ------------------------------------------------------------------------------- talk
def talk(*pages):
    ok = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!:/-+.<>,'? ")
    for p in pages:
        body = p.lstrip(">")
        lines = body.split("\n")
        assert 1 <= len(lines) <= 3, p
        assert sum(len(x.replace(" ", "")) for x in lines) <= 72, p
        for row in lines:
            assert len(row) <= 22 and set(row) <= ok, row
    return "|".join(pages)
