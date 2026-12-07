//! Checks every level's map for authoring mistakes, then plays it with the route bot.

use diamond_hands_logic::{
    Difficulty, Events, Input, SCREEN_H, TILE, Tile, World, bot,
    block::MAX_BLOCKS,
    boss::BossState,
    enemy::{ActorKind, MAX_ACTORS},
    keys,
    level::ARENA_TILES,
    levels,
    physics::Body,
    player::{JUMP_APEX, PLAYER_H, PLAYER_W, Player},
    rig::MAX_WAGONS,
};

#[test]
fn maps_are_well_formed() {
    for level in levels::ALL {
        let name = level.name;
        let width = level.width();
        assert!(level.rows.iter().all(|r| r.len() as i32 == width), "{name}: ragged rows");
        let screen = SCREEN_H / TILE;
        if level.explore {
            assert!(level.height() >= screen, "{name}: at least a screen tall");
            assert!(!level.route.is_empty(), "{name}: the route bot needs waypoints");
        } else {
            assert_eq!(level.height(), screen, "{name}: one screen tall");
        }
        let count = |c| level.markers().filter(|&(m, _, _)| m == c).count();
        assert_eq!(count(b'P'), 1, "{name}: one start");
        // A level ends at its boss, or else at the Wormhole portal.
        let boss = count(b'B') > 0;
        // A boss in a side lair (the Big Crab Bot) leaves the level to end at a portal.
        let side_boss = boss && !level.boss.ends_level();
        if boss {
            assert_eq!(count(b'X'), 1, "{name}: one arena");
            assert_eq!(count(b'B'), 1, "{name}: one boss");
        }
        if side_boss {
            assert_eq!(count(b'w'), 1, "{name}: a level whose boss is aside ends at one portal");
        } else if !boss {
            assert_eq!(count(b'w'), 1, "{name}: a level without a boss ends at one portal");
            assert_eq!(count(b'X'), 0, "{name}: no arena without a boss");
        }
        let actors = level
            .markers()
            .filter(|&(c, _, _)| ActorKind::from_marker(c).is_some())
            .count();
        assert!(actors <= MAX_ACTORS, "{name}: {actors} actors");
        // A block past the list's end would silently be left out.
        let blocks = level
            .markers()
            .filter(|&(c, _, _)| matches!(ActorKind::from_marker(c), Some(ActorKind::Block(_))))
            .count();
        assert!(blocks <= MAX_BLOCKS, "{name}: {blocks} blocks, at most {MAX_BLOCKS}");
        // As would a wagon.
        let wagons = count(b'_');
        assert!(wagons <= MAX_WAGONS, "{name}: {wagons} wagons, at most {MAX_WAGONS}");

        if boss {
            let (arena_x, _) = level.find(b'X').unwrap();
            let (boss_x, boss_y) = level.find(b'B').unwrap();
            if side_boss {
                // Walled at both ends, one screen apart: the floor runs from the edge to
                // the far wall (a prisoner's blocks may stand in it, which are air here).
                let wall = (arena_x..width).find(|&x| level.tile(x, boss_y) != Tile::Empty).unwrap();
                assert!(wall - arena_x >= ARENA_TILES, "{name}: the arena is one screen wide");
                assert!(boss_x < arena_x + ARENA_TILES, "{name}: boss inside the arena");
            } else {
                assert_eq!(width - arena_x, ARENA_TILES, "{name}: the arena is one screen wide");
            }
            assert!(boss_x > arena_x, "{name}: boss inside the arena");
        }
        // Every lever, wagon and iron gate is wired, and nothing else is.
        let wired = level.markers().filter(|&(c, _, _)| matches!(c, b'!' | b'_' | b'[')).count();
        assert_eq!(level.rigs.len(), wired, "{name}: a wiring for each lever, wagon and iron gate");
        for (c, tx, ty) in level.markers().filter(|&(c, _, _)| matches!(c, b'!' | b'_' | b'[')) {
            let rig = level.rig_at(tx, ty).unwrap_or_else(|| panic!("{name}: {} at ({tx},{ty}) is not wired", c as char));
            let least = if c == b'_' { 0 } else { 1 };
            assert!((least..16).contains(&rig.channel), "{name}: channel {} at ({tx},{ty})", rig.channel);
            if c == b'_' {
                // A wagon on a channel needs a lever to move it, and its line, deck and
                // all, stays on the map.
                let thrown = |r: &diamond_hands_logic::rig::Rig| r.channel == rig.channel && level.char_at(r.col, r.row) == b'!';
                assert!(rig.channel == 0 || level.rigs.iter().any(thrown), "{name}: no lever for the wagon at ({tx},{ty})");
                for (x, y) in [rig.home(), rig.destination()] {
                    let deck = diamond_hands_logic::rig::deck(x, y);
                    assert!(
                        deck.x >= 0 && deck.right() <= level.px_width() && deck.y >= 0 && deck.bottom() <= level.px_height(),
                        "{name}: the wagon at ({tx},{ty}) leaves the map"
                    );
                }
            }
        }
        for &(waypoint, _) in level.acts {
            assert!((waypoint as usize) < level.route.len(), "{name}: an action at waypoint {waypoint}, past the route's end");
        }
        assert!(level.acts.is_sorted_by_key(|a| a.0), "{name}: actions listed in route order");
        let people = level.markers().filter(|&(c, _, _)| matches!(c, b'e' | b'c' | b'f' | b'I' | b'5')).count();
        assert_eq!(people, level.npcs.len(), "{name}: lines for everyone on the map");

        // Every doorway is wired, stands where its wiring says, on a floor, and leads to
        // exactly one other.
        assert_eq!(level.doors.len(), count(b'@'), "{name}: a wiring for each doorway");
        for (_, tx, ty) in level.markers().filter(|&(c, _, _)| c == b'@') {
            let door = level.door_at(tx, ty).unwrap_or_else(|| panic!("{name}: the door at ({tx},{ty}) is not wired"));
            assert!((1..=15).contains(&door.link), "{name}: link {} at ({tx},{ty})", door.link);
            assert_eq!(door.x.div_euclid(TILE), tx, "{name}: the door at ({tx},{ty}) is off its marker");
            let paired = level.doors.iter().filter(|d| d.link == door.link).count();
            assert_eq!(paired, 2, "{name}: door link {} at ({tx},{ty}) pairs {paired}", door.link);
            for col in (door.x - 8).div_euclid(TILE)..=(door.x + 7).div_euclid(TILE) {
                assert!(level.is_floor(col, ty + 1), "{name}: no floor under the door at ({tx},{ty}), column {col}");
            }
        }
        // Gear is owned while its pickup is taken: one of each at most.
        for gear in [b'<', b'>'] {
            assert!(count(gear) <= 1, "{name}: two of the gear {}", gear as char);
        }

        for (c, tx, ty) in level.markers() {
            assert_eq!(level.tile(tx, ty), Tile::Empty, "{name}: {} at ({tx},{ty}) is in rock", c as char);
            let grounded = matches!(c, b'P' | b'C' | b'b' | b's' | b't' | b'B' | b'x' | b'e' | b'c' | b'w' | b'h' | b'm' | b'a' | b'f' | b'z' | b'I' | b'4' | b'5' | b'7' | b'8' | b'@');
            if grounded {
                assert!(level.is_floor(tx, ty + 1), "{name}: {} at ({tx},{ty}) floats", c as char);
            }
        }
    }
}

