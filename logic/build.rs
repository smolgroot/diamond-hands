//! Reads the levels painted in GBA-Studio (`../project/studio/`) and writes them out as
//! the map rows and dialogue `logic` plays: one character per 8x8 cell, in the legend of
//! `src/level.rs`. The studio rooms are the only place such a level is edited; this keeps
//! the rules, the host tests and the route bot on exactly the map the ROM draws.
//!
//! A level is several rooms, stitched into one map where they sit on the studio's world
//! map; cells no room covers are rock. Each room, or each run of side-by-side rooms of one
//! tileset and height, is a camera zone: the camera stays inside it, and cuts to the next
//! zone when the wassie walks through a doorway (`ZONES`, in tiles).
//!
//! A cell's character comes from its collision, resolved as the studio's build does (a
//! painted override, else the frontmost tile that has a class). An entity becomes its
//! marker on the cell its feet stand in (`MARKERS`), or, for a breakable block
//! (`BLOCKS`), on its bottom-left cell. An entity of a speaking type (`SPEAKERS`) with a
//! `talk` property brings its lines: pages split by `|`, rows by a newline, and a page
//! starting with `>` is the wassie's reply. Decor (`DECOR`: Ethereum City's pigeons,
//! taxis, passers-by, rats, bats, flags and steam vents, Satoshi Canyon's wildlife,
//! townsfolk and fittings, and Sol City's beach, street, club and zoo life) is the ROM's
//! alone: it stays out of the map, so the rules, the tests and the route bot never see
//! it. Any other entity type stops the build.
//!
//! A lever, wagon or iron gate (`RIGGED`) also brings how it is wired, as a `Rig` at its
//! marker's cell (`RIGS`): the `channel` it is on and, for a wagon, where its line ends
//! (`dx`, `dy`, in tiles) and its `look`. A property the entity doesn't set takes its
//! type's default in `project.json`.
//!
//! A doorway (`door`) brings its `link` and `look` the same way, with the pixel column of
//! its middle, as a `Door` at its marker's cell (`DOORS`). Each link a level uses must
//! have exactly two doors.
//!
//! The pickups' worth comes from the studio's behaviours: a diamond, a coin, a heal and an
//! emerald (charges back in the plasma shield) are
//! worth the `value` of their type's `collectible` behaviour, or of the entity's own
//! `value` where one was placed with it. The other behaviours a type lists (`hazard`,
//! `checkpoint`, `ability-pickup`) describe what the game's own code does with it.

use std::{collections::HashMap, env, fmt::Write, fs, path::PathBuf};

use serde_json::Value;

/// Levels made in the studio: the name of the generated module, and its rooms.
const LEVELS: &[(&str, &[&str])] = &[
    (
        "sol_city",
        &[
            "beach",
            "ocean-drive",
            "jurassic-zoo",
            "marina",
            "beach-tunnels",
            "storm-drain",
            "service-tunnels",
            "crab-lair",
            "hotel",
            "club",
            "arcade",
            "back-alley",
            "wormhole-hq",
        ],
    ),
    ("eth_city", &["eth-office", "eth-avenue", "eth-plaza", "eth-subway", "eth-sewer", "eth-tower", "ape-roof"]),
    ("satoshi_canyon", &["btc-canyon", "btc-town", "btc-gorge", "satoshi-mine", "satoshi-deep", "inscriber-vault"]),
];

