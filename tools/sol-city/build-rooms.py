#!/usr/bin/env python3
"""Lays out Sol City (level 3), a metroidvania round a hub, and saves its thirteen rooms
through GBA-Studio's MCP server, like tools/satoshi-canyon/build-rooms.py does for Satoshi
Canyon.

Running it again REPLACES the rooms below, so once they have been edited by hand in the
studio, edit them there instead. See tools/sol-city/design-notes (in the task folder) or
the comments in the rooms_*.py modules for the plan:

    START beach -> HUB ocean-drive. From the hub: the hotel (door, climb, the roof pool and
    the CANNONBALL), the back alley (club, DJ, the BASS CANNON), the arcade, and the zoo.
    The Cannonball breaks the cracked floors down into the aquarium tunnels, where the
    zoo's breaker waits under a crate puzzle; its power opens the zoo's exit gate to the
    marina, and the Wormhole building's lift gate. In the HQ a crate drops through a
    slammed floor for a step, and a chrome vault (Bass Cannon) guards the portal.

Every room is drawn in LEVEL tiles (col, row) of the stitched 360x100 map that logic/build.rs
makes, so seams between rooms line up by construction:

    room             box (cols x rows)    tileset
    beach            0-89 x 0-39          sol-day
    ocean-drive      90-209 x 0-39        sol-day      (the hub)
    jurassic-zoo     210-299 x 0-39       sol-jungle
    marina           300-359 x 0-39       sol-day
    beach-tunnels    0-89 x 40-59         sol-interior
    storm-drain      90-209 x 40-59       sol-interior
    service-tunnels  210-299 x 40-59      sol-interior
    crab-lair        0-59 x 60-79         sol-interior
    hotel            90-119 x 60-99       sol-interior
    club             120-179 x 60-79      sol-interior
    arcade           120-179 x 80-99      sol-interior
    back-alley       180-299 x 60-99      sol-day
    wormhole-hq      300-359 x 40-99      sol-interior

    python3 tools/sol-city/build-rooms.py                   # write (studio open)
    python3 tools/sol-city/build-rooms.py --preview DIR     # only draw PNGs + ASCII
    python3 tools/sol-city/build-rooms.py --check           # only the checks

STUDIO_PORT picks the studio's port (default 4519).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rooms_kit as kit  # noqa: E402
from rooms_alley import back_alley  # noqa: E402
from rooms_hq import wormhole  # noqa: E402
from rooms_inside import arcade, club, hotel  # noqa: E402
from rooms_marina import marina  # noqa: E402
from rooms_street import beach, ocean_drive  # noqa: E402
from rooms_under import beach_tunnels, crab_lair, service_tunnels, storm_drain  # noqa: E402
from rooms_zoo import zoo  # noqa: E402

# The most the game holds: actors, map markers, blocks, NPCs and decor.
MAX_ACTORS, MAX_MARKERS, MAX_BLOCKS, MAX_NPCS, MAX_DECOR = 240, 320, 64, 16, 128
NPCS = {"zookeeper", "cosmo-wassie", "smolsnip", "lifeguard-wassie", "dj-wassie", "surfer-wassie"}

# The openings meant between touching rooms: (room, room, "col"|"row", the line, from, to).
PASSAGES = [
    ("beach", "ocean-drive", "col", 89, 0, 35),
    ("ocean-drive", "jurassic-zoo", "col", 209, 0, 35),
    ("jurassic-zoo", "marina", "col", 299, 32, 35),
    ("beach-tunnels", "storm-drain", "col", 89, 44, 55),
    ("storm-drain", "service-tunnels", "col", 209, 44, 55),
    ("beach", "beach-tunnels", "row", 39, 34, 83),
    ("ocean-drive", "storm-drain", "row", 39, 145, 164),
    ("jurassic-zoo", "service-tunnels", "row", 39, 262, 286),
    ("marina", "wormhole-hq", "row", 39, 356, 358),
    ("beach-tunnels", "crab-lair", "row", 59, 5, 12),
]


def make_world():
    W = kit.World()
    beach(W)
    ocean_drive(W)
    marina(W)
    back_alley(W)
    zoo(W)
    beach_tunnels(W)
    storm_drain(W)
    service_tunnels(W)
    crab_lair(W)
    hotel(W)
    club(W)
    arcade(W)
    wormhole(W)
    kit.resolve(W)
    return W


def counts(W):
    c = W.count
    blocks = sum(c.get(k, 0) for k in kit.BLOCKS)
    decor = sum(c.get(k, 0) for k in kit.DECOR)
    actors = sum(v for k, v in c.items() if k in kit.MARKERS and k not in kit.NOT_ACTORS) + blocks
    return actors, blocks, decor


def report(W):
    problems = kit.check_world(W)
    actors, blocks, decor = counts(W)
    c = W.count
    markers = actors + c.get("player-start", 0) + c.get("arena-edge", 0) + c.get("crab-boss", 0)
    people = sum(c.get(k, 0) for k in NPCS)
    print(f"actors {actors} of {MAX_ACTORS}, markers {markers} of {MAX_MARKERS}, blocks {blocks} of {MAX_BLOCKS}, "
          f"people {people} of {MAX_NPCS}, decor {decor} of {MAX_DECOR}")
    print(f"  diamonds {c.get('diamond', 0)}, heals {c.get('heal', 0)}, beacons {c.get('checkpoint', 0)}, "
          f"doors {c.get('door', 0)}, cracked {c.get('cracked-block', 0)}, chrome {c.get('chrome-block', 0)}, "
          f"enemies {sum(c.get(k, 0) for k in ('sentry', 'crawler', 'drone', 'dino', 'crab-bot', 'bot-blockade', 'coconut'))}")
    for r in W.rooms:
        n = {}
        for e in r.entities:
            n[e["type"]] = n.get(e["type"], 0) + 1
        blocks = sum(n.get(k, 0) for k in kit.BLOCKS)
        acts = sum(v for k, v in n.items() if k in kit.MARKERS and k not in kit.NOT_ACTORS) + blocks
        print(f"    {r.id:16} actors {acts:3} diamonds {n.get('diamond', 0):2} heals {n.get('heal', 0)} beacons {n.get('checkpoint', 0)} "
              f"blocks {blocks:2} decor {sum(n.get(k, 0) for k in kit.DECOR):2}")
    unused = [k for k in kit.DECOR if not c.get(k)]
    print(f"  decor kinds unused: {unused or 'none'}")
    # The most decor on one screen (a 240x160 window anywhere), counting each piece's span.
    worst = (0, None)
    for r in W.rooms:
        pts = []
        for e in r.entities:
            if e["type"] in kit.DECOR:
                span = e["props"].get("span", 0) if e["type"] not in ("park-gate",) else 0
                pts.append((e["x"], e["y"], span))
        for wy in range(0, max(1, r.h * 8 - 160 + 1), 40):
            for wx in range(0, max(1, r.w * 8 - 240 + 1), 40):
                n = sum(1 for x, y, s in pts if wx - 32 <= x + s // 2 <= wx + 272 and wy - 16 <= y <= wy + 192)
                if n > worst[0]:
                    worst = (n, (r.id, wx // 8, wy // 8))
    print(f"  most decor on a screen: {worst[0]} at {worst[1]}")
    if actors > MAX_ACTORS or markers > MAX_MARKERS or blocks > MAX_BLOCKS or people > MAX_NPCS or decor > MAX_DECOR:
        problems.append("over a limit")
    links = {}
    for r in W.rooms:
        for e in r.entities:
            if e["type"] == "door":
                links.setdefault(e["props"]["link"], []).append(e)
    for link, doors in sorted(links.items()):
        if len(doors) != 2:
            problems.append(f"door link {link} has {len(doors)} doors")
    print(f"  door links {sorted(links)}")
    # Openings between touching rooms: every one must be a passage meant.
    meant = {(a, b, kind, line): (lo, hi) for a, b, kind, line, lo, hi in PASSAGES}
    for (a, b, kind, line), spans in kit.interfaces(W):
        lo, hi = meant.get((a, b, kind, line), meant.get((b, a, kind, line), (None, None)))
        mark = ""
        for s in spans:
            if lo is None or s[0] < lo or s[1] > hi:
                mark = "  <-- NOT MEANT"
                problems.append(f"open {a}/{b} {kind} {line}: {spans}")
        print(f"  open {a} | {b} at {kind} {line}: {spans}{mark}")
    for msg in sorted(set(W.warnings)):
        problems.append("warning: " + msg)
    return problems


def world_doc(W):
    world = json.loads(kit.rpc("read_document", {"kind": "world"}))
    new = {r.id: (kit.WORLD_AT[0] + r.sx, kit.WORLD_AT[1] + r.sy) for r in W.rooms}
    old = {"harbor"}
    world["rooms"] = [p for p in world["rooms"] if p["room"] not in old]
    have = {p["room"] for p in world["rooms"]}
    for p in world["rooms"]:
        if p["room"] in new:
            p["x"], p["y"] = new[p["room"]]
    for room, (x, y) in new.items():
        if room not in have:
            world["rooms"].append({"room": room, "x": x, "y": y})
    world["size"]["height"] = max(world["size"]["height"], max(y + r.sh for r in W.rooms for (x, y) in [new[r.id]]))
    return world


def main():
    W = make_world()
    problems = report(W)
    rows, more = kit.collision_map(W)
    problems += more
    if "--preview" in sys.argv:
        import rooms_preview

        only = None
        i = sys.argv.index("--preview")
        out = sys.argv[i + 1]
        if "--only" in sys.argv:
            only = sys.argv[sys.argv.index("--only") + 1].split(",")
        rooms_preview.preview(W, rows, out, only)
        for p in problems:
            print("problem:", p)
        return
    if "--check" in sys.argv:
        for p in problems:
            print("problem:", p)
        return
    if "--force" in sys.argv:
        problems = [p for p in problems if p != "over a limit"]
    if problems:
        for p in problems:
            print("problem:", p)
        raise SystemExit("not writing the rooms")
    for r in W.rooms:
        print(kit.rpc("write_document", {"kind": "room", "id": r.id, "document": kit.room_doc(r)}))
    print(kit.rpc("write_document", {"kind": "world", "document": world_doc(W)}))
    try:
        print(kit.rpc("delete_document", {"kind": "room", "id": "harbor"}))
    except SystemExit as e:
        print("harbor:", e)
    print(kit.rpc("validate", {}))


if __name__ == "__main__":
    main()
