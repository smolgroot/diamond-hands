//! Sol City's design, checked by playing its physics (see `support/reach.rs`): the
//! lock-and-key graph, each block puzzle in the real `World`, and the ways a wassie might
//! get stuck.
#![cfg(feature = "studio")]

mod support;

use std::sync::OnceLock;

use diamond_hands_logic::{
    Difficulty, Events, FX, Input, Level, TILE, World, bot,
    enemy::{ActorKind, state},
    keys, level::Door, levels,
    world::CHARGE_FRAMES,
    physics::Body,
    player::{PLAYER_H, PLAYER_W, Player},
};
use support::reach::{self, Config, Reach};

/// Sol City.
fn city() -> &'static Level {
    levels::get(2)
}

/// The cells the markers `c` stand in, in map order.
fn marks(level: &Level, c: u8) -> Vec<(i32, i32)> {
    let mut found = Vec::new();
    for (row, line) in level.rows.iter().enumerate() {
        for (col, &b) in line.as_bytes().iter().enumerate() {
            if b == c {
                found.push((col as i32, row as i32));
            }
        }
    }
    found
}

/// The one marker `c`.
fn one(level: &Level, c: u8) -> (i32, i32) {
    let found = marks(level, c);
    assert_eq!(found.len(), 1, "one {} on the map", c as char);
    found[0]
}

/// A copy of the level with the map's characters at `cells` changed to `to`, for asking what
/// the explorer would find with a puzzle solved or a door taken out.
fn edited(level: &'static Level, changes: &[((i32, i32), u8)], drop_doors: &[(i32, i32)]) -> &'static Level {
    let mut rows: Vec<Vec<u8>> = level.rows.iter().map(|r| r.as_bytes().to_vec()).collect();
    for &((col, row), c) in changes {
        rows[row as usize][col as usize] = c;
    }
    let rows: Vec<&'static str> = rows.into_iter().map(|r| &*String::from_utf8(r).unwrap().leak()).collect();
    let doors: Vec<Door> = level.doors.iter().filter(|d| !drop_doors.contains(&(d.x.div_euclid(8), d.row))).copied().collect();
    Box::leak(Box::new(Level { rows: rows.leak(), markers: None, doors: doors.leak(), ..*level }))
}

/// The crates that stand where the puzzles leave them, as the marker cells of their homes
/// (bottom-left tiles): they drop to a step when what holds them is shot. Everything else
/// that shots break is gone in [`solved`].
const STEPS: [(i32, i32); 6] = [(61, 17), (106, 69), (136, 65), (106, 91), (106, 93), (106, 95)];

/// The level with every puzzle solved: each block a shot breaks is gone but the crates of
/// [`STEPS`], which stand to be climbed (they settle onto what is under them once their
/// props are gone). Cracked tiles and chrome are left to the explorer's config.
fn solved() -> &'static Level {
    static LEVEL: OnceLock<&'static Level> = OnceLock::new();
    LEVEL.get_or_init(|| {
        let level = city();
        let gone: Vec<((i32, i32), u8)> = level
            .markers()
            .filter(|&(c, col, row)| matches!(c, b'n' | b'u' | b'y') && !STEPS.contains(&(col, row)))
            .map(|(_, col, row)| ((col, row), b'.'))
            .collect();
        edited(level, &gone, &[])
    })
}

fn explore_on(level: &'static Level, config: Config, from: (i32, i32)) -> Reach {
    reach::explore(level, &config, from)
}

/// The explorer on the solved level from the start, with the gates and gear `config` says.
fn explore(config: Config) -> Reach {
    let level = solved();
    explore_on(level, config, reach::start(level))
}


fn everything() -> Config {
    Config { blocks_broken: false, ..Config::ALL }
}

fn nothing() -> Config {
    Config { blocks_broken: false, ..Config::BARE }
}

#[test]
fn every_pickup_beacon_person_and_gear_can_be_got_to_with_everything() {
    let level = solved();
    let found = explore(everything());
    let mut missed = found.missed(level, b"o+C<>");
    // the tower crates (blocks) are no pickups
    missed.retain(|m| m.0 != 'u');
    assert_eq!(missed, Vec::new(), "out of reach with everything");
    for c in [b'c', b'e', b'f', b'E', b'w'] {
        for (col, row) in marks(level, c) {
            assert!(found.touches(col, row), "nobody gets to {} at ({col}, {row})", c as char);
        }
    }
}