/// Entity type to map marker.
const MARKERS: &[(&str, u8)] = &[
    ("player-start", b'P'),
    ("checkpoint", b'C'),
    ("diamond", b'o'),
    ("heal", b'+'),
    ("sentry", b'b'),
    ("crawler", b's'),
    ("drone", b'v'),
    ("mine", b't'),
    ("guard", b'g'),
    ("dealer", b'd'),
    ("coin", b'$'),
    ("plasma-cell", b'p'),
    ("jetpack", b'J'),
    ("breaker", b'E'),
    ("zoo-breaker", b'E'),
    ("dino", b'x'),
    ("zookeeper", b'e'),
    ("cosmo-wassie", b'c'),
    ("portal", b'w'),
    ("power-gate", b'h'),
    ("bot-blockade", b'm'),
    ("crab-bot", b'a'),
    ("arena-edge", b'X'),
    ("crab-boss", b'B'),
    ("smolsnip", b'f'),
    ("bad-cop", b'z'),
    ("emerald", b'i'),
    ("cl207", b'I'),
    ("ape-boss", b'B'),
    ("stalactite", b'3'),
    ("mine-cart", b'4'),
    ("btc-puppet", b'5'),
    ("inscriber", b'B'),
    ("zoo-fence", b'6'),
    ("laser-grid", b'7'),
    ("gas-pump", b'8'),
    ("hotdog-wassie", b'c'),
    ("doorman-wassie", b'c'),
    ("degen-wassie", b'c'),
    ("old-miner", b'c'),
    ("lever", b'!'),
    ("wagon", b'_'),
    ("signer", b'?'),
    ("vault-door", b']'),
    ("iron-gate", b'['),
    ("sheriff-wassie", b'c'),
    ("barkeep-wassie", b'c'),
    ("prospector-wassie", b'c'),
    ("cowgirl-wassie", b'c'),
    ("door", b'@'),
    ("gear-cannonball", b'<'),
    ("gear-bass", b'>'),
    ("coconut", b'3'),
    ("lifeguard-wassie", b'c'),
    ("dj-wassie", b'c'),
    ("surfer-wassie", b'c'),
];

/// Breakable blocks: entity type to the marker of its bottom-left tile. A block is 16x16
/// pixels with its feet at the middle of its bottom edge, on the 8 px grid, over 2x2
/// cells of air; only its marker goes in the map, since it moves (see `src/block.rs`).
const BLOCKS: &[(&str, u8)] = &[
    ("sand-block", b'n'),
    ("dock-crate", b'u'),
    ("soil-block", b'y'),
    ("brick-block", b'1'),
    ("ore-block", b'2'),
    ("gpu-rig", b'9'),
    ("plasma-crate", b'0'),
    ("cracked-block", b'('),
    ("chrome-block", b')'),
];

/// Entity types only the ROM draws, for life in the streets: no marker, nothing in the
/// map. The ROM reads their props (`span`, `speed`, `look`, ...) from the rooms itself.
const DECOR: &[&str] = &[
    "pigeon", "taxi", "pedestrian", "rat", "bat", "eth-flag", "steam-vent",
    // Satoshi Canyon.
    "vulture", "tumbleweed", "roadrunner", "lizard", "prairie-dog", "chicken", "horse", "cowfolk", "windmill",
    "campfire", "butterfly", "balloon", "glowfly", "mole", "btc-flag", "miner-worker", "drip",
    // Sol City (and the butterfly above).
    "seagull", "flamingo", "beach-ball", "sand-crab", "fish", "compy", "convertible", "tour-jeep", "jetski", "sol-folk",
    "pterodactyl", "blimp", "dolphin", "park-gate", "pelican", "parrot", "sunbather", "volleyball", "dancer",
    "disco-ball", "speaker-stack", "neon-sign", "sol-flag", "tiki-torch", "brazier", "bronto", "ice-cart", "water-glint",
];

/// Entity types wired by their properties: the channel's least number, and whether it
/// moves (a wagon's `dx`, `dy` and `look`).
const RIGGED: &[(&str, i64, bool)] = &[("lever", 1, false), ("wagon", 0, true), ("iron-gate", 1, false)];

/// What a wagon may be drawn as: the `look` property, and `WagonLook`'s name for it.
const LOOKS: &[(&str, &str)] = &[("cart", "Cart"), ("lift", "Lift"), ("bucket", "Bucket"), ("boat", "Boat")];

