//! Level 4: Ethereum City, through the Wormhole from Sol City. New York on a sunny
//! morning: brownstones with shop awnings and fire escapes, a park, the subway, the sewer
//! under it, and midtown's tallest tower with a giant ape on top. Sol City was Miami;
//! this is Manhattan.
//!
//! The map is painted in GBA-Studio as seven rooms (`project/studio/rooms/`), laid out by
//! `tools/eth-city-day/build-rooms.py` and stitched by `build.rs` where they sit on the
//! world map. Each room is a camera zone. The citizens' lines come from the `talk`
//! property of their entities. Bored Kong cut the tower's power: its doors are power
//! gates, and the breaker that brings the power back is down in the sewer.
//!
//! The map (rows 0-99, columns 0-329):
//!
//! - the Wormhole building's office (columns 0-59, rows 0-39): the wassie comes out on
//!   the top floor, where CL207 hands over the plasma shield and explains the city's
//!   rules (laser grids take two charges to walk through, pink plasma crates shatter at
//!   the shield's touch, gas pumps fill it up). The atrium drops to the lobby, whose door
//!   opens on the avenue; a balcony opens on the rooftops; a stairwell goes down to the
//!   building's own floor of the subway;
//! - Mainnet Avenue (60-179) and Merge Plaza (180-269), rows 0-39: the street at row 37,
//!   shops whose awnings hold a wassie, fire escapes up to the roofs, water towers and
//!   billboards, a penthouse stash behind a grid (or down its skylight), the Hot Dog
//!   Wassie, the park's terrace and fountain, two subway entrances (MAINNET ST, ROLLUP
//!   SQ), a steaming manhole, and the Doorman at Kong Tower's shut front door;
//! - the subway (0-269, rows 40-59): platforms at row 50 over the tracks at row 57, live
//!   third rails in the pits, a parked train, the Degen Wassie on his bench, a grid over
//!   a diamond alcove at ROLLUP SQ, and a maintenance door (GPU rigs to shoot, a plasma
//!   crate to bump) over the shaft down to the sewer;
//! - the sewer, THE DARK FOREST (0-269, rows 60-99): the hub with the Old Miner and his
//!   gas pump; west, the rig yard (stacks of old GPU rigs, some hiding pickups, one the
//!   only ladder to a cache), the manhole's neck plugged by a crate (bumped from below, a
//!   way up to the street) and a far-west cave behind a grid; east, grid A, the sludge
//!   channels and their crate door, grid B and the pump station with the breaker, whose
//!   power gate opens a shaft back up to the subway's east end;
//! - Kong Tower (270-299, rows 0-59): the basement (its gate opens with the power, a gas
//!   pump), the lobby (the front door's gate), the mid floor (grid C, a stack of rigs)
//!   and the top floor (a plasma-crate staircase to an emerald), out east onto the roof;
//! - the roof (300-329, rows 0-19): BORED KONG's arena, one screen wide. Beating it
//!   clears the level.

use crate::{
    level::{BossKind, Level, Markers, Theme, Worth},
    talk::{Line, Speaker},
};

include!(concat!(env!("OUT_DIR"), "/eth_city.rs"));

/// The route bot's way through, (column, feet row): past CL207 (the shield), down the
/// atrium and out along the avenue, down MAINNET ST's stairs, through the maintenance
/// door (rigs, then a crate: 5 charges) down to the sewer hub (the pump: 6), east through
/// grid A (4), the channels' crate door (3), grid B (1) to the breaker, through the power
/// gate and up the shaft to the subway's east end, into the tower's basement (its pump:
/// 6), up through the lobby, grid C (4) and the rigs to the top floor, and out onto the
/// roof.
static ROUTE: [(i32, i32); 35] = [
    (20, 17),
    (31, 36),
    (56, 36),
    (64, 36),
    (100, 36),
    (110, 39),
    (121, 49),
    (140, 49),
    (146, 56),
    (157, 74),
    (167, 74),
    (189, 74),
    (192, 93),
    (210, 93),
    (215, 93),
    (223, 87),
    (228, 81),
    (233, 74),
    (243, 74),
    (245, 74),
    (255, 74),
    (256, 68),
    (260, 62),
    (265, 56),
    (279, 56),
    (284, 56),
    (285, 51),
    (291, 46),
    (293, 41),
    (288, 36),
    (279, 31),
    (283, 26),
    (290, 26),
    (293, 21),
    (296, 15),
];

static MARKERS: Markers = Markers::scan(ROWS);

/// BORED KONG, when the roof's arena closes behind the wassie.
static BOSS_TALK: [Line; 4] = [
    Line { speaker: Speaker::Ape, rows: &["...YAWN. ANOTHER ONE", "CLIMBING MY TOWER."] },
    Line { speaker: Speaker::Ape, rows: &["I'M SO BORED. FLOOR", "PRICE, ROOF PRICE..."] },
    Line { speaker: Speaker::Ape, rows: &["SAME THING. LET'S SEE", "IF YOU'RE ANY FUN."] },
    Line { speaker: Speaker::Wassie, rows: &["NICE JPEG. I'M HERE", "TO RIGHT-CLICK IT."] },
];

pub static ETH_CITY: Level = Level {
    name: "ETHEREUM CITY",
    subtitle: "GOOD MORNING, MAINNET",
    theme: Theme::EthCity,
    boss_name: "BORED KONG",
    boss_talk: &BOSS_TALK,
    boss: BossKind::Ape,
    call: &[],
    coins: false,
    stages: &[],
    parts_base: 3,
    explore: true,
    sky_rows: 0,
    route: &ROUTE,
    bands: &[],
    zones: &ZONES,
    strata: &[],
    areas: &[],
    backdrop_y: 0,
    rows: ROWS,
    npcs: &TALKS,
    studio: true,
    markers: Some(&MARKERS),
    worth: &WORTH,
    rigs: &RIGS,
    acts: &[],
    rest: false,
    doors: &DOORS,
};
