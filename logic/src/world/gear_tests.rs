//! Sol City's mechanics on little test maps: doorways, the Cannonball slam, the Bass
//! Cannon, the blocks that stay broken, picking the gear up, and the arena's east edge.

extern crate std;

use std::{boxed::Box, string::String, vec::Vec};

use super::*;
use crate::{
    block::BLOCK,
    boss::BossState,
    enemy::state,
    level::{BossKind, Door},
    player::POUND_HANG_FRAMES,
};

/// A test map of `w` by `h` tiles of air, with `rock` rectangles (col, row, width,
/// height) and `markers` (col, row, character).
fn map(w: usize, h: usize, rock: &[(usize, usize, usize, usize)], markers: &[(usize, usize, u8)]) -> Level {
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
    Level { rows: Vec::leak(rows), explore: true, ..Level::BASE }
}

/// Another of the same map, to start a fresh world on.
fn level_copy(level: &Level) -> Level {
    Level { rows: level.rows, explore: true, ..Level::BASE }
}

fn start(level: Level) -> World {
    World::with_level(Box::leak(Box::new(level)), 0, Difficulty::Normal)
}

/// A flat floor under row 19, 60 tiles wide, with `markers` and the start at column 3.
fn floor(markers: &[(usize, usize, u8)]) -> Level {
    let mut all = std::vec![(3, 19, b'P')];
    all.extend_from_slice(markers);
    map(60, 24, &[(0, 20, 60, 4)], &all)
}

fn hold(w: &mut World, held: u16, frames: usize) -> Events {
    let mut events = Events::default();
    for _ in 0..frames {
        events.insert(w.step(&Input::from_keys(held, held)));
    }
    events
}

/// A fresh press of `key`.
fn tap(w: &mut World, key: u16) -> Events {
    w.step(&Input::from_keys(key, 0))
}