/// What a doorway may be drawn as: the `look` property, and `DoorLook`'s name for it.
const DOOR_LOOKS: &[(&str, &str)] =
    &[("deco", "Deco"), ("club", "Club"), ("glass", "Glass"), ("metal", "Metal"), ("hatch", "Hatch"), ("pipe", "Pipe")];

/// The pickups whose worth the game reads from their type's `collectible` behaviour.
const PICKUPS: &[&str] = &["diamond", "coin", "heal", "emerald"];

/// The speaker of an entity type's lines.
const SPEAKERS: &[(&str, &str)] = &[
    ("zookeeper", "Keeper"),
    ("cosmo-wassie", "Cosmo"),
    ("smolsnip", "Smolsnip"),
    ("cl207", "Cl207"),
    ("btc-puppet", "Puppet"),
    ("hotdog-wassie", "Vendor"),
    ("doorman-wassie", "Doorman"),
    ("degen-wassie", "Degen"),
    ("old-miner", "Miner"),
    ("sheriff-wassie", "Sheriff"),
    ("barkeep-wassie", "Barkeep"),
    ("prospector-wassie", "Prospector"),
    ("cowgirl-wassie", "Cowgirl"),
    ("lifeguard-wassie", "Lifeguard"),
    ("dj-wassie", "Dj"),
    ("surfer-wassie", "Surfer"),
];

/// What an entity type is to `logic`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Placing {
    /// A breakable block: the marker of its bottom-left cell.
    Block(u8),
    /// A marker on the cell its feet stand in.
    Marker(u8),
    /// Decor the ROM alone draws: nothing in the map.
    Decor,
}

/// How entity type `kind`, in room `id`, goes into the map.
fn placing(id: &str, kind: &str) -> Placing {
    if DECOR.contains(&kind) {
        return Placing::Decor;
    }
    if let Some(&(_, marker)) = BLOCKS.iter().find(|b| b.0 == kind) {
        return Placing::Block(marker);
    }
    let &(_, marker) = MARKERS.iter().find(|m| m.0 == kind).unwrap_or_else(|| panic!("{id}: entity type {kind} has no marker"));
    Placing::Marker(marker)
}

/// Puts `entity` of room `id`, whose top-left cell is `(left, top)` in `map`, in the
/// map. Returns the cell of its marker if it stands on one, as (col, row): a block
/// covers its 2x2 cells (only the bottom-left one holds its marker) and decor nothing.
fn mark(id: &str, entity: &Value, left: usize, top: usize, map: &mut [Vec<u8>]) -> Option<(usize, usize)> {
    let kind = entity["type"].as_str().unwrap();
    let (x, y) = (entity["x"].as_i64().unwrap(), entity["y"].as_i64().unwrap());
    match placing(id, kind) {
        Placing::Decor => None,
        Placing::Block(marker) => {
            assert!(x % 8 == 0 && y % 8 == 0, "{id}: {kind} at {x},{y} is off the 8 px grid");
            let (col, row) = (left + (x as usize - 8) / 8, top + (y as usize - 16) / 8);
            for (dy, dx) in [(0, 0), (0, 1), (1, 0), (1, 1)] {
                let cell = &mut map[row + dy][col + dx];
                assert_eq!(*cell, b'.', "{id}: {kind} at {x},{y} overlaps a cell that isn't air ({})", *cell as char);
                if (dy, dx) == (1, 0) {
                    *cell = marker;
                }
            }
            None
        }
        Placing::Marker(marker) => {
            let (col, row) = (left + x.div_euclid(8) as usize, top + (y - 1).div_euclid(8) as usize);
            let cell = &mut map[row][col];
            assert_eq!(*cell, b'.', "{id}: {kind} at {x},{y} stands in a cell that isn't air ({})", *cell as char);
            *cell = marker;
            Some((col, row))
        }
    }
}

/// Property `name` of `entity`: its own value, else its type's default in `project`.
fn prop(project: &Value, entity: &Value, name: &str) -> Option<Value> {
    let own = entity["props"].get(name).filter(|v| !v.is_null());
    let default = || {
        project["entityTypes"].as_array()?.iter().find(|t| t["id"] == entity["type"])?["props"]
            .as_array()?
            .iter()
            .find(|p| p["name"] == name)?
            .get("default")
    };
    own.or_else(default).cloned()
}

