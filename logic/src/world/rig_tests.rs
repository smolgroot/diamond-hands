//! The machinery on little test maps: levers, wagons and the rides on them, signers and
//! the vault door, iron gates, and a forgiving level's regrowth, refills and beacons.

extern crate std;

use std::{boxed::Box, string::String, vec::Vec};

use super::*;
use crate::{
    enemy::state,
    rig::{LEVER_COOLDOWN, MAX_WAGONS},
};

/// A test map of `w` by `h` tiles of air, with `rock` rectangles (col, row, width,
/// height), `markers` (col, row, character) and the wiring.
fn map(w: usize, h: usize, rock: &[(usize, usize, usize, usize)], markers: &[(usize, usize, u8)], rigs: &[Rig], rest: bool) -> &'static Level {
    let mut cells = std::vec![std::vec![b'.'; w]; h];
    for &(col, row, width, height) in rock {
        for line in &mut cells[row..row + height] {
            line[col..col + width].fill(b'#');
        }
    }
    for &(col, row, c) in markers {
        assert_eq!(cells[row][col], b'.', "({col},{row}) is taken");
        cells[row][col] = c;
    }
    let rows: Vec<&'static str> = cells.into_iter().map(|r| &*Box::leak(String::from_utf8(r).unwrap().into_boxed_str())).collect();
    Box::leak(Box::new(Level {
        rows: Vec::leak(rows),
        rigs: Vec::leak(rigs.to_vec()),
        explore: true,
        rest,
        ..Level::BASE
    }))
}

fn lever(col: i32, row: i32, channel: u8) -> Rig {
    Rig { col, row, channel, dx: 0, dy: 0, look: WagonLook::Cart }
}

fn wagon(col: i32, row: i32, channel: u8, dx: i32, dy: i32) -> Rig {
    Rig { col, row, channel, dx, dy, look: WagonLook::Lift }
}

fn start(level: &'static Level) -> World {
    World::with_level(level, 0, Difficulty::Normal)
}

fn hold(w: &mut World, held: u16, frames: usize) -> Events {
    let mut events = Events::default();
    for _ in 0..frames {
        events.insert(w.step(&Input::from_keys(held, held)));
    }
    events
}

/// A tap of B, then `frames` with nothing held.
fn fire(w: &mut World, aim: u16, frames: usize) -> Events {
    let mut events = w.step(&Input::from_keys(keys::B | aim, aim));
    events.insert(hold(w, aim, frames));
    events
}

/// Stands the wassie with its middle at pixel column `x` and its feet at pixel row
/// `feet`, the camera on it.
fn stand(w: &mut World, x: i32, feet: i32) {
    let body = Body { x_fx: (x - PLAYER_W / 2) * FX, y_fx: (feet - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
    w.player = Player::new(body);
    w.snap_camera();
}

fn stand_on_tile(w: &mut World, tx: i32, ty: i32) {
    stand(w, tx * TILE + TILE / 2, (ty + 1) * TILE);
}

fn slots(w: &World, kind: ActorKind) -> Vec<usize> {
    (0..w.placed_actors().len()).filter(|&i| w.actors[i].kind == kind).collect()
}

/// Throws every lever of `channel` by hand.
fn set_channel(w: &mut World, channel: u8, on: bool) {
    for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Lever && a.channel == channel) {
        a.state = if on { state::LIT } else { state::IDLE };
    }
}

fn deck(w: &World, i: usize) -> Rect {
    w.wagons.get(i).unwrap().deck()
}

fn in_rock(w: &World) -> bool {
    let map = w.map();
    crate::physics::tiles_in(&w.player.body.rect()).any(|(tx, ty)| map.tile(tx, ty) == Tile::Solid)
}

fn on_screen(w: &World) -> bool {
    let r = w.player.body.rect();
    r.x >= w.camera_x && r.right() <= w.camera_x + SCREEN_W && r.y >= w.camera_y && r.bottom() <= w.camera_y + SCREEN_H
}

/// A bolt (or a beam) appearing at `(x, y)`, all but at rest, so that it strikes there
/// on the next frame.
fn shot_at(w: &mut World, kind: ShotKind, x: i32, y: i32) -> Events {
    assert!(shot::spawn(&mut w.shots, kind, x, y, 1, 0));
    w.step(&Input::default())
}

fn shots_in_flight(w: &World) -> usize {
    w.shots.iter().filter(|s| s.active).count()
}

// Levers.

/// A floor (row 20) with, at barrel height on it, two levers of channel 1 (columns 12
/// and 30) and one of channel 2 (column 22).
fn lever_hall() -> &'static Level {
    map(
        48,
        24,
        &[(0, 20, 48, 4)],
        &[(3, 19, b'P'), (12, 19, b'!'), (30, 19, b'!'), (22, 8, b'!')],
        &[lever(12, 19, 1), lever(30, 19, 1), lever(22, 8, 2)],
        false,
    )
}

fn states(w: &World) -> Vec<(u8, bool)> {
    slots(w, ActorKind::Lever).into_iter().map(|i| (w.actors[i].channel, w.actors[i].state == state::LIT)).collect()
}

#[test]
fn a_shot_flips_every_lever_of_its_channel_and_is_spent() {
    let mut w = start(lever_hall());
    let l = slots(&w, ActorKind::Lever);
    assert_eq!(w.actors[l[1]].rect(), Rect::new(12 * TILE - 2, 18 * TILE, 12, 16), "bottom of its cell, centred");
    assert!(!w.channel_on(1) && !w.channel_on(2) && !w.channel_on(0) && !w.channel_on(200));
    let events = fire(&mut w, 0, 30);
    assert!(events.contains(Events::SHOOT) && events.contains(Events::SWITCH));
    assert!(w.channel_on(1) && !w.channel_on(2), "{:?}", states(&w));
    assert!(w.actors[l[1]].state == state::LIT && w.actors[l[2]].state == state::LIT, "both of channel 1");
    assert_eq!(shots_in_flight(&w), 0, "the lever took the bolt");
    assert!(w.taken().contains(l[1]) && w.taken().contains(l[2]) && !w.taken().contains(l[0]), "saved with the run");
    hold(&mut w, 0, LEVER_COOLDOWN as usize);
    let events = fire(&mut w, 0, 30);
    assert!(events.contains(Events::SWITCH) && !w.channel_on(1), "and off again");
}