/// Stands the wassie with its middle at pixel column `x` and its feet at pixel row
/// `feet`, the camera on it.
fn stand(w: &mut World, x: i32, feet: i32) {
    let body = Body { x_fx: (x - PLAYER_W / 2) * FX, y_fx: (feet - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
    w.player = Player::new(body);
    w.snap_camera();
}

fn slots(w: &World, kind: ActorKind) -> Vec<usize> {
    (0..w.placed_actors().len()).filter(|&i| w.actors[i].kind == kind).collect()
}

fn first(w: &World, kind: ActorKind) -> usize {
    slots(w, kind)[0]
}

/// The wassie takes the gear of `kind`, wherever it lies.
fn take(w: &mut World, kind: ActorKind) {
    let i = first(w, kind);
    w.actors[i].alive = false;
    w.actors[i].killed = true;
}

/// The block whose home's top-left tile is `(col, row)`.
fn block(w: &World, col: i32, row: i32) -> usize {
    (0..w.blocks.len())
        .find(|&b| (w.blocks.home(b).x, w.blocks.home(b).y) == (col * TILE, row * TILE))
        .unwrap_or_else(|| panic!("no block at home at ({col},{row})"))
}

fn broken(w: &World, col: i32, row: i32) -> bool {
    w.blocks.is_broken(block(w, col, row))
}

fn fx_count(w: &World, kind: FxKind) -> usize {
    w.fx.active().filter(|f| f.kind == kind).count()
}

/// In the air with its middle at `x` and its feet at `feet`, Down and A, and on until
/// the slam is over.
fn slam(w: &mut World, x: i32, feet: i32) -> Events {
    stand(w, x, feet);
    w.player.grounded = false;
    let mut events = w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
    assert!(events.contains(Events::POUND) && w.player.state == PlayerState::Pound);
    for _ in 0..200 {
        if !w.player.pounding() {
            return events;
        }
        events.insert(w.step(&Input::default()));
    }
    panic!("still slamming at {:?}", w.player.body.rect());
}

/// Fires a shot of `kind` appearing at `(x, y)`, all but at rest, so that it strikes
/// there on the next frame.
fn shot_into(w: &mut World, kind: ShotKind, x: i32, y: i32) -> Events {
    assert!(shot::spawn(&mut w.shots, kind, x, y, 1, 0));
    w.step(&Input::default())
}

/// The middle of block `b`, struck by a shot of `kind`.
fn strike(w: &mut World, kind: ShotKind, b: usize) -> Events {
    let r = w.blocks.rect(b);
    shot_into(w, kind, r.centre_x(), r.centre_y())
}

// Doorways.

fn door(col: i32, row: i32, link: u8) -> Door {
    Door { col, row, x: col * TILE, link, look: DoorLook::Club }
}

/// Two floors far apart, a doorway on each: at column 10 of the upper and column 90 of
/// the lower.
fn doors(extra: &[(usize, usize, u8)]) -> Level {
    let mut markers = std::vec![(3, 19, b'P'), (10, 19, b'@'), (90, 59, b'@')];
    markers.extend_from_slice(extra);
    let level = map(120, 64, &[(0, 20, 120, 2), (0, 60, 120, 4)], &markers);
    Level { doors: Box::leak(Box::new([door(10, 19, 3), door(90, 59, 3)])), ..level }
}

/// The wassie in front of the upper doorway, a frame in.
fn at_door(extra: &[(usize, usize, u8)]) -> World {
    let mut w = start(doors(extra));
    stand(&mut w, 10 * TILE, 20 * TILE);
    w.step(&Input::default());
    w
}

#[test]
fn a_doorway_stands_where_its_wiring_says_and_knows_its_partner() {
    let w = start(doors(&[]));
    let d = slots(&w, ActorKind::Door);
    assert_eq!(w.actors[d[0]].rect(), Rect::new(10 * TILE - 8, 20 * TILE - 32, 16, 32), "centred on its x");
    assert_eq!((w.actors[d[0]].channel, w.door_partner(d[0]), w.door_partner(d[1])), (3, Some(d[1]), Some(d[0])));
    assert_eq!(w.door_look(d[0]), DoorLook::Club);
    assert_eq!(w.door_partner(0).filter(|_| w.actors[0].kind != ActorKind::Door), None);
    // Unwired, it leads nowhere.
    let mut unwired = start(Level { doors: &[], ..doors(&[]) });
    stand(&mut unwired, 10 * TILE + 4, 20 * TILE);
    unwired.step(&Input::default());
    assert_eq!(unwired.door_prompt(), None);
    assert!(!tap(&mut unwired, keys::UP).contains(Events::DOOR));
}

#[test]
fn up_at_a_doorway_fades_out_moves_across_in_the_dark_and_fades_back_in() {
    let mut w = at_door(&[(40, 19, b'x')]);
    let d = slots(&w, ActorKind::Door);
    assert_eq!(w.door_prompt(), Some((10 * TILE, 16 * TILE - 4)));
    assert_eq!(w.up_prompt(), None, "kept apart, so the route bot leaves doors be");
    assert_eq!((w.door_fade(), w.door_passage()), (0, None));
    // A shot in flight, and the dino ambling.
    assert!(shot::spawn(&mut w.shots, ShotKind::Bolt, 8 * TILE, 40, -4 * FX, 0));
    w.player.facing = -1;
    let dino = w.actors[first(&w, ActorKind::Dino)];
    let events = tap(&mut w, keys::UP);
    assert!(events.contains(Events::DOOR));
    assert_eq!(w.door_passage(), Some(DoorPassage { from: d[0] as u8, to: d[1] as u8, timer: 0 }));
    assert_eq!(w.door_prompt(), None);
    assert!(w.door_open(d[0]) && w.door_open(d[1]));
    let was = w.player.body.rect();
    let mut fades = std::vec![w.door_fade()];
    for t in 1..=DOOR_FRAMES {
        // Up and A pressed on the way change nothing.
        let events = w.step(&Input::from_keys(keys::UP | keys::A | keys::LEFT, 0));
        assert_eq!(events, Events::default(), "frame {t}");
        fades.push(w.door_fade());
        assert_eq!(w.actors[first(&w, ActorKind::Dino)].body, dino.body, "the world waits");
        let r = w.player.body.rect();
        if t < DOOR_FADE_FRAMES {
            assert_eq!(r, was, "still going in at frame {t}");
            assert_eq!(shots_in_flight(&w), 1);
        } else {
            assert_eq!((r.centre_x(), r.bottom()), (90 * TILE, 60 * TILE), "out of the other at frame {t}");
            assert_eq!(shots_in_flight(&w), 0);
            let seen = r.x >= w.camera_x && r.right() <= w.camera_x + SCREEN_W && r.y >= w.camera_y && r.bottom() <= w.camera_y + SCREEN_H;
            assert!(seen, "the camera went at once: {r:?} from ({}, {})", w.camera_x, w.camera_y);
        }
    }
    let rising: Vec<u8> = (0..=12u16).map(|t| (t * 16 / 12) as u8).collect();
    assert_eq!(fades[..13], rising[..]);
    assert!(fades[12..=24].iter().all(|&f| f == 16), "black while it moves: {fades:?}");
    let falling: Vec<u8> = rising.iter().rev().copied().collect();
    assert_eq!(fades[24..], falling[..]);
    assert_eq!((w.door_passage(), w.player.state, w.player.facing), (None, PlayerState::Idle, -1));
    assert!(!w.door_open(d[0]));
}

fn shots_in_flight(w: &World) -> usize {
    w.shots.iter().filter(|s| s.active).count()
}

#[test]
fn up_held_on_the_way_out_does_not_go_straight_back() {
    let mut w = at_door(&[]);
    tap(&mut w, keys::UP);
    // Held all the way through, and long after.
    let events = hold(&mut w, keys::UP, DOOR_FRAMES as usize + 90);
    assert!(!events.contains(Events::DOOR));
    assert_eq!(w.player.body.rect().bottom(), 60 * TILE);
    assert!(w.door_prompt().is_some(), "it could go back");
    w.step(&Input::default());
    assert!(tap(&mut w, keys::UP).contains(Events::DOOR), "with a new press");
    hold(&mut w, 0, DOOR_FRAMES as usize);
    assert_eq!((w.player.body.rect().centre_x(), w.player.body.rect().bottom()), (10 * TILE, 20 * TILE));
}

#[test]
fn a_doorway_needs_the_wassie_on_its_feet_close_by_and_free_to_go() {
    let refuses = |w: &mut World, what: &str| {
        assert_eq!(w.door_prompt(), None, "{what}");
        assert!(!tap(w, keys::UP).contains(Events::DOOR), "{what}");
        assert_eq!(w.door_passage(), None, "{what}");
    };
    // Eight pixels off is near enough, nine isn't.
    for (off, near) in [(8, true), (-8, true), (9, false), (-9, false)] {
        let mut w = start(doors(&[]));
        stand(&mut w, 10 * TILE + off, 20 * TILE);
        w.step(&Input::default());
        assert_eq!(w.door_prompt().is_some(), near, "{off} px off");
    }
    let mut w = at_door(&[]);
    w.player.body.y_fx -= 12 * FX;
    w.player.grounded = false;
    refuses(&mut w, "in the air");
    let mut w = at_door(&[]);
    w.player.hurt = 5;
    refuses(&mut w, "reeling from a hit");
    let mut w = at_door(&[]);
    w.arena = true;
    refuses(&mut w, "in a boss's arena");
    let mut w = at_door(&[]);
    w.npc_due = Some(0);
    refuses(&mut w, "about to talk");
    let mut w = at_door(&[]);
    w.walk_in = true;
    assert_eq!(w.door_prompt(), None, "walking into the portal");
    // With the feet planted, Up aims.
    let mut w = at_door(&[]);
    assert!(!w.step(&Input::from_keys(keys::L | keys::UP, keys::L)).contains(Events::DOOR));
    assert_eq!(w.player.aim, Aim::Up);
    // A terminal in the doorway takes the Up first.
    let mut w = at_door(&[(11, 19, b'E')]);
    assert!(w.up_prompt().is_some());
    assert_eq!(w.door_prompt(), None);
    let events = tap(&mut w, keys::UP);
    assert!(events.contains(Events::POWER) && !events.contains(Events::DOOR));
    assert!(w.door_prompt().is_some(), "and then the door");
}

#[test]
fn a_blockade_bot_jams_its_doorway_until_slammed() {
    let mut w = at_door(&[(11, 19, b'm'), (50, 19, b'<')]);
    w.god = true;
    w.step(&Input::default());
    assert_eq!(w.door_prompt(), None);
    assert!(!tap(&mut w, keys::UP).contains(Events::DOOR));
    take(&mut w, ActorKind::GearCannonball);
    let events = slam(&mut w, 11 * TILE + 4, 14 * TILE);
    assert!(events.contains(Events::ENEMY_DOWN));
    stand(&mut w, 10 * TILE, 20 * TILE);
    hold(&mut w, 0, 2);
    assert!(w.door_prompt().is_some(), "the way is clear");
}

#[test]
fn a_crate_on_the_far_doorstep_is_knocked_apart_but_chrome_there_bars_the_way() {
    let mut w = at_door(&[(89, 59, b'u')]);
    assert!(w.door_prompt().is_some());
    tap(&mut w, keys::UP);
    let events = hold(&mut w, 0, DOOR_FRAMES as usize);
    assert!(events.contains(Events::BREAK) && w.blocks.is_broken(0));
    for c in [b')', b'(', b'0'] {
        let mut w = at_door(&[(89, 59, c)]);
        assert_eq!(w.door_prompt(), None, "{}", c as char);
        assert!(!tap(&mut w, keys::UP).contains(Events::DOOR));
        w.break_block(0, &mut Events::default());
        assert!(w.door_prompt().is_some(), "{} gone", c as char);
    }
}

// The Cannonball.

/// A floor with the Cannonball lying at column 50, and `markers`.
fn pound_hall(markers: &[(usize, usize, u8)]) -> World {
    let mut all = std::vec![(50, 19, b'<')];
    all.extend_from_slice(markers);
    let mut w = start(floor(&all));
    take(&mut w, ActorKind::GearCannonball);
    w
}

#[test]
fn only_the_gear_gives_the_slam() {
    let mut w = start(floor(&[(50, 19, b'<')]));
    assert!(!w.has_pound());
    stand(&mut w, 100, 100);
    w.player.grounded = false;
    assert!(!w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN)).contains(Events::POUND));
    take(&mut w, ActorKind::GearCannonball);
    assert!(w.has_pound() && !w.has_bass());
    slam(&mut w, 100, 100);
}