/// A doorway in a level's map: the cell of its marker, the pixel column of its middle,
/// the pair it belongs to, and `DoorLook`'s name for its look.
#[derive(Clone, Debug, PartialEq, Eq)]
struct Door {
    col: usize,
    row: usize,
    x: i64,
    link: i64,
    look: &'static str,
}

impl Door {
    /// The Rust for it.
    fn code(&self) -> String {
        let Door { col, row, x, link, look } = self;
        format!("crate::level::Door {{ col: {col}, row: {row}, x: {x}, link: {link}, look: crate::level::DoorLook::{look} }}")
    }
}

/// The doorway `entity` (of room `id`, whose left edge is column `left` of the map) is,
/// if it is a `door`, its marker at cell `(col, row)`.
fn door(id: &str, project: &Value, entity: &Value, left: usize, col: usize, row: usize) -> Option<Door> {
    if entity["type"] != "door" {
        return None;
    }
    let (x, y) = (entity["x"].as_i64().unwrap(), entity["y"].as_i64().unwrap());
    assert!(x % 4 == 0 && y % 8 == 0, "{id}: door at {x},{y}: its feet go on the 8 px grid, its middle on the grid or half a tile off it");
    let link = prop(project, entity, "link")
        .and_then(|v| v.as_i64())
        .unwrap_or_else(|| panic!("{id}: door at cell {col},{row} has no whole-number `link`"));
    assert!((1..=15).contains(&link), "{id}: door at cell {col},{row}: `link` is {link}, not in 1..=15");
    let named = prop(project, entity, "look").unwrap_or_else(|| Value::from("deco"));
    let look = DOOR_LOOKS
        .iter()
        .find(|l| named == l.0)
        .unwrap_or_else(|| panic!("{id}: door at cell {col},{row}: `look` {named} is not one of deco, club, glass, metal, hatch and pipe"))
        .1;
    Some(Door { col, row, x: left as i64 * 8 + x, link, look })
}

/// Whether every link among `doors` pairs exactly two of them.
fn check_pairs(doors: &[Door]) -> Result<(), String> {
    for link in doors.iter().map(|d| d.link) {
        let cells: Vec<(usize, usize)> = doors.iter().filter(|d| d.link == link).map(|d| (d.col, d.row)).collect();
        if cells.len() != 2 {
            return Err(format!("door link {link} has {} doors, at {cells:?}: a link pairs exactly two", cells.len()));
        }
    }
    Ok(())
}

/// Run on every build: a doorway takes its own properties, else its type's defaults,
/// stands where its entity does, and every link has exactly two.
fn check_doors() {
    let project = serde_json::json!({ "entityTypes": [{ "id": "door", "props": [
        { "name": "link", "default": 4 }, { "name": "look", "default": "club" },
    ] }] });
    let entity = |kind: &str, props: Value| serde_json::json!({ "type": kind, "x": 48, "y": 80, "props": props });
    let at = |props: Value| door("self-check", &project, &entity("door", props), 30, 36, 9);
    let expect = |link: i64, look: &'static str| Door { col: 36, row: 9, x: 288, link, look };
    assert_eq!(at(serde_json::json!({})), Some(expect(4, "Club")));
    assert_eq!(at(serde_json::json!({ "link": 15, "look": "pipe" })), Some(expect(15, "Pipe")));
    assert_eq!(door("self-check", &project, &entity("power-gate", serde_json::json!({})), 0, 6, 9), None);
    assert_eq!(
        expect(2, "Hatch").code(),
        "crate::level::Door { col: 36, row: 9, x: 288, link: 2, look: crate::level::DoorLook::Hatch }"
    );
    let linked = |links: &[i64]| links.iter().map(|&l| expect(l, "Deco")).collect::<Vec<_>>();
    assert!(check_pairs(&linked(&[])).is_ok() && check_pairs(&linked(&[1, 2, 1, 2])).is_ok());
    for odd in [&[1][..], &[1, 2, 2], &[3, 3, 3], &[1, 1, 2]] {
        assert!(check_pairs(&linked(odd)).is_err(), "{odd:?} passed");
    }
    assert!(MARKERS.iter().any(|m| m.0 == "door"));
}

