//! The reachability explorer: where on a map the wassie can get to, found by playing the
//! real player physics ([`Player::update`]) from every place it can stand, with all
//! manner of inputs, until it lands again. For checking a level's design: that a ledge
//! meant to be out of reach is, and that every beacon, diamond and signer can be got to.
//!
//! ```ignore
//! mod support;
//! use support::reach::{self, Config};
//!
//! let level = levels::get(4);
//! let config = Config { gates_open: false, ..Config::ALL };
//! let found = reach::explore(level, &config, reach::start(level));
//! assert!(found.stands(120, 33), "the jail's shelf");
//! assert!(found.touches(14, 7), "the diamond over the saloon");
//! reach::dump(level, &found, "target/satoshi.txt");
//! ```
//!
//! What it plays: walking; walking off ledges with the pad held, let go or reversed, with
//! or without the jetpack; jumps from standing, after a run-up and from a ledge's edge
//! (coyote time), A held for several lengths, turning in mid-air; the jetpack lit,
//! let go and lit again; and stepping through a doorway (`@`) from anywhere on its floor
//! within reach of its middle. Standing places are told apart to 4 pixels across.
//!
//! What it takes for granted, or leaves out:
//!
//! - The jetpack is the wassie's unless the map hides it (`J`), and then once it has
//!   been touched.
//! - The old levels' elevator (`L`, `l`) is not ridden.
//! - No villains: nothing hurts, and nothing is there to stomp on for a bounce. Water
//!   and falling out of the map are death. But the blockade bots (`m`), without the
//!   Cannonball ([`Config::pound`]), turn the wassie back sideways as a shut door does,
//!   and jam a doorway they stand in; with it they are gone.
//! - [`Config`] says whether the shield, the shooting of blocks, the breaking of cracked
//!   tiles and chrome, the doors, the Cannonball and the wagons are the wassie's. A shut
//!   door (power gate, vault door or iron gate), or a laser grid without the shield,
//!   turns the wassie back sideways as the game does, so it can be flown over where the
//!   room above is open.
//! - A doorway leads nowhere if its far side is in rock, or in a block standing under
//!   this config (the game would knock a breakable one apart; the explorer doesn't
//!   count on it).
//! - With wagons usable, each one's two stops are platforms (both at once), and once the
//!   wassie stands on a wagon anywhere it may ride to every point of its line about four
//!   tiles apart, both ends included, as far as rock, water or a shut door let a rider
//!   go; a floor met on the way down is stepped off onto. Whether its lever can be shot
//!   is not checked here: see [`shooting_spots`]. While on a wagon, that wagon's stops
//!   are gone (it is where the wassie is).
//! - Blocks are there or gone from the start: none breaks or falls during a jump, none
//!   serves as a step that a wassie then removes, and no Cannonball slam is played.

use std::{
    collections::HashSet,
    fmt::Write,
    hash::{BuildHasherDefault, Hasher},
    path::Path,
    sync::atomic::{AtomicUsize, Ordering},
};

use diamond_hands_logic::{
    Difficulty, Events, FX, Input, Level, TILE, Tile, World,
    block::{BlockLook, Blocks, MAX_BLOCKS},
    enemy::{Actor, ActorKind},
    keys,
    level::Terrain,
    physics::{Body, Rect, tiles_in},
    player::{PLAYER_H, PLAYER_W, Player},
    rig::{self, MAX_WAGONS, Rig, WagonLook},
    world::DOOR_REACH,
};

/// How far apart the points of a wagon's line are that a rider stops at, in pixels.
const SAMPLE_EVERY: i32 = 4 * TILE;
/// How finely standing places are told apart across, in pixels.
const GRAIN: i32 = 4;
/// The longest a move may last, in frames: longer than any fall.
const LONGEST: u32 = 480;
/// How long a run-up to a ledge's edge may be, in frames.
const RUN_UP: u8 = 40;
/// Frames of a walk that stays on the ground.
const STROLL: u32 = 12;

/// What the wassie can do on the way.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Config {
    /// It has the plasma shield (charged): plasma crates and laser grids are as good as
    /// gone.
    pub shield: bool,
    /// Every block a shot breaks is gone (what rested on one has come down); else all
    /// stand.
    pub blocks_broken: bool,
    /// Power gates, the vault door and iron gates stand open; else all shut.
    pub gates_open: bool,
    /// The wagons can be ridden, their levers worked; else each waits at home for good.
    pub wagons: bool,
    /// Every cracked tile is broken, whatever [`Config::blocks_broken`] says; else all
    /// stand.
    pub cracked_broken: bool,
    /// Every block of chrome is shattered, likewise; else all stand.
    pub chrome_broken: bool,
    /// The Cannonball: the blockade bots are as good as gone. It breaks no block by
    /// itself here: see [`Config::cracked_broken`].
    pub pound: bool,
}

