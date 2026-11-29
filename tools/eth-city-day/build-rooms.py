#!/usr/bin/env python3
"""Lays out Ethereum City by day (level 4) and saves its seven rooms through GBA-Studio's
MCP server, like tools/satoshi-canyon/build-rooms.py does for Satoshi Canyon.

Running it again REPLACES the rooms below (and ape-roof's tileset, backgrounds and dim,
but not its terrain or entities), so once they have been edited by hand in the studio,
edit them there instead.

Everything is drawn in LEVEL tiles (col, row) of the stitched map that logic/build.rs
makes, so seams between rooms line up by construction:

    room         box (cols x rows)   tileset
    eth-office   0-59    x 0-39      eth-office-day
    eth-avenue   60-179  x 0-39      eth-brownstone-day
    eth-plaza    180-269 x 0-39      eth-brownstone-day
    eth-tower    270-299 x 0-59      eth-skyscraper-day
    ape-roof     300-329 x 0-19      eth-skyscraper-day (terrain kept)
    eth-subway   0-269   x 40-59     eth-underground
    eth-sewer    0-269   x 60-99     eth-underground (the Trenches sewer tiles)

A room is a plan of one character a tile (`#` rock, `=` one-way girder, `c` a one-way
cornice, `L` a floating slab, `/` and `\\` 45-degree slopes, `~` a hazard, `.` air),
autotiled at tile level from the tilegen block layout (or the sewer kit), plus decor
stamps from project/generated/tilesets/eth-day-manifest.json, a back wall, collision
overrides and entities.

    python3 tools/eth-city-day/build-rooms.py            # write the rooms (studio open)
    python3 tools/eth-city-day/build-rooms.py --preview DIR   # only draw PNGs + ASCII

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
MANIFEST = json.load(open(os.path.join(PROJECT, "generated/tilesets/eth-day-manifest.json")))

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
OVR = {name: i + 1 for i, name in enumerate(CLASSES)}  # room collision override values


def block_tile(name, qx, qy):
    """Tile of quarter (qx, qy) of block `name`."""
    c, r = BLOCK[name]
    return (r * 2 + qy) * 16 + c * 2 + qx


def hash01(x, y, seed):
    h = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967296


# The Trenches sewer kit, as eth-underground indices (trenches index - 96).
SW = {
    "brick": 354, "jamb-r": 355, "back": 356, "jamb-l": 357, "ceil": 358, "ceil-l": 359, "ceil-r": 360,
    "walk": (446, 447), "under": (464, 465), "slab": (400, 401, 402, 403), "grate": (387, 388, 389),
    "slime": (454, 455, 456, 457), "chevron": (482, 483), "ngmi": (441, 442, 443, 444),
    "drip": ((361, 362), (372, 373)), "nozzle": (472, 474, 484),
}
# The arcade module of reports/studio.md 1b (trenches room x=4..11, y=67..79), remapped.
ARCADE = [
    [462, 463, 464, 452, 452, 465, 466, 467],
    [473, 474, 475, 476, 477, 478, 479, 473],
    [473, 473, 486, 487, 488, 489, 473, 473],
    [473, 473, 473, 490, 491, 473, 473, 473],
    [473, 473, 473, 500, 501, 473, 473, 473],
    [506, 473, 473, 507, 508, 473, 473, 509],
    [512, 513, 473, 514, 515, 473, 516, 517],
    [519, 524, 525, 526, 521, 522, 473, 523],
    [529, 529, 452, 530, 531, 452, 529, 529],
    [533, 533, 533, 534, 535, 533, 533, 533],
    [452] * 8,
    [545, 546, 546, 547, 548, 546, 546, 549],
    [565, 473, 473, 566, 567, 473, 473, 569],
]
ARCADE = [[t - 96 for t in row] for row in ARCADE]


def load_collision(ts):
    doc = json.load(open(os.path.join(PROJECT, "studio/tilesets", ts + ".json")))
    return {int(k): v for k, v in doc["collision"].items()}


SKY = [
    {"image": "generated/backgrounds/eth-day-sky.png", "parallax": {"x": 0, "y": 0}},
    {"image": "generated/backgrounds/eth-day-skyline.png", "parallax": {"x": 20, "y": 0}},
]


class Room:
    def __init__(self, rid, name, tileset, ox, oy, sw, sh, dim, backgrounds, kind="block"):
        self.id, self.name, self.tileset = rid, name, tileset
        self.ox, self.oy, self.sw, self.sh = ox, oy, sw, sh
        self.w, self.h = sw * 30, sh * 20
        self.dim, self.backgrounds, self.kind = dim, backgrounds, kind
        self.plan = [["."] * self.w for _ in range(self.h)]
        self.front = [[None] * self.w for _ in range(self.h)]
        self.back = [[None] * self.w for _ in range(self.h)]
        self.ovr = [[0] * self.w for _ in range(self.h)]
        self.entities = []
        self.coll = load_collision(tileset)
        self.stamps = {s["name"]: s for s in MANIFEST["tilesets"][tileset]["stamps"]}

    def has(self, x, y):
        return self.ox <= x < self.ox + self.w and self.oy <= y < self.oy + self.h


class World:
    """All of the level's rooms; painting in level tiles goes to whichever room holds the
    tile."""

    def __init__(self, rooms):
        self.rooms = rooms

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

    # -- terrain ---------------------------------------------------------------------
    def fill(self, x0, y0, x1, y1, c="#"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def air(self, x0, y0, x1, y1):
        self.fill(x0, y0, x1, y1, ".")

    def girder(self, x0, x1, y):
        self.fill(x0, y, x1, y, "=")

    def cornice(self, x0, x1, y):
        """A roof's stone cap: drawn as rock's top edge, one-way to stand on."""
        self.fill(x0, y, x1, y, "c")

    def slab(self, x0, x1, y):
        self.fill(x0, y, x1, y, "L")

    def hazard(self, x0, y0, x1, y1):
        self.fill(x0, y0, x1, y1, "~")

    def slope_down(self, x, y, n, fill_to):
        """`n` 45-degree tiles going down to the right from (x, y), rock under them down to
        row `fill_to`. x + y must be even (the sheet's diagonal)."""
        assert (x + y) % 2 == 0, (x, y)
        for i in range(n):
            self.set(x + i, y + i, "\\")
            for yy in range(y + i + 1, fill_to + 1):
                self.set(x + i, yy, "#")

    def slope_up(self, x, y, n, fill_to):
        """`n` tiles going up to the right from (x, y) (the lowest). x + y must be odd."""
        assert (x + y) % 2 == 1, (x, y)
        for i in range(n):
            self.set(x + i, y - i, "/")
            for yy in range(y - i + 1, fill_to + 1):
                self.set(x + i, yy, "#")

    # -- art -------------------------------------------------------------------------
    def stamp(self, name, x, y, n=1, down=1, layer=None, ts_room=None):
        """Stamp `name` with its top-left at (x, y), `n` times across and `down` times
        down. Cells with collision become part of the plan."""
        for k in range(n):
            for j in range(down):
                self._stamp(name, x, y, k, j, layer)

    def _stamp(self, name, x, y, k, j, layer):
        r0 = self.room(x, y)
        e = r0.stamps[name]
        layer = layer or ("back" if e.get("layer") == "Back wall" else "front")
        for sr in range(e["h"]):
            for sc in range(e["w"]):
                t = e["tile"] + sr * 16 + sc
                if t in e.get("blank", []):
                    continue
                xx, yy = x + sc + k * e["w"], y + sr + j * e["h"]
                r, lx, ly = self.cell(xx, yy)
                if not r or r.tileset != r0.tileset:
                    continue
                if layer == "back":
                    r.back[ly][lx] = t
                    continue
                cls = r.coll.get(t, "empty")
                p = r.plan[ly][lx]
                if p in "#Sc/\\L":
                    # Art over rock: keep it rock.
                    r.front[ly][lx] = t
                    if cls != "solid":
                        r.ovr[ly][lx] = OVR["solid"]
                    continue
                r.front[ly][lx] = t
                if cls == "oneway":
                    r.plan[ly][lx] = "s"
                elif cls == "solid":
                    r.plan[ly][lx] = "S"

    def tile(self, x, y, t, layer="front", over=None):
        r, lx, ly = self.cell(x, y)
        if not r:
            return
        if layer == "back":
            r.back[ly][lx] = t
        else:
            r.front[ly][lx] = t
            if over:
                r.ovr[ly][lx] = OVR[over]

    def back_rect(self, x0, y0, x1, y1, windows=None, alt=0.25, shadow_top=False, seed=7):
        """A back wall of 16 px blocks over the rectangle (aligned to even tiles).
        windows = (every x blocks, every y blocks, x offset, y offset)."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                bx, by = x // 2, y // 2
                name = "back-alt" if hash01(bx, by, seed) < alt else "back"
                if windows:
                    ex, ey, offx, offy = windows
                    if (bx - x0 // 2 - offx) % ex == 0 and (by - y0 // 2 - offy) % ey == 0 and y < y1 - 1:
                        name = "window"
                if shadow_top and by == y0 // 2:
                    name = "back-shadow"
                self.tile(x, y, block_tile(name, x % 2, y % 2), "back")

    def clear_back(self, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.tile(x, y, None, "back")

    # -- entities --------------------------------------------------------------------
    def _add(self, kind, px, py, props):
        r = self.room(px // 8, (py - 1) // 8)
        assert r, (kind, px, py)
        r.entities.append({"type": kind, "x": px - r.ox * 8, "y": py - r.oy * 8, "props": props})

    def ent(self, kind, col, floor, **props):
        """An entity standing in column `col` on the floor whose top is row `floor`."""
        self._add(kind, col * 8 + 4, floor * 8, props)

    def ent_px(self, kind, px, py, **props):
        self._add(kind, px, py, props)

    def block(self, kind, col, bottom):
        """A 16x16 breakable block over cols col..col+1, rows bottom-1..bottom."""
        self._add(kind, (col + 1) * 8, (bottom + 1) * 8, {})

    def pickup(self, kind, col, row):
        """A floating pickup in cell (col, row)."""
        self._add(kind, col * 8 + 4, (row + 1) * 8, {})

    def hang(self, kind, col, ceil):
        """Hanging from the ceiling whose underside is the top of row `ceil`."""
        self._add(kind, col * 8 + 4, ceil * 8, {})


# ---------------------------------------------------------------------------- autotile
def solidish(c):
    return c in "#S/\\L"


def resolve(world):
    """Front tile layer for every room from its plan."""
    for r in world.rooms:
        if r.kind == "keep":
            continue
        for ly in range(r.h):
            for lx in range(r.w):
                if r.front[ly][lx] is not None:
                    continue
                x, y = lx + r.ox, ly + r.oy
                c = r.plan[ly][lx]
                t = None
                if r.kind == "sewer":
                    t = sewer_tile(world, r, x, y, c)
                else:
                    t = block_tile_at(world, r, x, y, c)
                r.front[ly][lx] = t


def run(world, x, y, dx, dy, limit=3):
    n = 0
    while n < limit:
        x, y = x + dx, y + dy
        if not solidish(world.get(x, y)):
            return n
        n += 1
    return limit


def block_tile_at(world, r, x, y, c):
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
    if c == "c":
        left, right = world.get(x - 1, y) == "c", world.get(x + 1, y) == "c"
        name = "t" if left and right else "tl" if right else "tr" if left else "t"
        r.ovr[y - r.oy][x - r.ox] = OVR["oneway"]
        return block_tile(name, x % 2, 0)
    if c == "=":
        left, right = world.get(x - 1, y) == "=", world.get(x + 1, y) == "=",
        name = "platform" if left and right else "platform-l" if right else "platform-r" if left else "platform"
        qx = 0 if name == "platform-l" else 1 if name == "platform-r" else x % 2
        return block_tile(name, qx, 0)
    if c == "/":
        return block_tile("slope-up", 1, 0) if x % 2 else block_tile("slope-up", 0, 1)
    if c == "\\":
        return block_tile("slope-down", 0, 0) if x % 2 == 0 else block_tile("slope-down", 1, 1)
    if c == "~":
        return block_tile("spikes", x % 2, (y % 2))
    if c == "L":
        return block_tile("platform" if world.get(x - 1, y) == "L" and world.get(x + 1, y) == "L" else
                          "platform-r" if world.get(x - 1, y) == "L" else "platform-l", x % 2, 0)
    if c == ".":
        # The girder's truss under it, as decor.
        if world.get(x, y - 1) == "=":
            return block_tile("platform", x % 2, 1)
        above = world.get(x, y - 1)
        if above in "/\\" or (above == "#" and False):
            return None
    return None


def sewer_tile(world, r, x, y, c):
    if c == "#":
        air = lambda dx, dy: not solidish(world.get(x + dx, y + dy))
        if air(0, -1):
            return SW["walk"][x % 2]
        if air(0, -2) and not air(0, -1):
            return SW["under"][x % 2]
        if air(0, 1):
            if air(-1, 0) or air(-1, 1):
                return SW["ceil-r"]
            if air(1, 0) or air(1, 1):
                return SW["ceil-l"]
            return SW["ceil"]
        if air(1, 0):
            return SW["jamb-r"]
        if air(-1, 0):
            return SW["jamb-l"]
        return SW["brick"]
    if c == "=":
        left, right = world.get(x - 1, y) == "=", world.get(x + 1, y) == "=",
        return SW["grate"][1] if left and right else SW["grate"][0] if right else SW["grate"][2] if left else SW["grate"][1]
    if c == "L":
        left, right = world.get(x - 1, y) == "L", world.get(x + 1, y) == "L"
        return SW["slab"][1 + x % 2] if left and right else SW["slab"][0] if right else SW["slab"][3] if left else SW["slab"][1]
    if c == "~":
        r.ovr[y - r.oy][x - r.ox] = OVR["hazard"]
        if world.get(x, y - 1) == "~":
            return SW["brick"] if False else 356
        return SW["slime"][x % 4]
    return None


def sewer_decor(W, name, x, y):
    """Sewer set pieces from the Trenches sheet, on the Ground layer over air."""
    pieces = {
        "pipe": [[396, 397, 398, 399], [406, 407, 408, 409], [None, None, 414, 415]],
        "porthole": [[363, 364, 365], [374, 375, 376], [384, 385, 386]],
        "drip": [[361, 362], [372, 373]],
        "ngmi": [[441, 442, 443, 444], [454, 455, 456, 457]],
        "chevron": [[482, 483]],
    }
    for j, row in enumerate(pieces[name]):
        for i, t in enumerate(row):
            if t is not None and W.get(x + i, y + j) == ".":
                W.tile(x + i, y + j, t)


def sewer_back(world, r):
    """The sewer's back wall: arcades over every walkway, plain brick back elsewhere."""
    coll = r.coll
    for ly in range(r.h):
        for lx in range(r.w):
            if r.back[ly][lx] is None and not solidish(r.plan[ly][lx]):
                r.back[ly][lx] = SW["back"]
    for (x0, x1, floor) in r.arcades:
        for y in range(floor - 13, floor):
            for x in range(x0, x1 + 1):
                rr, lx, ly = world.cell(x, y)
                if rr is not r or solidish(r.plan[ly][lx]):
                    continue
                t = ARCADE[y - (floor - 13)][x % 8]
                if coll.get(t, "empty") == "empty":
                    r.back[ly][lx] = t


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
    front = [0 if t is None else t + 1 for row in r.front for t in row]
    back = [0 if t is None else t + 1 for row in r.back for t in row]
    ovr = [v for row in r.ovr for v in row]
    doc = {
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
    if any(ovr):
        doc["collision"] = rle(ovr)
    return doc


def rpc(name, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=120) as resp:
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


# ------------------------------------------------------------------------------- talk
def talk(*pages):
    """Pages of rows; checks the font and the box's limits."""
    ok = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!:/-+.<>,'? ")
    for p in pages:
        rows = p.lstrip(">").split("\n")
        assert len(rows) <= 3, p
        assert sum(len(r.replace(" ", "")) for r in rows) <= 72, p
        for row in rows:
            assert len(row) <= 22, row
            assert set(row) <= ok, row
    return "|".join(pages)


CL207_TALK = talk(
    "WASSIE! YOU MADE IT\nTHROUGH THE WORMHOLE.",
    "GOOD MORNING, MAINNET!\nBUT BORED KONG CUT THE\nPOWER TO HIS TOWER.",
    "HIS DOORS STAY SHUT\nTILL SOMEONE FLIPS THE\nBREAKER IN THE SEWER.",
    "TAKE MY PLASMA SHIELD.\nIT SOAKS UP HITS, ONE\nCHARGE A HIT.",
    "KONG'S LASER GRIDS EAT\nTWO CHARGES TO WALK\nTHROUGH. RUN DRY? ZAP!",
    "PINK PLASMA CRATES\nSHATTER WHEN YOUR\nSHIELD BUMPS THEM.",
    "YOU CAN STAND ON TOP\nOF ONE, THOUGH. THINK\nBEFORE YOU PUSH.",
    "GAS PUMPS FILL IT UP.\nEMERALDS ADD A CHARGE.\nDIAMONDS WON'T.",
    ">GM. TIME TO GO\nAPE HUNTING.",
)
HOTDOG_TALK = talk(
    "HOT DOGS! GET 'EM\nWHILE GAS IS LOW!",
    "MUSTARD, KETCHUP OR\nLAYER TWO SAUCE?",
    ">WHAT'S IN THEM?",
    "100 PERCENT ON-CHAIN\nBEEF. FULLY AUDITED.\nPROBABLY.",
    "SEE THAT MANHOLE BY\nTHE PIZZA PLACE? IT\nSTEAMS. NOBODY KNOWS.",
    "THE SEWER UNDER IT IS\nTHE DARK FOREST. DON'T\nGO DOWN THERE HUNGRY.",
)
DOORMAN_TALK = talk(
    "WHOA THERE, LITTLE\nGUY. KONG TOWER IS\nCLOSED.",
    "THE BIG APE CUT THE\nPOWER. NO POWER, NO\nDOOR. HOUSE RULES.",
    ">HOW DO I GET IN?",
    "THE CITY'S MAIN\nBREAKER IS DOWN IN THE\nSEWER PUMP STATION.",
    "TAKE THE SUBWAY DOWN,\nFLIP IT, AND THIS DOOR\nOPENS UP. I'LL WAIT.",
    "OR THE BASEMENT DOOR,\nAT THE SUBWAY'S EAST\nEND. SAME POWER.",
)
DEGEN_TALK = talk(
    "GM SER. I'M WAITING\nFOR THE TRAIN TO THE\nMOON.",
    "BEEN HERE SINCE 2021.\nIT'S DEFINITELY\nCOMING.",
    ">THE TRACKS ARE LIVE.",
    "SO IS MY LEVERAGE.\n100X, BABY.",
    "PSST. THE MAINTENANCE\nDOOR EAST OF HERE\nDROPS TO THE SEWER.",
    "SHOOT THE OLD RIGS.\nBUMP THE PINK CRATE\nWITH YOUR SHIELD.",
)
MINER_TALK = talk(
    "HEH. A VISITOR. I\nMINED ETH DOWN HERE\nBEFORE THE MERGE.",
    "THEN IT WENT PROOF OF\nSTAKE AND LEFT MY\nRIGS TO THE RATS.",
    ">YOU LIVE HERE?",
    "RENT FREE. LIKE KONG\nIN YOUR HEAD.",
    "THE BREAKER IS EAST,\nPAST TWO LASER GRIDS.\nFILL UP AT MY PUMP.",
    "MY OLD RIGS WEST OF\nHERE HIDE GOODIES. BUT\nA STACK IS A LADDER.",
    "AND THE PINK CRATE UP\nTHE OLD MANHOLE? BUMP\nIT. HEAD FIRST.",
)


# ------------------------------------------------------------------------------- rooms
def make_world():
    office = Room("eth-office", "Wormhole office (by day)", "eth-office-day", 0, 0, 2, 2, 1, SKY)
    avenue = Room("eth-avenue", "Mainnet Avenue", "eth-brownstone-day", 60, 0, 4, 2, 1, SKY)
    plaza = Room("eth-plaza", "Merge Plaza", "eth-brownstone-day", 180, 0, 3, 2, 1, SKY)
    tower = Room("eth-tower", "Kong Tower", "eth-skyscraper-day", 270, 0, 1, 3, 2, SKY)
    roof = Room("ape-roof", "Tower roof (ape arena)", "eth-skyscraper-day", 300, 0, 1, 1, 1, SKY, kind="keep")
    subway = Room("eth-subway", "Subway: Mainnet St to Rollup Sq", "eth-underground", 0, 40, 9, 1, 3, [])
    sewer = Room("eth-sewer", "The Dark Forest (sewer)", "eth-underground", 0, 60, 9, 2, 5, [], kind="sewer")
    sewer.arcades = []
    w = World([office, avenue, plaza, tower, roof, subway, sewer])
    w.office, w.avenue, w.plaza, w.tower, w.roof, w.subway, w.sewer = office, avenue, plaza, tower, roof, subway, sewer
    # The roof: keep its painted terrain (read from the file), mirror it in the plan.
    doc = json.load(open(os.path.join(PROJECT, "studio/rooms/ape-roof.json")))
    w.roof_doc = doc
    ground = decode(doc["layers"][1]["data"], 600)
    for i, v in enumerate(ground):
        cls = roof.coll.get(v - 1, "empty") if v else "empty"
        roof.plan[i // 30][i % 30] = "#" if cls == "solid" else "=" if cls == "oneway" else "."
    build_office(w)
    build_street(w)
    build_subway(w)
    build_sewer(w)
    build_tower(w)
    build_stairs(w)
    resolve(w)
    sewer_back(w, sewer)
    under_street_back(w)
    return w


def under_street_back(w):
    """Shaded brick behind every opening in the street's last two rows (the stairwells,
    the manhole's neck, the alcove grate). The subway under them has another tileset, so
    the outdoor view draws nothing there: without a back wall the sky showed through."""
    for r in (w.avenue, w.plaza):
        for ly in (38, 39):
            for lx in range(r.w):
                if r.plan[ly][lx] != "#" and r.back[ly][lx] is None:
                    r.back[ly][lx] = block_tile("back-shadow", (r.ox + lx) % 2, ly % 2)


def decode(data, n):
    out = []
    for i in range(0, len(data), 2):
        out += [data[i + 1]] * data[i]
    assert len(out) == n
    return out


# ------------------------------------------------------------------------ the office
def build_office(w):
    """The Wormhole building, cols 0-59: the top floor (floor row 18), where the wassie
    comes out of the portal and meets CL207; the atrium down to the lobby (floor row
    37); the lobby's door east onto the avenue, and a stairwell down to the subway."""
    W = w
    W.fill(0, 0, 59, 1)            # roof
    W.fill(0, 0, 1, 39)            # west wall
    W.fill(58, 0, 59, 11)          # east wall, the balcony at rows 12-17
    W.fill(58, 18, 59, 29)         # the door at rows 30-36
    W.fill(2, 18, 57, 19)          # the top floor's floor
    W.air(28, 18, 35, 19)          # the atrium
    W.fill(0, 37, 59, 39)          # the lobby's floor
    W.air(2, 37, 9, 39)            # the stairwell down to the subway
    o = w.office
    # Back walls: pale panels, with big windows onto the sky.
    W.back_rect(2, 2, 57, 36, alt=0.2)
    W.back_rect(2, 37, 9, 39, alt=0.5)
    for x in (4, 12, 20, 40, 48):
        W.stamp("window-wall", x, 3, n=2 if x != 48 else 2, down=2)
    for x in (12, 44):
        W.stamp("window-wall", x, 22, n=2)
    W.clear_back(58, 12, 59, 17)
    # The top floor: the portal corner, CL207's desk, a mezzanine shelf over the desks.
    W.stamp("server-rack", 2, 14)
    W.stamp("plant-tall", 9, 14)
    W.stamp("desk", 17, 14)
    W.stamp("coffee-machine", 22, 16)
    W.stamp("chart-screen", 23, 5)
    W.girder(2, 8, 12)
    W.stamp("nft-frame", 4, 8)
    W.stamp("plant-small", 6, 10)
    W.stamp("water-cooler", 37, 14)
    W.stamp("desk", 40, 14)
    W.stamp("desk", 46, 14)
    W.stamp("plant-tall", 51, 14)
    W.girder(41, 53, 10)
    W.stamp("hodl-poster", 54, 13)
    W.stamp("plant-small", 55, 16)
    # The lobby: reception, the elevators, a mezzanine with the Wormhole's servers.
    W.stamp("desk", 40, 33)
    W.stamp("plant-small", 44, 35)
    W.stamp("elevator", 50, 32)
    W.stamp("plant-tall", 47, 33)
    W.stamp("plant-tall", 56, 33)
    W.stamp("water-cooler", 36, 33)
    W.girder(12, 24, 29)
    W.stamp("server-rack", 13, 25)
    W.stamp("server-rack", 16, 25)
    W.stamp("chart-screen", 19, 25)
    W.stamp("hodl-poster", 25, 31)
    W.stamp("coffee-machine", 22, 35)
    W.stamp("plant-small", 11, 35)
    W.stamp("nft-frame", 30, 23)
    W.stamp("nft-frame", 34, 23)
    # Who and what.
    W.ent("player-start", 5, 18)
    W.ent("cl207", 13, 18, talk=CL207_TALK)
    W.pickup("diamond", 3, 10)
    W.pickup("diamond", 5, 10)
    W.pickup("heal", 7, 10)
    for x in (43, 46, 49):
        W.pickup("diamond", x, 8)
    W.pickup("emerald", 52, 8)
    W.ent("checkpoint", 26, 37)
    for x in (14, 17, 20):
        W.pickup("diamond", x, 27)
    W.pickup("emerald", 23, 27)
    W.ent("drone", 44, 24)
    W.ent("pigeon", 58, 18)


# ------------------------------------------------------------------- avenue + plaza
def shop(W, x, sign, window, awning, width, door=True):
    """A shop front at street level (sidewalk row 37): sign, awning (one-way at row 31),
    window and door."""
    sw = W.avenue.stamps[sign]["w"] if sign in W.avenue.stamps else 6
    W.stamp(sign, x + 1, 29)
    W.stamp(f"awning-{awning}-l", x, 31)
    W.stamp(f"awning-{awning}-m", x + 2, 31, n=(width - 4) // 2)
    W.stamp(f"awning-{awning}-r", x + width - 2, 31)
    W.stamp(window, x + 1, 34)
    if door:
        W.stamp("shop-door", x + width - 4, 33)


def fire_escape(W, x, rows, width=3):
    """Fire-escape landings (one-way) at `rows`, `width` stamps wide, ladders between."""
    for i, y in enumerate(rows):
        W.stamp("fire-escape-l", x, y - 0)
        W.stamp("fire-escape-m", x + 2, y, n=width - 2)
        W.stamp("fire-escape-r", x + 2 * (width - 1), y)
    for a, b in zip(rows, rows[1:]):
        lx = x + 2 if (rows.index(a) % 2 == 0) else x + 2 * (width - 2)
        for yy in range(b + 2, a, 2):
            if yy + 1 < a:
                W.stamp("fire-ladder", lx, yy)


def build_street(w):
    """Mainnet Avenue (cols 60-179) and Merge Plaza (180-269): the street at floor row 37,
    shops with awnings to stand on, fire escapes up the brownstones to cornices, water
    towers and billboards on the roofs; two subway entrances; the manhole; the park; the
    tower's door."""
    W = w
    # The street.
    W.fill(60, 37, 269, 39)
    W.stamp("sidewalk-top", 60, 37, n=105)
    # The manhole (cols 68-73): a one-way cap over the shaft to the sewer.
    W.air(68, 37, 73, 39)
    for x in range(68, 74):
        W.set(x, 37, "s")
        W.tile(x, 37, W.avenue.stamps["manhole-top"]["tile"] + (x - 68) % 2, over="oneway")
    W.stamp("grate-top", 88, 37)
    W.stamp("grate-top", 150, 37)
    W.stamp("grate-top", 232, 37)

    # ---- the avenue's buildings: back-wall facades, one-way cornices on top ----
    # A: the pizza place, its roof level with the office's top floor (row 18).
    W.back_rect(60, 19, 75, 36, windows=(2, 3, 1, 0))
    W.cornice(60, 75, 18)
    shop(W, 60, "sign-pizza", "shop-window-pizza", "teal", 12)
    W.stamp("ac-unit", 70, 16)
    W.stamp("satellite-dish", 64, 16)
    W.stamp("flower-box", 62, 25)
    W.stamp("flower-box", 66, 25)
    # B: GM CAFE, tall, a water tower on top.
    W.back_rect(76, 13, 97, 36, windows=(2, 3, 0, 1))
    W.cornice(76, 97, 12)
    shop(W, 77, "sign-gm-cafe", "shop-window-cafe", "pink", 14)
    fire_escape(W, 90, [27, 22, 17], width=3)
    W.stamp("water-tower", 81, 6)
    W.stamp("laundry-line", 97, 17)
    W.stamp("graffiti-wagmi", 91, 33)
    # C: a low corner block, an NFT shop.
    W.back_rect(98, 23, 104, 36, windows=(2, 3, 1, 1))
    W.cornice(98, 104, 22)
    W.stamp("sign-nft", 99, 29)
    W.stamp("awning-yellow-l", 98, 31)
    W.stamp("awning-yellow-m", 100, 31, n=1)
    W.stamp("awning-yellow-r", 102, 31)
    W.stamp("shop-window-nft", 99, 34)
    W.stamp("ac-unit", 101, 20)
    # D: over the MAINNET ST entrance.
    W.back_rect(105, 19, 119, 33, windows=(2, 3, 1, 1))  # to 119: no one-tile alley
    W.cornice(105, 119, 18)
    W.stamp("subway-sign", 108, 30)
    W.stamp("subway-globe", 105, 33)
    W.stamp("subway-globe", 116, 33)
    W.stamp("subway-rail", 118, 35, n=1)
    W.stamp("eth-flag" if False else "satellite-dish", 114, 16)
    # E: BAGELS and the NFT gallery; fire escapes; the penthouse stash on the roof.
    W.back_rect(120, 15, 141, 36, windows=(2, 3, 1, 1))
    W.cornice(120, 141, 14)
    shop(W, 120, "sign-bagels", "shop-window-bagel", "yellow", 10)
    W.stamp("sign-nft", 133, 29)
    W.stamp("shop-window-nft", 133, 34)
    W.stamp("graffiti-gm", 138, 33)
    fire_escape(W, 120, [26, 22, 18], width=3)
    # The penthouse: a solid shed, its doorway west behind a laser grid, a skylight.
    W.fill(128, 6, 139, 7)
    W.fill(128, 14, 139, 14)       # its floor: solid, so nobody comes up through it
    W.air(134, 6, 135, 7)
    W.fill(138, 8, 139, 13)
    W.girder(134, 135, 11)
    W.back_rect(128, 8, 137, 13, alt=0.5, seed=3)
    W.stamp("water-tower", 122, 8)
    # F: a low block with the big billboard on stilts.
    W.back_rect(146, 23, 160, 36, windows=(2, 3, 1, 0))
    W.cornice(146, 160, 22)
    W.stamp("billboard", 149, 8)
    W.stamp("billboard-legs", 149, 14, down=4)
    W.stamp("hotdog-cart", 142, 33)
    W.stamp("street-lamp", 162, 31)
    W.stamp("trash-can", 146, 35)
    W.stamp("news-box", 158, 35)
    # G: a tall corner building into the plaza, the giant ETH billboard on top.
    W.back_rect(164, 17, 189, 36, windows=(2, 3, 0, 1))
    W.cornice(164, 189, 16)
    shop(W, 166, "sign-gm-cafe", "shop-window-cafe", "teal", 12)
    W.stamp("sign-pizza", 180, 29)
    W.stamp("awning-pink-l", 179, 31)
    W.stamp("awning-pink-m", 181, 31, n=3)
    W.stamp("awning-pink-r", 187, 31)
    W.stamp("shop-window-pizza", 181, 34)
    W.stamp("shop-door", 185, 33)
    fire_escape(W, 172, [26, 21], width=2)
    W.stamp("billboard", 176, 4)
    W.stamp("billboard-legs", 176, 10, down=3)
    W.stamp("water-tower", 166, 10)
    W.stamp("planter", 184, 14)
    # Street furniture on the avenue.
    W.stamp("hydrant", 76, 35)
    W.stamp("street-tree", 96, 31)
    W.stamp("bench", 152, 35)
    W.stamp("street-lamp", 78, 31)
    W.stamp("trash-can", 119, 35)

    # ---- Merge Plaza ----
    # H: a low deli west of the station, a billboard on its roof.
    W.back_rect(190, 27, 203, 36, windows=(2, 3, 1, 0))  # to 203: no one-tile alley
    W.cornice(190, 202, 26)
    shop(W, 190, "sign-nft", "shop-window-nft", "teal", 10)
    W.stamp("graffiti-gm", 199, 33)
    W.stamp("planter", 192, 24)
    W.stamp("ac-unit", 198, 24)
    W.stamp("satellite-dish", 200, 24)
    # The ROLLUP SQ station house over the stairs: a pavilion with a flat roof.
    W.back_rect(204, 28, 216, 36, alt=0.6, seed=4)
    W.cornice(203, 217, 27)
    W.stamp("subway-sign", 206, 29)
    W.stamp("subway-globe", 204, 33)
    W.stamp("subway-globe", 214, 33)
    W.stamp("flower-box", 204, 26)
    W.stamp("flower-box", 214, 26)
    # The park: ramps up to a lawn terrace, the fountain, the giant ETH billboard on
    # stilts with fire-escape rungs up its side.
    W.slope_up(219, 36, 4, 36)
    W.fill(223, 33, 240, 36)
    W.slope_down(241, 33, 4, 36)
    W.stamp("billboard", 224, 7)
    W.stamp("billboard-legs", 224, 13, down=10)
    for y in (27, 22, 17):
        W.stamp("fire-escape-l", 232, y)
        W.stamp("fire-escape-r", 234, y)
    W.stamp("fountain", 234, 29)
    W.stamp("flower-box", 239, 32)
    W.stamp("street-tree", 245, 31)
    W.stamp("bench", 216, 35) if False else None
    W.stamp("street-lamp", 217, 31)
    W.stamp("hydrant", 249, 35)
    # I: the block by the tower, its roof and water tower.
    W.back_rect(252, 21, 265, 36, windows=(2, 3, 1, 1))
    W.cornice(252, 265, 20)
    shop(W, 252, "sign-bagels", "shop-window-bagel", "yellow", 10, door=True)
    W.stamp("graffiti-wagmi", 262, 30)
    W.stamp("water-tower", 256, 14)
    fire_escape(W, 262, [26, 22], width=2)
    W.stamp("street-lamp", 267, 31)

    # ---- who and what on the street ----
    W.ent("checkpoint", 84, 37)
    W.ent("bad-cop", 98, 37)
    W.ent("bad-cop", 132, 37)
    W.ent("bad-cop", 160, 37)
    W.ent("hotdog-wassie", 147, 37, talk=HOTDOG_TALK)
    W.ent("drone", 125, 26)
    W.ent("steam-vent", 70, 37, every=80)
    W.ent("steam-vent", 151, 37, every=110)
    W.ent("steam-vent", 233, 37, every=95)
    # Taxis keep off the stairwells (MAINNET ST at 108-115, ROLLUP SQ at 206-213): a taxi
    # is 64 px wide, centred on its column.
    W.ent("taxi", 77, 37, span=150, speed=2, dir=1)
    W.ent("taxi", 200, 37, span=120, speed=3, dir=-1)
    W.ent("pedestrian", 80, 37, look=0, span=72, speed=1)
    W.ent("pedestrian", 124, 37, look=1, span=56, speed=2)
    W.ent("pedestrian", 170, 37, look=2, span=64, speed=1)
    W.ent("pedestrian", 196, 37, look=3, span=56, speed=1)
    W.ent("pedestrian", 226, 33, look=1, span=40, speed=1)
    # Roofs: cops on the beat, pigeons, flags, pickups.
    W.ent("bad-cop", 93, 12)
    W.ent("bad-cop", 178, 16)
    W.ent("pigeon", 64, 18)
    W.ent("pigeon", 101, 22)
    W.ent("pigeon", 147, 22)
    W.ent("pigeon", 196, 26)
    W.ent("eth-flag", 77, 12)
    W.ent("eth-flag", 140, 14)
    W.ent("eth-flag", 188, 16)
    W.ent("eth-flag", 264, 20)
    for x in (82, 84, 86):
        W.pickup("diamond", x, 4)
    W.pickup("emerald", 110, 16)
    for x in (150, 152, 154, 156):
        W.pickup("diamond", x, 6)
    W.pickup("heal", 100, 20)
    # The penthouse stash: behind a laser grid, or down the skylight from the shed roof.
    W.ent("laser-grid", 130, 14)
    for x in (131, 132, 133):
        W.pickup("diamond", x, 12)
    W.pickup("heal", 136, 12)
    W.pickup("emerald", 137, 12)
    # The giant billboard's top, the plaza's lawn and the girders.
    for x in (178, 180, 182):
        W.pickup("diamond", x, 2)
    for x in (193, 195):
        W.pickup("diamond", x, 21)
    W.pickup("emerald", 227, 5)
    for x in (225, 229, 231):
        W.pickup("diamond", x, 5)
    W.ent("checkpoint", 187, 37)
    W.ent("bad-cop", 247, 37)
    W.ent("doorman-wassie", 266, 37, talk=DOORMAN_TALK)
    W.ent("bad-cop", 254, 20)
    for x in (257, 258):
        W.pickup("diamond", x, 12)
    W.ent("pigeon", 229, 7)
    W.ent("pigeon", 236, 33)
    W.ent("pigeon", 210, 27)


# ------------------------------------------------------------------------- the subway
def build_subway(w):
    """Rows 40-59. Platforms stand at floor row 50 (slab 50-51), the tracks at row 57
    under them; the tunnel between the stations is tall. Cols 0-65 are the Wormhole
    building's basement, 66-75 the manhole's shaft (its own walls)."""
    W = w
    s = w.subway
    W.fill(0, 40, 269, 41)        # ceiling
    W.fill(0, 57, 269, 59)        # track bed
    W.fill(0, 40, 1, 59)          # west wall
    # Back wall everywhere: cream tile, the band, clocks here and there.
    W.back_rect(0, 40, 269, 59, alt=0.15, windows=(9, 4, 3, 1), seed=11)
    W.stamp("wall-band", 2, 44, n=134)
    # --- Wormhole B1 (cols 2-65): the stairwell from the lobby, and a hole to the sewer.
    W.air(2, 40, 9, 41)
    W.girder(6, 9, 52)
    W.girder(2, 5, 47)
    W.girder(6, 9, 42)
    W.fill(44, 50, 65, 51)        # the Wormhole's own platform
    W.air(29, 57, 34, 59)         # down to the sewer's far west
    W.stamp("turnstile", 18, 54)
    W.air(10, 57, 14, 59)         # a crack down into the sewer's far-west cave
    W.stamp("poster-moon", 16, 50)
    W.stamp("poster-gas", 20, 50)
    W.stamp("roundel-l2", 24, 51)
    W.stamp("tunnel-light", 36, 44)
    W.stamp("bench", 46, 48)
    W.stamp("poster-dip", 52, 45)
    W.stamp("poster-moon", 58, 45)
    for x in (46, 56):
        W.stamp("ibeam", x, 52, down=3)
    W.girder(36, 41, 53)
    W.ent("sentry", 54, 50)
    for x in (57, 59, 61, 63):
        W.pickup("diamond", x, 48)
    W.pickup("heal", 64, 46)
    W.pickup("diamond", 38, 51)
    W.ent("pedestrian", 22, 57, look=2, span=40, speed=1)
    W.ent("drone", 26, 47)
    # --- the manhole shaft (walls 66-67 and 74-75, inside 68-73).
    W.fill(66, 40, 67, 59)
    W.fill(74, 40, 75, 59)
    W.air(68, 40, 73, 59)
    W.girder(71, 73, 56)
    W.girder(68, 70, 50)
    W.girder(71, 73, 44)
    W.clear_back(68, 42, 73, 56)
    W.back_rect(68, 40, 73, 59, alt=0.6, seed=5)
    # --- west tunnel (76-106), track level; a live-rail pit, a ledge with diamonds.
    W.hazard(84, 57, 88, 59)
    W.girder(78, 83, 48)
    for x in (79, 81, 83):
        W.pickup("diamond", x, 46)
    W.stamp("tunnel-light", 92, 42)
    W.ent("drone", 96, 48)
    W.ent("crawler", 100, 57)
    # --- MAINNET ST: the stairs (made with the street), the platform 120-143.
    W.air(112, 40, 119, 41)
    W.fill(120, 50, 143, 51)
    W.stamp("sign-mainnet-st", 123, 43)
    W.stamp("bench", 126, 48)
    W.stamp("poster-moon", 135, 45)
    W.stamp("poster-dip", 138, 45)
    W.stamp("turnstile", 120, 47)
    for x in (122, 130, 138):
        W.stamp("ibeam", x, 52, down=2)
    W.ent("degen-wassie", 131, 50, talk=DEGEN_TALK)
    W.ent("checkpoint", 124, 50)
    W.ent("pedestrian", 135, 50, look=0, span=32, speed=1)
    W.pickup("emerald", 141, 47)
    # --- the maintenance door: a wall to the ceiling, its doorway blocked by two rigs,
    # then a plasma crate, then the shaft down to the sewer hub (154-159).
    W.fill(148, 42, 149, 51)
    W.block("gpu-rig", 148, 56)
    W.block("gpu-rig", 148, 54)
    W.block("plasma-crate", 151, 56)
    W.air(154, 57, 159, 59)
    W.stamp("tunnel-light", 152, 42)
    W.pickup("diamond", 150, 49)
    # --- the tunnel (160-204): the parked car, a ledge over it, a live-rail pit, the
    # escape shaft up from the sewer's channels (192-196).
    W.stamp("car-l", 164, 53)
    W.stamp("car-m", 168, 53, n=2)
    W.stamp("car-r", 176, 53)
    W.girder(168, 177, 47)
    for x in (169, 172, 175):
        W.pickup("diamond", x, 45)
    W.hazard(182, 57, 186, 59)
    W.air(196, 57, 200, 59)
    W.ent("drone", 173, 50)
    W.ent("drone", 189, 47)
    W.ent("bad-cop", 162, 57)
    W.ent("crawler", 206, 57)
    W.stamp("tunnel-light", 184, 42)
    W.stamp("tunnel-light", 198, 42)
    # --- ROLLUP SQ: stairs (with the plaza), platform A 218-236, a well, platform B
    # 241-250 with the grid and the diamond alcove (ceiling 42-44, wall 251-252).
    W.air(210, 40, 219, 41)
    W.fill(218, 50, 236, 51)
    W.fill(241, 50, 250, 51)
    W.fill(241, 42, 252, 44)
    W.fill(251, 45, 252, 51)
    W.stamp("sign-rollup-sq", 221, 43)
    W.stamp("poster-gas", 232, 45)
    W.stamp("bench", 226, 48)
    W.stamp("roundel-l2", 238, 45)
    W.ent("laser-grid", 242, 50)
    # The way out: up through a grate to the plaza (one-way from the street).
    W.air(247, 37, 248, 44)
    W.girder(247, 248, 44)
    for x in (247, 248):
        W.set(x, 37, "s")
        W.tile(x, 37, W.plaza.stamps["grate-top"]["tile"] + (x - 247), over="oneway")
    for x in (244, 246, 248):
        W.pickup("diamond", x, 48)
    W.pickup("emerald", 249, 46)
    W.ent("bad-cop", 230, 50)
    W.ent("checkpoint", 222, 50)
    W.ent("pedestrian", 224, 50, look=3, span=40, speed=2)
    # Under the platforms: tracks; a girder step up out of the well.
    W.girder(238, 239, 54)
    W.ent("crawler", 230, 57)
    # --- the east end: the exit hole from the pump station, the tower's basement door.
    W.air(254, 57, 262, 59)
    W.ent("drone", 262, 46)
    # Track decor along the bed, ibeams in the tunnels.
    for x in range(2, 268, 2):
        if s.plan[57 - 40][x] == "#" and s.plan[57 - 40][x + 1] == "#":
            W.stamp("tracks", x, 57)
    for x in (80, 100, 160, 188, 204, 258):
        if s.plan[42 - 40][x] == ".":
            W.stamp("ibeam-cap", x, 42)
            W.stamp("ibeam", x, 44, down=6)


# -------------------------------------------------------------------------- the sewer
def build_sewer(w):
    """Rows 60-99: THE DARK FOREST. An upper walkway at floor row 75, lower channels at
    floor row 94 (sludge pits at 94-95). West: the far-west cave behind a grid, the
    manhole's plugged neck, the RIG YARD below. The hub under the maintenance shaft.
    East: grid A, the channel chamber with a crate door, grid B, the pump station."""
    W = w
    sw = w.sewer
    W.fill(0, 60, 269, 99)                      # everything rock, then carve
    # The upper walkway level (air 62-74, floor 75).
    W.air(2, 62, 175, 74)
    sw.arcades.append((2, 175, 75))
    # The far-west cave (2-18) under a low ceiling, behind a grid.
    W.fill(2, 62, 19, 67)
    W.ent("laser-grid", 19, 75)
    for x in (4, 6, 8, 10, 12):
        W.pickup("diamond", x, 73)
    W.pickup("heal", 14, 73)
    W.pickup("emerald", 16, 73)
    W.hang("bat", 6, 68)
    W.hang("bat", 17, 68)
    # Its high route: a crack up into Wormhole B1, girders to climb it, so the cave is
    # also a way round its grid (and out of it with too few charges to pay).
    W.air(10, 60, 14, 67)
    W.girder(10, 11, 69)
    W.girder(13, 14, 63)
    # The hole from Wormhole B1 (29-34), with girders to climb back up.
    W.air(29, 60, 34, 61)
    W.girder(32, 34, 69)
    W.girder(29, 31, 63)  # then up through the hole onto B1's floor (row 57)
    # The manhole's neck: a plasma crate on a girder; ledges to jump from.
    W.air(68, 60, 71, 61)
    W.girder(68, 71, 62)
    W.block("plasma-crate", 68, 61)
    W.block("plasma-crate", 70, 61)
    W.girder(61, 64, 71)
    W.slab(66, 71, 66)
    W.ent("steam-vent", 70, 75, every=120)
    # The RIG YARD: the lower level under the west walkway (air 79-93, floor 94).
    W.air(20, 79, 186, 93)
    sw.arcades.append((20, 186, 94))
    # The Old Miner's stash, under the hub, behind a wall of two rigs.
    W.fill(148, 79, 149, 89)
    W.block("gpu-rig", 148, 93)
    W.block("gpu-rig", 148, 91)
    for x in (156, 160, 164, 168):
        W.pickup("diamond", x, 92)
    W.pickup("emerald", 176, 92)
    W.pickup("heal", 182, 92)
    W.hazard(170, 94, 173, 95)
    W.girder(158, 166, 88)
    for x in (159, 162, 165):
        W.pickup("diamond", x, 86)
    W.air(40, 75, 43, 78)                       # a hole down into the yard
    W.air(120, 75, 123, 78)                     # and one back up, with girders
    W.girder(116, 119, 88)
    W.girder(120, 123, 82)
    W.girder(36, 39, 88)
    W.girder(40, 43, 82)
    W.hazard(70, 94, 74, 95)
    W.hazard(98, 94, 102, 95)
    # The ladder: three rigs, the only step up to the high ledge (row 84) and its cache.
    W.slab(60, 66, 84)
    W.block("gpu-rig", 56, 93)
    W.block("gpu-rig", 56, 91)
    W.block("gpu-rig", 56, 89)
    W.pickup("emerald", 57, 88)     # inside the top rig: shoot it, not the bottom one
    for x in (61, 63, 65):
        W.pickup("diamond", x, 82)
    W.pickup("heal", 66, 82)
    # Rig stacks hiding pickups (a pickup in a rig's cells is freed when it breaks).
    W.block("gpu-rig", 30, 93)
    W.block("gpu-rig", 30, 91)
    W.pickup("emerald", 31, 90)
    W.block("gpu-rig", 84, 93)
    W.pickup("diamond", 85, 92)
    W.block("gpu-rig", 88, 93)
    W.block("gpu-rig", 88, 91)
    W.pickup("diamond", 89, 90)
    W.block("gpu-rig", 108, 93)
    W.pickup("emerald", 109, 92)
    W.ent("crawler", 48, 94)
    W.ent("crawler", 94, 94)
    W.ent("rat", 26, 94, span=48)
    W.ent("rat", 78, 94, span=40)
    W.ent("rat", 112, 94, span=56)
    W.ent("rat", 52, 75, span=64)
    W.hang("bat", 44, 79)
    W.hang("bat", 104, 79)
    W.hang("bat", 128, 79)
    W.ent("checkpoint", 46, 75)
    W.ent("checkpoint", 132, 94)
    W.ent("rat", 176, 94, span=48)
    W.hang("bat", 172, 79)
    # The hub (140-175) under the maintenance shaft (154-159).
    W.air(154, 60, 159, 61)
    W.ent("old-miner", 146, 75, talk=MINER_TALK)
    W.ent("checkpoint", 151, 75)
    W.ent("gas-pump", 165, 75)
    W.ent("rat", 168, 75, span=40)
    W.hang("bat", 162, 62)
    W.pickup("diamond", 172, 72)
    # East: the corridor with grid A (ceiling 60-66).
    W.air(176, 67, 190, 74)
    sw.arcades.append((176, 190, 75))
    W.ent("laser-grid", 182, 75)
    # The channel chamber (191-232): air 62-93, floor 94.
    W.air(191, 62, 232, 93)
    sw.arcades.append((191, 232, 94))
    # The escape ladder of girders up to the subway's tunnel (196-200), clear of the
    # drop off the walkway's end (191-193).
    W.air(196, 60, 200, 61)
    W.girder(196, 200, 88)
    W.girder(194, 198, 82)
    W.girder(196, 200, 76)
    W.girder(194, 198, 70)
    W.girder(196, 200, 64)
    # Salvage rigs on the floor (an emerald inside the top one), a sludge pit with a
    # slab over it, then the crate door through the partition (212-213).
    W.block("gpu-rig", 199, 93)
    W.block("gpu-rig", 199, 91)
    W.pickup("emerald", 200, 90)
    W.hazard(203, 94, 206, 95)
    W.slab(203, 206, 84)
    W.pickup("diamond", 204, 82)
    W.pickup("diamond", 205, 82)
    W.fill(212, 62, 213, 89)
    W.block("plasma-crate", 212, 93)
    W.hazard(216, 94, 219, 95)
    W.girder(221, 225, 88)
    W.girder(226, 230, 82)
    W.ent("crawler", 224, 94)
    W.ent("checkpoint", 209, 94)
    W.hang("bat", 205, 62)
    W.hang("bat", 222, 62)
    W.ent("rat", 228, 94, span=24)
    # The east walkway (231-267, floor 75): grid B's corridor, the pump station.
    W.air(231, 62, 267, 74)
    sw.arcades.append((231, 267, 75))
    W.fill(234, 62, 240, 66)
    W.ent("laser-grid", 237, 75)
    W.ent("zoo-breaker", 245, 75)
    W.ent("checkpoint", 248, 75)
    W.fill(251, 62, 253, 67)
    W.ent("power-gate", 252, 75)
    W.air(254, 60, 262, 61)
    W.girder(254, 257, 69)
    W.girder(258, 262, 63)
    W.hang("bat", 243, 62)
    W.ent("rat", 262, 75, span=24)
    W.pickup("heal", 265, 72)
    # Set pieces: portholes and drips under the ceilings, bent pipes, graffiti, chevrons.
    for x in (36, 84, 132, 147, 218, 244):
        sewer_decor(W, "porthole", x, 62)
    for x in (52, 100, 118, 143, 186, 226, 260):
        sewer_decor(W, "drip", x, 62 if x != 186 else 67)
    for x in (50, 76, 96):
        sewer_decor(W, "drip", x, 79)
    for (x, y) in ((90, 66), (166, 66), (205, 70), (263, 66), (24, 82)):
        sewer_decor(W, "pipe", x, y)
    for (x, y) in ((54, 70), (170, 71), (112, 90), (222, 90), (240, 71), (178, 89)):
        sewer_decor(W, "ngmi", x, y)
    for x in (68, 75, 96, 103, 201, 207, 214, 220):
        sewer_decor(W, "chevron", x, 93)
    sewer_decor(W, "chevron", 249, 74)


def build_stairs(w):
    """The two subway entrances: 45-degree stairs from the street (row 37) down to the
    platforms (row 50), rock under them down to the platforms' slab (row 51), the track
    level free under that."""
    W = w
    # MAINNET ST: from (107,37) to (119,49).
    W.air(108, 37, 115, 39)
    W.air(108, 40, 119, 41)
    W.slope_down(107, 37, 13, 51)
    # ROLLUP SQ: from (205,37) to (217,49).
    W.air(206, 37, 213, 39)
    W.air(206, 40, 219, 41)
    W.slope_down(205, 37, 13, 51)
    for (x0, x1) in ((107, 119), (205, 217)):
        W.back_rect(x0, 38, x1 + 2, 49, alt=0.4, seed=9) if False else None


# -------------------------------------------------------------------------- the tower
def build_tower(w):
    """Kong Tower (270-299): the basement (floor 57) behind a power gate, the lobby (37)
    behind another, the mid floor (27) with grid C and a rig stack, the top floor (16)
    with a plasma-crate staircase to the emerald, and the door east onto the roof."""
    W = w
    W.fill(270, 0, 299, 59)
    # Floors' air.
    W.air(272, 2, 297, 15)       # top floor
    W.air(272, 18, 297, 26)      # mid floor
    W.air(272, 29, 297, 36)      # lobby
    W.air(272, 42, 297, 56)      # basement
    # Doors: front (rows 30-36), basement (50-56), the roof (9-15).
    W.air(270, 30, 271, 36)
    W.air(270, 50, 271, 56)
    W.air(298, 9, 299, 15)
    # Gate lintels: the basement's vestibule, the lobby's.
    W.fill(272, 42, 276, 49)
    W.fill(272, 29, 275, 29)
    # Holes up: basement -> lobby (290-295), lobby -> mid (276-281), mid -> top (290-295).
    W.air(290, 37, 295, 41)
    W.air(276, 27, 281, 28)
    W.air(290, 16, 295, 17)
    W.girder(283, 287, 52)
    W.girder(289, 293, 47)
    W.girder(290, 295, 42)
    W.girder(276, 281, 32)
    W.girder(290, 295, 22)
    # Back walls with windows onto the day sky.
    W.back_rect(272, 2, 297, 15, alt=0.2)
    W.back_rect(272, 18, 297, 26, alt=0.2)
    W.back_rect(272, 29, 297, 36, alt=0.2)
    W.back_rect(272, 42, 297, 56, alt=0.3, shadow_top=True)
    W.back_rect(290, 37, 295, 41, alt=0.3)
    W.back_rect(276, 27, 281, 28, alt=0.3)
    W.back_rect(290, 16, 295, 17, alt=0.3)
    W.stamp("window-wall", 276, 3, n=2)
    W.stamp("window-wall", 288, 3, n=2)
    W.stamp("window-wall", 280, 19, n=1)
    W.stamp("window-wall", 292, 19, n=1)
    W.stamp("window-wall", 280, 7, n=1)
    W.stamp("window-wall", 292, 7, n=1)
    W.stamp("window-wall", 276, 30, n=1)
    W.stamp("window-wall", 292, 30, n=1)
    W.stamp("plant-small", 272, 35)
    W.stamp("water-cooler", 294, 33)
    W.stamp("coffee-machine", 277, 25)
    W.stamp("nft-frame", 289, 20)
    W.stamp("server-rack", 296, 12)
    # Basement.
    W.ent("power-gate", 274, 57)
    W.ent("checkpoint", 278, 57)
    W.ent("gas-pump", 281, 57)
    W.ent("sentry", 293, 57)
    W.stamp("server-rack", 285, 53)
    W.stamp("server-rack", 296, 53)
    W.stamp("kong-sign", 277, 45)
    W.pickup("diamond", 285, 50)
    # Lobby.
    W.ent("power-gate", 274, 37)
    W.stamp("reception", 283, 34)
    W.stamp("kong-sign", 284, 30)
    W.stamp("plant-tall", 289, 33)
    W.stamp("ape-bust", 296, 34)
    W.ent("bad-cop", 286, 37)
    # Mid floor: grid C, then a stack of three rigs, desks.
    W.ent("laser-grid", 286, 27)
    W.block("gpu-rig", 288, 26)
    W.block("gpu-rig", 288, 24)
    W.block("gpu-rig", 288, 22)
    W.stamp("desk", 272, 23)
    W.stamp("chart-screen", 282, 19)
    W.stamp("plant-tall", 296, 23)
    W.ent("bad-cop", 294, 27)
    W.ent("checkpoint", 284, 27)
    # Top floor: the crate staircase to the emerald ledge, a cop by the roof door.
    W.slab(272, 277, 7)
    W.block("plasma-crate", 283, 15)
    W.block("plasma-crate", 280, 15)
    W.block("plasma-crate", 280, 13)
    W.pickup("emerald", 273, 5)
    W.pickup("heal", 275, 5)
    W.pickup("diamond", 277, 5)
    W.stamp("hodl-poster", 286, 11)
    W.stamp("plant-tall", 288, 12)
    W.ent("bad-cop", 287, 16)
    W.stamp("desk", 293, 12) if False else None


# ----------------------------------------------------------------------------- preview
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


def preview(w, out):
    from PIL import Image
    os.makedirs(out, exist_ok=True)
    W, H = 330, 100
    big = Image.new("RGBA", (W * 8, H * 8), (20, 20, 30, 255))
    ascii_rows = [["#"] * W for _ in range(H)]
    for r in w.rooms:
        img = Image.new("RGBA", (r.w * 8, r.h * 8), (0, 0, 0, 255))
        for bg in r.backgrounds:
            b = Image.open(os.path.join(PROJECT, bg["image"])).convert("RGBA")
            for ox in range(0, r.w * 8, b.width):
                for oy in range(0, r.h * 8, b.height):
                    img.alpha_composite(b, (ox, oy))
        sheet = Image.open(os.path.join(PROJECT, "generated/tilesets", r.tileset + ".png")).convert("RGBA")
        tiles = {}
        if r.kind == "keep":
            layers = [decode(l["data"], r.w * r.h) for l in w.roof_doc["layers"]]
            grids = [[[None if v == 0 else v - 1 for v in L[i * r.w:(i + 1) * r.w]] for i in range(r.h)] for L in layers]
        else:
            grids = [r.back, r.front]
        for gi, grid in enumerate(grids):
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            for y in range(r.h):
                for x in range(r.w):
                    t = grid[y][x]
                    if t is None:
                        continue
                    if t not in tiles:
                        tiles[t] = sheet.crop(((t % 16) * 8, (t // 16) * 8, (t % 16) * 8 + 8, (t // 16) * 8 + 8))
                    lay.alpha_composite(tiles[t], (x * 8, y * 8))
            if gi == 0 and r.dim:
                px = lay.load()
                for yy in range(lay.height):
                    for xx in range(lay.width):
                        R, G, B, A = px[xx, yy]
                        if A:
                            k = r.dim
                            px[xx, yy] = (R - (R * k >> 4), G - (G * k >> 4), B - (B * k >> 4), A)
            img.alpha_composite(lay)
        # Entities: coloured boxes.
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        col = {"diamond": (80, 220, 255), "emerald": (40, 230, 90), "heal": (255, 90, 120), "bad-cop": (40, 60, 230),
               "laser-grid": (255, 0, 200), "gas-pump": (255, 200, 0), "gpu-rig": (90, 255, 90), "plasma-crate": (255, 110, 220),
               "checkpoint": (255, 255, 255), "player-start": (255, 160, 0), "power-gate": (200, 200, 60)}
        for e in r.entities if r.kind != "keep" else w.roof_doc["entities"]:
            x, y = e["x"], e["y"]
            c = col.get(e["type"], (255, 140, 0))
            if e["type"] in ("gpu-rig", "plasma-crate"):
                d.rectangle((x - 8, y - 16, x + 7, y - 1), outline=c)
            elif e["type"] == "laser-grid":
                d.rectangle((x - 4, y - 24, x + 3, y - 1), outline=c)
            elif e["type"] in ("diamond", "emerald", "heal"):
                d.rectangle((x - 3, y - 7, x + 2, y - 2), fill=c)
            else:
                d.rectangle((x - 4, y - 14, x + 3, y - 1), outline=c)
        img.save(os.path.join(out, r.id + ".png"))
        big.alpha_composite(img, (r.ox * 8, r.oy * 8))
        for y in range(r.h):
            for x in range(r.w):
                cls = collision_of(r, x, y)
                ascii_rows[y + r.oy][x + r.ox] = {"solid": "#", "oneway": "=", "hazard": "~", "empty": "."}.get(cls, "/")
    big.save(os.path.join(out, "overview.png"))
    big.resize((big.width // 2, big.height // 2)).save(os.path.join(out, "overview-half.png"))
    open(os.path.join(out, "collision.txt"), "w").write("\n".join("".join(r) for r in ascii_rows))


def main():
    w = make_world()
    if "--preview" in sys.argv:
        preview(w, sys.argv[sys.argv.index("--preview") + 1])
        return
    for r in w.rooms:
        if r.kind == "keep":
            doc = w.roof_doc
            doc["tileset"] = r.tileset
            doc["backgrounds"] = SKY
            doc["dimLevel"] = r.dim
            print(rpc("write_document", {"kind": "room", "id": r.id, "document": doc}))
            continue
        print(rpc("write_document", {"kind": "room", "id": r.id, "document": room_doc(r)}))
    # The world map: the seven rooms where they go; Satoshi Canyon two screens lower.
    world = json.loads(rpc("read_document", {"kind": "world"}))
    places = {"eth-office": (0, 15), "eth-avenue": (2, 15), "eth-plaza": (6, 15), "eth-tower": (9, 15),
              "ape-roof": (10, 15), "eth-subway": (0, 17), "eth-sewer": (0, 18),
              "btc-canyon": (0, 21), "btc-town": (5, 21), "satoshi-mine": (9, 22), "inscriber-vault": (12, 24)}
    have = {p["room"] for p in world["rooms"]}
    for p in world["rooms"]:
        if p["room"] in places:
            p["x"], p["y"] = places[p["room"]]
    for room, (x, y) in places.items():
        if room not in have:
            world["rooms"].append({"room": room, "x": x, "y": y})
    world["size"]["height"] = max(world["size"]["height"], 25)
    print(rpc("write_document", {"kind": "world", "document": world}))


if __name__ == "__main__":
    main()
