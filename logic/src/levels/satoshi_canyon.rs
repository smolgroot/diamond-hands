//! Level 5: Satoshi Canyon, the far west of the Bitcoin lands on a bright, funky day: a
//! western town with a saloon rooftop and aerial tramways, red-rock mesas climbed to an
//! eagle's summit, a jail across a gorge, and three levels of mine under it all, where THE
//! INSCRIBER, a laser-eyed cyborg miner, keeps every sat it digs behind a vault door.
//!
//! A metroidvania: the vault is a 3 of 3 multisig. Its door opens only when the three
//! signers' key consoles have been shot, and the three can be reached in any order from
//! the town. Levers shot with the blaster drive mine carts, lifts and tram gondolas
//! ([`crate::rig`]); the plasma shield breaks pink crates and crosses laser grids; blocks
//! can be shot apart and fall, and (the level's `rest` rules) come back once out of
//! sight, so no puzzle can be spoiled for good.
//!
//! The map is painted in GBA-Studio as six rooms (`project/studio/rooms/`), which
//! `build.rs` stitches where they sit on the world map, as for Sol City. They were laid
//! out by `tools/satoshi-canyon/build-rooms.py` (run it with `--preview DIR` to draw them
//! without the studio). One map of 360x120 tiles:
//!
//! - `btc-canyon` (columns 0-119): the ranch, the cave to the mine, and Eagle Mesa. Up
//!   the steps to the chasm cart; past it a prop to shoot, whose ore drops into a step; a
//!   pink-crate arch; a laser grid; and the gondola to the summit, where the first signer
//!   waits;
//! - `btc-town` (120-239): Satoshi Gulch, the hub: CL207 and the sheriff, the saloon and
//!   its lift to the roof, the mine lift under the headframe, the bank, and the water
//!   tower, reached by tramway from the saloon's roof, from which another tramway runs
//!   to the jail's roof;
//! - `btc-gorge` (240-329): the gorge, crossed by cart, and the jail (in by its pink
//!   crates or down its skylight): beat the Bad Cops, shoot out the bricks and free the
//!   Bitcoin Puppet, who opens the gate to the second signer. Boot Hill behind it;
//! - `satoshi-mine` and `satoshi-deep` (rows 60-119): level 1, the rail yard with its
//!   lava cart; level 2, the crystal caverns, whose lift's lever hides behind a laser
//!   grid (shoot through it); level 3, the Deep: a lava lake crossed by cart, a lever
//!   walled up behind ore, and the third signer high on a ledge; east, the vault door;
//! - `inscriber-vault` (columns 330-359, the bottom screen): the arena. Beating THE
//!   INSCRIBER clears the level.

use crate::{
    bot::Act,
    level::{BossKind, Level, Markers, Theme, Worth},
    talk::{Line, Speaker},
};

include!(concat!(env!("OUT_DIR"), "/satoshi_canyon.rs"));

/// The route bot's way through, as (column, the row the feet stand in): west up Eagle
/// Mesa to the first signer, over the town's rooftops by tramway to the jail and the
/// second, then down the mine lift to the Deep for the third, and east to the vault.
static ROUTE: [(i32, i32); 53] = [
    // The town, and west past the ranch.
    (140, 51),
    (92, 51),
    (82, 48),
    (76, 45),
    (63, 45),
    (59, 39),
    // 6: the chasm cart.
    (48, 38),
    (22, 38),
    // 8: shoot the prop, and climb the ore it drops.
    (19, 39),
    (9, 35),
    (5, 28),
    (14, 22),
    (28, 22),
    // 13: the gondola to the summit.
    (39, 21),
    (64, 9),
    // 15: the first signer.
    (71, 9),
    (84, 51),
    (140, 51),
    // 18: the saloon's lift.
    (178, 50),
    (178, 36),
    // 20: the tramway to the water tower, and 22, on to the jail.
    (170, 35),
    (218, 27),
    (235, 27),
    (271, 39),
    // Down the skylight.
    (289, 45),
    (295, 51),
    (301, 51),
    // 27: the second signer, behind the Puppet's gate.
    (306, 51),
    (288, 45),
    (283, 39),
    // 30: home by tramway.
    (271, 39),
    (235, 27),
    (186, 51),
    // 33: the mine lift, down to level 1.
    (191, 51),
    (191, 74),
    // West, down the shaft's planks to level 2 and east to the middle lift.
    (101, 80),
    (104, 85),
    (101, 90),
    (110, 95),
    (151, 95),
    (151, 114),
    // 38: the lava lake's cart.
    (102, 114),
    (67, 114),
    // Over the pillar to the signer's lift.
    (35, 109),
    (21, 114),
    (21, 105),
    // 43: the third signer.
    (15, 105),
    (30, 115),
    // Back over the pillar and the lake.
    (35, 109),
    (67, 114),
    (102, 114),
    // East to the vault.
    (200, 115),
    (300, 115),
];