impl Config {
    /// Nothing at all: no shield, no Cannonball, every block and door in the way, wagons
    /// at home.
    pub const BARE: Config = Config {
        shield: false,
        blocks_broken: false,
        gates_open: false,
        wagons: false,
        cracked_broken: false,
        chrome_broken: false,
        pound: false,
    };
    /// Everything done.
    pub const ALL: Config = Config {
        shield: true,
        blocks_broken: true,
        gates_open: true,
        wagons: true,
        cracked_broken: true,
        chrome_broken: true,
        pound: true,
    };

    /// Whether a block of `look` is out of the way.
    pub fn gone(&self, look: BlockLook) -> bool {
        match look {
            BlockLook::Plasma => self.shield,
            BlockLook::Cracked => self.cracked_broken,
            BlockLook::Chrome => self.chrome_broken,
            _ => self.blocks_broken,
        }
    }
}

/// A place the wassie can stand: its hitbox's left edge and its feet, in pixels.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Spot {
    pub x: i32,
    pub feet: i32,
    /// The wagon (in map order) it stands on, if nothing else holds it up there.
    pub wagon: Option<usize>,
}

impl Spot {
    /// The tile the feet stand in: the one under the middle of the hitbox.
    pub fn cell(&self) -> (i32, i32) {
        ((self.x + PLAYER_W / 2).div_euclid(TILE), (self.feet - 1).div_euclid(TILE))
    }
}

/// What [`explore`] found.
#[derive(Debug)]
pub struct Reach {
    /// The tiles the wassie can stand in: (column, row of the tile its feet are in), as
    /// route waypoints are given.
    pub stand: HashSet<(i32, i32)>,
    /// Every distinct place it stood.
    pub spots: Vec<Spot>,
    /// The wagons it got aboard, in map order.
    pub rode: Vec<bool>,
    /// Which tiles its body passed through, row by row.
    touched: Vec<bool>,
    width: i32,
    height: i32,
}

impl Reach {
    /// Whether the wassie can stand with its feet in tile `(col, row)`.
    pub fn stands(&self, col: i32, row: i32) -> bool {
        self.stand.contains(&(col, row))
    }

    /// Whether its body can pass through tile `(col, row)`, standing or in the air: as
    /// it must to take a pickup or light a beacon there.
    pub fn touches(&self, col: i32, row: i32) -> bool {
        (0..self.width).contains(&col) && (0..self.height).contains(&row) && self.touched[(row * self.width + col) as usize]
    }

    /// The markers of the characters in `chars` whose tile the wassie never touches, in
    /// map order.
    pub fn missed(&self, level: &Level, chars: &[u8]) -> Vec<(char, i32, i32)> {
        level
            .markers()
            .filter(|&(c, x, y)| chars.contains(&c) && !self.touches(x, y))
            .map(|(c, x, y)| (c as char, x, y))
            .collect()
    }
}

/// The level's start, as a standing tile.
pub fn start(level: &Level) -> (i32, i32) {
    level.find(b'P').expect("a start")
}

/// Where the wassie can stand, from standing in tile `start`: see [`explore`].
pub fn reach(level: &Level, config: &Config, start: (i32, i32)) -> HashSet<(i32, i32)> {
    explore(level, config, start).stand
}

/// Explores `level` from the wassie standing in tile `start` (column, row of the tile
/// its feet are in), able to do what `config` says.
pub fn explore(level: &Level, config: &Config, start: (i32, i32)) -> Reach {
    let mut field = Field::new(level, config);
    // Where a hidden jetpack lies.
    let jetpack = level.find(b'J');
    let moves = moves();
    let mut found = Found::new(&field);
    // Standing places seen, to the grain, and wagon points ridden from.
    let mut seen = Keys::default();
    let mut ridden: HashSet<usize> = HashSet::new();
    // Every standing place found, to move on from again should the jetpack turn up.
    let mut nodes: Vec<Node> = Vec::new();

    let first = Body::standing_on_tile(start.0, start.1, PLAYER_W, PLAYER_H);
    let mut opening = Found::new(&field);
    let ground = field.ground(None);
    // A frame standing still finds what holds the start up.
    let mut player = field.player(first.x(), first.bottom());
    player.update(&Input::default(), &ground, &mut Events::default());
    assert!(player.grounded, "nothing to stand on in tile {start:?}");
    opening.record(&field, &ground, &player.body, &seen);
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get());

    let mut results = vec![opening];
    loop {
        let mut frontier = Vec::new();
        let mut boarded = Vec::new();
        for result in results {
            boarded.extend(found.take_in(result, &mut seen, &mut frontier));
        }
        // Aboard a wagon somewhere new: ride it everywhere from there.
        boarded.sort_unstable();
        boarded.dedup();
        for point in boarded {
            found.rode[field.points[point].wagon] = true;
            if config.wagons && ridden.insert(point) {
                let mut rides = Found::new(&field);
                field.ride(point, &mut rides);
                // Whatever the ride boards, it is the same wagon, ridden from here.
                found.take_in(rides, &mut seen, &mut frontier);
            }
        }
        nodes.extend_from_slice(&frontier);
        if frontier.is_empty() {
            if field.jetpack || !jetpack.is_some_and(|(x, y)| found.touched[(y * field.width + x) as usize]) {
                break;
            }
            // The jetpack is the wassie's now: on from everywhere with it.
            field.jetpack = true;
            frontier = nodes.clone();
        }
        // Every move from every new place, shared out among the cores.
        let next = AtomicUsize::new(0);
        let workers = threads.min(frontier.len().div_ceil(2));
        let run = || {
            let mut found = Found::new(&field);
            while let Some(node) = frontier.get(next.fetch_add(1, Ordering::Relaxed)) {
                field.expand(node, &moves, &mut found, &seen);
            }
            found
        };
        results = std::thread::scope(|scope| {
            let handles: Vec<_> = (0..workers).map(|_| scope.spawn(run)).collect();
            handles.into_iter().map(|h| h.join().expect("an explorer thread")).collect()
        });
    }
    let mut spots: Vec<Spot> = nodes.iter().map(|n| field.spot(n)).collect();
    // The same whatever order the cores finished in.
    spots.sort_unstable_by_key(|s| (s.feet, s.x, s.wagon));
    spots.dedup();
    let stand = (0..field.height)
        .flat_map(|row| (0..field.width).map(move |col| (col, row)))
        .filter(|&(col, row)| found.stood[(row * field.width + col) as usize])
        .collect();
    Reach { stand, spots, rode: found.rode, touched: found.touched, width: field.width, height: field.height }
}