/// Every rise along the ground must be within a full jump: compares the height of
/// neighbouring ground columns. Ground is rock connected to the bottom of the map, so
/// floating ledges and arches overhead don't count. An explorable map has floors on
/// several levels, so its route bot stands in for this.
#[test]
fn steps_are_jumpable() {
    for level in levels::ALL.iter().filter(|l| !l.explore) {
        let floor = |tx: i32| {
            let bottom = level.height() - 1;
            if level.tile(tx, bottom) != Tile::Solid {
                return None;
            }
            let mut top = bottom;
            while top > 0 && level.tile(tx, top - 1) == Tile::Solid {
                top -= 1;
            }
            Some(top)
        };
        let mut last = floor(0);
        for tx in 1..level.width() {
            // Sealed walls are crossed by elevator, not on foot.
            if level.sealed(tx) {
                last = None;
                continue;
            }
            let here = floor(tx);
            if let (Some(a), Some(b)) = (last, here) {
                let rise = (a - b) * 8;
                assert!(rise < JUMP_APEX, "{}: {rise}px wall at column {tx}", level.name);
            }
            if here.is_some() {
                last = here;
            }
        }
    }
}

/// Nowhere the wassie can stand has a rock ceiling lower than it is tall: such a gap
/// would trap it.
#[test]
fn every_standing_spot_has_headroom() {
    let need = (PLAYER_H + 7) / 8;
    for level in levels::ALL {
        for tx in 0..level.width() {
            for ty in 1..level.height() {
                let standable = level.tile(tx, ty) != Tile::Solid && level.is_floor(tx, ty + 1);
                if !standable {
                    continue;
                }
                let room = (0..=ty).take_while(|&up| level.tile(tx, ty - up) != Tile::Solid).count() as i32;
                assert!(
                    room >= need || room == ty + 1,
                    "{}: only {room} tiles of headroom at ({tx},{ty})",
                    level.name
                );
            }
        }
    }
}