#[test]
fn a_lever_soaks_up_hits_while_cooling_for_thirty_frames() {
    let mut w = start(lever_hall());
    let l = slots(&w, ActorKind::Lever)[1];
    let r = w.actors[l].rect();
    let hit = |w: &mut World| shot_at(w, ShotKind::Bolt, r.centre_x(), r.centre_y());
    assert!(hit(&mut w).contains(Events::SWITCH));
    assert_eq!(w.actors[l].timer, LEVER_COOLDOWN);
    for after in 1..LEVER_COOLDOWN {
        // Every few frames, up to the last.
        if after % 7 == 1 || after == LEVER_COOLDOWN - 1 {
            let events = hit(&mut w);
            assert!(!events.contains(Events::SWITCH) && w.channel_on(1), "frame {after}");
            assert_eq!(shots_in_flight(&w), 0, "frame {after}: soaked up");
        } else {
            hold(&mut w, 0, 1);
        }
    }
    assert!(hit(&mut w).contains(Events::SWITCH), "thirty frames on, it flips");
    assert!(!w.channel_on(1));
}

#[test]
fn a_beam_burns_through_levers_flipping_each_channel_once() {
    let level = map(
        60,
        24,
        &[(0, 20, 60, 4)],
        &[(3, 19, b'P'), (10, 19, b'!'), (16, 19, b'!'), (22, 19, b'!')],
        &[lever(10, 19, 1), lever(16, 19, 2), lever(22, 19, 1)],
        false,
    );
    let mut w = start(level);
    hold(&mut w, keys::B, CHARGE_FRAMES as usize + 1);
    let mut events = Events::default();
    let mut switches = 0;
    for _ in 0..30 {
        let e = w.step(&Input::default());
        switches += e.contains(Events::SWITCH) as u32;
        events.insert(e);
    }
    assert!(events.contains(Events::BEAM));
    assert_eq!(switches, 2, "channel 1 once, channel 2 once");
    assert!(w.channel_on(1) && w.channel_on(2));
    assert!(w.shots.iter().any(|s| s.active && s.rect().x > 24 * TILE), "and flies on");
}

#[test]
fn levers_work_off_screen_and_their_cooldown_runs_there() {
    let level = map(120, 24, &[(0, 20, 120, 4)], &[(3, 19, b'P'), (100, 10, b'!')], &[lever(100, 10, 3)], false);
    let mut w = start(level);
    let l = slots(&w, ActorKind::Lever)[0];
    let r = w.actors[l].rect();
    // Just past the screen's right edge, where a shot still flies.
    w.camera_x = r.x - SCREEN_W - 8;
    assert!(shot_at(&mut w, ShotKind::Bolt, r.centre_x(), r.centre_y()).contains(Events::SWITCH));
    stand_on_tile(&mut w, 3, 19);
    assert!(!w.actors[l].awake, "never seen");
    hold(&mut w, 0, 10);
    assert_eq!(w.actors[l].timer, LEVER_COOLDOWN - 10);
    hold(&mut w, 0, 30);
    assert_eq!(w.actors[l].timer, 0);
    // And one awake near the camera cools no faster.
    stand_on_tile(&mut w, 96, 19);
    w.step(&Input::default());
    assert!(shot_at(&mut w, ShotKind::Bolt, r.centre_x(), r.centre_y()).contains(Events::SWITCH));
    hold(&mut w, 0, 10);
    assert_eq!(w.actors[l].timer, LEVER_COOLDOWN - 10);
}

#[test]
fn a_lever_is_worked_point_blank_flush_with_rock_but_never_through_it() {
    // A wall at column 20: one lever hard against it, one just behind it.
    let level = map(
        40,
        24,
        &[(0, 20, 40, 4), (20, 10, 1, 10)],
        &[(3, 19, b'P'), (19, 19, b'!'), (21, 19, b'!')],
        &[lever(19, 19, 1), lever(21, 19, 2)],
        false,
    );
    let mut w = start(level);
    stand_on_tile(&mut w, 10, 19);
    fire(&mut w, 0, 40);
    assert!(w.channel_on(1) && !w.channel_on(2), "flush with the wall");
    // Beams break their length on the wall without reaching past it.
    set_channel(&mut w, 1, false);
    for _ in 0..3 {
        hold(&mut w, keys::B, CHARGE_FRAMES as usize + 1);
        hold(&mut w, 0, 60);
        assert!(!w.channel_on(2), "not through rock");
    }
    // Pressed up to it, the barrel is past it.
    for x in [132, 140, 148, 20 * TILE - PLAYER_W / 2] {
        set_channel(&mut w, 1, false);
        stand(&mut w, x, 20 * TILE);
        hold(&mut w, 0, 40);
        let events = fire(&mut w, 0, 4);
        assert!(events.contains(Events::SWITCH) && w.channel_on(1), "point blank from x {x}");
        assert!(!w.channel_on(2));
    }
}

#[test]
fn a_lever_is_shot_from_below_and_on_the_diagonal() {
    let level = map(40, 24, &[(0, 20, 40, 4)], &[(3, 19, b'P'), (10, 8, b'!'), (24, 12, b'!')], &[lever(10, 8, 1), lever(24, 12, 2)], false);
    let mut w = start(level);
    stand_on_tile(&mut w, 10, 19);
    fire(&mut w, keys::UP, 30);
    assert!(w.channel_on(1), "straight up");
    // Planted, aiming up and forward from some way off.
    let target = w.actors[slots(&w, ActorKind::Lever)[1]].rect();
    stand_on_tile(&mut w, 16, 19);
    let top = w.player.body.rect().y;
    // A diagonal bolt leaves 17 ahead and 8 down from the top of the head.
    let x = target.centre_x() - 17 - (top + 8 - target.centre_y());
    stand(&mut w, x, 20 * TILE);
    fire(&mut w, keys::UP | keys::RIGHT | keys::L, 40);
    assert!(w.channel_on(2), "diagonally");
}

// Wagons and rides.

/// Open air with one wagon of channel 1 in the middle, going `(dx, dy)` tiles, a lever
/// out of the way and a floor far below.
fn sky(dx: i32, dy: i32) -> &'static Level {
    map(96, 72, &[(0, 70, 96, 2)], &[(2, 69, b'P'), (48, 36, b'_'), (2, 2, b'!')], &[wagon(48, 36, 1, dx, dy), lever(2, 2, 1)], false)
}

const HEADINGS: [(i32, i32); 12] =
    [(30, 0), (-30, 0), (0, -24), (0, 24), (24, -16), (-24, 16), (24, 16), (-24, -16), (3, -26), (34, 2), (-5, 28), (1, 1)];