#[test]
fn a_slam_hangs_drops_and_lands_on_rock_with_a_shockwave() {
    let mut w = pound_hall(&[]);
    stand(&mut w, 100, 100);
    w.player.grounded = false;
    w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
    for _ in 1..POUND_HANG_FRAMES {
        w.step(&Input::default());
    }
    assert_eq!(w.player.body.rect().bottom(), 100);
    // No shooting while at it.
    let events = w.step(&Input::from_keys(keys::B, 0));
    assert!(!events.contains(Events::SHOOT));
    assert_eq!(w.player.body.rect().bottom(), 106);
    let mut events = hold(&mut w, 0, 12);
    assert!(events.contains(Events::POUND_LAND) && !events.contains(Events::LAND) && !events.contains(Events::BREAK));
    assert_eq!((w.player.body.rect().bottom(), w.player.pounding(), w.player.grounded), (160, false, true));
    events = hold(&mut w, 0, 20);
    assert!(!events.contains(Events::POUND_LAND), "once");
    assert_eq!(fx_count(&w, FxKind::Shock), 0, "it has faded");
    let mut w = pound_hall(&[]);
    slam(&mut w, 100, 100);
    assert!(w.shake >= 8 && fx_count(&w, FxKind::Shock) == 1);
    assert_eq!(w.player.land, LAND_FRAMES);
}

