//! The reachability explorer (`support/reach.rs`) proved on little maps whose answers are
//! known.

mod support;

use std::time::Instant;

use diamond_hands_logic::{
    Level,
    level::{Door, DoorLook},
    rig::{Rig, WagonLook},
};
use support::reach::{self, Config};

/// A map of `w` by `h` tiles of air, with `rects` (col, row, width, height, character)
/// painted on it and the wiring.
fn map(w: usize, h: usize, rects: &[(usize, usize, usize, usize, u8)], rigs: &[Rig]) -> &'static Level {
    let mut cells = vec![vec![b'.'; w]; h];
    for &(col, row, width, height, c) in rects {
        for line in &mut cells[row..row + height] {
            line[col..col + width].fill(c);
        }
    }
    let rows: Vec<&'static str> = cells.into_iter().map(|r| &*String::from_utf8(r).unwrap().leak()).collect();
    Box::leak(Box::new(Level { rows: rows.leak(), rigs: rigs.to_vec().leak(), explore: true, ..Level::BASE }))
}

fn wagon(col: i32, row: i32, dx: i32, dy: i32) -> Rig {
    Rig { col, row, channel: 1, dx, dy, look: WagonLook::Lift }
}

#[test]
fn a_ledge_seven_tiles_up_is_the_jetpacks_and_eight_is_nobodys() {
    // A block of rock on a floor, `tall` tiles high; with a `J` on the map, out of
    // reach, no jetpack.
    for (tall, jetpack, reached) in
        [(4, true, true), (7, true, true), (8, true, false), (4, false, true), (5, false, false), (7, false, false)]
    {
        let mut rects = vec![(0, 20, 48, 4, b'#'), (20, 20 - tall, 6, tall, b'#'), (3, 19, 1, 1, b'P')];
        if !jetpack {
            rects.push((45, 0, 1, 1, b'J'));
        }
        let level = map(48, 24, &rects, &[]);
        let found = reach::explore(level, &Config::BARE, reach::start(level));
        let on_top = (19..27).any(|col| found.stands(col, 19 - tall as i32));
        assert_eq!(on_top, reached, "{tall} tiles up, jetpack {jetpack}");
        assert!(found.stands(2, 19), "the floor");
    }
}

#[test]
fn a_hidden_jetpack_opens_the_way_once_touched() {
    // A block 7 tiles tall to the right of the start, the jetpack at the floor's left end.
    let rects = [(0, 20, 48, 4, b'#'), (30, 13, 6, 7, b'#'), (10, 19, 1, 1, b'P'), (1, 19, 1, 1, b'J')];
    let level = map(48, 24, &rects, &[]);
    let found = reach::explore(level, &Config::BARE, reach::start(level));
    assert!(found.stands(32, 12), "back for the block with it");
    // Walled off from it, never.
    let mut walled = rects.to_vec();
    walled.push((5, 0, 2, 20, b'#'));
    let level = map(48, 24, &walled, &[]);
    assert!(!reach::explore(level, &Config::BARE, reach::start(level)).stands(32, 12));
}

#[test]
fn the_widest_pits_are_the_ones_the_physics_allow() {
    // From the report's measurements: 18 tiles on the jetpack, 8 on a jump.
    for (jetpack, widest) in [(true, 18), (false, 8)] {
        for (gap, crossed) in [(widest, true), (widest + 1, false)] {
            let mut rects = vec![(0, 20, 30, 1, b'#'), (30 + gap, 20, 30, 1, b'#'), (3, 19, 1, 1, b'P')];
            if !jetpack {
                rects.push((5, 0, 1, 1, b'J'));
            }
            let level = map(60 + gap, 40, &rects, &[]);
            let found = reach::explore(level, &Config::BARE, reach::start(level));
            assert_eq!((30 + gap..60 + gap).any(|col| found.stands(col as i32, 19)), crossed, "jetpack {jetpack}, {gap} tiles");
        }
    }
}

#[test]
fn a_wagon_carries_across_a_wide_pit() {
    // Ground to column 9 and from column 40, a cart flush with the near side.
    let rects = [(0, 20, 10, 12, b'#'), (40, 20, 16, 12, b'#'), (3, 19, 1, 1, b'P'), (11, 20, 1, 1, b'_'), (50, 19, 1, 1, b'o')];
    let level = map(56, 32, &rects, &[wagon(11, 20, 26, 0)]);
    let frozen = reach::explore(level, &Config { wagons: false, ..Config::ALL }, reach::start(level));
    assert!(frozen.stands(12, 19), "the cart waiting at home");
    assert!(!frozen.stands(45, 19) && !frozen.touches(50, 19) && frozen.rode == [true], "but no further");
    assert_eq!(frozen.missed(level, b"o"), [('o', 50, 19)]);
    let found = reach::explore(level, &Config::ALL, reach::start(level));
    assert!(found.stands(25, 19), "mid-ride");
    assert!(found.stands(38, 19) && found.stands(53, 19) && found.touches(50, 19));
    assert!(found.missed(level, b"o").is_empty());
}

