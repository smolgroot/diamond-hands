//! Level 3: Sol City, the morning after the casino. A Miami of the Solana ecosystem on a
//! bright, funky day: the beach, Ocean Drive's art deco boulevard (the hub), the MagicEden
//! dino zoo, the marina and the Wormhole building, with a third dimension: doorways that
//! step into buildings and behind them (press Up in front of one, see [`crate::level::Door`]).
//!
//! A metroidvania. Two pieces of gear can be found in either order and each reopens places
//! seen earlier: the CANNONBALL (Down and A in the air: a slam that breaks cracked tiles)
//! and the BASS CANNON (a charged beam that shatters chrome, and every chrome block touching
//! it). Puzzle blocks (sand, crates) grow back once off screen (`rest`), but cracked tiles and
//! chrome that were broken stay broken, saved with the run. Everything converges on the
//! Wormhole portal, which needs the power back, a slammed floor and a shattered vault.
//!
//! The map is painted in GBA-Studio as thirteen rooms (`project/studio/rooms/`), which
//! `build.rs` stitches where they sit on the world map: one map of 360x100 tiles, laid out
//! by `tools/sol-city/build-rooms.py` (run it with `--preview DIR` to draw them without the
//! studio). A room is a camera zone; the beach and Ocean Drive, the three tunnels, scroll as
//! one.
//!
//! - `beach` (columns 0-89, rows 0-39): the pier and the lifeguard's tower, the cracked patch
//!   (33-34) over the beach tunnels, the sandcastle arcade under the beach club (a plug of sand
//!   blocks to shoot clear; on the club's roof a diamond tower whose prop, when shot, drops a
//!   crate into the step up), the chrome cabana (a diamond safe, over its awning), and the grate
//!   (80-83) the tunnels climb out through;
//! - `ocean-drive` (90-209, the hub): the Solana Sands hotel (door 1 into the lobby, door 2 from
//!   the hotel's roof, a walled pool deck where the Cannonball waits, and a cracked tile in it
//!   to slam through at once), the cafe (door 3 to the back alley, door 10 from the alley's
//!   roofs), the cracked manhole (144) down to the storm drain, a chrome kiosk, the plaza's grate
//!   (161-164), the arcade (door 6), the club's rooftop terrace (door 5, only by the door) and
//!   the zookeeper, at the zoo's end;
//! - `hotel` (90-119, rows 60-99): lobby, a luggage tower to lower by shooting its top trunk,
//!   plank and slab, then a prop (sand) on the third floor's edge that holds a trunk high: shot
//!   from below, the trunk drops against the slab and is the step up to door 2;
//! - `back-alley` (180-299, rows 60-99): Ocean Drive from behind, every door where its twin out
//!   front is (column + 90): fire escapes up to the cafe's roof (door 10), rooftops over the
//!   middle block (a cracked vault hides in it) and down to the club's door (4) and the arcade's
//!   back door (11);
//! - `club` (120-179, rows 60-79): the pool party. A prop (sand) holds a speaker crate high on
//!   the DJ's stage; shot, it drops against the stage and is the step up to the DJ and the Bass
//!   Cannon, and the stage door (5);
//! - `arcade` (120-179, rows 80-99): neon cabinets and a stash behind a wall of chrome;
//! - `jurassic-zoo` (210-299, rows 0-39): the timber park gate with its flames, a plaza, two
//!   paddocks of loose dinos (fenced once the power is back) with canopy walkways over them, the
//!   feeding pit (261-262, a cracked tile down to the breaker's alcove) and the great exit gate
//!   (293), shut until the power is back;
//! - `beach-tunnels`, `storm-drain`, `service-tunnels` (rows 40-59): aquarium glass. Service
//!   shafts of planks climb to a grate in the street above each (a way up and no way down). The
//!   breaker (267) sits in an alcove under the feeding pit, plugged with sand towards the
//!   tunnel. At the west end of the beach tunnels two stacked cracked tiles (4-5) cover the lair:
//!   one slam breaks both;
//! - `crab-lair` (0-59, rows 60-79): down from the tunnels, a zigzag to a beacon, the arena of
//!   the Big Crab Bot (the level's only boss, which doesn't end it), a sand wall and Smolsnip's
//!   cell with the pipe door (7) back to the beach tunnels;
//! - `marina` (300-359, rows 0-39): a quay below the zoo's cliff, a channel (too wide to cross
//!   on the jetpack) the speedboat crosses when a lever is shot, the east pier and its crane up to
//!   the Wormhole tower's roof, where a blockade bot (a slam breaks it) stands by the skylight, a
//!   cracked tile over a chute into the HQ; the tower's front door (8) is at its foot;
//! - `wormhole-hq` (300-359, rows 40-99): the lobby (door 8, the chute), the lift gate (330,
//!   power), a pit down to the lab and a cracked tile (340) in its floor, the vault of chrome
//!   (346-349) and the portal, with the cosmonaut wassie by it. Grates (a way up) climb back.
//!
//! The lock-and-key graph is proved by `tests/sol_city.rs`: each gear can be got to with no gear
//! and without the other, the breaker needs a broken floor, and the portal needs the power, a
//! broken floor and the shattered chrome; from every beacon the hub is in reach with the cracked
//! tiles and chrome standing.

use crate::{
    bot::Act,
    level::{Level, Markers, Theme, Worth},
    talk::{Line, Speaker},
};