/// One frame of a ride, with `held` down: the wassie stays on its feet on the deck of
/// wagon `i`, where the wagon has taken it.
fn ride_frame(w: &mut World, i: usize, held: u16, what: &str) -> Events {
    let events = w.step(&Input::from_keys(held, held));
    let (d, r) = (deck(w, i), w.player.body.rect());
    assert!(w.player.grounded, "{what}: left the deck at {r:?}, deck {d:?}");
    assert_eq!(r.bottom(), d.y, "{what}: feet off the deck at {r:?}, deck {d:?}");
    assert_eq!(w.riding(), Some(i), "{what}");
    assert!(!events.contains(Events::LAND), "{what}: bounced");
    assert!(on_screen(w), "{what}: the camera lost it at {r:?}");
    events
}

/// Stands the wassie on wagon 0, its middle `offset` pixels along the deck.
fn board(w: &mut World, offset: i32) {
    let d = deck(w, 0);
    stand(w, d.x + offset, d.y);
    hold(w, 0, 2);
    assert_eq!(w.riding(), Some(0), "aboard at {offset}");
}

#[test]
fn a_wagon_carries_the_wassie_on_every_heading_without_a_jitter() {
    for (dx, dy) in HEADINGS {
        // In the middle, hanging over either end, and toes only.
        for offset in [-4, 1, 16, 31, 35] {
            let mut w = start(sky(dx, dy));
            board(&mut w, offset);
            let along = w.player.body.rect().x - deck(&w, 0).x;
            let home = deck(&w, 0);
            let far = Rect::new(home.x + dx * TILE, home.y + dy * TILE, home.w, home.h);
            for (on, goal) in [(true, far), (false, home), (true, far)] {
                set_channel(&mut w, 1, on);
                let what = std::format!("({dx},{dy}) at {offset}");
                let mut frames = 0;
                loop {
                    ride_frame(&mut w, 0, 0, &what);
                    assert_eq!(w.player.body.rect().x - deck(&w, 0).x, along, "{what}: drifted");
                    assert_eq!(w.player.state, PlayerState::Idle, "{what}");
                    let slot = w.wagons.get(0).unwrap().slot as usize;
                    assert_eq!(w.actors[slot].rect(), deck(&w, 0), "the actor is the deck");
                    frames += 1;
                    if w.wagon_settled(0) {
                        break;
                    }
                    assert!(frames < 600, "{what}: never arrived");
                }
                assert_eq!(deck(&w, 0), goal, "{what}");
                for _ in 0..20 {
                    ride_frame(&mut w, 0, 0, &what);
                }
            }
        }
    }
}

#[test]
fn flicking_the_lever_mid_ride_never_shakes_the_wassie_off() {
    for (dx, dy) in HEADINGS {
        let mut w = start(sky(dx, dy));
        board(&mut w, 16);
        for frame in 0..900 {
            set_channel(&mut w, 1, (frame / 23 + frame / 101) % 2 == 0);
            ride_frame(&mut w, 0, 0, "flicked");
            assert_eq!(w.player.body.rect().centre_x(), deck(&w, 0).centre_x());
        }
    }
}

#[test]
fn walking_about_on_a_moving_deck() {
    for (dx, dy) in HEADINGS {
        let mut w = start(sky(dx, dy));
        board(&mut w, 16);
        for frame in 0..400 {
            set_channel(&mut w, 1, frame < 200);
            let held = match frame % 24 {
                0..6 => keys::RIGHT,
                12..18 => keys::LEFT,
                _ => 0,
            };
            ride_frame(&mut w, 0, held, "walking");
        }
    }
}

#[test]
fn a_hop_on_a_moving_wagon_comes_down_on_it_again() {
    for dx in [30, -30] {
        let mut w = start(sky(dx, 0));
        board(&mut w, 0);
        set_channel(&mut w, 1, true);
        // Up to speed, then a full jump with no hand on the d-pad.
        for _ in 0..40 {
            ride_frame(&mut w, 0, 0, "speeding up");
        }
        w.step(&Input::from_keys(keys::A, 0));
        for _ in 0..60 {
            let held = if w.player.body.vy_fx < 0 { keys::A } else { 0 };
            w.step(&Input::from_keys(held, keys::A));
        }
        assert_eq!(w.riding(), Some(0), "dx {dx}: back on the wagon, at {:?} over {:?}", w.player.body.rect(), deck(&w, 0));
    }
}

#[test]
fn walking_off_a_moving_wagon_drops_the_wassie() {
    let mut w = start(sky(30, 0));
    board(&mut w, 16);
    set_channel(&mut w, 1, true);
    hold(&mut w, 0, 40);
    hold(&mut w, keys::LEFT, 20);
    assert!(!w.player.grounded && w.player.body.rect().bottom() > deck(&w, 0).y, "off the back");
}

#[test]
fn jumping_on_a_lift_lands_back_on_it_going_up_or_down() {
    for dy in [-30, 30, -8, 8] {
        for wait in [0, 5, 20, 45, 100, 140] {
            for held_for in [1, 3, 6, 12, 20, 90] {
                let mut w = start(sky(0, dy));
                board(&mut w, 16);
                set_channel(&mut w, 1, true);
                hold(&mut w, 0, wait);
                let mut previous = 0;
                let mut airborne = false;
                for frame in 0..400 {
                    let held = if frame < held_for { keys::A } else { 0 };
                    w.step(&Input::from_keys(held, previous));
                    previous = held;
                    let (d, r) = (deck(&w, 0), w.player.body.rect());
                    assert!(r.bottom() <= d.y, "dy {dy} wait {wait} held {held_for} frame {frame}: through the deck, {r:?} {d:?}");
                    airborne |= !w.player.grounded;
                    if airborne && w.player.grounded {
                        break;
                    }
                }
                assert!(airborne && w.player.grounded, "dy {dy} wait {wait} held {held_for}: jumped and landed");
                for _ in 0..200 {
                    ride_frame(&mut w, 0, 0, "after the jump");
                }
            }
        }
    }
}

#[test]
fn a_jump_forward_along_a_moving_cart_lands_back_on_it() {
    let mut w = start(sky(40, 0));
    board(&mut w, 16);
    set_channel(&mut w, 1, true);
    hold(&mut w, 0, 60);
    let mut previous = 0;
    for frame in 0..60 {
        let held = if frame < 12 { keys::A | keys::RIGHT } else if frame < 36 { keys::RIGHT } else { 0 };
        w.step(&Input::from_keys(held, previous));
        previous = held;
        if frame > 2 && w.player.grounded {
            break;
        }
    }
    assert_eq!(w.riding(), Some(0), "{:?} {:?}", w.player.body.rect(), deck(&w, 0));
}

