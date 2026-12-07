//! Satoshi Canyon's design, checked by playing its physics (see `support/reach.rs`):
//! everything can be got to, each of the three keys and the vault really need the
//! machinery that guards them, and no beacon leaves the wassie stranded.
#![cfg(feature = "studio")]

mod support;

use diamond_hands_logic::{Level, TILE, levels, rig::Rig};
use support::reach::{self, Config, Reach};

/// Satoshi Canyon.
fn canyon() -> &'static Level {
    levels::get(4)
}

/// The cells the markers `c` stand in.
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

fn explore(config: Config) -> Reach {
    let level = canyon();
    reach::explore(level, &config, reach::start(level))
}

/// The three signers' cells, west to east: the Deep's ledge, Eagle Mesa's summit and the
/// jail.
fn signers() -> [(i32, i32); 3] {
    let mut s = marks(canyon(), b'?');
    s.sort();
    s.try_into().expect("three signers")
}

/// The canyon with the express lift (channel 10) stuck at the top: its lever is down in
/// the Deep, so it is no way down for a wassie that hasn't been there, which the
/// explorer, taking every lever as workable, can't tell.
fn express_stuck() -> &'static Level {
    let level = canyon();
    let mut rigs: Vec<Rig> = level.rigs.to_vec();
    let express: Vec<&mut Rig> = rigs.iter_mut().filter(|r| r.channel == 10 && r.dy != 0).collect();
    assert_eq!(express.len(), 1, "one express lift");
    for lift in express {
        lift.dy = 0;
    }
    Box::leak(Box::new(Level { rigs: rigs.leak(), ..*level }))
}

/// The middle of the vault's floor.
const VAULT: (i32, i32) = (340, 115);

#[test]
fn every_pickup_beacon_switch_and_person_can_be_got_to() {
    let level = canyon();
    let found = explore(Config::ALL);
    assert_eq!(found.missed(level, b"o$+iC"), Vec::new(), "pickups and beacons out of reach");
    for c in [b'?', b'!'] {
        for cell in marks(level, c) {
            let spots = reach::shooting_spots(level, &Config::ALL, &found, cell, 1);
            assert!(!spots.is_empty() || found.touches(cell.0, cell.1), "nowhere to shoot {} at {cell:?}", c as char);
        }
    }
    for c in [b'c', b'I', b'5'] {
        for (col, row) in marks(level, c) {
            assert!(found.touches(col, row), "nobody gets to {} at ({col}, {row})", c as char);
        }
    }
    assert!(found.stands(VAULT.0, VAULT.1), "the vault");
}

#[test]
fn without_the_wagons_no_summit_no_deep_and_no_vault() {
    let found = explore(Config { wagons: false, ..Config::ALL });
    let [deep, summit, jail] = signers();
    assert!(!found.touches(summit.0, summit.1), "the summit is reached on foot");
    assert!(!found.touches(deep.0, deep.1), "the Deep's ledge is reached on foot");
    assert!(!found.stands(VAULT.0, VAULT.1), "the vault is reached on foot");
    // The jail has a back way on foot: under the gorge through the mine, up Boot Hill.
    assert!(found.touches(jail.0, jail.1), "the jail's back way");
}

#[test]
fn eagle_mesa_and_the_deep_need_the_plasma_shield() {
    let level = express_stuck();
    let found = reach::explore(level, &Config { shield: false, ..Config::ALL }, reach::start(level));
    let [deep, summit, jail] = signers();
    assert!(!found.touches(summit.0, summit.1), "the summit without the shield");
    assert!(!found.touches(deep.0, deep.1), "the Deep's ledge without the shield");
    // The rooftops lead to the jail's skylight: a way round for a flat shield.
    assert!(found.touches(jail.0, jail.1), "the jail by the rooftops");
}

#[test]
fn eagle_mesa_needs_its_blocks_shot() {
    let found = explore(Config { blocks_broken: false, ..Config::ALL });
    let [_, summit, _] = signers();
    assert!(!found.touches(summit.0, summit.1), "the summit with every block standing");
}

#[test]
fn the_gulchs_water_tower_is_only_reached_by_tramway() {
    let found = explore(Config { wagons: false, ..Config::ALL });
    for col in 221..=233 {
        assert!(!found.stands(col, 27), "the water tower's deck at column {col} without the tram");
    }
}

/// From every beacon the wassie can get back to the town: no one-way trap. Slow (an
/// exploration for every beacon): run with
/// `cargo test --release -p diamond_hands_logic --features studio --test satoshi -- --ignored`.
#[test]
#[ignore]
fn every_beacon_has_a_way_back_to_town() {
    let level = canyon();
    let town = reach::start(level);
    let mut trapped = Vec::new();
    for (col, row) in marks(level, b'C') {
        let found = reach::explore(level, &Config::ALL, (col, row));
        if !found.stands(town.0, town.1) {
            trapped.push((col, row, found.stand.len()));
        }
    }
    assert!(trapped.is_empty(), "no way back from {trapped:?} (a tile is {TILE} px)");
}