include!(concat!(env!("OUT_DIR"), "/sol_city.rs"));

/// The route bot's way through, as (column, the row the feet stand in).
static ROUTE: [(i32, i32); 54] = [
    // The beach: through the sandcastle arcade, over the chrome cabana's awning, east.
    (57, 35),   // 0
    (67, 35),   // 1
    (72, 30),   // 2
    (79, 35),   // 3
    // Ocean Drive, and the hotel's door.
    (102, 35),   // 4
    // The hotel: lower the luggage tower, climb to the balcony, plank A, the second floor,
    // then shoot the prop that holds the trunk, climb the trunk and go out by the roof door.
    (100, 95),   // 5
    (112, 87),   // 6
    (111, 83),   // 7
    (107, 79),   // 8
    (98, 79),   // 9
    (106, 77),   // 10
    (114, 71),   // 11
    // The roof: the Cannonball, then the cracked tile, down to the street.
    (109, 13),   // 12
    (111, 13),   // 13
    (114, 23),   // 14
    (106, 35),   // 15
    // The cafe's door to the back alley, up the fire escapes to the cafe's roof, over the
    // middle block and down east to the club's door.
    (124, 35),   // 16
    (223, 95),   // 17
    (221, 91),   // 18
    (225, 87),   // 19
    (221, 83),   // 20
    (224, 79),   // 21
    (232, 81),   // 22
    (241, 79),   // 23
    (256, 95),   // 24
    (285, 95),   // 25
    // The club: drop the speaker crate against the stage, climb it, take the Bass Cannon,
    // out by the stage door onto the roof terrace.
    (144, 75),   // 26
    (137, 73),   // 27
    (134, 67),   // 28
    (126, 67),   // 29
    (133, 67),   // 30
    // Off the terrace; the manhole into the storm drain; through the sand plug to the breaker.
    (201, 35),   // 31
    (153, 29),   // 32
    (143, 35),   // 33
    (146, 55),   // 34
    (152, 55),   // 35
    (255, 55),   // 36
    (267, 55),   // 37
    // The hatch up to the zoo and the exit gate.
    (285, 51),   // 38
    (285, 47),   // 39
    (285, 43),   // 40
    (285, 39),   // 41
    (285, 35),   // 42
    (298, 35),   // 43
    // The marina: the lever, the boat, the east pier, the tower's front door.
    (312, 35),   // 44
    (336, 35),   // 45
    (348, 35),   // 46
    // The HQ: through the lift gate, down the gallery's pit, along the lab to the cracked
    // tile, down to the chrome vault, the cosmonaut and the portal.
    (333, 55),   // 47
    (326, 55),   // 48
    (302, 75),   // 49
    (338, 75),   // 50
    (342, 95),   // 51
    (345, 95),   // 52
    (351, 95),   // 53
];

/// A lever or signer shot from where the bot stands: facing `face`, aiming level.
const fn shoot(face: i8, col: i32, row: i32, on: bool) -> Act {
    Act::Shoot { face, up: 0, diagonal: false, col, row, on }
}

/// What the bot does at those waypoints.
static ACTS: [(u8, Act); 17] = [
    (0, Act::Break { face: 1, up: 0, diagonal: false, col: 58, row: 35 }),
    (4, Act::Enter { col: 94, row: 95 }),
    (5, Act::Break { face: 1, up: 1, diagonal: true, col: 106, row: 89 }),
    (9, Act::Break { face: 1, up: 1, diagonal: true, col: 107, row: 71 }),
    (11, Act::Enter { col: 96, row: 13 }),
    (13, Act::Pound { col: 111, row: 15 }),
    (16, Act::Enter { col: 214, row: 95 }),
    (25, Act::Enter { col: 173, row: 75 }),
    (26, Act::Break { face: -1, up: 1, diagonal: true, col: 135, row: 67 }),
    (30, Act::Enter { col: 193, row: 17 }),
    (33, Act::Pound { col: 144, row: 37 }),
    (36, Act::Break { face: 1, up: 0, diagonal: false, col: 257, row: 55 }),
    (44, shoot(-1, 309, 35, true)),
    (44, Act::Ride { col: 333, row: 35 }),
    (46, Act::Enter { col: 347, row: 55 }),
    (50, Act::Pound { col: 340, row: 77 }),
    (52, Act::Charge { face: 1, up: 0, diagonal: false, col: 347, row: 95 }),
];

static MARKERS: Markers = Markers::scan(ROWS);

/// The Big Crab Bot, when its arena closes behind the wassie.
static BOSS_TALK: [Line; 4] = [
    Line { speaker: Speaker::CrabBot, rows: &["WHO ARE YOU? HOW DARE", "YOU COME DOWN HERE?"] },
    Line { speaker: Speaker::CrabBot, rows: &["I'M DOING EXPERIMENTS", "ON THIS WEIRD CRAB", "SPECIMEN..."] },
    Line { speaker: Speaker::CrabBot, rows: &["...TO BUILD MY CRAB", "BOT ARMY! SNIP SNIP!"] },
    Line { speaker: Speaker::Wassie, rows: &["LET THE LITTLE GUY GO."] },
];

pub static SOL_CITY: Level = Level {
    name: "SOL CITY",
    subtitle: "GM FROM THE BEACH",
    theme: Theme::SolCity,
    boss_name: "BIG CRAB BOT",
    boss_talk: &BOSS_TALK,
    boss: crate::level::BossKind::Crab,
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