/// Ground up to column 9, a pit, ground again from column 40; a cart flush with the left
/// side crosses to flush with the right.
fn crossing() -> &'static Level {
    map(
        56,
        32,
        &[(0, 20, 10, 12), (40, 20, 16, 12), (10, 30, 30, 2)],
        &[(3, 19, b'P'), (11, 20, b'_'), (3, 8, b'!')],
        &[wagon(11, 20, 1, 26, 0), lever(3, 8, 1)],
        false,
    )
}

#[test]
fn the_wassie_walks_aboard_rides_across_and_walks_off() {
    let mut w = start(crossing());
    assert_eq!(deck(&w, 0), Rect::new(10 * TILE, 20 * TILE, 32, 8), "flush with the ground");
    while w.player.body.rect().centre_x() < 12 * TILE - 2 {
        w.step(&Input::from_keys(keys::RIGHT, keys::RIGHT));
        assert_eq!(w.player.body.rect().bottom(), 20 * TILE);
        assert!(w.player.grounded);
    }
    hold(&mut w, 0, 20);
    assert_eq!(w.riding(), Some(0));
    set_channel(&mut w, 1, true);
    while !w.wagon_settled(0) {
        ride_frame(&mut w, 0, 0, "crossing");
    }
    assert_eq!(deck(&w, 0), Rect::new(36 * TILE, 20 * TILE, 32, 8));
    for _ in 0..50 {
        w.step(&Input::from_keys(keys::RIGHT, keys::RIGHT));
        assert!(w.player.grounded && w.player.body.rect().bottom() == 20 * TILE, "off onto the far side");
    }
    assert!(w.player.body.rect().x > 40 * TILE);
}

#[test]
fn a_wagon_leaves_a_wassie_standing_beside_it_on_solid_ground() {
    // A toe on the cart, the rest on the ground: the ground has it.
    let mut w = start(crossing());
    stand(&mut w, 10 * TILE - 2, 20 * TILE);
    hold(&mut w, 0, 2);
    assert_eq!(w.riding(), None);
    set_channel(&mut w, 1, true);
    let x = w.player.body.rect().x;
    hold(&mut w, 0, 60);
    assert_eq!((w.player.body.rect().x, w.player.body.rect().bottom()), (x, 20 * TILE));
    // And a lift going down from there.
    let level = map(40, 40, &[(0, 20, 10, 20), (10, 38, 30, 2)], &[(3, 19, b'P'), (11, 20, b'_'), (3, 8, b'!')], &[wagon(11, 20, 1, 0, 14), lever(3, 8, 1)], false);
    let mut w = start(level);
    stand(&mut w, 10 * TILE - 2, 20 * TILE);
    hold(&mut w, 0, 2);
    set_channel(&mut w, 1, true);
    for _ in 0..120 {
        w.step(&Input::default());
        assert!(w.player.grounded && w.player.body.rect().bottom() == 20 * TILE);
    }
}

#[test]
fn jumping_onto_a_wagon_under_way_from_every_side() {
    // Falling onto it from above, going down, up or along.
    for (dx, dy) in [(0, 20), (0, -20), (12, 0), (-12, 8)] {
        for height in [1, 6, 20, 45] {
            let mut w = start(sky(dx, dy));
            let d = deck(&w, 0);
            set_channel(&mut w, 1, true);
            stand(&mut w, d.centre_x() + dx.signum() * 8, d.y - height);
            w.player.grounded = false;
            let mut landed = false;
            for _ in 0..90 {
                w.step(&Input::default());
                let (d, r) = (deck(&w, 0), w.player.body.rect());
                let over = r.x < d.right() && d.x < r.right();
                if landed {
                    assert_eq!(r.bottom(), d.y, "({dx},{dy}) from {height}");
                } else if over {
                    assert!(r.bottom() <= d.y, "({dx},{dy}) from {height}: through it, {r:?} {d:?}");
                }
                landed |= w.riding() == Some(0);
            }
            assert!(landed, "({dx},{dy}) from {height}: never landed");
        }
    }
    // And jumping up through it from below, then landing on it.
    let mut w = start(map(40, 24, &[(0, 20, 40, 4)], &[(3, 19, b'P'), (10, 17, b'_')], &[wagon(10, 17, 1, 0, 0)], false));
    stand(&mut w, 11 * TILE, 20 * TILE);
    hold(&mut w, 0, 2);
    let mut previous = 0;
    for frame in 0..60 {
        let held = if frame < 14 { keys::A } else { 0 };
        w.step(&Input::from_keys(held, previous));
        previous = held;
    }
    assert_eq!((w.player.body.rect().bottom(), w.riding()), (17 * TILE, Some(0)));
}

#[test]
fn a_lift_rising_past_a_foot_picks_the_wassie_up() {
    let level = map(40, 40, &[(0, 20, 13, 2), (0, 38, 40, 2)], &[(3, 19, b'P'), (14, 30, b'_'), (3, 8, b'!')], &[wagon(14, 30, 1, 0, -20), lever(3, 8, 1)], false);
    let mut w = start(level);
    stand(&mut w, 13 * TILE - 2, 20 * TILE);
    hold(&mut w, 0, 2);
    set_channel(&mut w, 1, true);
    let mut up = false;
    for _ in 0..150 {
        w.step(&Input::default());
        assert!(w.player.grounded && !in_rock(&w), "{:?}", w.player.body.rect());
        up |= w.riding() == Some(0);
    }
    assert!(up);
    assert_eq!(w.player.body.rect().bottom(), 10 * TILE);
}

#[test]
fn rock_overhead_holds_the_rider_back_and_the_lift_goes_on() {
    // A lift going up through a ceiling.
    let level = map(40, 40, &[(0, 38, 40, 2), (0, 20, 40, 2)], &[(3, 37, b'P'), (11, 32, b'_'), (3, 25, b'!')], &[wagon(11, 32, 1, 0, -18), lever(3, 25, 1)], false);
    let mut w = start(level);
    board(&mut w, 16);
    set_channel(&mut w, 1, true);
    for frame in 0..200 {
        w.step(&Input::default());
        assert!(!in_rock(&w), "frame {frame}: {:?}", w.player.body.rect());
        assert!(w.player.body.rect().y >= 22 * TILE, "frame {frame}: through the ceiling");
    }
    assert_eq!(deck(&w, 0).y, 14 * TILE, "the lift arrived");
    assert!(w.player.grounded && w.player.body.rect().bottom() == 38 * TILE, "the wassie fell off, to the floor");
}