#[test]
fn a_lift_is_the_way_up_and_rock_stops_its_rider() {
    // A shelf 20 tiles over the floor, and a lift that rises beside it.
    let rects = [(0, 30, 60, 2, b'#'), (30, 10, 20, 1, b'#'), (3, 29, 1, 1, b'P'), (26, 30, 1, 1, b'_')];
    // The lift's home is sunk flush in the floor.
    let rects: Vec<_> = rects.iter().map(|&r| if r.0 == 0 { (0, 30, 25, 2, b'#') } else { r }).chain([(29, 30, 31, 2, b'#')]).collect();
    let level = map(60, 32, &rects, &[wagon(26, 30, 0, -20)]);
    let frozen = reach::explore(level, &Config { wagons: false, ..Config::ALL }, reach::start(level));
    assert!(!frozen.stands(35, 9));
    let found = reach::explore(level, &Config::ALL, reach::start(level));
    assert!(found.stands(35, 9) && found.stands(48, 9), "up and onto the shelf");
    // Under a ceiling right across the map, it carries nobody past it.
    let mut shut = rects.clone();
    shut.push((0, 16, 60, 1, b'#'));
    // (The lift's marker is below it.)
    let level = map(60, 32, &shut, &[wagon(26, 30, 0, -20)]);
    let found = reach::explore(level, &Config::ALL, reach::start(level));
    assert!(!found.stands(35, 9) && !found.stands(26, 15), "through the ceiling");
    assert!(found.stands(26, 21), "up to where a head fits under it");
}

#[test]
fn a_lift_going_down_through_a_floor_leaves_its_rider_on_it() {
    // Down a shaft from a ledge, onto planks half way; the bottom is water.
    let rects = [
        (0, 10, 10, 1, b'#'),
        (10, 24, 4, 1, b'='),
        (0, 38, 40, 2, b'~'),
        (3, 9, 1, 1, b'P'),
        (11, 10, 1, 1, b'_'),
    ];
    let level = map(40, 40, &rects, &[wagon(11, 10, 0, 24)]);
    let found = reach::explore(level, &Config::ALL, reach::start(level));
    assert!(found.stands(11, 23), "off onto the planks");
    assert!((0..40).all(|col| !found.stands(col, 37) && !found.stands(col, 38)), "water is death");
}

#[test]
fn doors_grids_and_crates_hold_until_the_config_says_otherwise() {
    // A corridor four tiles high, shut halfway by each thing in turn.
    for (c, opens) in [
        (b'h', Config { gates_open: true, ..Config::BARE }),
        (b']', Config { gates_open: true, ..Config::BARE }),
        (b'[', Config { gates_open: true, ..Config::BARE }),
        (b'7', Config { shield: true, ..Config::BARE }),
        (b'0', Config { shield: true, ..Config::BARE }),
        (b'1', Config { blocks_broken: true, ..Config::BARE }),
        (b'(', Config { cracked_broken: true, ..Config::BARE }),
        (b')', Config { chrome_broken: true, ..Config::BARE }),
        (b'm', Config { pound: true, ..Config::BARE }),
    ] {
        let height = if c == b']' { 8 } else { 4 };
        let mut rects = vec![(0, 20, 40, 2, b'#'), (0, 19 - height, 40, 1, b'#'), (3, 19, 1, 1, b'P'), (20, 19, 1, 1, c)];
        if matches!(c, b'0' | b'1' | b'(' | b')') {
            // Two blocks, one on the other, fill the corridor.
            rects.push((20, 17, 1, 1, c));
        }
        let level = map(40, 24, &rects, &[]);
        let past = |config: &Config| reach::reach(level, config, reach::start(level)).contains(&(30, 19));
        assert!(!past(&Config::BARE), "{} lets the bare wassie by", c as char);
        assert!(past(&opens), "{} with {opens:?}", c as char);
        let everything_else = Config {
            shield: !opens.shield,
            blocks_broken: !opens.blocks_broken,
            gates_open: !opens.gates_open,
            wagons: true,
            cracked_broken: !opens.cracked_broken,
            chrome_broken: !opens.chrome_broken,
            pound: !opens.pound,
        };
        assert!(!past(&everything_else), "{} with {everything_else:?}", c as char);
    }
}

/// A floor with a wall across it, floor to sky, and a doorway on each side of it, the
/// second one tile off the grid.
fn walled(extra: &[(usize, usize, usize, usize, u8)]) -> &'static Level {
    let mut rects = vec![(0, 20, 60, 2, b'#'), (28, 0, 4, 20, b'#'), (3, 19, 1, 1, b'P'), (10, 19, 1, 1, b'@'), (40, 19, 1, 1, b'@'), (55, 19, 1, 1, b'o')];
    rects.extend_from_slice(extra);
    let level = map(60, 24, &rects, &[]);
    let doors = [door(10, 19, 84, 3), door(40, 19, 320, 3)];
    Box::leak(Box::new(Level { doors: Box::leak(Box::new(doors)), ..*level }))
}

fn door(col: i32, row: i32, x: i32, link: u8) -> Door {
    Door { col, row, x, link, look: DoorLook::Deco }
}

