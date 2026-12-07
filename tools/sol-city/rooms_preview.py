"""Draws Sol City's planned rooms as the console would layer them: backgrounds (with
their parallax), the back wall, the sprites the renderer puts behind the front tiles, the
front tiles, then everyone else, as 240x160 screens at 3x and whole rooms."""
import json
import os

from PIL import Image, ImageDraw

import rooms_kit as kit

SPRITES = {}
# Where the renderer puts a piece of decor: behind the back wall, or behind the front.
FAR = {"blimp"}
BEHIND = {"park-gate", "pterodactyl", "neon-sign", "bronto"}
ENTITY_TYPES = {t["id"]: t for t in kit.load_json(os.path.join(kit.PROJECT, "studio/project.json"))["entityTypes"]}


def sprite(name):
    if name not in SPRITES:
        doc = kit.load_json(os.path.join(kit.PROJECT, "studio/sprites", name + ".json"))
        sheet = Image.open(os.path.join(kit.PROJECT, doc["image"])).convert("RGBA")
        SPRITES[name] = (doc, sheet)
    return SPRITES[name]


def frame_of(name, anim=None, step=0):
    doc, sheet = sprite(name)
    anims = {a["name"]: a for a in doc["animations"]}
    a = anims.get(anim) or doc["animations"][0]
    index = a["frames"][step % len(a["frames"])]["index"]
    fw, fh = doc["frame"]["width"], doc["frame"]["height"]
    cols = sheet.width // fw
    im = sheet.crop(((index % cols) * fw, (index // cols) * fh, (index % cols + 1) * fw, (index // cols + 1) * fh))
    return im, (doc["anchor"]["x"], doc["anchor"]["y"])


def paste(dst, im, x, y):
    layer = Image.new("RGBA", dst.size)
    layer.paste(im, (x, y))
    dst.alpha_composite(layer)


def placed(e):
    """(sprite, animation, x, y, flip, depth) of entity `e`, in its room's pixels."""
    k, x, y, props = e["type"], e["x"], e["y"], e["props"]
    name = ENTITY_TYPES.get(k, {}).get("sprite")
    anim, flip, depth = None, False, "front"
    if k == "door":
        anim = props.get("look", "deco")
    elif k == "gear-cannonball":
        anim = "cannonball"
    elif k == "gear-bass":
        anim = "bass"
    elif k.endswith("-wassie") and name == "sol-npc":
        anim = k.split("-")[0] + "_idle"
    elif k == "checkpoint":
        anim = "off"
    elif k == "wagon":
        name, anim = "sol-boat", "parked"
        left, top = (x // 8 - 1) * 8, y - 8
        x, y = left + 16, top + 8
    elif k == "lever":
        name, anim = "sol-lever", "off"
    elif k == "power-gate":
        name, anim = "sol-zoo-gate", "shut"
    elif k == "coconut":
        anim = "hang"
    elif k in ("diamond", "heal"):
        name, anim, y = "fx", k, y - 4
    elif k in kit.BLOCKS:
        anim = "block"
    elif k == "bot-blockade":
        name = "sentry"
        flip = True
    elif k == "player-start":
        name, anim = "wassie", "idle"
    elif k == "zoo-fence":
        anim = "dead"
    elif k == "arena-edge":
        return None
    elif k in kit.DECOR:
        if k == "park-gate":
            anim, flip = "closed", props.get("side", -1) > 0
        elif k == "sol-folk":
            anim = f"walk{props.get('look', 0)}"
        elif k in ("convertible", "jetski"):
            anim, flip = "drive", props.get("dir", 1) < 0
        elif k == "tour-jeep":
            anim = "parked" if props.get("span", 0) == 0 else "drive"
            flip = props.get("dir", 1) < 0
        elif k == "dolphin":
            anim = "leap"
            y -= 24
        if k in FAR:
            depth = "far"
        elif k in BEHIND:
            depth = "behind"
    if name is None:
        return None
    return name, anim, x, y, flip, depth


def sheet_of(tileset):
    return Image.open(os.path.join(kit.PROJECT, "generated/tilesets", tileset + ".png")).convert("RGBA")


def layers(r):
    """The room's two tile layers and the three depths of sprites, each room-sized."""
    sheet = sheet_of(r.tileset)
    tiles = {}

    def tile(t):
        if t not in tiles:
            tiles[t] = sheet.crop(((t % 16) * 8, (t // 16) * 8, (t % 16) * 8 + 8, (t // 16) * 8 + 8))
        return tiles[t]

    size = (r.w * 8, r.h * 8)
    out = {key: Image.new("RGBA", size) for key in ("back", "front", "far", "behind", "sprites")}
    for key, grid in (("back", r.back), ("front", r.front)):
        for y in range(r.h):
            for x in range(r.w):
                if grid[y][x] is not None:
                    out[key].alpha_composite(tile(grid[y][x]), (x * 8, y * 8))
    order = lambda e: 0 if e["type"] in kit.DECOR else 1 if e["type"] == "door" else 2
    for e in sorted(r.entities, key=order):
        p = placed(e)
        if p is None:
            continue
        name, anim, x, y, flip, depth = p
        im, (ax, ay) = frame_of(name, anim)
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            ax = im.width - ax
        layer = out["sprites" if depth == "front" else depth]
        paste(layer, im, x - ax, y - ay)
        if e["type"] == "wagon":
            dx, dy = e["props"]["dx"] * 8, e["props"]["dy"] * 8
            ghost = im.copy()
            ghost.putalpha(ghost.getchannel("A").point(lambda a: a // 3))
            paste(layer, ghost, x - ax + dx, y - ay + dy)
    return out


def backdrop(r, w, h, cam_x):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    for bg in r.backgrounds:
        b = Image.open(os.path.join(kit.PROJECT, bg["image"])).convert("RGBA")
        off = (cam_x * bg["parallax"]["x"] // 100) % b.width
        for ox in range(-off, w, b.width):
            part = b.crop((max(0, -ox), 0, min(b.width, w - ox), min(b.height, h)))
            img.alpha_composite(part, (max(0, ox), 0))
    return img


class Screens:
    def __init__(self, world):
        self.world = world
        self.cache = {}

    def layers(self, r):
        if r.id not in self.cache:
            self.cache[r.id] = layers(r)
        return self.cache[r.id]

    def screen(self, rid, cx, cy, wassie=None, scale=3):
        """The 240x160 view with its top-left at room pixel (cx, cy)."""
        r = self.world.by_id[rid]
        cx = max(0, min(cx, r.w * 8 - 240))
        cy = max(0, min(cy, r.h * 8 - 160))
        ls = self.layers(r)
        img = backdrop(r, 240, 160, cx + r.ox * 8)
        box = (cx, cy, cx + 240, cy + 160)
        for key in ("far", "back", "behind", "front", "sprites"):
            img.alpha_composite(ls[key].crop(box))
        if wassie:
            im, (ax, ay) = frame_of("wassie", "idle")
            wx, wy = wassie
            paste(img, im, wx - ax - cx, wy - ay - cy)
        return img.resize((240 * scale, 160 * scale), Image.NEAREST) if scale != 1 else img

    def room(self, rid, scale=2):
        """The whole room, its backgrounds repeated a screen at a time, screen edges
        dotted."""
        r = self.world.by_id[rid]
        out = Image.new("RGBA", (r.w * 8, r.h * 8))
        for sy in range(r.sh):
            for sx in range(r.sw):
                out.alpha_composite(self.screen(rid, sx * 240, sy * 160, scale=1), (sx * 240, sy * 160))
        d = ImageDraw.Draw(out)
        for sx in range(1, r.sw):
            for y in range(0, r.h * 8, 6):
                d.line((sx * 240, y, sx * 240, y + 2), fill=(255, 255, 255, 120))
        for sy in range(1, r.sh):
            for x in range(0, r.w * 8, 6):
                d.line((x, sy * 160, x + 2, sy * 160), fill=(255, 255, 255, 120))
        return out.resize((out.width * scale, out.height * scale), Image.NEAREST)


def level_overview(world, rows, path, scale=3):
    """The whole level's collision map, one pixel block a tile, with markers on top."""
    colours = {"#": (96, 64, 96), ".": (214, 236, 250), "=": (230, 150, 60), "~": (40, 110, 220)}
    img = Image.new("RGB", (kit.COLS * scale, kit.ROWS * scale))
    d = ImageDraw.Draw(img)
    marks = {"o": (0, 190, 255), "+": (255, 60, 120), "C": (255, 255, 255), "@": (200, 0, 255), "P": (255, 120, 0),
             "<": (255, 0, 0), ">": (255, 0, 0), "(": (255, 70, 170), ")": (120, 130, 150), "n": (240, 200, 90),
             "u": (150, 90, 40), "y": (120, 80, 50), "E": (0, 220, 0), "w": (0, 220, 180), "h": (0, 0, 0)}
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            col = colours.get(c)
            if col is None:
                d.rectangle((x * scale, y * scale, x * scale + scale - 1, y * scale + scale - 1), fill=colours["."])
                col = marks.get(c, (60, 60, 60))
                if c in "(){}nuy":
                    d.rectangle((x * scale, (y - 1) * scale, (x + 2) * scale - 1, (y + 1) * scale - 1), fill=col)
                    continue
                d.rectangle((x * scale, (y - 1) * scale, x * scale + scale - 1, y * scale + scale - 1), fill=col)
                continue
            if img.getpixel((x * scale, y * scale)) == (0, 0, 0):
                d.rectangle((x * scale, y * scale, x * scale + scale - 1, y * scale + scale - 1), fill=col)
    for r in world.rooms:
        d.rectangle((r.ox * scale, r.oy * scale, (r.ox + r.w) * scale - 1, (r.oy + r.h) * scale - 1), outline=(255, 255, 0))
    img.save(path)


def preview(world, rows, out, only=None):
    os.makedirs(out, exist_ok=True)
    screens = Screens(world)
    for r in world.rooms:
        if only and r.id not in only:
            continue
        screens.room(r.id, scale=1).resize((r.w * 8 * 2, r.h * 8 * 2), Image.NEAREST).save(os.path.join(out, f"room-{r.id}.png"))
        for sy in range(r.sh):
            for sx in range(r.sw):
                screens.screen(r.id, sx * 240, sy * 160).save(os.path.join(out, f"screen-{r.id}-{sx}{sy}.png"))
    level_overview(world, rows, os.path.join(out, "overview.png"))
    with open(os.path.join(out, "collision.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