#[test]
fn a_floor_in_the_way_down_keeps_the_rider_and_the_lift_goes_on() {
    let level = map(
        40,
        40,
        &[(0, 38, 40, 2)],
        &[(3, 37, b'P'), (11, 16, b'_'), (3, 5, b'!'), (9, 24, b'='), (10, 24, b'='), (11, 24, b'='), (12, 24, b'='), (13, 24, b'=')],
        &[wagon(11, 16, 1, 0, 18), lever(3, 5, 1)],
        false,
    );
    let mut w = start(level);
    board(&mut w, 16);
    set_channel(&mut w, 1, true);
    for _ in 0..200 {
        w.step(&Input::default());
        assert!(w.player.grounded, "{:?}", w.player.body.rect());
    }
    assert_eq!((w.player.body.rect().bottom(), deck(&w, 0).y), (24 * TILE, 34 * TILE));
}

#[test]
fn a_wall_pushes_the_rider_off_and_never_into_rock() {
    for dx in [20, -20] {
        let wall = (48 + dx / 2) as usize;
        let level = map(
            96,
            72,
            &[(0, 70, 96, 2), (wall, 20, 1, 16)],
            &[(2, 69, b'P'), (48, 36, b'_'), (2, 2, b'!')],
            &[wagon(48, 36, 1, dx, 0), lever(2, 2, 1)],
            false,
        );
        let mut w = start(level);
        board(&mut w, 16);
        set_channel(&mut w, 1, true);
        for frame in 0..200 {
            w.step(&Input::default());
            assert!(!in_rock(&w), "dx {dx} frame {frame}: {:?}", w.player.body.rect());
        }
        let r = w.player.body.rect();
        assert!(w.player.grounded && r.bottom() == 70 * TILE, "dx {dx}: off and down on the floor, {r:?}");
    }
}

#[test]
fn wagons_run_far_from_the_camera_and_shuttles_run_on_their_own() {
    let level = map(
        200,
        24,
        &[(0, 22, 200, 2)],
        &[(3, 21, b'P'), (150, 10, b'_'), (180, 15, b'_'), (3, 5, b'!')],
        &[wagon(150, 10, 4, -20, 0), wagon(180, 15, 0, 0, -6), lever(3, 5, 4)],
        false,
    );
    let mut w = start(level);
    let slot = w.wagons.get(0).unwrap().slot as usize;
    assert_eq!(w.wagon(slot), Some((WagonLook::Lift, false)));
    assert_eq!(w.wagon(0).is_some(), slot == 0);
    assert_eq!(w.actors[slot].rect(), Rect::new(149 * TILE, 10 * TILE, 32, 8));
    set_channel(&mut w, 4, true);
    hold(&mut w, 0, 30);
    assert_eq!(w.wagon(slot), Some((WagonLook::Lift, true)));
    let mut shuttled = false;
    for _ in 0..400 {
        hold(&mut w, 0, 1);
        shuttled |= deck(&w, 1).y == 9 * TILE;
    }
    assert_eq!(w.actors[slot].rect(), Rect::new(129 * TILE, 10 * TILE, 32, 8), "never on screen");
    assert!(!w.actors[slot].awake && w.wagon_settled(0));
    assert!(shuttled, "the shuttle reached its far end");
}

#[test]
fn riding_a_shuttle_to_and_fro() {
    let level = map(96, 72, &[(0, 70, 96, 2)], &[(2, 69, b'P'), (48, 36, b'_')], &[wagon(48, 36, 0, 12, -9)], false);
    let mut w = start(level);
    board(&mut w, 16);
    let mut ends = [false; 2];
    for _ in 0..1000 {
        ride_frame(&mut w, 0, 0, "shuttle");
        ends[0] |= deck(&w, 0).y == 36 * TILE && w.wagon_settled(0);
        ends[1] |= deck(&w, 0).y == 27 * TILE;
    }
    assert_eq!(ends, [true; 2]);
}

#[test]
fn a_shot_lever_drives_its_wagon_out_and_back() {
    let level = map(
        60,
        24,
        &[(0, 20, 20, 4), (0, 22, 60, 2)],
        &[(3, 19, b'P'), (14, 19, b'!'), (24, 18, b'_')],
        &[lever(14, 19, 1), wagon(24, 18, 1, 16, 0)],
        false,
    );
    let mut w = start(level);
    fire(&mut w, 0, 200);
    assert_eq!(deck(&w, 0).x, 39 * TILE);
    fire(&mut w, 0, 200);
    assert_eq!(deck(&w, 0).x, 23 * TILE);
}

#[test]
fn a_level_holds_twelve_wagons() {
    let markers: Vec<(usize, usize, u8)> = (0..14).map(|i| (4 + 5 * i, 8, b'_')).chain([(1, 9, b'P')]).collect();
    let level = map(90, 12, &[(0, 10, 90, 2)], &markers, &[], false);
    let w = start(level);
    assert_eq!(w.wagons.len(), MAX_WAGONS);
    assert_eq!(slots(&w, ActorKind::Wagon).len(), MAX_WAGONS);
}

// Signers, the vault door and iron gates.

/// A floor (row 20), signers at columns 10 and 16, the vault door at column 30 with
/// rock over it.
fn bank() -> &'static Level {
    map(
        48,
        24,
        &[(0, 20, 48, 4), (28, 0, 5, 12)],
        &[(3, 19, b'P'), (10, 19, b'?'), (16, 12, b'?'), (30, 19, b']')],
        &[],
        false,
    )
}

#[test]
fn signers_sign_once_and_the_vault_opens_when_all_have() {
    let mut w = start(bank());
    let (s, v) = (slots(&w, ActorKind::Signer), slots(&w, ActorKind::Vault)[0]);
    assert_eq!(w.actors[v].rect(), Rect::new(30 * TILE - 4, 12 * TILE, 16, 64));
    let low = *s.iter().max_by_key(|&&i| w.actors[i].rect().y).unwrap();
    let high = s.iter().copied().find(|&i| i != low).unwrap();
    assert_eq!(w.actors[low].rect(), Rect::new(10 * TILE - 3, 20 * TILE - 28, 14, 28));
    assert_eq!(w.signed(), (0, 2));
    let events = fire(&mut w, 0, 30);
    assert!(events.contains(Events::SIGN) && !events.contains(Events::VAULT));
    assert_eq!((w.signed(), shots_in_flight(&w)), ((1, 2), 0));
    assert!(w.actors[low].state == state::LIT && w.taken().contains(low));
    // Signed, it only soaks up shots: beams too.
    let events = fire(&mut w, 0, 30);
    assert!(!events.contains(Events::SIGN) && shots_in_flight(&w) == 0);
    hold(&mut w, keys::B, CHARGE_FRAMES as usize + 1);
    let events = hold(&mut w, 0, 12);
    assert!(events.contains(Events::BEAM) && !events.contains(Events::SIGN) && shots_in_flight(&w) == 0);
    // The door holds.
    stand_on_tile(&mut w, 24, 19);
    hold(&mut w, keys::RIGHT, 60);
    assert!(w.player.body.rect().right() <= w.actors[v].rect().x, "shut");
    // The second signature opens it, once.
    let r = w.actors[high].rect();
    stand_on_tile(&mut w, 22, 19);
    let events = shot_at(&mut w, ShotKind::Bolt, r.centre_x(), r.centre_y());
    assert!(events.contains(Events::SIGN) && events.contains(Events::VAULT));
    assert_eq!((w.actors[v].state, w.actors[v].timer), (state::LIT, 0));
    let events = hold(&mut w, 0, 50);
    assert!(!events.contains(Events::VAULT), "once");
    assert_eq!(w.actors[v].timer, 50, "counting the frames it has been open");
    hold(&mut w, keys::RIGHT, 80);
    assert!(w.player.body.rect().x > w.actors[v].rect().right(), "through");
    // After a respawn it stands open, with nothing to see move.
    w.respawn(&mut Events::default());
    assert_eq!((w.actors[v].state, w.actors[v].timer), (state::LIT, u16::MAX));
    assert!(!hold(&mut w, 0, 5).contains(Events::VAULT));
}