#[test]
fn bot_clears_every_level_in_god_mode() {
    for (index, level) in levels::ALL.iter().enumerate() {
        let mut world = World::new(index as u8, Difficulty::Normal);
        world.god = true;
        let mut bot = bot::Bot::default();
        let mut previous = 0;
        let mut reached_arena = None;
        for frame in 0..30_000 {
            let keys = bot.keys(&world, previous);
            world.step(&Input::from_keys(keys, previous));
            previous = keys;
            // As the game does once someone has had their say: CL207 hands over the
            // plasma shield, which the grids and crates on the way need.
            if let Some(n) = world.npc_due.take() {
                world.heard_out(n, &mut Events::default());
            }
            if world.arena && reached_arena.is_none() {
                reached_arena = Some(frame);
            }
            if world.cleared {
                break;
            }
        }
        if world.level.find(b'B').is_none() || !world.level.boss.ends_level() {
            // A level without a boss is cleared by stepping into its portal.
            assert!(world.cleared, "{}: stuck at x={} y={} after waypoint {}", level.name, world.player.body.x(), world.player.body.y(), bot.step());
            assert_eq!(bot.step(), level.route.len(), "{}: waypoints left", level.name);
            assert!(world.diamonds > 0 && world.kills > 0);
            assert!(world.powered(), "{}: the power never came back", level.name);
            continue;
        }
        if level.find(b'I').is_some() {
            assert!(world.has_shield(), "{}: CL207 never handed over the shield", level.name);
        }
        let arena = reached_arena.unwrap_or_else(|| {
            panic!(
                "{}: stuck at x={} y={} after waypoint {}",
                level.name,
                world.player.body.x(),
                world.player.body.y(),
                bot.step()
            )
        });
        assert_eq!(bot.step(), level.route.len(), "{}: waypoints left", level.name);
        assert!(world.cleared, "{}: boss not beaten, state {:?} hp {}", level.name, world.boss.state, world.boss.hp);
        assert_eq!(world.boss.state, BossState::Defeated);
        assert!(world.diamonds > 0 && world.kills > 0);
        let limit = if level.explore { 12_000 } else { 6_000 };
        assert!(arena < limit, "{}: took {arena} frames to reach the arena", level.name);
        if std::env::var_os("DIAMOND_HANDS_VERBOSE").is_some() {
            println!("{}: arena at frame {arena}, cleared at {}", level.name, world.frames);
        }
    }
}