/// The Rust for the `Rig` of `entity` (of room `id`), whose marker is at cell
/// `(col, row)`, if its type is wired. `project` gives the types' defaults.
fn rig(id: &str, project: &Value, entity: &Value, col: usize, row: usize) -> Option<String> {
    let kind = entity["type"].as_str().unwrap();
    let &(_, least, moves) = RIGGED.iter().find(|r| r.0 == kind)?;
    // The entity's own value, else its type's default, else `fallback`.
    let prop = |name: &str| prop(project, entity, name);
    let int = |name: &str, fallback: i64, range: std::ops::RangeInclusive<i64>| -> i64 {
        let value = prop(name).map_or(fallback, |v| v.as_i64().unwrap_or_else(|| panic!("{id}: {kind} at cell {col},{row}: `{name}` is not a whole number")));
        assert!(range.contains(&value), "{id}: {kind} at cell {col},{row}: `{name}` is {value}, not in {range:?}");
        value
    };
    let channel = int("channel", 1, least..=15);
    let (mut dx, mut dy, mut look) = (0, 0, "Cart");
    if moves {
        dx = int("dx", 0, -300..=300);
        dy = int("dy", 0, -150..=150);
        let named = prop("look").unwrap_or_else(|| Value::from("cart"));
        look = LOOKS
            .iter()
            .find(|l| named == l.0)
            .unwrap_or_else(|| panic!("{id}: {kind} at cell {col},{row}: `look` {named} is not one of cart, lift, bucket and boat"))
            .1;
    }
    Some(format!(
        "crate::rig::Rig {{ col: {col}, row: {row}, channel: {channel}, dx: {dx}, dy: {dy}, look: crate::rig::WagonLook::{look} }}"
    ))
}

/// Run on every build: an entity's wiring takes its own properties, else its type's
/// defaults, and only the wired types have any.
fn check_rigs() {
    let project = serde_json::json!({ "entityTypes": [{ "id": "wagon", "props": [
        { "name": "channel", "default": 3 }, { "name": "dx", "default": 0 }, { "name": "dy", "default": -4 }, { "name": "look", "default": "lift" },
    ] }] });
    let entity = |kind: &str, props: Value| serde_json::json!({ "type": kind, "props": props });
    let wired = |kind: &str, props: Value| rig("self-check", &project, &entity(kind, props), 5, 7);
    let expect = |channel: i64, dx: i64, dy: i64, look: &str| {
        format!("crate::rig::Rig {{ col: 5, row: 7, channel: {channel}, dx: {dx}, dy: {dy}, look: crate::rig::WagonLook::{look} }}")
    };
    assert_eq!(wired("wagon", serde_json::json!({})), Some(expect(3, 0, -4, "Lift")));
    assert_eq!(wired("wagon", serde_json::json!({ "channel": 0, "dx": -12, "look": "bucket" })), Some(expect(0, -12, -4, "Bucket")));
    // A type the project doesn't describe falls back to channel 1.
    assert_eq!(wired("lever", serde_json::json!({})), Some(expect(1, 0, 0, "Cart")));
    assert_eq!(wired("iron-gate", serde_json::json!({ "channel": 15 })), Some(expect(15, 0, 0, "Cart")));
    assert_eq!(wired("signer", serde_json::json!({})), None);
    for &(kind, ..) in RIGGED {
        assert!(MARKERS.iter().any(|m| m.0 == kind), "{kind} is wired and has no marker");
    }
}