/// Writes the map to `path` with what was found marked on it: `@` a tile stood in, `:`
/// air passed through, `%` a block still standing, `-` a wagon's deck at a stop, and the
/// map's own characters elsewhere (markers always). Under the map, the markers the
/// wassie never touches.
pub fn dump(level: &Level, found: &Reach, path: impl AsRef<Path>) {
    let mut out = String::new();
    writeln!(out, "{}: @ stood in, : passed through; columns below, rows down the side", level.name).unwrap();
    for digit in [100, 10, 1] {
        let ruler: String = (0..level.width()).map(|c| char::from(b'0' + (c / digit % 10) as u8)).collect();
        writeln!(out, "     {ruler}").unwrap();
    }
    for row in 0..level.height() {
        let line: String = (0..level.width())
            .map(|col| {
                let c = level.char_at(col, row);
                let marker = level.tile(col, row) == Tile::Empty && !b".,*&|%".contains(&c) && diamond_hands_logic::level::decor_size(c).is_none();
                if marker {
                    c as char
                } else if found.stands(col, row) {
                    '@'
                } else if c == b'.' && found.touches(col, row) {
                    ':'
                } else {
                    c as char
                }
            })
            .collect();
        writeln!(out, "{row:4} {line}").unwrap();
    }
    writeln!(out, "never touched:").unwrap();
    for (c, x, y) in level.markers().filter(|&(_, x, y)| !found.touches(x, y)) {
        writeln!(out, "  {} at ({x},{y})", c as char).unwrap();
    }
    let path = path.as_ref();
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir).expect("a directory for the map");
    }
    std::fs::write(path, out).expect("the map written");
}

/// A way to shoot a lever or signer: stand in tile `(col, row)` facing `face`, aiming
/// `up` (-1 down, 0 level, 1 up), `diagonal` or not: the fields of the route bot's
/// `Act::Shoot`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Aimed {
    pub col: i32,
    pub row: i32,
    pub face: i8,
    pub up: i8,
    pub diagonal: bool,
}