#[test]
fn walking_up_to_a_console_and_firing_signs_it() {
    // Right in front of it, a step to either side, facing it or not quite.
    for (offset, aim) in [(0, 0), (0, keys::UP), (-4, 0), (4, 0), (-9, 0), (-20, 0)] {
        let mut w = start(bank());
        stand(&mut w, 10 * TILE + 4 + offset, 20 * TILE);
        hold(&mut w, 0, 2);
        let events = fire(&mut w, aim, 20);
        assert!(events.contains(Events::SIGN), "from {offset} px, aim {aim}");
    }
}

#[test]
fn a_vault_without_signers_stays_shut() {
    let mut w = start(map(24, 12, &[(0, 10, 24, 2)], &[(3, 9, b'P'), (12, 9, b']')], &[], false));
    let events = hold(&mut w, keys::RIGHT, 80);
    assert!(!events.contains(Events::VAULT) && w.player.body.rect().right() <= w.actors[slots(&w, ActorKind::Vault)[0]].rect().x);
}

/// A corridor (floor row 20, ceiling row 16) with an iron gate of channel 2 at column
/// 20; `wall` rock hard against its left, if asked.
fn corridor(wall: bool) -> &'static Level {
    let mut rock = std::vec![(0, 20, 48, 4), (0, 12, 48, 4)];
    if wall {
        rock.push((16, 16, 3, 4));
    }
    map(48, 24, &rock, &[(3, 19, b'P'), (20, 19, b'['), (40, 19, b'!')], &[lever(20, 19, 2), lever(40, 19, 2)], false)
}

#[test]
fn an_iron_gate_is_open_exactly_while_its_channel_is_on() {
    let mut w = start(corridor(false));
    let g = slots(&w, ActorKind::IronGate)[0];
    assert_eq!(w.actors[g].rect(), Rect::new(20 * TILE - 4, 16 * TILE, 16, 32));
    assert_eq!((w.actors[g].state, w.actors[g].timer), (state::IDLE, u16::MAX));
    stand_on_tile(&mut w, 14, 19);
    hold(&mut w, keys::RIGHT, 60);
    assert!(w.player.body.rect().right() <= w.actors[g].rect().x);
    let l = w.actors[slots(&w, ActorKind::Lever)[0]].rect();
    w.camera_x = 160;
    shot_at(&mut w, ShotKind::Bolt, l.centre_x(), l.centre_y());
    assert_eq!((w.actors[g].state, w.actors[g].timer), (state::LIT, 0), "open the same frame");
    hold(&mut w, keys::RIGHT, 80);
    assert!(w.player.body.rect().x > w.actors[g].rect().right());
    assert!(!w.taken().contains(g), "not saved: the lever is");
    hold(&mut w, 0, 1);
    shot_at(&mut w, ShotKind::Bolt, l.centre_x(), l.centre_y());
    assert_eq!(w.actors[g].state, state::IDLE);
    hold(&mut w, keys::LEFT, 80);
    assert!(w.player.body.rect().x >= w.actors[g].rect().right(), "shut again");
}

#[test]
fn a_gate_shutting_on_the_wassie_lets_it_out_the_nearer_side_but_never_into_rock() {
    for (wall, x, out_left) in [(false, 20 * TILE, true), (false, 20 * TILE + 8, false), (true, 20 * TILE, false), (true, 20 * TILE + 8, false)] {
        let mut w = start(corridor(wall));
        let g = slots(&w, ActorKind::IronGate)[0];
        set_channel(&mut w, 2, true);
        hold(&mut w, 0, 1);
        stand(&mut w, x, 20 * TILE);
        hold(&mut w, 0, 2);
        let gate = w.actors[g].rect();
        assert!(w.player.body.rect().overlaps(&gate), "standing in the gateway");
        let l = w.actors[slots(&w, ActorKind::Lever)[0]].rect();
        w.camera_x = 160;
        shot_at(&mut w, ShotKind::Bolt, l.centre_x(), l.centre_y());
        let r = w.player.body.rect();
        assert!(!r.overlaps(&gate), "wall {wall} at {x}: pushed out the very frame it shut");
        assert_eq!(r.right() <= gate.x, out_left, "wall {wall} at {x}: {r:?}");
        assert!(!in_rock(&w));
        hold(&mut w, 0, 20);
        assert!(!w.player.body.rect().overlaps(&gate) && !in_rock(&w));
    }
}

#[test]
fn a_respawn_snaps_the_machinery_to_where_the_levers_have_it() {
    let level = map(
        80,
        24,
        &[(0, 22, 80, 2)],
        &[(3, 21, b'P'), (20, 10, b'_'), (50, 10, b'_'), (30, 21, b'['), (3, 5, b'!')],
        &[wagon(20, 10, 1, 40, 4), wagon(50, 10, 0, 16, 0), lever(30, 21, 1), lever(3, 5, 1)],
        false,
    );
    let mut w = start(level);
    let g = slots(&w, ActorKind::IronGate)[0];
    set_channel(&mut w, 1, true);
    hold(&mut w, 0, 130);
    assert!(!w.wagon_settled(0) && deck(&w, 1) != Rect::new(49 * TILE, 10 * TILE, 32, 8), "both under way");
    w.respawn(&mut Events::default());
    assert!(w.channel_on(1), "the lever stays thrown");
    assert_eq!(deck(&w, 0), Rect::new(59 * TILE, 14 * TILE, 32, 8), "at its far end");
    assert_eq!(deck(&w, 1), Rect::new(49 * TILE, 10 * TILE, 32, 8), "the shuttle home");
    for (i, wagon) in w.wagons.iter().enumerate() {
        assert!(!wagon.moving(), "wagon {i}");
        assert_eq!(w.actors[wagon.slot as usize].rect(), wagon.deck());
    }
    assert_eq!((w.actors[g].state, w.actors[g].timer), (state::LIT, u16::MAX));
    set_channel(&mut w, 1, false);
    w.respawn(&mut Events::default());
    assert_eq!(deck(&w, 0), Rect::new(19 * TILE, 10 * TILE, 32, 8), "home");
    assert_eq!(w.actors[g].state, state::IDLE);
}