/// Run on every build: decor stays out of the map, while a marker and a block beside
/// it go in, and no decor type is also a marker or a block.
fn check_decor_is_skipped() {
    let entity = |kind: &str, x: i64, y: i64| serde_json::json!({ "type": kind, "x": x, "y": y, "props": {} });
    let mut map = vec![vec![b'.'; 6]; 4];
    for &kind in DECOR {
        assert!(!MARKERS.iter().any(|m| m.0 == kind) && !BLOCKS.iter().any(|b| b.0 == kind), "{kind} is decor and has a marker too");
        assert_eq!(placing("self-check", kind), Placing::Decor);
        assert_eq!(mark("self-check", &entity(kind, 12, 16), 0, 0, &mut map), None);
    }
    assert!(map.iter().flatten().all(|&c| c == b'.'), "decor left a mark in the map");
    assert_eq!(mark("self-check", &entity("diamond", 4, 16), 0, 0, &mut map), Some((0, 1)));
    assert_eq!(mark("self-check", &entity("plasma-crate", 32, 32), 0, 0, &mut map), None);
    let rows: Vec<String> = map.iter().map(|r| String::from_utf8(r.clone()).unwrap()).collect();
    assert_eq!(rows, ["......", "o.....", "......", "...0.."], "a marker where its feet stand, a block at its bottom-left cell");
}