/// Ways to shoot the lever or signer whose marker is at tile `(col, row)` from places in
/// `found` that don't need a wagon, nearest first, at most `most`. Each is played in the
/// game itself: planted, a tap of B at a time, villains gone, wagons at home, and the
/// blocks gone that `config` has out of the way.
pub fn shooting_spots(level: &'static Level, config: &Config, found: &Reach, (col, row): (i32, i32), most: usize) -> Vec<Aimed> {
    let mut base = World::with_level(level, 0, Difficulty::Normal);
    base.god = true;
    for a in base.actors.iter_mut() {
        let gone = match a.kind {
            ActorKind::Block(look) => config.gone(look),
            kind => kind.is_enemy(),
        };
        if gone {
            a.alive = false;
            a.killed = true;
        }
    }
    for b in 0..base.blocks.len() {
        let slot = base.blocks.slots()[b] as usize;
        base.blocks.set_broken(b, base.actors[slot].killed);
    }
    let target = base.switch_at(col, row).unwrap_or_else(|| panic!("no lever or signer at ({col},{row})"));
    let (was, at) = (target.state, target.rect());
    let mut places: Vec<&Spot> = found
        .spots
        .iter()
        .filter(|s| s.wagon.is_none())
        .filter(|s| (s.x + PLAYER_W / 2 - at.centre_x()).abs() <= 150 && (s.feet - PLAYER_H / 2 - at.centre_y()).abs() <= 150)
        .collect();
    places.sort_by_key(|s| (s.x + PLAYER_W / 2 - at.centre_x()).abs() + (s.feet - PLAYER_H / 2 - at.centre_y()).abs());
    let mut ways: Vec<Aimed> = Vec::new();
    for spot in places {
        let (c, r) = spot.cell();
        if ways.iter().any(|w| (w.col, w.row) == (c, r)) {
            continue;
        }
        let toward: i8 = if at.centre_x() < spot.x + PLAYER_W / 2 { -1 } else { 1 };
        let aims = [(toward, 0, false), (toward, 1, true), (toward, 1, false), (toward, -1, true), (toward, -1, false), (-toward, 1, false)];
        // From the middle of the tile, as the bot would stand when it gets there.
        let stood = Body::standing_on_tile(c, r, PLAYER_W, PLAYER_H);
        for (face, up, diagonal) in aims {
            if ways.len() >= most {
                return ways;
            }
            let mut world = base.clone();
            world.player = Player::new(stood);
            let r_now = world.player.body.rect();
            world.camera_x = (r_now.centre_x() - 116).clamp(0, (level.px_width() - 240).max(0));
            world.camera_y = (r_now.centre_y() - 78).clamp(0, (level.px_height() - 160).max(0));
            let mut previous = 0;
            let mut hit = false;
            for frame in 0..100 {
                let side = if face < 0 { keys::LEFT } else { keys::RIGHT };
                let vertical = match up {
                    1 => keys::UP,
                    -1 => keys::DOWN,
                    _ => 0,
                };
                let mut held = keys::L;
                if frame < 20 || vertical == 0 {
                    held |= side;
                } else {
                    held |= vertical | if diagonal { side } else { 0 };
                }
                if frame >= 22 && previous & keys::B == 0 {
                    held |= keys::B;
                }
                world.step(&Input::from_keys(held, previous));
                previous = held;
                // Still standing where it was meant to.
                let now = world.player.body.rect();
                if !world.player.grounded && frame < 22 {
                    break;
                }
                if (now.centre_x().div_euclid(TILE) - c).abs() > 1 {
                    break;
                }
                if world.switch_at(col, row).is_some_and(|a| a.state != was) {
                    hit = true;
                    break;
                }
            }
            if hit {
                ways.push(Aimed { col: c, row: r, face, up, diagonal });
                break;
            }
        }
    }
    ways
}

/// A point of a wagon's line.
#[derive(Clone, Copy, Debug)]
struct Point {
    wagon: usize,
    deck: Rect,
}

/// A wagon: its points, `first..first + count` of [`Field::points`], from home to the
/// far end.
#[derive(Clone, Copy, Debug)]
struct Line {
    home: (i32, i32),
    span: (i32, i32),
    first: usize,
    count: usize,
}

/// The map as a config leaves it.
struct Field {
    width: i32,
    height: i32,
    tiles: Vec<Tile>,
    /// What turns the wassie back sideways: its box, how far clear of it the wassie is
    /// put, and whether it is put the other side where one is rock.
    doors: Vec<(Rect, i32, bool)>,
    lines: Vec<Line>,
    points: Vec<Point>,
    /// The doorways that lead somewhere: where one stands, and the wassie's box as it
    /// comes out of its partner.
    ways: Vec<(Rect, Rect)>,
    jetpack: bool,
    /// Whether the map has any water at all.
    wet: bool,
}

/// What the wassie moves through: the field, with `decks` of wagon points (each with
/// its number) to stand on.
struct Ground<'a> {
    field: &'a Field,
    decks: Vec<(Rect, usize)>,
    /// The columns of tiles some deck is in: most frames are nowhere near one.
    under: Vec<bool>,
}

impl Terrain for Ground<'_> {
    fn tile(&self, tx: i32, ty: i32) -> Tile {
        self.field.tile(tx, ty)
    }

    fn platform(&self, x0: i32, x1: i32, from_bottom: i32, to_bottom: i32) -> Option<i32> {
        let near = |x: i32| self.under.get(x.div_euclid(TILE) as usize).is_some_and(|&u| u);
        if !near(x0) && !near(x1 - 1) {
            return None;
        }
        self.decks
            .iter()
            .filter_map(|&(deck, _)| rig::catches(deck, deck.y, x0, x1, from_bottom, to_bottom))
            .min()
    }
}

/// A standing place to move from: on the ground, or on a wagon at one of its points.
#[derive(Clone, Copy, Debug)]
struct Node {
    x: i32,
    feet: i32,
    point: Option<usize>,
}

impl Node {
    /// The place, to the grain, as one number.
    fn key(&self) -> u64 {
        let across = self.x.div_euclid(GRAIN) as u16 as u64;
        let down = self.feet as u16 as u64;
        let point = self.point.map_or(0, |p| p as u64 + 1);
        across | down << 16 | point << 32
    }
}