/// Diamonds on floating rock must be reachable: from the floor just left of the rock
/// face, holding jump rides the jetpack up, Right once above the top drifts over it,
/// and letting go there drops onto it.
#[test]
fn floating_diamond_ledges_are_reachable_on_the_jetpack() {
    for (index, level) in levels::ALL.iter().enumerate() {
        let mut checked = 0;
        for (c, tx, ty) in level.markers() {
            let top = ty + 1;
            // A slab with air under it, not the floor of a cave with another below.
            let floating = level.tile(tx, top) == Tile::Solid
                && (top..(top + 4).min(level.height())).any(|y| level.tile(tx, y) == Tile::Empty);
            if c != b'o' || !floating {
                continue;
            }
            let mut left = tx;
            while level.tile(left - 1, top) == Tile::Solid && level.tile(left - 1, top - 1) != Tile::Solid {
                left -= 1;
            }
            // Hug the rock face, standing on whatever floor is below.
            let x = left * 8 - PLAYER_W - 1;
            let cols = [x.div_euclid(8), (x + PLAYER_W - 1).div_euclid(8)];
            let standable = |y: i32| {
                cols.iter().all(|&c| level.tile(c, y) != Tile::Solid)
                    && cols.iter().any(|&c| level.is_floor(c, y + 1))
            };
            let Some(floor) = (top..level.height()).find(|&y| standable(y)) else {
                continue;
            };
            let mut world = World::new(index as u8, Difficulty::Normal);
            world.god = true;
            for a in world.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
                a.alive = false;
            }
            let mut body = Body::standing_on_tile(0, floor, PLAYER_W, PLAYER_H);
            body.x_fx = x * diamond_hands_logic::FX;
            world.player = Player::new(body);
            let mut previous = 0;
            let mut landed = false;
            for _ in 0..240 {
                let r = world.player.body.rect();
                let above = r.bottom() <= top * 8;
                let over = r.centre_x() >= left * 8 + 4;
                let held = if over { 0 } else { keys::A } | if above { keys::RIGHT } else { 0 };
                world.step(&Input::from_keys(held, previous));
                previous = held;
                let p = &world.player;
                if p.grounded && p.body.bottom() == top * 8 {
                    landed = true;
                    break;
                }
            }
            let rise = (floor + 1 - top) * 8;
            assert!(landed, "{}: diamond at ({tx},{ty}) on rock {rise} px up is out of reach", level.name);
            checked += 1;
        }
        // A studio level's high places are girders and perches, not rock: the studio
        // map's own check (and the route bot) covers them.
        assert!(checked > 0 || level.studio, "{}: no floating ledges checked", level.name);
    }
}



/// The Badlands' cliff face (column 108) is the gate to the plateau and the arena: a
/// jump from its foot can't top it, the jetpack can.
#[test]
fn the_badlands_cliff_needs_the_jetpack() {
    for jetpack in [false, true] {
        let mut world = World::new(0, Difficulty::Normal);
        world.god = true;
        for a in world.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
            a.alive = false;
        }
        world.player = Player::new(Body::standing_on_tile(104, 12, PLAYER_W, PLAYER_H));
        world.player.jetpack = jetpack;
        let mut previous = 0;
        let mut on_top = false;
        for frame in 0..600 {
            // Jump again after each landing, holding A all the way up.
            let p = &world.player;
            let held = keys::RIGHT | if p.grounded && frame % 40 == 0 { 0 } else { keys::A };
            world.step(&Input::from_keys(held, previous));
            previous = held;
            let r = world.player.body.rect();
            on_top |= world.player.grounded && r.x >= 108 * 8 && r.bottom() == 6 * 8;
        }
        let r = world.player.body.rect();
        assert_eq!(on_top, jetpack, "jetpack {jetpack}: ended at x={} y={}", r.x, r.y);
    }
}

/// The jetpack, once found, comes back with a resumed run, and so does exactly what
/// was taken: no more and no less.
#[test]
fn a_resumed_badlands_run_keeps_the_jetpack_and_what_was_taken() {
    use diamond_hands_logic::Progress;
    let mut world = World::new(0, Difficulty::Normal);
    world.god = true;
    assert!(!world.player.jetpack, "the jetpack is hidden in the deep");
    let (jx, jy) = world.level.find(b'J').unwrap();
    world.player = Player::new(Body::standing_on_tile(jx, jy, PLAYER_W, PLAYER_H));
    world.step(&Input::default());
    assert!(world.has_jetpack() && world.player.jetpack);
    // A diamond up on the surface is still there; light the deep's beacon.
    let (bx, by) = (60, 55);
    world.player = Player::new(Body::standing_on_tile(bx, by, PLAYER_W, PLAYER_H));
    world.player.jetpack = true;
    world.step(&Input::default());
    assert_eq!(world.checkpoints_lit, 1);
    let progress = Progress {
        level: 0,
        checkpoint: Some(world.checkpoint),
        beacons: world.checkpoints_lit,
        parts: world.parts,
        taken: world.taken(),
        ..Progress::default()
    };
    let mut again = World::resume(&progress, Difficulty::Normal);
    again.own_parts(progress.parts);
    assert!(again.player.jetpack, "the jetpack came back with the run");
    assert!(again.actors.iter().filter(|a| a.kind == ActorKind::Jetpack).all(|a| !a.alive));
    let diamonds = |w: &World| w.actors.iter().filter(|a| a.kind == ActorKind::Diamond && a.alive).count();
    assert_eq!(diamonds(&again), diamonds(&World::new(0, Difficulty::Normal)), "nothing else was taken");
    let r = again.player.body.rect();
    assert_eq!((r.centre_x().div_euclid(8), r.bottom().div_euclid(8) - 1), (bx, by), "back at the deep's beacon");
    assert!(again.camera_y > 0, "the camera went down with it");
}

