#![cfg(feature = "studio")]
mod support;
use diamond_hands_logic::{Difficulty, Input, TILE, World, FX, keys, levels, enemy::ActorKind, physics::Body, player::{PLAYER_H, PLAYER_W, Player}};
use support::reach::{self, Config};

fn marks(c: u8) -> Vec<(i32, i32)> {
    levels::get(2).markers().filter(|&(m, _, _)| m == c).map(|(_, x, y)| (x, y)).collect()
}

#[test]
fn probe_beacons() {
    let level = levels::get(2);
    let hub = (98, 35);
    let variants: [(&str, Config); 4] = [
        ("cracked broken", Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: true, ..Config::ALL }),
        ("both broken, gates shut", Config { cracked_broken: true, chrome_broken: true, gates_open: false, blocks_broken: true, ..Config::ALL }),
        ("cracked broken, blocks stand", Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: false, ..Config::ALL }),
        ("all", Config::ALL),
    ];
    for (name, config) in variants {
        for (col, row) in marks(b'C') {
            let found = reach::explore(level, &config, (col, row));
            println!("{name}: beacon ({col},{row}) hub={} stands={}", found.stands(hub.0, hub.1), found.stand.len());
        }
    }
}

#[test]
fn probe_landings() {
    let level = levels::get(2);
    let hub = (98, 35);
    for (col, row) in marks(b'(') {
        let mut w = World::new(2, Difficulty::Normal);
        w.god = true;
        for a in w.actors.iter_mut() { if matches!(a.kind, ActorKind::GearCannonball) { a.alive = false; a.killed = true; } }
        let top = (row - 4).max(0);
        let body = Body { x_fx: (col * TILE + 8 - PLAYER_W / 2) * FX, y_fx: ((top + 1) * TILE - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
        w.player = Player::new(body);
        w.player.grounded = false;
        let r = w.player.body.rect();
        w.camera_x = (r.centre_x() - 116).clamp(0, (w.level.px_width() - 240).max(0));
        w.camera_y = (r.centre_y() - 78).clamp(0, (w.level.px_height() - 160).max(0));
        w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
        for _ in 0..500 { w.step(&Input::default()); }
        let r = w.player.body.rect();
        let cell = ((r.centre_x()).div_euclid(TILE), (r.bottom() - 1).div_euclid(TILE));
        println!("cracked ({col},{row}): landed {:?} grounded {} hp {}", cell, w.player.grounded, w.player.hp);
        for (name, config) in [("cracked broken", Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: true, ..Config::ALL }), ("cracked broken blocks stand", Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: false, ..Config::ALL })] {
            if w.player.grounded {
                let found = reach::explore(level, &config, cell);
                println!("   {name}: hub={} stands={}", found.stands(hub.0, hub.1), found.stand.len());
            }
        }
    }
}

#[test]
fn probe_club() {
    let level = levels::get(2);
    let config = Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: false, ..Config::ALL };
    let found = reach::explore(level, &config, (168, 75));
    reach::dump(level, &found, "/tmp/claude-1000/-home-user-repos-diamond-hands/5dd62e7a-a1ca-4619-9a71-c01c106c8ed8/scratchpad/club.txt");
}

#[test]
fn probe_club2() {
    let level = levels::get(2);
    let config = Config { cracked_broken: true, chrome_broken: false, gates_open: false, blocks_broken: true, ..Config::ALL };
    let found = reach::explore(level, &config, (168, 75));
    reach::dump(level, &found, "/tmp/claude-1000/-home-user-repos-diamond-hands/5dd62e7a-a1ca-4619-9a71-c01c106c8ed8/scratchpad/club2.txt");
}

#[test]
fn probe_spawn_in_block() {
    let w = World::new(2, Difficulty::Normal);
    let level = levels::get(2);
    let spots: Vec<(char, i32, i32)> = level.markers().filter(|&(c, _, _)| matches!(c, b'C' | b'P')).map(|(c, x, y)| (c as char, x, y)).chain(level.doors.iter().map(|d| ('@', d.col, d.row))).collect();
    for (c, col, row) in spots {
        let r = Body::standing_on_tile(col, row, PLAYER_W, PLAYER_H).rect();
        for b in 0..w.blocks.len() {
            let br = w.blocks.home(b);
            if br.overlaps(&r) { println!("OVERLAP {c} ({col},{row}) with block home {:?}", br); }
        }
        // also blocks within 1 tile (door spawn: break; beacon: stuck?)
        let wide = diamond_hands_logic::physics::Rect::new(r.x - 4, r.y - 8, r.w + 8, r.h + 8);
        for b in 0..w.blocks.len() {
            let br = w.blocks.home(b);
            if br.overlaps(&wide) && !br.overlaps(&r) { println!("near {c} ({col},{row}) block {:?}", br); }
        }
    }
}