/// A set of places' keys, hashed cheaply: it is asked on most frames played.
type Keys = HashSet<u64, BuildHasherDefault<Mix>>;

#[derive(Default)]
struct Mix(u64);

impl Hasher for Mix {
    fn finish(&self) -> u64 {
        self.0
    }

    fn write(&mut self, bytes: &[u8]) {
        bytes.iter().for_each(|&b| self.write_u64(b as u64));
    }

    fn write_u64(&mut self, n: u64) {
        let m = (self.0 ^ n).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        self.0 = m ^ m >> 29;
    }
}

/// What one explorer has come across.
struct Found {
    /// Tiles stood in, row by row.
    stood: Vec<bool>,
    touched: Vec<bool>,
    rode: Vec<bool>,
    nodes: Vec<Node>,
    keys: Keys,
    /// The wagon points it got aboard at.
    boarded: Vec<usize>,
}

impl Found {
    fn new(field: &Field) -> Found {
        let tiles = (field.width * field.height) as usize;
        Found {
            stood: vec![false; tiles],
            touched: vec![false; tiles],
            rode: vec![false; field.lines.len()],
            nodes: Vec::new(),
            keys: Keys::default(),
            boarded: Vec::new(),
        }
    }

    /// Adds what `other` found, putting its new places in `frontier`. Returns the
    /// wagon points it boarded.
    fn take_in(&mut self, other: Found, seen: &mut Keys, frontier: &mut Vec<Node>) -> Vec<usize> {
        self.stood.iter_mut().zip(&other.stood).for_each(|(a, &b)| *a |= b);
        self.touched.iter_mut().zip(&other.touched).for_each(|(a, &b)| *a |= b);
        frontier.extend(other.nodes.into_iter().filter(|n| seen.insert(n.key())));
        other.boarded
    }

    /// Marks the tiles `body` is in.
    fn touch(&mut self, field: &Field, body: &Rect) {
        for (tx, ty) in tiles_in(body) {
            if (0..field.width).contains(&tx) && (0..field.height).contains(&ty) {
                self.touched[(ty * field.width + tx) as usize] = true;
            }
        }
    }

    /// Notes that `body` stands on `ground`.
    fn record(&mut self, field: &Field, ground: &Ground, body: &Body, seen: &Keys) {
        let r = body.rect();
        self.touch(field, &r);
        let mut point = None;
        let under = ground.decks.iter().find(|(d, _)| d.y == r.bottom() && d.x < r.right() && r.x < d.right());
        if let Some(&(_, p)) = under {
            if !self.boarded.contains(&p) {
                self.boarded.push(p);
            }
            if !body.standing(&field.ground_without_decks()) {
                point = Some(p);
            }
        }
        self.node(field, Node { x: r.x, feet: r.bottom(), point }, seen);
        // Up in front of a doorway: out of its partner.
        for &(door, out) in &field.ways {
            if (r.centre_x() - door.centre_x()).abs() <= DOOR_REACH && (r.bottom() - door.bottom()).abs() <= TILE {
                self.touch(field, &out);
                self.node(field, Node { x: out.x, feet: out.bottom(), point: None }, seen);
            }
        }
    }

    fn node(&mut self, field: &Field, node: Node, seen: &Keys) {
        let (col, row) = field.spot(&node).cell();
        if (0..field.width).contains(&col) && (0..field.height).contains(&row) {
            self.stood[(row * field.width + col) as usize] = true;
        }
        let key = node.key();
        if !seen.contains(&key) && self.keys.insert(key) {
            self.nodes.push(node);
        }
    }
}

/// A way to move from standing: first, with `dir`, a run-up of `run` frames (or, for
/// [`TO_THE_EDGE`], until the ground runs out); then A held from frame `delay` for
/// `press` frames and again from frame `again` on, with the pad `first` until frame
/// `turn` and `then` after, until it lands.
#[derive(Clone, Copy, Debug)]
struct Move {
    dir: i8,
    run: u8,
    delay: u8,
    press: u8,
    again: u8,
    first: i8,
    turn: u8,
    then: i8,
}

const TO_THE_EDGE: u8 = 255;
const NEVER: u8 = 255;