#[test]
fn a_slam_goes_through_every_floor_of_blocks_it_can_break() {
    // Brick on cracked on sand on a crate, in a column on the floor.
    let mut w = pound_hall(&[(20, 19, b'u'), (20, 17, b'n'), (20, 15, b'('), (20, 13, b'1')]);
    let events = slam(&mut w, 21 * TILE, 8 * TILE);
    assert!(events.contains(Events::BREAK) && events.contains(Events::POUND_LAND) && !events.contains(Events::HIT));
    assert!((0..4).all(|b| w.blocks.is_broken(b)), "all four");
    assert_eq!((w.player.body.rect().bottom(), w.player.hp), (160, MAX_HP));
    // Every look it breaks, and across two at once.
    for c in [b'n', b'u', b'y', b'1', b'2', b'9', b'('] {
        let mut w = pound_hall(&[(20, 19, c), (22, 19, c)]);
        slam(&mut w, 22 * TILE, 12 * TILE);
        assert!(w.blocks.is_broken(0) && w.blocks.is_broken(1), "{}", c as char);
        assert_eq!(w.player.body.rect().bottom(), 160);
    }
}

#[test]
fn a_slam_ends_on_what_it_cannot_break() {
    // Plasma and chrome hold.
    for c in [b'0', b')'] {
        let mut w = pound_hall(&[(20, 19, c), (20, 17, b'n')]);
        let events = slam(&mut w, 21 * TILE, 10 * TILE);
        assert!(events.contains(Events::POUND_LAND));
        assert!(!broken(&w, 20, 18) && broken(&w, 20, 16), "{}: through the sand onto it", c as char);
        assert_eq!(w.player.body.rect().bottom(), 18 * TILE);
    }
    // Rock under one foot: the block under the other breaks, and the slam stops there.
    let level = map(60, 24, &[(0, 20, 60, 4), (22, 18, 3, 2)], &[(3, 19, b'P'), (50, 19, b'<'), (20, 19, b'n')]);
    let mut w = start(level);
    take(&mut w, ActorKind::GearCannonball);
    slam(&mut w, 22 * TILE, 12 * TILE);
    assert!(w.blocks.is_broken(0));
    assert_eq!(w.player.body.rect().bottom(), 18 * TILE, "on the rock");
    // A toe on the rock, no more than a few pixels: it slips off into the hole and on.
    for (over, through) in [(1, true), (POUND_SLIP, true), (POUND_SLIP + 1, false)] {
        // A two tile hole in a floor, plugged by a stack of blocks standing on a lower
        // floor.
        let markers = [(3, 19, b'P'), (50, 19, b'<'), (20, 21, b'n'), (20, 23, b'n'), (20, 25, b'n')];
        let level = map(60, 28, &[(0, 20, 20, 6), (22, 20, 38, 6), (0, 26, 60, 2)], &markers);
        for x in [20 * TILE + PLAYER_W / 2 - over, 22 * TILE - PLAYER_W / 2 + over] {
            let mut w = start(level_copy(&level));
            take(&mut w, ActorKind::GearCannonball);
            slam(&mut w, x, 14 * TILE);
            assert!(w.blocks.is_broken(0));
            let r = w.player.body.rect();
            assert_eq!(r.bottom(), if through { 26 * TILE } else { 20 * TILE }, "{over} px over, from {x}");
            if through {
                assert!(r.x >= 20 * TILE && r.right() <= 22 * TILE, "{r:?}");
            }
        }
    }
    // A plank.
    let mut w = pound_hall(&[(20, 14, b'='), (21, 14, b'='), (20, 19, b'n')]);
    slam(&mut w, 21 * TILE, 10 * TILE);
    assert_eq!(w.player.body.rect().bottom(), 14 * TILE);
    assert!(!w.blocks.is_broken(0));
    // A wagon's deck.
    let rig = Rig { col: 20, row: 14, channel: 1, dx: 0, dy: 0, look: WagonLook::Boat };
    let level = Level { rigs: Box::leak(Box::new([rig])), ..floor(&[(50, 19, b'<'), (20, 14, b'_')]) };
    let mut w = start(level);
    take(&mut w, ActorKind::GearCannonball);
    let events = slam(&mut w, 21 * TILE, 10 * TILE);
    assert!(events.contains(Events::POUND_LAND));
    assert_eq!(w.player.body.rect().bottom(), 14 * TILE);
    assert_eq!(w.riding(), Some(0));
}