/// In a map built in storeys, everywhere the wassie can stand shows whole on screen
/// with the camera kept to the storey it is in.
#[test]
fn every_floor_shows_whole_in_its_storey() {
    for level in levels::ALL.iter().filter(|l| !l.bands.is_empty()) {
        for tx in 0..level.width() {
            for ty in 0..level.height() - 1 {
                let standable = level.tile(tx, ty) == Tile::Empty
                    && level.is_floor(tx, ty + 1)
                    && !matches!(level.tile(tx, ty + 1), Tile::Slope(_));
                if !standable {
                    continue;
                }
                let feet = (ty + 1) * TILE;
                let (lo, hi) = World::camera_y_range(level, feet - PLAYER_H / 2);
                assert!(
                    feet - PLAYER_H >= lo && feet <= hi + SCREEN_H,
                    "{}: standing at ({tx},{ty}) is cut off by its storey's camera {lo}..{hi}",
                    level.name
                );
            }
        }
    }
}

/// A slope is cut from rock: there is rock under every slope cell, so nothing walks
/// under one.
#[test]
fn slopes_have_rock_under_them() {
    for level in levels::ALL {
        for tx in 0..level.width() {
            for ty in 0..level.height() {
                if matches!(level.tile(tx, ty), Tile::Slope(_)) {
                    assert_eq!(level.tile(tx, ty + 1), Tile::Solid, "{}: nothing under the slope at ({tx},{ty})", level.name);
                }
            }
        }
    }
}

/// The Trenches keep CL207's plasma cells below ground: in the underground casino and
/// in the sewers.
#[test]
fn the_trenches_hide_the_plasma_cells_below_ground() {
    let level = levels::get(1);
    let strata: Vec<usize> = level.markers().filter(|m| m.0 == b'p').map(|(_, _, ty)| level.stratum(ty)).collect();
    assert_eq!(strata.len(), 3);
    assert!(strata.contains(&1) && strata.contains(&2), "both below-ground strata hold one: {strata:?}");
    assert!(!strata.contains(&0));
}

/// The hatch at the top of the shaft from the sewers opens only from below: standing on
/// it holds, so the lobby is no way down.
#[test]
fn the_trenches_hatch_holds_from_above() {
    let level = levels::get(1);
    let (tx, ty) = (199, 42);
    assert_eq!(level.tile(tx, ty + 1), Tile::OneWay, "the hatch");
    let mut world = World::new(1, Difficulty::Normal);
    world.god = true;
    world.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
    for keys in [0, keys::DOWN, keys::DOWN | keys::A, 0] {
        for _ in 0..30 {
            world.step(&Input::from_keys(keys, keys));
        }
    }
    assert!(world.player.body.bottom() <= (ty + 1) * TILE, "fell through the hatch");
}

/// In a studio level nothing starts out stuck in the ground: every villain and person
/// stands clear of rock. (The hand-written maps predate this check: a Badlands drone
/// starts against a rock face, harmlessly, since drones fly.)
#[test]
fn studio_actors_start_clear_of_terrain() {
    for (index, level) in levels::ALL.iter().enumerate().filter(|(_, l)| l.studio) {
        let world = World::new(index as u8, Difficulty::Normal);
        let stands = |kind| {
            matches!(
                kind,
                ActorKind::Npc
                    | ActorKind::Portal
                    | ActorKind::Gate
                    | ActorKind::Grid
                    | ActorKind::Pump
                    | ActorKind::Door
                    | ActorKind::GearCannonball
                    | ActorKind::GearBass
            )
        };
        for a in world.placed_actors().iter().filter(|a| a.kind.is_enemy() || a.kind.is_rigged() || stands(a.kind)) {
            let r = a.rect();
            let clips = (r.y.div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE))
                .any(|ty| (r.x.div_euclid(TILE)..=(r.right() - 1).div_euclid(TILE)).any(|tx| level.tile(tx, ty) == Tile::Solid));
            assert!(!clips, "{}: {:?} at {:?} starts inside rock", level.name, a.kind, a.home);
        }
    }
}