fn moves() -> Vec<Move> {
    const STILL: Move = Move { dir: 0, run: 0, delay: 0, press: 0, again: NEVER, first: 0, turn: 0, then: 0 };
    // The pad through a jump: held one way, or changed on the way.
    let mut pads: Vec<(i8, u8, i8)> = vec![(0, 0, 0)];
    for way in [-1, 1] {
        pads.push((way, 0, way));
        pads.extend([8, 16, 28, 44].map(|t| (0, t, way)));
        pads.extend([12, 22, 34, 50].map(|t| (way, t, -way)));
        pads.extend([10, 20, 34].map(|t| (way, t, 0)));
    }
    let mut moves = Vec::new();
    for &(first, turn, then) in &pads {
        // Jumps from standing, short to held all the way (which flies the jetpack).
        for press in [1, 4, 8, 12, 16, 22, NEVER] {
            moves.push(Move { press, first, turn, then, ..STILL });
        }
        // Let go and lit again later.
        for press in [16, 22] {
            for again in [26, 34, 44, 56] {
                moves.push(Move { press, again, first, turn, then, ..STILL });
            }
        }
    }
    for dir in [-1i8, 1] {
        // A stroll.
        moves.push(Move { first: dir, turn: 0, then: dir, ..STILL });
        // Off a ledge: carrying on, letting go or turning back.
        let after: [(i8, u8, i8); 8] = [(1, 0, 1), (0, 0, 0), (-1, 0, -1), (1, 8, 0), (1, 20, 0), (1, 8, -1), (1, 20, -1), (0, 16, 1)];
        // (delay, press, again): a drop, the jetpack on the way down, and jumps from
        // the very edge.
        let buttons = [
            (0, 0, NEVER),
            (0, 0, 6),
            (0, 0, 12),
            (0, 0, 24),
            (0, 0, 40),
            (0, 1, NEVER),
            (0, 8, NEVER),
            (0, NEVER, NEVER),
            (4, NEVER, NEVER),
            (0, 16, 30),
            (0, 22, 44),
        ];
        for (first, turn, then) in after {
            for (delay, press, again) in buttons {
                moves.push(Move { dir, run: TO_THE_EDGE, delay, press, again, first: first * dir, turn, then: then * dir });
            }
        }
        // Jumps after a run-up.
        for run in [6, 12, 20] {
            for press in [4, 12, NEVER] {
                for (first, turn, then) in [(dir, 0, dir), (0, 0, 0), (dir, 20, -dir)] {
                    moves.push(Move { dir, run, press, first, turn, then, ..STILL });
                }
            }
        }
    }
    moves
}

impl Field {
    fn new(level: &Level, config: &Config) -> Field {
        let (width, height) = (level.width(), level.height());
        let mut tiles: Vec<Tile> = (0..height).flat_map(|ty| (0..width).map(move |tx| level.tile(tx, ty))).collect();
        let mut blocks = Blocks::EMPTY;
        let mut gone = Vec::new();
        let mut doors = Vec::new();
        let mut lines = Vec::new();
        let mut points = Vec::new();
        // The doorways, with their links, and the blockade bots standing guard.
        let mut doorways: Vec<(u8, Rect)> = Vec::new();
        let mut blockades: Vec<Rect> = Vec::new();
        for (c, tx, ty) in level.markers() {
            let Some(kind) = ActorKind::from_marker(c) else {
                continue;
            };
            match kind {
                ActorKind::Block(look) if blocks.len() < MAX_BLOCKS => {
                    blocks.add(tx, ty, 0);
                    gone.push(config.gone(look));
                }
                ActorKind::Door => {
                    let a = Actor::spawn_in(level, kind, tx, ty);
                    doorways.push((a.channel, a.rect()));
                }
                ActorKind::Blockade if !config.pound => {
                    let rect = Actor::spawn_in(level, kind, tx, ty).rect();
                    blockades.push(rect);
                    doors.push((rect, 0, true));
                }
                ActorKind::Gate | ActorKind::Vault | ActorKind::IronGate if !config.gates_open => {
                    let rect = Actor::spawn_in(level, kind, tx, ty).rect();
                    doors.push((rect, 0, kind != ActorKind::Gate));
                }
                ActorKind::Grid if !config.shield => doors.push((Actor::spawn_in(level, kind, tx, ty).rect(), 1, false)),
                ActorKind::Wagon if lines.len() < MAX_WAGONS => {
                    let unwired = Rig { col: tx, row: ty, channel: 1, dx: 0, dy: 0, look: WagonLook::Cart };
                    let wired = level.rig_at(tx, ty).copied().unwrap_or(unwired);
                    let home = wired.home();
                    let span = (wired.dx * TILE, wired.dy * TILE);
                    let length = (((span.0 * span.0 + span.1 * span.1) as f64).sqrt()) as i32;
                    // Home, the far end, and points about four tiles apart between.
                    let gaps = if config.wagons { length.div_euclid(SAMPLE_EVERY) + i32::from(length % SAMPLE_EVERY != 0) } else { 0 };
                    let first = points.len();
                    for k in 0..=gaps {
                        let along = |s: i32| if gaps == 0 { 0 } else { s * k / gaps };
                        let deck = rig::deck(home.0 + along(span.0), home.1 + along(span.1));
                        points.push(Point { wagon: lines.len(), deck });
                    }
                    lines.push(Line { home, span, first, count: points.len() - first });
                }
                _ => {}
            }
        }
        for (b, &gone) in gone.iter().enumerate() {
            blocks.set_broken(b, gone);
        }
        blocks.settle(level);
        for b in (0..blocks.len()).filter(|&b| !blocks.is_broken(b)) {
            for (tx, ty) in tiles_in(&blocks.rect(b)) {
                if (0..width).contains(&tx) && (0..height).contains(&ty) {
                    tiles[(ty * width + tx) as usize] = Tile::Solid;
                }
            }
        }
        // A map that hides the jetpack starts the wassie without it.
        let jetpack = level.find(b'J').is_none();
        let wet = tiles.contains(&Tile::Water);
        let mut field = Field { width, height, tiles, doors, lines, points, ways: Vec::new(), jetpack, wet };
        field.ways = doorways
            .iter()
            .enumerate()
            .filter_map(|(i, &(link, door))| {
                let other = |&(j, &(l, _)): &(usize, &(u8, Rect))| j != i && link != 0 && l == link;
                let (_, &(_, partner)) = doorways.iter().enumerate().find(other)?;
                let out = Rect::new(partner.centre_x() - PLAYER_W / 2, partner.bottom() - PLAYER_H, PLAYER_W, PLAYER_H);
                let jammed = blockades.iter().any(|b| b.overlaps(&door));
                (!jammed && !field.rock(&out)).then_some((door, out))
            })
            .collect();
        field
    }