#[test]
fn doorways_lead_to_their_partners_both_ways() {
    let level = walled(&[]);
    let found = reach::explore(level, &Config::BARE, reach::start(level));
    assert!(found.stands(40, 19) && found.stands(55, 19) && found.touches(55, 19));
    // From the far side, back again.
    let back = reach::explore(level, &Config::BARE, (50, 19));
    assert!(back.stands(3, 19));
    // Without its wiring, a doorway leads nowhere.
    let unwired = Box::leak(Box::new(Level { doors: &[], ..*level }));
    assert!(!reach::explore(unwired, &Config::ALL, reach::start(unwired)).stands(40, 19));
}

#[test]
fn a_doorway_with_a_blockade_bot_or_a_block_in_the_way_leads_nowhere() {
    let through = |level: &'static Level, config: &Config| reach::explore(level, config, reach::start(level)).stands(55, 19);
    // A blockade bot in the doorway jams it, until the Cannonball can smash it.
    let jammed = walled(&[(11, 19, 1, 1, b'm')]);
    assert!(!through(jammed, &Config { pound: false, ..Config::ALL }));
    assert!(through(jammed, &Config { pound: true, ..Config::BARE }));
    // Chrome that comes down on the far side's doorstep: no way through until it is
    // shattered. (A crate there the game would knock apart, but the explorer counts it
    // a wall too.)
    let chrome = walled(&[(39, 17, 1, 1, b')')]);
    assert!(!through(chrome, &Config { chrome_broken: false, ..Config::ALL }));
    assert!(through(chrome, &Config::ALL));
}

#[test]
fn planks_are_jumped_up_through_and_blocks_settle_before_the_walk() {
    // A plank 6 tiles up, a brick on the floor with a plasma crate resting on it.
    let rects = [(0, 20, 40, 2, b'#'), (3, 19, 1, 1, b'P'), (10, 14, 6, 1, b'='), (24, 19, 1, 1, b'1'), (24, 17, 1, 1, b'0')];
    let level = map(40, 24, &rects, &[]);
    let standing = reach::explore(level, &Config::BARE, reach::start(level));
    assert!(standing.stands(12, 13), "through the plank");
    assert!(standing.stands(25, 15), "on the crate on the brick");
    let broken = reach::explore(level, &Config { blocks_broken: true, ..Config::BARE }, reach::start(level));
    assert!(!broken.stands(25, 15) && broken.stands(25, 17), "the crate came down");
}

#[test]
fn shooting_spots_find_a_lever_and_the_dump_marks_the_map() {
    // A lever high over the middle of a floor.
    let rects = [(0, 20, 40, 2, b'#'), (3, 19, 1, 1, b'P'), (30, 8, 1, 1, b'!')];
    let level = map(40, 24, &rects, &[Rig { col: 30, row: 8, channel: 1, dx: 0, dy: 0, look: WagonLook::Cart }]);
    let found = reach::explore(level, &Config::BARE, reach::start(level));
    let ways = reach::shooting_spots(level, &Config::BARE, &found, (30, 8), 4);
    assert!(!ways.is_empty() && ways.len() <= 4);
    assert!(ways.iter().all(|w| w.row == 19 && level.is_floor(w.col, 20)), "{ways:?}");
    assert!(ways.iter().any(|w| w.up == 1), "{ways:?}");
    let path = std::path::Path::new(env!("CARGO_TARGET_TMPDIR")).join("reach-dump.txt");
    reach::dump(level, &found, &path);
    let text = std::fs::read_to_string(path).unwrap();
    let row = text.lines().find(|l| l.starts_with("  19 ")).unwrap();
    assert!(row.contains('P') && row.matches('@').count() > 30, "{row}");
}

/// A map the size of the redesigned canyon, full of floors, planks and wagons, is
/// explored well inside a minute.
#[test]
fn a_big_map_is_explored_quickly() {
    let (w, h) = (360, 120);
    let mut rects = vec![(0, h - 2, w, 2, b'#'), (3, h - 3, 1, 1, b'P')];
    // Floors every 6 rows with holes through them, and planks between.
    for (i, row) in (8..h - 6).step_by(6).enumerate() {
        for col in (0..w - 30).step_by(40) {
            rects.push((col + i * 3 % 10, row, 30, 1, b'#'));
            rects.push((col + 31, row + 3, 6, 1, b'='));
        }
    }
    let rigs: Vec<Rig> = (0..12).map(|i| wagon(20 + 28 * i, 5, 0, 20 + 4 * i)).collect();
    for rig in &rigs {
        rects.push((rig.col as usize, rig.row as usize, 1, 1, b'_'));
    }
    let level = map(w, h, &rects, &rigs);
    let started = Instant::now();
    let found = reach::explore(level, &Config::ALL, reach::start(level));
    let took = started.elapsed();
    println!("{} standing tiles, {} places, in {took:?}", found.stand.len(), found.spots.len());
    assert!(found.stand.len() > 3000, "{}", found.stand.len());
    assert!(took.as_secs() < 60, "{took:?}");
}