#[test]
fn each_gear_is_reachable_without_any_gear_and_neither_needs_the_other() {
    let level = solved();
    let found = explore(nothing());
    for (c, name) in [(b'<', "the Cannonball"), (b'>', "the Bass Cannon")] {
        let (col, row) = one(level, c);
        assert!(found.touches(col, row), "{name} at ({col}, {row}) needs a gear");
    }
}

#[test]
fn the_gear_needs_its_puzzles() {
    // With every block standing: no climbing the hotel, no climbing to the DJ.
    let level = city();
    let found = reach::explore(level, &nothing(), reach::start(level));
    for c in [b'<', b'>'] {
        let (col, row) = one(level, c);
        assert!(!found.touches(col, row), "{} without solving a puzzle", c as char);
    }
}

#[test]
fn the_cannonball_roof_is_only_reached_through_the_hotel() {
    // Take out the hotel's roof door and its partner on the top floor: no Cannonball.
    let level = solved();
    let roof = marks(level, b'@').into_iter().filter(|&(c, r)| level.door_at(c, r).is_some_and(|d| d.link == 2)).collect::<Vec<_>>();
    assert_eq!(roof.len(), 2);
    let cut = edited(level, &roof.iter().map(|&cell| (cell, b'.')).collect::<Vec<_>>(), &roof);
    let found = reach::explore(cut, &nothing(), reach::start(cut));
    let (col, row) = one(level, b'<');
    assert!(!found.touches(col, row), "the Cannonball without the hotel's door");
    // And the street is far below the roof: no jetpack gets to it.
    for dx in -12..=12 {
        assert!(!found.stands(109 + dx, 13), "standing on the roof at column {}", 109 + dx);
    }
}

#[test]
fn the_breaker_needs_a_broken_floor_and_the_portal_needs_all_three() {
    let level = solved();
    let (bc, br) = one(level, b'E');
    let (pc, pr) = one(level, b'w');
    let no_cracked = explore(Config { cracked_broken: false, ..everything() });
    assert!(!no_cracked.touches(bc, br), "the breaker with every cracked tile standing");
    // The portal: each of the three on its own.
    let no_power = explore(Config { gates_open: false, ..everything() });
    assert!(!no_power.touches(pc, pr), "the portal without the power");
    let no_chrome = explore(Config { chrome_broken: false, ..everything() });
    assert!(!no_chrome.touches(pc, pr), "the portal with the chrome vault standing");
    assert!(!no_cracked.touches(pc, pr), "the portal with the cracked floors standing");
    let all = explore(everything());
    assert!(all.touches(pc, pr), "the portal with everything");
}

/// Slow (an exploration for every beacon): run with
/// `cargo test --release -p diamond_hands_logic --features studio --test sol_city -- --ignored`.
#[test]
#[ignore]
fn from_every_beacon_the_hub_is_in_reach_with_the_cracked_tiles_and_chrome_standing() {
    // No gear's work done: every cracked tile and chrome block stands (shots break the rest,
    // and what a wassie leaves behind regrows, which only helps a climb it has made).
    let level = city();
    let hub = (98, 35);
    let config = Config { cracked_broken: false, chrome_broken: false, ..Config::ALL };
    let mut trapped = Vec::new();
    for (col, row) in marks(level, b'C') {
        let found = reach::explore(level, &config, (col, row));
        if !found.stands(hub.0, hub.1) {
            trapped.push((col, row, found.stand.len()));
        }
    }
    assert!(trapped.is_empty(), "no way back to the hub from {trapped:?}");
}

// ---------------------------------------------------------------------------------------
// The real `World`: each puzzle played, the naive way blocked first.
// ---------------------------------------------------------------------------------------

/// A fresh Sol City, the wassie unhurtable so that no villain gets in the way of the physics.
fn world() -> World {
    let mut w = World::new(2, Difficulty::Normal);
    w.god = true;
    w
}

