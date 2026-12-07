#!/usr/bin/env python3
"""Puts Sol City's sprite documents and entity types in the studio, over its MCP server
(HTTP JSON-RPC, port $STUDIO_PORT, 4519 by default). Studio documents are only changed
this way.

    python3 tools/sol-city/draw-sprites.py --docs DIR
    python3 tools/sol-city/sprite-push.py --docs DIR      # write_document each sprite
    python3 tools/sol-city/sprite-push.py --types         # entity types, wagon's `boat`
    python3 tools/sol-city/sprite-push.py --validate

--types adds or updates only the types listed below, and adds `boat` to the wagon's
`look` options; everything else in the project is left as it is.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

URL = f"http://127.0.0.1:{os.environ.get('STUDIO_PORT', '4519')}/mcp"


def call(tool, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=600) as r:
        text = r.read().decode()
    if text.startswith(("event:", "data:")):
        text = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")][-1]
    res = json.loads(text)
    if "error" in res:
        raise SystemExit(f"{tool}: {res['error']}")
    out = "\n".join(c["text"] for c in res["result"].get("content", []) if c["type"] == "text")
    if res["result"].get("isError"):
        raise SystemExit(f"{tool}: {out}")
    return out


def i(name, default, low, high):
    return {"name": name, "type": "int", "default": default, "min": low, "max": high}


def span(default):
    return i("span", default, 0, 640)


SPEED = i("speed", 1, 1, 4)
TALK = [{"name": "talk", "type": "string", "default": ""}]
DOOR_LOOKS = ["deco", "club", "glass", "metal", "hatch", "pipe"]

# (id, editor name, colour, sprite, props, behaviours)
TYPES = [
    ("door", "Door (press Up; the two of one link are a pair)", "#ff58a8", "sol-door",
     [i("link", 1, 1, 15), {"name": "look", "type": "enum", "default": "deco", "options": DOOR_LOOKS}], []),
    ("gear-cannonball", "Gear: Cannonball (ground pound)", "#ffd830", "sol-gear", [], []),
    ("gear-bass", "Gear: Bass Cannon", "#981860", "sol-gear", [], []),
    ("cracked-block", "Cracked block (only a Cannonball slam breaks it)", "#ff90c0", "cracked-block-sheen", [], []),
    ("chrome-block", "Chrome block (only the Bass beam breaks it)", "#c8d0e8", "chrome-block-sheen", [], []),
    ("coconut", "Coconut (drops when the wassie walks under)", "#a86028", "sol-coconut", [], ["hazard"]),
    ("lifeguard-wassie", "Lifeguard wassie", "#e82840", "sol-npc", TALK, []),
    ("dj-wassie", "DJ wassie", "#8830c0", "sol-npc", TALK, []),
    ("surfer-wassie", "Surfer wassie", "#50d0f8", "sol-npc", TALK, []),
    # Decor: only the ROM draws these.
    ("seagull", "Seagull (decor, flies off when neared)", "#d0d8f0", "sol-seagull", [], []),
    ("flamingo", "Flamingo (decor, struts off)", "#ff70b0", "sol-flamingo", [span(64), SPEED], []),
    ("beach-ball", "Beach ball (decor, hops away)", "#f84858", "sol-beach-ball", [span(64), SPEED], []),
    ("sand-crab", "Sand crab (decor, scurries)", "#f86830", "sol-sand-crab", [span(48)], []),
    ("fish", "Fish (decor, swims in the glass)", "#ffa028", "sol-fish", [span(48)], []),
    ("compy", "Compy (decor, tiny dino scurrying)", "#78c838", "sol-compy", [span(48)], []),
    ("convertible", "Convertible (decor, drives back and forth)", "#ff58a8", "sol-convertible",
     [span(160), i("speed", 2, 1, 4), i("dir", 1, -1, 1)], []),
    ("tour-jeep", "Tour jeep (decor; span 0 = parked)", "#e8b020", "sol-tour-jeep",
     [span(0), i("speed", 1, 1, 4), i("dir", 1, -1, 1)], []),
    ("jetski", "Jetski (decor, on water)", "#30c0e8", "sol-jetski",
     [span(160), i("speed", 2, 1, 4), i("dir", 1, -1, 1)], []),
    ("sol-folk", "Miami folk (decor; look 0 skater, 1 surfer, 2 influencer, 3 jogger)", "#10a078", "sol-folk",
     [i("look", 0, 0, 3), span(64), SPEED], []),
    ("pterodactyl", "Pterodactyl (decor, circles)", "#c05828", "sol-pterodactyl", [span(64), SPEED], []),
    ("blimp", "Blimp, GM SOL (decor, drifts)", "#c0a0f0", "sol-blimp", [span(64), SPEED], []),
    ("dolphin", "Dolphin (decor, leaps `span` px every `every` frames)", "#3878d8", "sol-dolphin",
     [i("every", 180, 30, 600), span(64)], []),
    ("park-gate", "Park gate leaf (decor; side -1 left, 1 right; opens within span px)", "#a06030", "sol-park-gate",
     [i("side", -1, -1, 1), span(64)], []),
    ("pelican", "Pelican (decor)", "#f0e0a0", "sol-pelican", [], []),
    ("parrot", "Parrot (decor)", "#e83030", "sol-parrot", [], []),
    ("sunbather", "Sunbather (decor)", "#ffb070", "sol-sunbather", [], []),
    ("volleyball", "Beach volleyball (decor)", "#ffe060", "sol-volleyball", [], []),
    ("dancer", "Dancer (decor)", "#e040d0", "sol-dancer", [], []),
    ("disco-ball", "Disco ball (decor, hangs from its point)", "#e0e0ff", "sol-disco-ball", [], []),
    ("speaker-stack", "Speaker stack (decor)", "#605090", "sol-speaker-stack", [], []),
    ("neon-sign", "Neon flamingo sign (decor)", "#ff40a0", "sol-neon-sign", [], []),
    ("sol-flag", "Sol flag (decor)", "#ff8830", "sol-flag", [], []),
    ("tiki-torch", "Tiki torch (decor)", "#ff9020", "sol-tiki-torch", [], []),
    ("brazier", "Brazier (decor)", "#f85818", "sol-brazier", [], []),
    ("bronto", "Bronto (decor, munching behind the front tiles)", "#508838", "sol-bronto", [], []),
    ("ice-cart", "Ice cream cart (decor)", "#70e0c0", "sol-ice-cart", [], []),
    ("water-glint", "Water glint (decor)", "#a0f0ff", "sol-water-glint", [], []),
]


def push_docs(directory):
    for path in sorted(Path(directory).glob("*.json")):
        out = call("write_document", {"kind": "sprite", "id": path.stem, "document": json.loads(path.read_text())})
        print(out.splitlines()[0] if out else f"{path.stem}: written")
        for line in out.splitlines()[1:]:
            print("   ", line)


def push_types():
    project = json.loads(call("read_document", {"kind": "project"}))
    have = {t["id"]: t for t in project["entityTypes"]}
    for tid, name, colour, sprite, props, behaviours in TYPES:
        out = call("entity_type_set", {"id": tid, "name": name, "colour": colour, "sprite": sprite, "props": props})
        print(out.splitlines()[0] if out else tid)
        for behaviour in behaviours:
            now = {t["id"]: t for t in json.loads(call("read_document", {"kind": "project"}))["entityTypes"]}[tid]
            if behaviour not in [b["id"] for b in now.get("behaviours", [])]:
                print(call("entity_type_add_behaviour", {"type": tid, "behaviour": behaviour}).splitlines()[0])
    wagon = have["wagon"]
    props = wagon["props"]
    look = next(p for p in props if p["name"] == "look")
    if "boat" not in look["options"]:
        look["options"] = look["options"] + ["boat"]
        print(call("entity_type_set", {"id": "wagon", "props": props}).splitlines()[0])
    else:
        print("wagon: `boat` already there")


def main():
    argv = sys.argv[1:]
    if "--docs" in argv:
        push_docs(argv[argv.index("--docs") + 1])
    if "--types" in argv:
        push_types()
    if "--validate" in argv:
        print(call("validate", {}))


if __name__ == "__main__":
    main()