#[test]
fn a_resumed_run_finds_levers_signers_and_doors_as_it_left_them() {
    let level = map(
        80,
        24,
        &[(0, 22, 80, 2)],
        &[(3, 21, b'P'), (20, 10, b'_'), (30, 21, b'['), (3, 5, b'!'), (10, 21, b'?'), (60, 21, b']')],
        &[wagon(20, 10, 1, 16, 4), lever(30, 21, 1), lever(3, 5, 1)],
        false,
    );
    let mut w = start(level);
    for kind in [ActorKind::Signer, ActorKind::Lever] {
        let i = slots(&w, kind)[0];
        let r = w.actors[i].rect();
        w.camera_x = 0;
        w.camera_y = 0;
        shot_at(&mut w, ShotKind::Bolt, r.centre_x(), r.centre_y());
    }
    assert!(w.channel_on(1) && w.signed() == (1, 1));
    let progress = Progress { checkpoint: Some((3, 21)), taken: w.taken(), ..Progress::default() };
    let mut again = start(level);
    again.restore(&progress);
    assert!(again.channel_on(1) && again.signed() == (1, 1));
    assert_eq!(deck(&again, 0), Rect::new(35 * TILE, 14 * TILE, 32, 8));
    for kind in [ActorKind::IronGate, ActorKind::Vault] {
        let a = &again.actors[slots(&again, kind)[0]];
        assert_eq!((a.state, a.timer), (state::LIT, u16::MAX), "{kind:?}");
    }
    let events = hold(&mut again, 0, 10);
    assert!(!events.contains(Events::VAULT) && !events.contains(Events::SIGN) && !events.contains(Events::SWITCH));
}

// Forgiving rules.

/// A floor (row 20): two bricks stacked at column 10, one alone at 16. The tests break
/// them with the wassie standing in view, then look from where they please.
fn yard(rest: bool) -> &'static Level {
    map(100, 32, &[(0, 20, 100, 12)], &[(60, 19, b'P'), (10, 19, b'1'), (10, 17, b'1'), (16, 19, b'1')], &[], rest)
}

fn block_at(w: &World, tx: i32, ty: i32) -> usize {
    w.blocks.at_px(tx * TILE + 4, ty * TILE + 4).expect("a block there")
}

/// Lets the world look over its blocks with the camera's top left at `(x, y)`.
fn regrow_seen_from(w: &mut World, x: i32, y: i32) {
    (w.camera_x, w.camera_y) = (x, y);
    w.frames = REGROW_EVERY;
    w.regrow();
}

fn whole(w: &World, b: usize) -> bool {
    let a = &w.actors[w.blocks.slots()[b] as usize];
    !w.blocks.is_broken(b) && !w.blocks.displaced(b) && a.alive && !a.killed && a.hp == a.kind.max_hp() && a.rect() == w.blocks.rect(b)
}

/// Breaks the block at tile `(tx, ty)` in view of the wassie, standing at column 3 or
/// as near as `watcher` says, and lets whatever stood on it land.
fn break_and_settle_by(w: &mut World, tx: i32, ty: i32, watcher: i32) -> usize {
    stand_on_tile(w, watcher, 19);
    let b = block_at(w, tx, ty);
    w.break_block(b, &mut Events::default());
    hold(w, 0, 40);
    b
}

fn break_and_settle(w: &mut World, tx: i32, ty: i32) -> usize {
    break_and_settle_by(w, tx, ty, 3)
}

#[test]
fn a_broken_stack_goes_back_together_once_off_screen() {
    let mut w = start(yard(true));
    let (bottom, top, alone) = (block_at(&w, 10, 19), block_at(&w, 10, 17), block_at(&w, 16, 19));
    break_and_settle(&mut w, 10, 19);
    assert_eq!(w.blocks.rect(top).y, 18 * TILE, "the top one came down");
    let slot = w.blocks.slots()[bottom] as usize;
    assert!(!w.taken().contains(slot), "a forgiving level doesn't save it");
    // Watched, or within the margin of the screen, nothing comes back.
    for x in [0, 96 + REGROW_MARGIN] {
        regrow_seen_from(&mut w, x, 40);
        assert!(w.blocks.is_broken(bottom) && w.blocks.displaced(top), "camera at {x}");
    }
    regrow_seen_from(&mut w, 96 + REGROW_MARGIN + 1, 40);
    assert!(whole(&w, bottom) && whole(&w, top) && whole(&w, alone));
    assert_eq!((w.blocks.rect(bottom).y, w.blocks.rect(top).y), (18 * TILE, 16 * TILE));
    let events = hold(&mut w, 0, 30);
    assert!(!events.contains(Events::BREAK) && whole(&w, bottom) && whole(&w, top), "and they stay put");
}

#[test]
fn a_stack_never_goes_back_in_part() {
    // Both broken; only the lower one is near the screen, so neither returns.
    let mut w = start(yard(true));
    let (bottom, top) = (block_at(&w, 10, 19), block_at(&w, 10, 17));
    break_and_settle(&mut w, 10, 19);
    w.break_block(top, &mut Events::default());
    // The screen's margin reaching up from below to the lower block's home alone.
    regrow_seen_from(&mut w, 0, 18 * TILE + REGROW_MARGIN + 1);
    assert!(w.blocks.is_broken(bottom) && w.blocks.is_broken(top), "nothing to rest the upper one on");
    // Only the upper one's home near the screen: the lower may return, the upper not.
    regrow_seen_from(&mut w, 0, 18 * TILE - REGROW_MARGIN - 1 - SCREEN_H);
    assert!(whole(&w, bottom) && w.blocks.is_broken(top));
    regrow_seen_from(&mut w, 400, 0);
    assert!(whole(&w, top));
    // The upper one fallen into the lower one's place, and the screen near its home: it
    // stays, so the lower one can't come back under it.
    let mut w = start(yard(true));
    break_and_settle(&mut w, 10, 19);
    regrow_seen_from(&mut w, 0, 18 * TILE - REGROW_MARGIN - 1 - SCREEN_H);
    assert!(w.blocks.is_broken(bottom) && w.blocks.rect(top).y == 18 * TILE);
}