#[test]
fn blocks_hold_against_a_slam_in_a_boss_fight_and_in_a_guarded_cell() {
    let mut w = pound_hall(&[(20, 19, b'(')]);
    w.arena = true;
    let events = slam(&mut w, 21 * TILE, 12 * TILE);
    assert!(events.contains(Events::POUND_LAND) && !events.contains(Events::BREAK));
    assert_eq!(w.player.body.rect().bottom(), 18 * TILE);
    // A hostage with its guard standing by the block.
    let mut w = pound_hall(&[(20, 19, b'n'), (24, 19, b'5'), (34, 19, b'z')]);
    w.god = true;
    assert!(w.guarded_hostage().is_some());
    slam(&mut w, 21 * TILE, 12 * TILE);
    assert!(!w.blocks.is_broken(0));
    let guard = first(&w, ActorKind::Cop);
    w.actors[guard].destroy();
    slam(&mut w, 21 * TILE, 12 * TILE);
    assert!(w.blocks.is_broken(0), "the guard gone, it breaks");
}

#[test]
fn a_slam_destroys_whatever_villain_it_comes_down_on_without_a_scratch() {
    for c in [b'x', b'm', b'g', b'b', b's', b'a', b'z', b'4', b'3'] {
        let mut w = pound_hall(&[(20, 19, c)]);
        let i = w.placed_actors().iter().position(|a| a.kind.is_enemy()).unwrap();
        w.actors[i].timer = 600;
        // The stalactite hangs: come down from over it.
        let kind = w.actors[i].kind;
        let r = w.actors[i].rect();
        let events = slam(&mut w, r.centre_x(), r.y - 20);
        assert!(!w.actors[i].alive && w.actors[i].killed, "{kind:?}");
        assert!(events.contains(Events::ENEMY_DOWN) && !events.contains(Events::HIT), "{kind:?}");
        assert_eq!((w.kills, w.player.hp), (1, MAX_HP), "{kind:?}");
        assert!(events.contains(Events::POUND_LAND), "{kind:?}: on through to the floor");
        assert_eq!(w.player.body.rect().bottom(), 160, "{kind:?}");
    }
}

#[test]
fn the_shockwave_hurts_villains_near_on_the_same_floor_and_no_blockade() {
    // Pixel columns: the wassie lands at 160.
    let mut w = pound_hall(&[(23, 19, b's'), (16, 19, b'x'), (30, 19, b's'), (22, 12, b'v')]);
    let near: Vec<usize> = slots(&w, ActorKind::Crawler);
    let dino = first(&w, ActorKind::Dino);
    for a in w.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
        a.timer = 600;
    }
    // Held still: the dino would amble.
    w.actors[dino].state = state::AIM;
    slam(&mut w, 160, 140);
    assert!(!w.actors[near[0]].alive, "two damage: a crawler is done");
    assert!(w.actors[near[1]].alive && w.actors[near[1]].hp == 2, "too far");
    assert_eq!(w.actors[dino].hp, 4 - SHOCKWAVE_DAMAGE);
    assert_eq!(w.actors[first(&w, ActorKind::Drone)].hp, 2, "up in the air");
    assert_eq!(w.kills, 1);
    let mut w = pound_hall(&[(23, 19, b'm')]);
    let events = slam(&mut w, 160, 140);
    let bot = first(&w, ActorKind::Blockade);
    assert!(w.actors[bot].alive && !events.contains(Events::ENEMY_DOWN), "only the slam itself breaks it");
}

/// A crab boss in an arena whose floor runs on east of it, awake and walking.
fn arena_level() -> Level {
    let level = map(80, 24, &[(0, 20, 80, 4)], &[(50, 19, b'P'), (0, 19, b'X'), (20, 19, b'B'), (70, 19, b'<')]);
    Level { boss: BossKind::Crab, ..level }
}

#[test]
fn a_slam_on_the_boss_takes_three_and_bounces_the_wassie() {
    let mut w = start(arena_level());
    take(&mut w, ActorKind::GearCannonball);
    stand(&mut w, 40, 160);
    w.step(&Input::default());
    assert!(w.arena);
    w.boss.state = BossState::Walk;
    w.boss.timer = 600;
    let boss = w.boss.rect();
    let hp = w.boss.hp;
    stand(&mut w, boss.centre_x(), boss.y - 4);
    w.player.grounded = false;
    let mut events = w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
    for _ in 0..POUND_HANG_FRAMES + 4 {
        if !w.player.pounding() {
            break;
        }
        events.insert(w.step(&Input::default()));
    }
    assert!(events.contains(Events::BOSS_HIT) && !events.contains(Events::HIT), "{events:?}");
    assert_eq!(w.boss.hp, hp - POUND_BOSS_DAMAGE);
    assert!(!w.player.pounding() && w.player.body.vy_fx < 0 && w.player.hp == MAX_HP);
    assert!(!events.contains(Events::POUND_LAND));
}