/// The wassie standing in tile `(col, row)` (its feet row), the camera on it.
fn put(w: &mut World, col: i32, row: i32) {
    w.player = Player::new(Body::standing_on_tile(col, row, PLAYER_W, PLAYER_H));
    let r = w.player.body.rect();
    w.camera_x = (r.centre_x() - 116).clamp(0, (w.level.px_width() - 240).max(0));
    w.camera_y = (r.centre_y() - 78).clamp(0, (w.level.px_height() - 160).max(0));
}

/// The wassie takes the gear of `kind`, wherever it lies.
fn take(w: &mut World, kind: ActorKind) {
    let i = w.actors.iter().position(|a| a.kind == kind).expect("the gear");
    w.actors[i].alive = false;
    w.actors[i].killed = true;
}

fn run(w: &mut World, held: u16, frames: u32) {
    for _ in 0..frames {
        w.step(&Input::from_keys(held, held));
    }
}

/// Whether a block stands over tile `(col, row)`.
fn standing(w: &World, col: i32, row: i32) -> bool {
    w.blocks.at_px(col * TILE + 4, row * TILE + 4).is_some()
}

/// Taps the blaster, planted and aimed (`face`, `up`, `diagonal`), until `done` or `frames`
/// frames have passed. Returns whether it was done.
fn fire(w: &mut World, face: i8, up: i8, diagonal: bool, frames: u32, done: &dyn Fn(&World) -> bool) -> bool {
    let mut previous = 0;
    for frame in 0..frames {
        let side = if face < 0 { keys::LEFT } else { keys::RIGHT };
        let aim = match up {
            1 => keys::UP,
            -1 => keys::DOWN,
            _ => 0,
        };
        let mut held = keys::L | aim | if diagonal || aim == 0 { side } else { 0 };
        if frame >= 8 && previous & keys::B == 0 {
            held |= keys::B;
        }
        w.step(&Input::from_keys(held, previous));
        previous = held;
        if done(w) {
            return true;
        }
    }
    false
}

/// Holds B planted, facing `face`, until the beam is charged and a bit more, then lets go and
/// waits for the beam to fly.
fn charge_and_fire(w: &mut World, face: i8) -> Events {
    let side = if face < 0 { keys::LEFT } else { keys::RIGHT };
    let mut events = Events::default();
    let mut previous = 0;
    for _ in 0..(CHARGE_FRAMES as u32 + 30) {
        let held = keys::L | side | keys::B;
        events.insert(w.step(&Input::from_keys(held, previous)));
        previous = held;
    }
    for _ in 0..60 {
        let held = keys::L | side;
        events.insert(w.step(&Input::from_keys(held, previous)));
        previous = held;
    }
    events
}

/// A plain player's way up: runs toward, jumps at, and holds A on the jetpack to reach, standing
/// with its middle in pixel columns `x0..x1` and its feet on the top of tile row `row`.
fn go(w: &mut World, x0: i32, x1: i32, row: i32, frames: u32) -> bool {
    let feet = row * TILE;
    let mut previous = 0;
    for _ in 0..frames {
        let r = w.player.body.rect();
        if w.player.grounded && r.bottom() == feet && r.centre_x() >= x0 && r.centre_x() < x1 {
            return true;
        }
        let target = (x0 + x1) / 2;
        let dx = target - r.centre_x();
        let dir = if dx > 3 { keys::RIGHT } else if dx < -3 { keys::LEFT } else { 0 };
        let mut held = dir;
        if w.player.grounded {
            if previous & keys::A == 0 {
                held |= keys::A;
            }
        } else if r.bottom() > feet + 2 || w.player.body.vy_fx < 0 {
            held |= keys::A;
        }
        w.step(&Input::from_keys(held, previous));
        previous = held;
    }
    false
}

#[test]
fn p1_the_sandcastle_arcade_is_plugged_with_sand_that_shots_clear() {
    let mut w = world();
    put(&mut w, 55, 35);
    run(&mut w, keys::RIGHT, 150);
    assert!(w.player.body.rect().right() <= 58 * TILE, "the plug is a wall");
    assert!(standing(&w, 58, 35) && standing(&w, 58, 33), "two blocks stacked");
    assert!(fire(&mut w, 1, 0, false, 900, &|w| !standing(w, 58, 35) && !standing(w, 58, 33)), "shots clear it");
    run(&mut w, keys::RIGHT, 200);
    assert!(w.player.body.rect().x > 62 * TILE, "and the way is open: {:?}", w.player.body.rect());
}