fn read(path: &PathBuf) -> Value {
    println!("cargo:rerun-if-changed={}", path.display());
    let text = fs::read_to_string(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
    serde_json::from_str(&text).unwrap_or_else(|e| panic!("{}: {e}", path.display()))
}

/// Run-length pairs `[count, cell, ...]` to cells.
fn decode(data: &Value, cells: usize) -> Vec<u32> {
    let pairs: Vec<u32> = data.as_array().expect("run-length data").iter().map(|v| v.as_u64().unwrap() as u32).collect();
    let mut out = Vec::with_capacity(cells);
    for pair in pairs.chunks(2) {
        out.extend(std::iter::repeat_n(pair[1], pair[0] as usize));
    }
    assert_eq!(out.len(), cells, "run-length data of the wrong size");
    out
}

/// What entity type `kind` is worth, from its `collectible` behaviour: the `value` it sets,
/// else the behaviour's default of one.
fn worth_of(project: &Value, kind: &str) -> i64 {
    let ty = project["entityTypes"].as_array().unwrap().iter().find(|t| t["id"] == kind).unwrap_or_else(|| panic!("the project has no entity type {kind}"));
    let behaviour = ty["behaviours"]
        .as_array()
        .and_then(|list| list.iter().find(|b| b["id"] == "collectible"))
        .unwrap_or_else(|| panic!("entity type {kind} has no `collectible` behaviour: the game reads what it is worth from it (entity_type_add_behaviour)"));
    behaviour["props"]["value"].as_i64().unwrap_or(1)
}

fn main() {
    check_decor_is_skipped();
    check_rigs();
    check_doors();
    let studio = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap()).join("../project/studio");
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    let project = read(&studio.join("project.json"));
    let classes: Vec<(String, String)> = project["collisionClasses"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| (c["id"].as_str().unwrap().to_owned(), c["kind"].as_str().unwrap().to_owned()))
        .collect();
    let class_char = |id: &str, kind: &str| -> u8 {
        match (kind, id) {
            ("empty", _) => b'.',
            ("solid", _) => b'#',
            ("oneway", _) => b'=',
            // In a studio level, the only hazard is water.
            ("hazard", _) => b'~',
            (_, "slope-up") => b'/',
            (_, "slope-down") => b'\\',
            (_, "slope-up-low" | "slope-up-high") => b'{',
            (_, "slope-down-high" | "slope-down-low") => b'}',
            _ => panic!("collision class {id} ({kind}) has no map character"),
        }
    };

    let worth: HashMap<&str, i64> = PICKUPS.iter().map(|&kind| (kind, worth_of(&project, kind))).collect();

    let world = read(&studio.join("world.json"));
    for &(module, ids) in LEVELS {
        // Each room's screen on the world map, then the box around them all.
        let placed: Vec<(&str, Value, i64, i64)> = ids
            .iter()
            .map(|&id| {
                let room = read(&studio.join(format!("rooms/{id}.json")));
                let place = world["rooms"].as_array().unwrap().iter().find(|p| p["room"] == id).unwrap_or_else(|| panic!("{id} is not on the world map"));
                (id, room, place["x"].as_i64().unwrap(), place["y"].as_i64().unwrap())
            })
            .collect();
        let sx0 = placed.iter().map(|p| p.2).min().unwrap();
        let sy0 = placed.iter().map(|p| p.3).min().unwrap();
        let sx1 = placed.iter().map(|p| p.2 + p.1["width"].as_i64().unwrap()).max().unwrap();
        let sy1 = placed.iter().map(|p| p.3 + p.1["height"].as_i64().unwrap()).max().unwrap();
        let (cols, rows) = ((sx1 - sx0) as usize * 30, (sy1 - sy0) as usize * 20);
        let mut map = vec![vec![b'#'; cols]; rows];
        let mut people: Vec<(usize, usize, Vec<String>)> = Vec::new();
        // Pickups placed with a worth of their own: (col, row, value).
        let mut valued: Vec<(usize, usize, i64)> = Vec::new();
        // How the levers, wagons and iron gates are wired: (row, col, the `Rig`).
        let mut rigs: Vec<(usize, usize, String)> = Vec::new();
        let mut doors: Vec<Door> = Vec::new();
        // Zones as (left, top, right, bottom) in tiles, right and bottom exclusive, with
        // the tileset they are drawn in.
        let mut zones: Vec<(usize, usize, usize, usize, String)> = Vec::new();

        for (id, room, sx, sy) in &placed {
            let (left, top) = ((*sx - sx0) as usize * 30, (*sy - sy0) as usize * 20);
            let tileset_id = room["tileset"].as_str().unwrap();
            let tileset = read(&studio.join(format!("tilesets/{tileset_id}.json")));
            let tile_class: HashMap<u32, usize> = tileset["collision"]
                .as_object()
                .unwrap()
                .iter()
                .map(|(tile, class)| {
                    let class = classes.iter().position(|c| c.0 == class.as_str().unwrap()).expect("known class");
                    (tile.parse::<u32>().unwrap(), class)
                })
                .collect();
            let (room_cols, room_rows) = (room["width"].as_u64().unwrap() as usize * 30, room["height"].as_u64().unwrap() as usize * 20);
            let cells = room_cols * room_rows;
            let layers: Vec<Vec<u32>> = room["layers"].as_array().unwrap().iter().map(|l| decode(&l["data"], cells)).collect();
            let overrides = room.get("collision").filter(|v| !v.is_null()).map(|d| decode(d, cells));
            for row in 0..room_rows {
                for col in 0..room_cols {
                    let i = row * room_cols + col;
                    let class = match overrides.as_ref().map(|o| o[i]).filter(|&o| o > 0) {
                        Some(o) => o as usize - 1,
                        None => layers
                            .iter()
                            .rev()
                            .filter(|layer| layer[i] > 0)
                            .filter_map(|layer| tile_class.get(&(layer[i] - 1)).copied())
                            .find(|&c| classes[c].1 != "empty")
                            .unwrap_or(0),
                    };
                    map[top + row][left + col] = class_char(&classes[class].0, &classes[class].1);
                }
            }
            zones.push((left, top, left + room_cols, top + room_rows, tileset_id.to_owned()));
            // People, in map order (row by row) as `logic` numbers them: (row, col, lines).
            for entity in room["entities"].as_array().unwrap() {
            let kind = entity["type"].as_str().unwrap();
            let Some((col, row)) = mark(id, entity, left, top, &mut map) else {
                continue;
            };
            if let Some(&type_worth) = worth.get(kind)
                && let Some(own) = entity["props"].get("value").and_then(Value::as_i64)
                && own != type_worth
            {
                valued.push((col, row, own));
            }
            if let Some(code) = rig(id, &project, entity, col, row) {
                rigs.push((row, col, code));
            }
            if let Some(door) = door(id, &project, entity, left, col, row) {
                doors.push(door);
            }
            if let Some(&(_, speaker)) = SPEAKERS.iter().find(|s| s.0 == kind) {
                let text = entity["props"]["talk"].as_str().unwrap_or("");
                let mut lines = Vec::new();
                for page in text.split('|').filter(|p| !p.is_empty()) {
                    let (who, page) = match page.strip_prefix('>') {
                        Some(rest) => ("Wassie", rest),
                        None => (speaker, page),
                    };
                    let rows: Vec<String> = page.split('\n').map(|r| format!("{r:?}")).collect();
                    lines.push(format!("Line {{ speaker: Speaker::{who}, rows: &[{}] }}", rows.join(", ")));
                }
                people.push((row, col, lines));
            }
        }
        }
        people.sort_by_key(|p| (p.0, p.1));
        // Side-by-side zones of one tileset and the same rows scroll as one.
        zones.sort_by_key(|z| (z.1, z.0));
        let mut merged: Vec<(usize, usize, usize, usize, String)> = Vec::new();
        for z in zones {
            match merged.iter_mut().find(|m| m.2 == z.0 && m.1 == z.1 && m.3 == z.3 && m.4 == z.4) {
                Some(m) => m.2 = z.2,
                None => merged.push(z),
            }
        }
        let mut talks = String::new();
        let mut talk_names = Vec::new();
        for (n, (_, _, lines)) in people.iter().enumerate() {
            writeln!(talks, "static TALK_{n}: [Line; {}] = [{}];", lines.len(), lines.join(", ")).unwrap();
            talk_names.push(format!("TALK_{n}"));
        }

        let mut code = String::new();
        writeln!(code, "// Generated by logic/build.rs from the studio rooms {}. Do not edit.", ids.join(", ")).unwrap();
        writeln!(code, "const ROWS: &[&str] = &[").unwrap();
        for row in &map {
            writeln!(code, "    {:?},", String::from_utf8(row.clone()).unwrap()).unwrap();
        }
        writeln!(code, "];").unwrap();
        code.push_str(&talks);
        writeln!(code, "static TALKS: [&[Line]; {}] = [{}];", talk_names.len(), talk_names.iter().map(|n| format!("&{n}")).collect::<Vec<_>>().join(", ")).unwrap();
        rigs.sort();
        let rigs: Vec<String> = rigs.into_iter().map(|r| r.2).collect();
        writeln!(code, "static RIGS: [crate::rig::Rig; {}] = [{}];", rigs.len(), rigs.join(", ")).unwrap();
        doors.sort_by_key(|d| (d.row, d.col));
        if let Err(odd) = check_pairs(&doors) {
            panic!("{module}: {odd}");
        }
        let doors: Vec<String> = doors.iter().map(Door::code).collect();
        writeln!(code, "static DOORS: [crate::level::Door; {}] = [{}];", doors.len(), doors.join(", ")).unwrap();
        valued.sort();
        let valued: Vec<String> = valued.iter().map(|p| format!("({}, {}, {})", p.0, p.1, p.2)).collect();
        writeln!(
            code,
            "static WORTH: Worth = Worth {{ diamond: {}, coin: {}, heal: {}, emerald: {}, placed: &[{}] }};",
            worth["diamond"],
            worth["coin"],
            worth["heal"],
            worth["emerald"],
            valued.join(", ")
        )
        .unwrap();
        let zones: Vec<String> = merged.iter().map(|z| format!("({}, {}, {}, {})", z.0, z.1, z.2, z.3)).collect();
        writeln!(code, "static ZONES: [(i32, i32, i32, i32); {}] = [{}];", zones.len(), zones.join(", ")).unwrap();
        fs::write(out.join(format!("{module}.rs")), code).unwrap();
    }
}