#[test]
fn the_arena_closes_only_on_a_wassie_inside_it_across() {
    let mut w = start(arena_level());
    // East of the arena, on its floor: nothing.
    for x in [30 * TILE + PLAYER_W / 2, 50 * TILE, 75 * TILE] {
        stand(&mut w, x, 160);
        let events = w.step(&Input::default());
        assert!(!w.arena && !events.contains(Events::BOSS_START), "at {x}");
    }
    // West of the line two tiles in: not yet.
    stand(&mut w, 2 * TILE - 1 + PLAYER_W / 2, 160);
    w.step(&Input::default());
    assert!(!w.arena);
    // The last pixel inside.
    stand(&mut w, 30 * TILE - 1 + PLAYER_W / 2, 160);
    assert!(w.step(&Input::default()).contains(Events::BOSS_START));
    assert!(w.arena);
}

// The Bass Cannon.

/// A floor with the Bass Cannon taken, and `markers`.
fn bass_hall(rock: &[(usize, usize, usize, usize)], markers: &[(usize, usize, u8)]) -> World {
    let mut all = std::vec![(3, 19, b'P'), (50, 19, b'>')];
    all.extend_from_slice(markers);
    let mut ground = std::vec![(0, 20, 60, 4)];
    ground.extend_from_slice(rock);
    let mut w = start(map(60, 24, &ground, &all));
    take(&mut w, ActorKind::GearBass);
    w
}

#[test]
fn the_bass_cannon_turns_the_charged_beam_into_a_sonic_boom() {
    for owned in [false, true] {
        let mut w = bass_hall(&[], &[(20, 19, b')')]);
        if !owned {
            let i = first(&w, ActorKind::GearBass);
            w.actors[i].alive = true;
            w.actors[i].killed = false;
        }
        assert_eq!(w.has_bass(), owned);
        stand(&mut w, 100, 160);
        hold(&mut w, keys::B, CHARGE_FRAMES as usize + 5);
        let mut events = w.step(&Input::from_keys(0, keys::B));
        assert!(events.contains(Events::BEAM));
        assert_eq!(events.contains(Events::BASS), owned);
        let kind = if owned { ShotKind::Bass } else { ShotKind::Beam };
        assert!(w.shots.iter().any(|s| s.active && s.kind == kind));
        events.insert(hold(&mut w, 0, 30));
        assert_eq!(w.blocks.is_broken(0), owned);
        assert_eq!(events.contains(Events::BOOM), owned);
        assert_eq!(events.contains(Events::BLOCKED), !owned);
    }
}

#[test]
fn bolts_and_plain_beams_clank_off_cracked_tiles_and_chrome() {
    for c in [b'(', b')'] {
        let mut w = bass_hall(&[], &[(20, 19, c)]);
        for _ in 0..6 {
            for kind in [ShotKind::Bolt, ShotKind::Beam] {
                let events = strike(&mut w, kind, 0);
                assert!(events.contains(Events::BLOCKED) && !events.contains(Events::BREAK), "{} {kind:?}", c as char);
            }
        }
        assert!(!w.blocks.is_broken(0));
    }
    // The Bass Cannon's clanks off cracked tiles and plasma too.
    for c in [b'(', b'0'] {
        let mut w = bass_hall(&[], &[(20, 19, c)]);
        let events = strike(&mut w, ShotKind::Bass, 0);
        assert!(events.contains(Events::BLOCKED) && !events.contains(Events::BOOM), "{}", c as char);
        assert!(!w.blocks.is_broken(0));
    }
}

#[test]
fn the_bass_cannon_breaks_any_other_block_outright_and_only_that_one() {
    for c in [b'n', b'u', b'y', b'1', b'2', b'9'] {
        // Chrome beside it stays: the boom spreads from chrome alone.
        let mut w = bass_hall(&[], &[(20, 19, c), (22, 19, b')')]);
        let events = strike(&mut w, ShotKind::Bass, 0);
        assert!(events.contains(Events::BOOM) && events.contains(Events::BREAK), "{}", c as char);
        assert!(broken(&w, 20, 18) && !broken(&w, 22, 18), "{}", c as char);
        assert_eq!(fx_count(&w, FxKind::Ring), 1);
    }
}