#[test]
fn p2_the_beach_roofs_prop_drops_its_crate_into_the_step_to_the_diamond_tower() {
    let mut w = world();
    let tower = (64 * TILE, 68 * TILE);
    put(&mut w, 55, 25);
    assert!(!go(&mut w, tower.0, tower.1, 18, 900), "the tower's top is out of reach, even on the jetpack");
    assert!(standing(&w, 62, 19) && standing(&w, 61, 17), "the prop holds the crate high");
    put(&mut w, 55, 25);
    assert!(fire(&mut w, 1, 1, true, 900, &|w| !standing(w, 62, 19)), "shoot the prop from below");
    run(&mut w, 0, 90);
    assert!(w.blocks.at_px(61 * TILE + 4, 25 * TILE + 4).is_some(), "the crate came down on the roof");
    assert!(go(&mut w, tower.0, tower.1, 18, 900), "and it is the step up");
}

#[test]
fn p3_the_hotels_luggage_tower_is_too_tall_until_its_top_trunk_is_shot() {
    let mut w = world();
    let balcony = (109 * TILE, 117 * TILE);
    put(&mut w, 103, 95);
    assert!(!go(&mut w, balcony.0, balcony.1, 88, 900), "the balcony is eight rows up");
    put(&mut w, 100, 95);
    assert!(fire(&mut w, 1, 1, true, 900, &|w| !standing(w, 106, 89)), "the top trunk goes from afar");
    run(&mut w, 0, 60);
    put(&mut w, 103, 95);
    assert!(go(&mut w, balcony.0, balcony.1, 88, 900), "a stack one trunk shorter is a way up");
}

#[test]
fn p4_the_hanging_trunk_drops_when_its_prop_is_shot_from_below() {
    let mut w = world();
    let deck = (110 * TILE, 117 * TILE);
    put(&mut w, 98, 79);
    assert!(!go(&mut w, deck.0, deck.1, 72, 900), "the third floor is eight rows over the second");
    assert!(standing(&w, 107, 71) && standing(&w, 106, 69), "a prop on the deck's edge, a trunk on it");
    put(&mut w, 98, 79);
    assert!(fire(&mut w, 1, 1, true, 900, &|w| !standing(w, 107, 71)), "shoot the prop");
    run(&mut w, 0, 90);
    assert!(w.blocks.at_px(106 * TILE + 4, 79 * TILE - 4).is_some(), "the trunk came down against the deck");
    put(&mut w, 100, 79);
    assert!(go(&mut w, 106 * TILE, 108 * TILE, 78, 600), "up onto the trunk");
    assert!(go(&mut w, deck.0, deck.1, 72, 600), "and from it onto the deck");
}

#[test]
fn p6_the_clubs_speaker_crate_drops_against_the_stage_when_its_prop_is_shot() {
    let mut w = world();
    let stage = (123 * TILE, 134 * TILE);
    put(&mut w, 144, 75);
    assert!(!go(&mut w, stage.0, stage.1, 68, 900), "the stage is eight rows up");
    put(&mut w, 144, 75);
    assert!(fire(&mut w, -1, 1, true, 900, &|w| !standing(w, 135, 67)), "shoot the prop under the crate");
    run(&mut w, 0, 90);
    assert!(w.blocks.at_px(136 * TILE + 4, 75 * TILE - 4).is_some(), "the crate came down against the stage");
    put(&mut w, 142, 75);
    assert!(go(&mut w, stage.0, stage.1, 68, 900), "and it is the step up");
}

