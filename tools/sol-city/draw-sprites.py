#!/usr/bin/env python3
"""The sprites of Sol City's daytime Miami redesign (level 3): depth doors, the two
gear pickups, the cracked and chrome blocks, lever, lift, boat, gates, coconut, the
wassies who talk, the street life and the Jurassic zoo set. First-pass art by script,
as the author asked; the author may repaint any file. Pillow only, deterministic.

Every sheet uses one of TWO palette files, so together they cost two GBA sprite
palettes: project/generated/palettes/sol-life.png and sol-zoo.png.

Frames are numbered row by row from 0 at the top-left; characters face right with their
feet on the bottom row unless a sheet says otherwise. SPECS below lists each sheet's
palette, frame size, columns, anchor and animations (the studio's sprite documents are
made from it).

    python3 tools/sol-city/draw-sprites.py [--force] [--only id,id] [--docs DIR]
    python3 tools/sol-city/draw-sprites.py --contact DIR [--only id,id] [--scale N]

--docs DIR writes the sprite documents there (sprite-push.py puts them in the studio).
--contact DIR writes preview sheets and animated GIFs only. Files already there are
left alone unless --force.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import sprite_folk as folk  # noqa: E402
import sprite_gear as gear  # noqa: E402
import sprite_miami as miami  # noqa: E402
import sprite_zoo as zoo  # noqa: E402
from sprite_kit import PALETTES, anim, palette_image, to_image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
SPRITES = PROJECT / "generated" / "sprites"
PALETTE_DIR = PROJECT / "generated" / "palettes"

LIFE, ZOO = "sol-life", "sol-zoo"
DOOR_LOOKS = ["deco", "club", "glass", "metal", "hatch", "pipe"]


def loop(n, d):
    return [anim("loop", list(range(n)), d)]


def sheen_anims():
    return [anim("block", [0], 60), anim("sheen", list(range(1, 9)), 3, False)]


def door_anims():
    out = []
    for k, look in enumerate(DOOR_LOOKS):
        out.append(anim(look, [3 * k, 3 * k + 1], [46, 14]))
        # The studio's animation names are snake_case: `<look>_open`.
        out.append(anim(f"{look}_open", [3 * k + 2], 60))
    return out


def talk_anims(names):
    out = []
    for n, who in enumerate(names):
        b = n * 4
        out.append(anim(f"{who}_idle", [b, b + 1], [32, 24]))
        out.append(anim(f"{who}_talk", [b + 2, b + 3], 6))
    return out


# id -> (frames, palette, frame width, height, columns, anchor, animations)
SPECS = {
    # Gameplay.
    "sol-door": (gear.door, LIFE, 16, 32, 3, (8, 32), door_anims()),
    "sol-gear": (gear.gear, LIFE, 16, 16, 4, (8, 16),
                 [anim("cannonball", [0, 1, 2, 3], [24, 6, 6, 6]), anim("bass", [4, 5, 6, 7], [10, 7, 7, 7])]),
    "sol-gear-hud": (gear.gear_hud, LIFE, 8, 8, 3, (0, 0),
                     [anim("cannonball", [0], 60), anim("bass", [1], 60), anim("empty", [2], 60)]),
    "cracked-block-sheen": (gear.cracked_sheen, LIFE, 16, 16, 9, (8, 16), sheen_anims()),
    "chrome-block-sheen": (gear.chrome_sheen, LIFE, 16, 16, 9, (8, 16), sheen_anims()),
    "sol-lever": (gear.lever, LIFE, 16, 16, 3, (8, 16), [anim("off", [0], 60), anim("on", [1], 60), anim("flip", [2], 6)]),
    "sol-lift": (gear.lift, LIFE, 32, 16, 3, (16, 16), [anim("parked", [0], 60), anim("roll", [1, 2], 5)]),
    "sol-boat": (gear.boat, LIFE, 32, 16, 3, (16, 16), [anim("parked", [0], 60), anim("roll", [1, 2], 5)]),
    "sol-gate": (gear.gate, LIFE, 16, 32, 3, (8, 32),
                 [anim("shut", [0], 60), anim("opening", [1], 8), anim("open", [2], 60)]),
    # Frame 2 is the open gate, as on the power-gate sheet; 3 and 4 are the creak.
    "sol-zoo-gate": (zoo.zoo_gate, ZOO, 16, 32, 5, (8, 32),
                     [anim("shut", [0], 60), anim("open", [3, 1, 3, 1, 4, 2], [7, 9, 5, 8, 8, 60], False)]),
    "sol-coconut": (zoo.coconut, ZOO, 16, 32, 2, (8, 8), [anim("hang", [0], 60), anim("crack", [0, 1], 3)]),
    "sol-npc": (folk.npc, LIFE, 32, 32, 4, (16, 32), talk_anims(["lifeguard", "dj", "surfer"])),
    "sol-portraits": (folk.portraits, LIFE, 32, 32, 6, (0, 0),
                      [anim("lifeguard", [0, 1], 8), anim("dj", [2, 3], 8), anim("surfer", [4, 5], 8)]),
    "sol-bass-ring": (gear.bass_ring, LIFE, 16, 16, 6, (8, 8), [anim("ring", [0, 1, 2, 3, 4, 5], 3, False)]),
    "sol-shock": (gear.shock, LIFE, 32, 8, 1, (16, 8), [anim("burst", [0, 1, 2, 3, 4], 3, False)]),
    # Miami life (decor).
    "sol-seagull": (miami.seagull, LIFE, 16, 16, 4, (8, 16), [anim("peck", [0, 1], [40, 10]), anim("fly", [2, 3], 5)]),
    "sol-flamingo": (miami.flamingo, LIFE, 16, 32, 4, (8, 32), [anim("stand", [0, 1], [48, 14]), anim("run", [2, 3], 4)]),
    "sol-beach-ball": (miami.beach_ball, LIFE, 16, 16, 6, (8, 16),
                       [anim("peck", [0, 1], [36, 12]), anim("fly", [2, 3, 4, 5], 4)]),
    "sol-sand-crab": (miami.sand_crab, LIFE, 16, 16, 4, (8, 16), [anim("run", [0, 1, 2, 3], 4)]),
    "sol-fish": (miami.fish, LIFE, 16, 16, 4, (8, 16), [anim("run", [0, 1, 2, 3], 6)]),
    "sol-convertible": (miami.convertible, LIFE, 64, 32, 1, (32, 32), [anim("drive", [0, 1], 6)]),
    "sol-jetski": (miami.jetski, LIFE, 32, 16, 1, (16, 16), [anim("drive", [0, 1], 6)]),
    "sol-folk": (folk.folk, LIFE, 32, 32, 4, (16, 32), [anim(f"walk{k}", [k * 4 + i for i in range(4)], 8) for k in range(4)]),
    "sol-blimp": (miami.blimp, LIFE, 64, 32, 1, (32, 16), [anim("drift", [0, 1], 24)]),
    "sol-dolphin": (miami.dolphin, LIFE, 32, 32, 3, (16, 16),
                    [anim("leap", [0, 1, 2], [18, 14, 18], False), anim("splash", [3, 4, 5], 5, False)]),
    "sol-pelican": (miami.pelican, LIFE, 16, 16, 4, (8, 16), [anim("loop", [0, 1, 0, 2, 3, 2], [50, 24, 40, 8, 20, 8])]),
    "sol-sunbather": (folk.sunbather, LIFE, 32, 16, 1, (16, 16), [anim("loop", [0, 1, 0, 2], [40, 40, 30, 20])]),
    "sol-volleyball": (folk.volleyball, LIFE, 64, 32, 2, (32, 32), loop(8, 8)),
    "sol-dancer": (folk.dancer, LIFE, 16, 32, 4, (8, 32), loop(4, 9)),
    "sol-disco-ball": (miami.disco_ball, LIFE, 16, 16, 4, (8, 0), loop(4, 8)),
    "sol-speaker-stack": (miami.speaker_stack, LIFE, 16, 32, 4, (8, 32), loop(4, 7)),
    "sol-neon-sign": (miami.neon_sign, LIFE, 32, 32, 4, (16, 32), [anim("loop", [0, 1, 0, 2, 3, 2], [50, 6, 40, 5, 30, 5])]),
    "sol-flag": (miami.sol_flag, LIFE, 16, 32, 4, (2, 32), loop(4, 9)),
    "sol-ice-cart": (miami.ice_cart, LIFE, 32, 32, 4, (16, 32), loop(4, 14)),
    "sol-water-glint": (miami.water_glint, LIFE, 8, 8, 4, (4, 4), [anim("loop", [0, 1, 2, 3, 0], [8, 8, 10, 8, 40])]),
    # The Jurassic zoo.
    "sol-park-gate": (zoo.park_gate, ZOO, 32, 64, 8, (16, 64),
                      [anim("closed", [0], 60), anim("opening", [1, 2, 1, 3, 4, 3, 5, 6], [8, 14, 5, 12, 12, 5, 12, 10], False),
                       anim("open", [7], 60)]),
    "sol-tiki-torch": (zoo.tiki_torch, ZOO, 16, 32, 6, (8, 32), loop(6, 5)),
    "sol-brazier": (zoo.brazier, ZOO, 16, 16, 6, (8, 16), loop(6, 5)),
    "sol-tour-jeep": (zoo.tour_jeep, ZOO, 64, 32, 1, (32, 32), [anim("drive", [0, 1], 6), anim("parked", [2, 3], [40, 20])]),
    "sol-pterodactyl": (zoo.pterodactyl, ZOO, 32, 16, 3, (16, 8), [anim("glide", [0], 60), anim("flap", [1, 0, 2, 0], 7)]),
    "sol-compy": (zoo.compy, ZOO, 16, 16, 4, (8, 16), [anim("run", [0, 1, 2, 3], 4)]),
    "sol-bronto": (zoo.bronto, ZOO, 64, 64, 4, (32, 64),
                   [anim("loop", [0, 1, 0, 1, 2, 3, 4, 5, 4, 5, 4, 6, 7], [14, 12, 14, 40, 10, 10, 12, 12, 12, 12, 24, 10, 10])]),
    "sol-parrot": (zoo.parrot, ZOO, 16, 16, 4, (8, 16), [anim("loop", [0, 1, 0, 0, 2, 3, 2, 3], [40, 10, 30, 20, 5, 5, 5, 5])]),
}


def build(sid):
    make, palette, fw, fh, cols, anchor, anims = SPECS[sid]
    frames = make()
    assert all((f.w, f.h) == (fw, fh) for f in frames), sid
    used_frames = {fr["index"] for a in anims for fr in a["frames"]}
    assert used_frames == set(range(len(frames))), (sid, len(frames), sorted(used_frames))
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGBA", (cols * fw, rows * fh), (0, 0, 0, 0))
    images = [to_image(f, palette) for f in frames]
    for i, im in enumerate(images):
        out.paste(im, ((i % cols) * fw, (i // cols) * fh))
    used = {p[:3] for p in out.get_flattened_data() if p[3]}
    assert len(used) <= 15, sid
    doc = {"version": 1, "name": sid, "image": f"generated/sprites/{sid}.png", "frame": {"width": fw, "height": fh},
           "anchor": {"x": anchor[0], "y": anchor[1]}, "animations": anims, "palette": f"generated/palettes/{palette}.png"}
    return out, doc, images


# --------------------------------------------------------------------------------------
# Previews.

BACKS = {LIFE: (120, 200, 248, 255), ZOO: (150, 206, 180, 255)}


def back_of(doc):
    return BACKS[Path(doc["palette"]).stem]


def contact(built, out, scale):
    out.mkdir(parents=True, exist_ok=True)
    pad, width = 8, 1560
    rows = []
    for sid, (_, doc, images) in built.items():
        fw, fh = doc["frame"]["width"], doc["frame"]["height"]
        per = max(1, (width - 2 * pad) // (fw * scale + 4))
        lines = (len(images) + per - 1) // per
        block = Image.new("RGBA", (width, lines * (fh * scale + 4) + 16), (52, 48, 70, 255))
        ImageDraw.Draw(block).text((pad, 2), f"{sid}  {fw}x{fh} anchor {tuple(doc['anchor'].values())}", fill=(255, 255, 255, 255))
        for i, im in enumerate(images):
            cell = Image.new("RGBA", (fw * scale, fh * scale), back_of(doc))
            cell.alpha_composite(im.resize(cell.size, Image.NEAREST))
            x, y = pad + (i % per) * (fw * scale + 4), 14 + (i // per) * (fh * scale + 4)
            block.paste(cell, (x, y))
            ImageDraw.Draw(block).text((x + 1, y), str(i), fill=(40, 20, 60, 255))
        rows.append(block)
        # One animated GIF per sheet, its animations one after another.
        gif, durations = [], []
        for a in doc["animations"]:
            for fr in a["frames"]:
                cell = Image.new("RGBA", (fw * scale, fh * scale + 12), back_of(doc))
                cell.alpha_composite(images[fr["index"]].resize((fw * scale, fh * scale), Image.NEAREST), (0, 12))
                ImageDraw.Draw(cell).text((1, 0), a["name"], fill=(40, 20, 60, 255))
                gif.append(cell.convert("P", palette=Image.ADAPTIVE))
                durations.append(max(20, fr["duration"] * 1000 // 60))
        gif[0].save(out / f"{sid}.gif", save_all=True, append_images=gif[1:], duration=durations, loop=0)
    sheet = Image.new("RGBA", (width, sum(r.height + 4 for r in rows)), (30, 28, 44, 255))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 4
    sheet.save(out / "sprites.png")
    print("previews in", out)


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def main():
    force = "--force" in sys.argv
    only = arg("--only").split(",") if arg("--only") else None
    assert not only or all(s in SPECS for s in only), only
    built = {sid: build(sid) for sid in SPECS if not only or sid in only}
    if arg("--contact"):
        contact(built, Path(arg("--contact")), int(arg("--scale") or 6))
        return
    PALETTE_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES.mkdir(parents=True, exist_ok=True)
    for name in PALETTES:
        path = PALETTE_DIR / f"{name}.png"
        if path.exists() and not force:
            have = list(Image.open(path).convert("RGBA").get_flattened_data())
            assert have == list(palette_image(name).get_flattened_data()), f"{path} holds other colours; use --force"
            print(f"{path.name}: already there, left as it is")
        else:
            palette_image(name).save(path)
            print(f"{path.name}: written")
    docs = Path(arg("--docs")) if arg("--docs") else None
    for sid, (im, doc, _) in built.items():
        path = PROJECT / doc["image"]
        if path.exists() and not force:
            print(f"{path.name}: already there, left as it is")
        else:
            im.save(path)
            print(f"{path.name}: {im.width}x{im.height}")
        if docs:
            docs.mkdir(parents=True, exist_ok=True)
            (docs / f"{sid}.json").write_text(json.dumps(doc, indent=2) + "\n")


if __name__ == "__main__":
    main()