#[test]
fn a_sonic_boom_shatters_all_the_chrome_touching_what_it_hits() {
    // A stack of three on the floor, one beside it, one more beside that; one on a
    // ledge off the top one's corner; one past a block of sand.
    let wall = [
        (20, 19, b')'),
        (20, 17, b')'),
        (20, 15, b')'),
        (22, 19, b')'),
        (24, 19, b')'),
        (22, 13, b')'),
        (26, 19, b'n'),
        (28, 19, b')'),
    ];
    let mut w = bass_hall(&[(22, 14, 2, 1)], &wall);
    hold(&mut w, 0, 2);
    assert!((0..w.blocks.len()).all(|b| !w.blocks.displaced(b)));
    let top = block(&w, 20, 14);
    let events = strike(&mut w, ShotKind::Bass, top);
    assert!(events.contains(Events::BOOM));
    for (col, row) in [(20, 18), (20, 16), (20, 14), (22, 18), (24, 18)] {
        assert!(broken(&w, col, row), "({col},{row})");
    }
    assert!(!broken(&w, 22, 12), "corner to corner");
    assert!(!broken(&w, 26, 18) && !broken(&w, 28, 18), "past the sand");
    assert_eq!(fx_count(&w, FxKind::Ring), 5);
    assert!(w.shake >= 8);
}

#[test]
fn a_guarded_cells_chrome_holds_against_the_boom() {
    // Chrome in a row from well outside the cell into it.
    let mut w = bass_hall(&[], &[(12, 19, b')'), (14, 19, b')'), (16, 19, b')'), (21, 19, b'5'), (30, 19, b'z')]);
    w.god = true;
    assert!(w.guarded_hostage().is_some());
    strike(&mut w, ShotKind::Bass, 0);
    assert!(w.blocks.is_broken(0) && w.blocks.is_broken(1) && !w.blocks.is_broken(2), "the one in reach of the cell holds");
    let events = strike(&mut w, ShotKind::Bass, 2);
    assert!(events.contains(Events::BLOCKED) && !w.blocks.is_broken(2));
}

// Blocks broken for good.

/// A long forgiving floor: sand on a cracked tile at column 20, a cracked tile on sand
/// at column 30, chrome at column 40; both pieces of gear taken.
fn lasting_hall() -> World {
    let markers = [(3, 19, b'P'), (20, 19, b'('), (20, 17, b'n'), (30, 19, b'n'), (30, 17, b'('), (40, 19, b')'), (110, 19, b'<'), (112, 19, b'>')];
    let level = Level { rest: true, ..map(120, 24, &[(0, 20, 120, 4)], &markers) };
    let mut w = start(level);
    take(&mut w, ActorKind::GearCannonball);
    take(&mut w, ActorKind::GearBass);
    w
}

/// Far east, and long enough for everything off screen to grow back.
fn walk_away(w: &mut World) {
    stand(w, 100 * TILE, 160);
    hold(w, 0, 40);
}

#[test]
fn lasting_blocks_stay_broken_and_what_rested_on_them_rests_lower() {
    let mut w = lasting_hall();
    let (sand, cracked) = (block(&w, 20, 16), block(&w, 20, 18));
    slam(&mut w, 21 * TILE, 12 * TILE);
    assert!(w.blocks.is_broken(sand) && w.blocks.is_broken(cracked));
    let wall = block(&w, 40, 18);
    strike(&mut w, ShotKind::Bass, wall);
    walk_away(&mut w);
    assert!(!w.blocks.is_broken(sand), "the sand grows back");
    assert_eq!(w.blocks.rect(sand), Rect::new(20 * TILE, 18 * TILE, BLOCK, BLOCK), "on the floor now");
    assert!(w.blocks.is_broken(cracked) && w.blocks.is_broken(4), "the cracked tile and the chrome don't");
    // Shot away again, it grows back there again.
    stand(&mut w, 15 * TILE, 160);
    for _ in 0..2 {
        strike(&mut w, ShotKind::Bolt, sand);
    }
    assert!(w.blocks.is_broken(sand));
    walk_away(&mut w);
    assert!(!w.blocks.is_broken(sand) && !w.blocks.displaced(sand));
    // Nor does a knockout bring them back.
    w.player.hp = 0;
    w.die(1, &mut Events::default());
    let events = hold(&mut w, 0, 120);
    assert!(events.contains(Events::RESPAWN));
    assert!(w.blocks.is_broken(cracked) && w.blocks.is_broken(4));
    assert!(!w.blocks.is_broken(sand));
    assert_eq!(w.blocks.rect(sand).bottom(), 160);
    let actor = w.actors[w.blocks.slots()[cracked] as usize];
    assert!(!actor.alive && actor.killed);
}

#[test]
fn a_knockout_right_after_the_break_still_rests_the_rest_lower() {
    // No time for the regrowth to look: the respawn works the homes out itself.
    let mut w = lasting_hall();
    let (sand, cracked) = (block(&w, 20, 16), block(&w, 20, 18));
    w.frames = 1;
    w.break_block(cracked, &mut Events::default());
    w.respawn(&mut Events::default());
    assert!(w.blocks.is_broken(cracked));
    assert_eq!(w.blocks.rect(sand).bottom(), 160);
    assert!(!w.blocks.displaced(sand));
}