#[test]
fn a_block_waits_while_the_wassie_stands_where_it_goes() {
    let mut w = start(yard(true));
    let alone = break_and_settle(&mut w, 16, 19);
    stand_on_tile(&mut w, 17, 19);
    regrow_seen_from(&mut w, 400, 0);
    assert!(w.player.body.rect().overlaps(&w.blocks.home(alone)));
    assert!(w.blocks.is_broken(alone));
    stand_on_tile(&mut w, 60, 19);
    regrow_seen_from(&mut w, 400, 0);
    assert!(whole(&w, alone));
}

#[test]
fn blocks_regrow_as_the_wassie_walks_away() {
    let mut w = start(yard(true));
    let (alone, top) = (break_and_settle(&mut w, 16, 19), block_at(&w, 10, 17));
    break_and_settle(&mut w, 10, 19);
    assert!(w.blocks.is_broken(alone));
    stand_on_tile(&mut w, 70, 19);
    hold(&mut w, 0, REGROW_EVERY as usize);
    assert!(whole(&w, alone) && whole(&w, top));
}

#[test]
fn other_levels_keep_their_broken_blocks() {
    let mut w = start(yard(false));
    let b = break_and_settle(&mut w, 16, 19);
    regrow_seen_from(&mut w, 400, 0);
    assert!(w.blocks.is_broken(b));
    assert!(w.taken().contains(w.blocks.slots()[b] as usize), "and save them");
    w.parts |= GEAR_SHIELD;
    w.shield = 1;
    w.respawn(&mut Events::default());
    assert!(w.blocks.is_broken(b), "still broken after a respawn");
    assert_eq!(w.shield, 1, "and no refill");
}

#[test]
fn a_respawn_puts_the_blocks_back_and_refills_the_shield() {
    let mut w = start(yard(true));
    let (bottom, top, alone) = (block_at(&w, 10, 19), block_at(&w, 10, 17), block_at(&w, 16, 19));
    break_and_settle(&mut w, 10, 19);
    break_and_settle(&mut w, 16, 19);
    w.shield = 0;
    w.respawn(&mut Events::default());
    assert_eq!(w.shield, 0, "none to refill without the shield");
    assert!(whole(&w, bottom) && whole(&w, top) && whole(&w, alone), "all home, however near");
    w.parts |= GEAR_SHIELD;
    w.shield = 1;
    w.respawn(&mut Events::default());
    assert_eq!(w.shield, SHIELD_MAX);
}

/// A hostage at column 20 with a brick in its cell (column 23), and a brick well away.
fn jail() -> &'static Level {
    map(100, 32, &[(0, 20, 100, 12)], &[(60, 19, b'P'), (20, 19, b'5'), (23, 19, b'1'), (40, 19, b'1')], &[], true)
}

#[test]
fn a_freed_hostages_cell_stays_broken_open() {
    let mut w = start(jail());
    let (cell, away) = (block_at(&w, 23, 19), block_at(&w, 40, 19));
    // While it is held, its cell comes back like any other.
    break_and_settle_by(&mut w, 23, 19, 30);
    regrow_seen_from(&mut w, 500, 0);
    assert!(whole(&w, cell));
    // Free, it stays open: off screen, and after a respawn.
    let h = slots(&w, ActorKind::Hostage)[0];
    w.actors[h].state = state::LIT;
    break_and_settle_by(&mut w, 23, 19, 30);
    break_and_settle_by(&mut w, 40, 19, 30);
    assert!(w.blocks.is_broken(cell) && w.blocks.is_broken(away));
    regrow_seen_from(&mut w, 500, 0);
    assert!(w.blocks.is_broken(cell) && whole(&w, away));
    break_and_settle_by(&mut w, 40, 19, 30);
    assert!(w.blocks.is_broken(away));
    w.respawn(&mut Events::default());
    assert!(w.blocks.is_broken(cell) && whole(&w, away));
    // And a resumed run, which saved no blocks, opens it again.
    let progress = Progress { checkpoint: Some((60, 19)), taken: w.taken(), ..Progress::default() };
    assert!(!progress.taken.contains(w.blocks.slots()[cell] as usize));
    let mut again = start(jail());
    again.restore(&progress);
    assert!(again.blocks.is_broken(cell) && whole(&again, away));
    // A run saved before it was freed finds the cell shut.
    let mut early = start(jail());
    early.restore(&Progress { checkpoint: Some((60, 19)), ..Progress::default() });
    assert!(whole(&early, cell));
}

#[test]
fn in_a_forgiving_level_any_beacon_is_come_back_to_and_refills_the_shield() {
    for rest in [true, false] {
        let level = map(100, 12, &[(0, 10, 100, 2)], &[(3, 9, b'P'), (10, 9, b'C'), (30, 9, b'C')], &[], rest);
        let mut w = start(level);
        w.parts |= GEAR_SHIELD;
        let walk = |w: &mut World, keys: u16, to: i32| {
            let mut events = Events::default();
            for _ in 0..300 {
                if (w.player.body.rect().centre_x() - to).abs() <= 2 {
                    break;
                }
                events.insert(w.step(&Input::from_keys(keys, keys)));
            }
            events
        };
        w.shield = 2;
        let events = walk(&mut w, keys::RIGHT, 10 * TILE + 4);
        assert!(events.contains(Events::CHECKPOINT));
        assert_eq!((w.checkpoint, w.checkpoints_lit), ((10, 9), 1));
        assert_eq!(w.shield, if rest { SHIELD_MAX } else { 2 }, "lighting it, rest {rest}");
        // Staying on it does nothing more.
        w.shield = 3;
        assert_eq!(hold(&mut w, 0, 20), Events::default());
        assert_eq!(w.shield, 3);
        walk(&mut w, keys::RIGHT, 30 * TILE + 4);
        assert_eq!((w.checkpoint, w.checkpoints_lit), ((30, 9), 2));
        hold(&mut w, 0, 20);
        w.shield = 1;
        // Back past the first.
        let events = walk(&mut w, keys::LEFT, 5 * TILE);
        assert_eq!(events, Events::default(), "quietly: no sound, no save");
        assert_eq!(w.checkpoints_lit, 2);
        assert_eq!(w.checkpoint, if rest { (10, 9) } else { (30, 9) });
        assert_eq!(w.shield, if rest { SHIELD_MAX } else { 1 });
    }
}