    /// As [`Level::tile`], with the blocks that stand.
    fn tile(&self, tx: i32, ty: i32) -> Tile {
        if tx < 0 || tx >= self.width {
            Tile::Solid
        } else if ty < 0 || ty >= self.height {
            Tile::Empty
        } else {
            self.tiles[(ty * self.width + tx) as usize]
        }
    }

    /// The ground to move over from `point`: both stops of every wagon, except the one
    /// the wassie is on, which is at `point` alone.
    fn ground(&self, point: Option<usize>) -> Ground<'_> {
        let riding = point.map(|p| self.points[p].wagon);
        let mut decks: Vec<usize> = self
            .lines
            .iter()
            .enumerate()
            .filter(|&(w, _)| riding != Some(w))
            .flat_map(|(_, line)| {
                let far = (line.count > 1).then_some(line.first + line.count - 1);
                [Some(line.first), far].into_iter().flatten()
            })
            .collect();
        decks.extend(point);
        let decks: Vec<(Rect, usize)> = decks.into_iter().map(|p| (self.points[p].deck, p)).collect();
        let mut under = vec![false; if decks.is_empty() { 0 } else { self.width as usize }];
        for (deck, _) in &decks {
            for tx in deck.x.div_euclid(TILE)..=(deck.right() - 1).div_euclid(TILE) {
                if (0..self.width).contains(&tx) {
                    under[tx as usize] = true;
                }
            }
        }
        Ground { field: self, decks, under }
    }

    fn ground_without_decks(&self) -> Ground<'_> {
        Ground { field: self, decks: Vec::new(), under: Vec::new() }
    }

    fn player(&self, x: i32, feet: i32) -> Player {
        let body = Body { x_fx: x * FX, y_fx: (feet - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
        let mut player = Player::new(body);
        player.jetpack = self.jetpack;
        player
    }

    fn spot(&self, node: &Node) -> Spot {
        Spot { x: node.x, feet: node.feet, wagon: node.point.map(|p| self.points[p].wagon) }
    }

    /// Whether any of `r` is rock.
    fn rock(&self, r: &Rect) -> bool {
        tiles_in(r).any(|(tx, ty)| self.tile(tx, ty) == Tile::Solid)
    }

    /// Whether a wassie at `r` is in the water: its lower half.
    fn drowned(&self, r: &Rect) -> bool {
        let lower = Rect::new(r.x, r.y + r.h / 2, r.w, r.h - r.h / 2);
        tiles_in(&lower).any(|(tx, ty)| self.tile(tx, ty) == Tile::Water)
    }

    /// Turns `body` back from a shut door or grid, as the game does.
    fn hold_doors(&self, body: &mut Body) {
        let r = body.rect();
        let Some(&(door, margin, either)) = self.doors.iter().find(|d| r.overlaps(&d.0)) else {
            return;
        };
        let mut left = r.centre_x() < door.centre_x();
        let beside = |left: bool| if left { door.x - r.w - margin } else { door.right() + margin };
        if either && self.rock(&Rect::new(beside(left), r.y, r.w, r.h)) {
            left = !left;
        }
        body.x_fx = beside(left) * FX;
        body.vx_fx = if left { body.vx_fx.min(0) } else { body.vx_fx.max(0) };
    }

    /// Tries every move from `node`.
    fn expand(&self, node: &Node, moves: &[Move], found: &mut Found, seen: &Keys) {
        let ground = self.ground(node.point);
        for m in moves {
            self.play(node, m, &ground, found, seen);
        }
    }

    /// One move from `node`, noting everywhere it goes.
    fn play(&self, node: &Node, m: &Move, ground: &Ground, found: &mut Found, seen: &Keys) {
        let mut player = self.player(node.x, node.feet);
        let mut previous = 0;
        let mut last = (i32::MIN, i32::MIN);
        // Holds `held` for a frame; false once it has died.
        let mut step = |player: &mut Player, held: u16, found: &mut Found| {
            player.update(&Input::from_keys(held, previous), ground, &mut Events::default());
            previous = held;
            self.hold_doors(&mut player.body);
            let r = player.body.rect();
            if r.y > self.height * TILE || (self.wet && self.drowned(&r)) {
                return false;
            }
            if (r.x, r.y) != last {
                last = (r.x, r.y);
                if player.grounded {
                    found.record(self, ground, &player.body, seen);
                } else {
                    found.touch(self, &r);
                }
            }
            true
        };
        let pad = |d: i8| match d {
            1 => keys::RIGHT,
            -1 => keys::LEFT,
            _ => 0,
        };
        if m.dir != 0 && m.run > 0 {
            let limit = if m.run == TO_THE_EDGE { RUN_UP } else { m.run };
            for _ in 0..limit {
                if !step(&mut player, pad(m.dir), found) {
                    return;
                }
                if !player.grounded {
                    break;
                }
            }
            // No edge within reach, or one met before the run-up was over.
            if (m.run == TO_THE_EDGE) == player.grounded {
                return;
            }
        }
        let mut airborne = !player.grounded;
        for frame in 0..LONGEST {
            let t = frame.min(254) as u8;
            let pressed = (m.press > 0 && t >= m.delay && (t - m.delay) < m.press) || (m.again != NEVER && t >= m.again);
            let held = pad(if t < m.turn { m.first } else { m.then }) | if pressed { keys::A } else { 0 };
            if !step(&mut player, held, found) {
                return;
            }
            if !player.grounded {
                airborne = true;
            } else if airborne || frame >= STROLL.max(m.delay as u32 + 2) {
                return;
            }
        }
    }

    /// From aboard wagon point `from`: along the line both ways, wherever a rider fits.
    fn ride(&self, from: usize, found: &mut Found) {
        let wagon = self.points[from].wagon;
        let line = self.lines[wagon];
        let k0 = (from - line.first) as i32;
        let gaps = line.count as i32 - 1;
        let none = Keys::default();
        // The deck's left edge at `at` sixteenths of the way from one point to the next.
        let deck_at = |at: i32| {
            let whole = (gaps * 16).max(1);
            rig::deck(line.home.0 + line.span.0 * at / whole, line.home.1 + line.span.1 * at / whole)
        };
        // Where along the deck the rider stands, from a toe on one end to the other.
        for offset in (1 - PLAYER_W..rig::DECK_W).step_by(GRAIN as usize) {
            let rider = |deck: Rect| Rect::new(deck.x + offset, deck.y - PLAYER_H, PLAYER_W, PLAYER_H);
            let blocked = |r: &Rect| self.rock(r) || self.drowned(r) || self.doors.iter().any(|d| r.overlaps(&d.0));
            if blocked(&rider(self.points[from].deck)) {
                continue;
            }
            for (way, end) in [(-1, 0), (1, gaps * 16)] {
                let mut at = k0 * 16;
                let mut before = rider(self.points[from].deck);
                loop {
                    if at % 16 == 0 {
                        let point = line.first + (at / 16) as usize;
                        let deck = self.points[point].deck;
                        let r = rider(deck);
                        found.touch(self, &r);
                        let held = Body { x_fx: r.x * FX, y_fx: r.y * FX, w: r.w, h: r.h, ..Body::default() };
                        let point = (!held.standing(&self.ground_without_decks())).then_some(point);
                        found.node(self, Node { x: r.x, feet: r.bottom(), point }, &none);
                    }
                    if at == end {
                        break;
                    }
                    // A pixel or two at a time, to the next point.
                    let stride = (16 / (SAMPLE_EVERY / 2)).max(1);
                    at = if way < 0 { (at - stride).max(end) } else { (at + stride).min(end) };
                    let r = rider(deck_at(at));
                    // A floor met on the way down is where the rider gets off.
                    if r.bottom() > before.bottom() {
                        let floor = (before.bottom() + TILE - 1).div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE);
                        let columns = r.x.div_euclid(TILE)..=(r.right() - 1).div_euclid(TILE);
                        let met = floor.into_iter().find(|&ty| {
                            columns.clone().any(|tx| matches!(self.tile(tx, ty), Tile::Solid | Tile::OneWay))
                        });
                        if let Some(ty) = met {
                            let off = Rect::new(r.x, ty * TILE - r.h, r.w, r.h);
                            if !blocked(&off) {
                                found.node(self, Node { x: off.x, feet: off.bottom(), point: None }, &none);
                            }
                            break;
                        }
                    }
                    if blocked(&r) {
                        break;
                    }
                    found.touch(self, &r);
                    before = r;
                }
            }
        }
    }
}