#[test]
fn a_saved_run_keeps_lasting_blocks_broken_and_grows_the_rest_back() {
    let mut w = lasting_hall();
    let (sand, cracked) = (block(&w, 20, 16), block(&w, 20, 18));
    slam(&mut w, 21 * TILE, 12 * TILE);
    strike(&mut w, ShotKind::Bass, 4);
    let taken = w.taken();
    for b in 0..w.blocks.len() {
        let saved = taken.contains(w.blocks.slots()[b] as usize);
        assert_eq!(saved, b == cracked || b == 4, "block {b}");
    }
    let progress = Progress { checkpoint: Some((3, 19)), taken, ..Progress::default() };
    let mut again = World::with_level(w.level, 0, Difficulty::Normal);
    again.restore(&progress);
    assert!(again.has_pound() && again.has_bass() && again.player.cannonball);
    assert!(again.blocks.is_broken(cracked) && again.blocks.is_broken(4));
    assert!(!again.blocks.is_broken(sand));
    assert_eq!(again.blocks.rect(sand), Rect::new(20 * TILE, 18 * TILE, BLOCK, BLOCK), "come down already");
    assert!(!again.blocks.displaced(sand));
    for b in [block(&again, 30, 18), block(&again, 30, 16)] {
        assert!(!again.blocks.is_broken(b) && !again.blocks.displaced(b));
    }
    // The same where the level isn't explored freely.
    let linear = Box::leak(Box::new(Level { explore: false, ..*w.level }));
    let mut again = World::with_level(linear, 0, Difficulty::Normal);
    again.restore(&progress);
    assert!(again.blocks.is_broken(cracked) && again.blocks.is_broken(4) && !again.blocks.is_broken(sand));
    // Played again from the start, everything is there and the gear is to be found.
    let fresh = World::with_level(w.level, 0, Difficulty::Normal);
    assert!(!fresh.has_pound() && !fresh.has_bass());
    assert!((0..fresh.blocks.len()).all(|b| !fresh.blocks.is_broken(b)));
}

#[test]
fn a_lasting_block_that_only_fell_goes_home_like_any_other() {
    let mut w = lasting_hall();
    let (sand, cracked) = (block(&w, 30, 18), block(&w, 30, 16));
    stand(&mut w, 25 * TILE, 160);
    for _ in 0..2 {
        strike(&mut w, ShotKind::Bolt, sand);
    }
    hold(&mut w, 0, 30);
    assert!(w.blocks.is_broken(sand) && !w.blocks.is_broken(cracked));
    assert_eq!(w.blocks.rect(cracked).bottom(), 160, "it came down");
    walk_away(&mut w);
    assert!(!w.blocks.is_broken(sand) && !w.blocks.displaced(sand) && !w.blocks.displaced(cracked));
}

#[test]
fn a_lasting_block_that_falls_out_of_the_map_is_gone_for_good() {
    // Sand half on a ledge over a pit, chrome on its other half.
    let markers = [(3, 19, b'P'), (29, 19, b'n'), (30, 17, b')')];
    let level = Level { rest: true, ..map(120, 24, &[(0, 20, 30, 4), (32, 20, 88, 4)], &markers) };
    let mut w = start(level);
    hold(&mut w, 0, 2);
    let (sand, chrome) = (block(&w, 29, 18), block(&w, 30, 16));
    stand(&mut w, 25 * TILE, 160);
    for _ in 0..2 {
        strike(&mut w, ShotKind::Bolt, sand);
    }
    hold(&mut w, 0, 60);
    let slot = w.blocks.slots()[chrome] as usize;
    assert!(w.blocks.is_broken(chrome) && w.actors[slot].killed && w.taken().contains(slot));
    walk_away(&mut w);
    assert!(w.blocks.is_broken(chrome) && !w.blocks.is_broken(sand));
}

// Gear.

#[test]
fn touching_the_gear_takes_it_and_says_so() {
    for (c, bass) in [(b'<', false), (b'>', true)] {
        let mut w = start(floor(&[(8, 19, c)]));
        assert!(!w.has_pound() && !w.has_bass());
        let events = hold(&mut w, keys::RIGHT, 40);
        assert!(events.contains(Events::GEAR) && events.contains(Events::ABILITY) && !events.contains(Events::CHECKPOINT));
        assert_eq!((w.has_pound(), w.has_bass()), (!bass, bass));
        assert_eq!(w.player.cannonball, !bass);
        let slot = w.placed_actors().iter().position(|a| a.kind.is_pickup()).unwrap();
        assert!(w.taken().contains(slot));
        // A knockout keeps it.
        w.respawn(&mut Events::default());
        assert_eq!((w.has_pound(), w.has_bass()), (!bass, bass));
        assert_eq!(w.player.cannonball, !bass);
        // And a saved run.
        let progress = Progress { checkpoint: Some((3, 19)), taken: w.taken(), ..Progress::default() };
        let mut again = World::with_level(w.level, 0, Difficulty::Normal);
        again.restore(&progress);
        assert_eq!((again.has_pound(), again.has_bass(), again.player.cannonball), (!bass, bass, !bass));
        assert_eq!(again.parts, 0, "nothing carried to other levels");
    }
}