#[test]
fn p8_one_slam_chains_down_both_cracked_tiles_into_the_crab_lair() {
    let mut w = world();
    put(&mut w, 10, 53);
    // Bolts and beams clank off cracked tiles.
    assert!(!fire(&mut w, -1, 0, false, 200, &|w| (0..w.blocks.len()).any(|b| w.blocks.is_broken(b))), "clank");
    take(&mut w, ActorKind::GearCannonball);
    let body = Body { x_fx: (4 * TILE + 8 - PLAYER_W / 2) * FX, y_fx: (53 * TILE - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
    w.player = Player::new(body);
    w.player.grounded = false;
    let events = w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
    assert!(events.contains(Events::POUND));
    for _ in 0..400 {
        w.step(&Input::default());
    }
    let broken = (0..w.blocks.len()).filter(|&b| w.blocks.is_broken(b)).count();
    assert_eq!(broken, 2, "both tiles");
    run(&mut w, keys::RIGHT, 20);
    run(&mut w, 0, 120);
    assert!(w.player.body.rect().bottom() >= 60 * TILE, "down in the lair: {:?}", w.player.body.rect());
}

#[test]
fn p10_one_charged_bass_beam_shatters_the_whole_chrome_wall_and_a_plain_beam_none() {
    let mut w = world();
    put(&mut w, 143, 95);
    let chrome: Vec<usize> = (0..w.blocks.len()).filter(|&b| standing(&w, w.blocks.rect(b).x / TILE, w.blocks.rect(b).y / TILE) && w.blocks.rect(b).x >= 146 * TILE && w.blocks.rect(b).x < 150 * TILE && w.blocks.rect(b).y >= 90 * TILE).collect();
    assert_eq!(chrome.len(), 6, "a wall of six");
    let events = charge_and_fire(&mut w, 1);
    assert!(chrome.iter().all(|&b| !w.blocks.is_broken(b)) && !events.contains(Events::BOOM), "a plain beam clanks off chrome");
    take(&mut w, ActorKind::GearBass);
    put(&mut w, 143, 95);
    let events = charge_and_fire(&mut w, 1);
    assert!(events.contains(Events::BOOM));
    assert!(chrome.iter().all(|&b| w.blocks.is_broken(b)), "the whole wall at once");
}

#[test]
fn the_hqs_lift_gate_is_a_wall_until_the_breaker_is_thrown() {
    let mut w = world();
    put(&mut w, 333, 55);
    let gate = w.actors.iter().filter(|a| a.kind == ActorKind::Gate).map(|a| a.rect()).find(|r| r.x > 320 * TILE).expect("the lift gate");
    run(&mut w, keys::LEFT, 120);
    assert!(w.player.body.rect().x >= gate.right(), "shut, it holds");
    let t = w.actors.iter().position(|a| a.kind == ActorKind::Terminal).unwrap();
    w.actors[t].state = state::LIT;
    run(&mut w, keys::LEFT, 120);
    assert!(w.player.body.rect().right() < gate.x, "open, it lets the wassie through");
}

#[test]
fn the_chrome_vault_does_not_yield_to_the_cannonball_nor_the_cracked_floors_to_the_bass() {
    let mut w = world();
    take(&mut w, ActorKind::GearCannonball);
    put(&mut w, 343, 95);
    let events = charge_and_fire(&mut w, 1);
    assert!(!events.contains(Events::BOOM), "chrome only yields to the Bass Cannon");
    let mut w = world();
    take(&mut w, ActorKind::GearBass);
    put(&mut w, 38, 35);
    let events = charge_and_fire(&mut w, -1);
    assert!(!(0..w.blocks.len()).any(|b| w.blocks.is_broken(b)), "a cracked tile only yields to the slam, {events:?}");
}

#[test]
fn every_doorway_takes_the_wassie_to_its_partner_unhurt() {
    let level = city();
    let mut checked = 0;
    for d in level.doors {
        let mut w = World::new(2, Difficulty::Normal);
        // A normal wassie: whoever stands at the far end could hurt it.
        w.player = Player::new(Body::standing_on_tile(d.col, d.row, PLAYER_W, PLAYER_H));
        let r = w.player.body.rect();
        w.camera_x = (r.centre_x() - 116).clamp(0, (w.level.px_width() - 240).max(0));
        w.camera_y = (r.centre_y() - 78).clamp(0, (w.level.px_height() - 160).max(0));
        w.step(&Input::default());
        w.step(&Input::from_keys(keys::UP, 0));
        for _ in 0..140 {
            w.step(&Input::default());
        }
        let partner = level.doors.iter().find(|o| o.link == d.link && (o.col, o.row) != (d.col, d.row)).unwrap();
        let r = w.player.body.rect();
        assert!(
            (r.centre_x() - partner.x).abs() <= 12 && r.bottom() / TILE - 1 == partner.row,
            "link {} from ({}, {}) ends at {:?}, not ({}, {})",
            d.link,
            d.col,
            d.row,
            r,
            partner.col,
            partner.row
        );
        assert_eq!(w.player.hp, diamond_hands_logic::player::MAX_HP, "link {} from ({}, {}): hurt on arrival", d.link, d.col, d.row);
        assert!(!w.player.is_dead());
        checked += 1;
    }
    assert!(checked >= 18, "{checked} doorways walked through");
}

#[test]
fn the_speedboats_levers_can_be_shot_from_both_quays() {
    let level = solved();
    let found = explore(everything());
    for lever in marks(level, b'!') {
        let spots = reach::shooting_spots(level, &everything(), &found, lever, 1);
        assert!(!spots.is_empty(), "nowhere to shoot the lever at {lever:?}");
    }
    assert!(found.rode.iter().all(|&r| r), "the boat is boarded");
}

#[test]
fn the_route_bot_clears_the_whole_level_through_both_gear_the_breaker_and_the_portal() {
    let mut w = World::new(2, Difficulty::Normal);
    w.god = true;
    let mut bot = bot::Bot::default();
    let mut previous = 0;
    let mut events = Events::default();
    for _ in 0..30_000 {
        let keys = bot.keys(&w, previous);
        events.insert(w.step(&Input::from_keys(keys, previous)));
        previous = keys;
        if let Some(n) = w.npc_due.take() {
            w.heard_out(n, &mut Events::default());
        }
        if w.cleared {
            break;
        }
    }
    assert!(w.cleared, "stuck at {:?} after waypoint {}", w.player.body.rect(), bot.step());
    assert!(w.has_pound() && w.has_bass(), "both gear");
    assert!(w.powered(), "the breaker");
    for (flag, what) in [(Events::DOOR, "a door"), (Events::POUND, "a slam"), (Events::BOOM, "a boom"), (Events::POWER, "the power"), (Events::GEAR, "the gear")] {
        assert!(events.contains(flag), "never {what}");
    }
}


/// Straight up a service shaft, a plain jump at a time, until standing on the street's grate.
fn climb_out(w: &mut World, floor_col: i32, floor_row: i32, top: i32) -> bool {
    put(w, floor_col, floor_row);
    for _ in 0..20 {
        let mut previous = 0;
        for f in 0..44 {
            let held = if f < 14 { keys::A } else { 0 };
            w.step(&Input::from_keys(held, previous));
            previous = held;
        }
        if w.player.grounded && w.player.body.rect().bottom() == top * TILE {
            return true;
        }
    }
    false
}

#[test]
fn every_service_shaft_climbs_out_to_the_street_and_holds_from_above() {
    // (the shaft's middle column, the tunnel floor's stand row, the street's grate row)
    for (col, row) in [(81, 53), (162, 55), (284, 55)] {
        let mut w = world();
        assert!(climb_out(&mut w, col, row, 36), "no way up from ({col}, {row}): {:?}", w.player.body.rect());
        // And the grate holds: standing on it, Down does nothing.
        run(&mut w, keys::DOWN, 90);
        assert_eq!(w.player.body.rect().bottom(), 36 * TILE, "fell through the grate at {col}");
    }
}

#[test]
fn a_plug_that_grows_back_is_only_shot_again() {
    let mut w = world();
    put(&mut w, 55, 35);
    assert!(fire(&mut w, 1, 0, false, 900, &|w| !standing(w, 58, 35) && !standing(w, 58, 33)));
    // Away east, out of sight: the sand grows back where it rests.
    put(&mut w, 100, 35);
    run(&mut w, 0, 200);
    assert!(standing(&w, 58, 35), "the plug is back");
    // And back again, shot clear once more.
    put(&mut w, 55, 35);
    assert!(fire(&mut w, 1, 0, false, 900, &|w| !standing(w, 58, 35) && !standing(w, 58, 33)), "shot again");
}

#[test]
fn broken_cracked_tiles_and_chrome_stay_broken_through_a_respawn_but_sand_grows_back() {
    use diamond_hands_logic::Progress;
    let mut w = world();
    take(&mut w, ActorKind::GearCannonball);
    take(&mut w, ActorKind::GearBass);
    // The arcade's chrome wall, shattered; the hub's manhole tile, slammed; a sand plug shot.
    put(&mut w, 143, 95);
    charge_and_fire(&mut w, 1);
    put(&mut w, 100, 35);
    put(&mut w, 55, 35);
    assert!(fire(&mut w, 1, 0, false, 900, &|w| !standing(w, 58, 35) && !standing(w, 58, 33)));
    let body = Body { x_fx: (145 * TILE - PLAYER_W / 2) * FX, y_fx: (35 * TILE - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
    w.player = Player::new(body);
    w.player.grounded = false;
    w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
    for _ in 0..300 {
        w.step(&Input::default());
    }
    let progress = Progress { level: 2, checkpoint: Some((98, 35)), taken: w.taken(), ..Progress::default() };
    let again = World::resume(&progress, Difficulty::Normal);
    assert!(again.has_pound() && again.has_bass(), "the gear comes back with the run");
    assert!(!standing(&again, 146, 91) && !standing(&again, 148, 95), "the chrome wall stays down");
    assert!(!standing(&again, 144, 37), "the manhole's tile stays broken");
    assert!(standing(&again, 58, 35), "the sand is back");
}

#[test]
fn no_doorway_comes_out_in_rock_or_in_a_block() {
    // The arrival box of each doorway (the wassie's, on the partner's feet) is clear of rock and
    // of every block as it settles, so the fade never ends in a wall.
    let w = World::new(2, Difficulty::Normal);
    for d in w.level.doors {
        let out = Body::standing_on_tile(d.col, d.row, PLAYER_W, PLAYER_H).rect();
        for (tx, ty) in diamond_hands_logic::physics::tiles_in(&out) {
            assert_ne!(w.level.tile(tx, ty), diamond_hands_logic::Tile::Solid, "link {} at ({}, {}) arrives in rock", d.link, d.col, d.row);
        }
        for b in 0..w.blocks.len() {
            assert!(!w.blocks.rect(b).overlaps(&out), "link {} at ({}, {}) arrives in a block", d.link, d.col, d.row);
        }
    }
}

#[test]
fn after_every_slam_the_wassie_can_climb_back_to_the_hub_with_the_blocks_still_standing() {
    // A slam from four rows over each cracked tile, played in the real World; its landing, with
    // every cracked tile (this one included) broken for good, the power on and the chrome
    // standing, has a way back to the street: no pit is closed behind a slam.
    let level = city();
    let hub = (98, 35);
    let config = Config { cracked_broken: true, chrome_broken: false, blocks_broken: false, wagons: false, ..Config::ALL };
    for (col, row) in marks(level, b'(') {
        let mut w = world();
        take(&mut w, ActorKind::GearCannonball);
        let top = (row - 4).max(0);
        let body = Body { x_fx: (col * TILE + 8 - PLAYER_W / 2) * FX, y_fx: ((top + 1) * TILE - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
        w.player = Player::new(body);
        w.player.grounded = false;
        let r = w.player.body.rect();
        w.camera_x = (r.centre_x() - 116).clamp(0, (w.level.px_width() - 240).max(0));
        w.camera_y = (r.centre_y() - 78).clamp(0, (w.level.px_height() - 160).max(0));
        w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
        run(&mut w, 0, 500);
        assert!(w.player.grounded, "the slam over ({col}, {row}) never lands: {:?}", w.player.body.rect());
        let r = w.player.body.rect();
        let landed = (r.centre_x().div_euclid(TILE), (r.bottom() - 1).div_euclid(TILE));
        let found = reach::explore(level, &config, landed);
        assert!(found.stands(hub.0, hub.1), "no way back to the hub from {landed:?} after slamming ({col}, {row})");
    }
}