/// A lever or signer shot from where the bot stands: facing `face`, aiming level.
const fn shoot(face: i8, col: i32, row: i32, on: bool) -> Act {
    Act::Shoot { face, up: 0, diagonal: false, col, row, on }
}

/// What the bot does at those waypoints.
static ACTS: [(u8, Act); 27] = [
    (6, shoot(1, 53, 38, true)),
    (6, Act::Ride { col: 21, row: 38 }),
    (8, Act::Break { face: -1, up: 1, diagonal: true, col: 10, row: 31 }),
    (13, shoot(1, 43, 21, true)),
    (13, Act::Ride { col: 63, row: 9 }),
    (15, shoot(1, 74, 9, true)),
    (18, shoot(1, 183, 50, true)),
    (18, Act::Ride { col: 178, row: 36 }),
    (20, shoot(-1, 167, 35, true)),
    (20, Act::Ride { col: 218, row: 27 }),
    (22, shoot(-1, 231, 26, true)),
    (22, Act::Ride { col: 271, row: 39 }),
    (27, shoot(1, 308, 51, true)),
    (30, shoot(1, 281, 38, false)),
    (30, Act::Ride { col: 235, row: 27 }),
    (33, shoot(-1, 187, 50, true)),
    (33, Act::Ride { col: 191, row: 74 }),
    (39, shoot(1, 164, 94, true)),
    (39, Act::Ride { col: 151, row: 114 }),
    (41, shoot(1, 108, 114, true)),
    (41, Act::Ride { col: 67, row: 114 }),
    (44, Act::Break { face: 1, up: 0, diagonal: false, col: 32, row: 112 }),
    (44, shoot(1, 34, 114, true)),
    (44, Act::Ride { col: 21, row: 105 }),
    (46, shoot(-1, 11, 105, true)),
    (49, shoot(-1, 63, 114, false)),
    (49, Act::Ride { col: 102, row: 114 }),
];

static MARKERS: Markers = Markers::scan(ROWS);

/// THE INSCRIBER, when the vault's arena closes behind the wassie.
static BOSS_TALK: [Line; 5] = [
    Line { speaker: Speaker::Inscriber, rows: &["HALT. THREE KEYS? YOU", "SIGNED MY MULTISIG?!"] },
    Line { speaker: Speaker::Inscriber, rows: &["EVERY SAT IN HERE IS", "INSCRIBED. RARE. MINE."] },
    Line { speaker: Speaker::Wassie, rows: &["YOU LOCKED UP A PUPPET", "FOR HODLING."] },
    Line { speaker: Speaker::Inscriber, rows: &["AND I WILL INSCRIBE", "YOU NEXT. HOLD STILL."] },
    Line { speaker: Speaker::Wassie, rows: &["NOT YOUR KEYS,", "NOT YOUR VAULT."] },
];

pub static SATOSHI_CANYON: Level = Level {
    name: "SATOSHI CANYON",
    subtitle: "GM FROM THE FAR WEST",
    theme: Theme::SatoshiCanyon,
    boss_name: "THE INSCRIBER",
    boss_talk: &BOSS_TALK,
    boss: BossKind::Inscriber,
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
    acts: &ACTS,
    rest: true,
    doors: &DOORS,
};
