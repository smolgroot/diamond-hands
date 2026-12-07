//! The levels in play order, and the places on the world map.

pub mod badlands;
pub mod eth_city;
pub mod satoshi_canyon;
pub mod sol_city;
pub mod trenches;

use crate::{arrival::Arrival, level::Level};

pub static ALL: [&Level; 5] =
    [&badlands::BADLANDS, &trenches::TRENCHES, &sol_city::SOL_CITY, &eth_city::ETH_CITY, &satoshi_canyon::SATOSHI_CANYON];

/// Whether this build can play `level`: a level painted in GBA-Studio needs the studio
/// ROM (the `studio` feature). Elsewhere it shows on the map as coming soon.
pub const fn playable_here(level: &Level) -> bool {
    !level.studio || cfg!(feature = "studio")
}

/// Which levels a save file has cleared: bit `i` is level `i`. A `u8` holds eight
/// levels; widen it (and the save format) before adding a ninth.
pub type Cleared = u8;

/// Every level cleared.
pub const ALL_CLEARED: Cleared = ((1u16 << ALL.len()) - 1) as Cleared;

/// Whether level `index` is cleared in `cleared`.
pub const fn is_cleared(cleared: Cleared, index: u8) -> bool {
    cleared & (1 << index) != 0
}

/// Whether the level before `index` is cleared (or `index` is the first), built yet or
/// not.
pub const fn is_reached(cleared: Cleared, index: u8) -> bool {
    index == 0 || is_cleared(cleared, index - 1)
}

/// Levels unlock in order: the first is always open, each later one once the level
/// before it is cleared.
pub const fn is_unlocked(cleared: Cleared, index: u8) -> bool {
    (index as usize) < ALL.len() && is_reached(cleared, index)
}

/// The first level not yet cleared, or the last level when all are.
pub fn frontier(cleared: Cleared) -> u8 {
    (0..ALL.len() as u8)
        .find(|&i| !is_cleared(cleared, i))
        .unwrap_or(ALL.len() as u8 - 1)
}

/// Level `index`'s arrival scene, played when a run starts it fresh.
pub fn arrival(index: u8) -> Option<&'static Arrival> {
    match index {
        0 => Some(&badlands::ARRIVAL),
        _ => None,
    }
}

/// Level `index`, or the last one when out of range.
pub fn get(index: u8) -> &'static Level {
    ALL[(index as usize).min(ALL.len() - 1)]
}

/// A stop on the world map.
#[derive(Debug)]
pub struct Place {
    pub name: &'static str,
    pub blurb: &'static str,
    /// Where its marker sits on the 240x160 map screen.
    pub x: i32,
    pub y: i32,
    /// Its place in the play order: level number minus one.
    pub order: u8,
    /// Index into [`ALL`], or `None` while the level is still being built.
    pub level: Option<u8>,
}

impl Place {
    /// The level this build can play here, if any.
    fn built(&self) -> Option<u8> {
        self.level.filter(|&i| playable_here(ALL[i as usize]))
    }
}

/// How a place shows on the map for a save file.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlaceStatus {
    /// Beaten; it can be replayed.
    Cleared,
    /// Unlocked and not yet beaten.
    Open,
    /// Built, but the level before it isn't cleared yet.
    Locked,
    /// No level here yet.
    Soon,
    /// Unlocked by clearing the level before it, but not built yet.
    Upcoming,
}

impl Place {
    pub fn status(&self, cleared: Cleared) -> PlaceStatus {
        match self.built() {
            None if is_reached(cleared, self.order) => PlaceStatus::Upcoming,
            None => PlaceStatus::Soon,
            Some(i) if is_cleared(cleared, i) => PlaceStatus::Cleared,
            Some(i) if is_unlocked(cleared, i) => PlaceStatus::Open,
            Some(_) => PlaceStatus::Locked,
        }
    }

    /// Whether A starts its level.
    pub fn playable(&self, cleared: Cleared) -> bool {
        matches!(self.status(cleared), PlaceStatus::Cleared | PlaceStatus::Open)
    }
}

/// In play order, the order the map cursor walks them: clockwise round the four islands,
/// from the south west back to it, a bridge between each place and the next. The map's
/// picture is drawn by `tools/world-map/draw-map.py`, with its roads through these points.
pub static MAP: [Place; 5] = [
    Place {
        name: "THE BADLANDS",
        blurb: "MOSSY CLIFFS. BERA 3000 WAITS.",
        x: 36,
        y: 96,
        order: 0,
        level: Some(0),
    },
    Place {
        name: "SOLANA TRENCHES",
        blurb: "MEMECOIN CASINO. SAM RUNS IT.",
        x: 56,
        y: 44,
        order: 1,
        level: Some(1),
    },
    Place {
        name: "SOL CITY",
        blurb: "DOORS, DINOS AND A WORMHOLE.",
        x: 184,
        y: 44,
        order: 2,
        level: Some(2),
    },
    Place {
        name: "ETHEREUM CITY",
        blurb: "CL207'S PLASMA SHIELD AWAITS.",
        x: 200,
        y: 96,
        order: 3,
        level: Some(3),
    },
    Place {
        name: "SATOSHI CANYON",
        blurb: "THE FAR WEST. MIND THE MINES.",
        x: 88,
        y: 92,
        order: 4,
        level: Some(4),
    },
];

/// The corners of the road from each place to the next, both places included. Every
/// stretch is level or upright.
pub static ROADS: [&[(i32, i32)]; MAP.len() - 1] = [
    &[(36, 96), (36, 84), (56, 84), (56, 44)],
    &[(56, 44), (92, 44), (92, 36), (148, 36), (148, 44), (184, 44)],
    &[(184, 44), (212, 44), (212, 96), (200, 96)],
    &[(200, 96), (160, 96), (160, 104), (100, 104), (100, 92), (88, 92)],
];

/// Where a walk along the road from place `from` to the later place `to` has got to,
/// `t` of `n` steps in, at an even pace.
pub fn walk(from: usize, to: usize, t: i32, n: i32) -> (i32, i32) {
    let stretches = || ROADS[from..to].iter().flat_map(|road| road.windows(2));
    let length = |s: &[(i32, i32)]| (s[1].0 - s[0].0).abs() + (s[1].1 - s[0].1).abs();
    let mut left = stretches().map(length).sum::<i32>() * t.clamp(0, n) / n;
    for s in stretches() {
        let len = length(s);
        if left <= len {
            let (a, b) = (s[0], s[1]);
            return (a.0 + (b.0 - a.0).signum() * left, a.1 + (b.1 - a.1).signum() * left);
        }
        left -= len;
    }
    (MAP[to].x, MAP[to].y)
}

/// The map place for level `index`, or the first place.
pub fn place_of(index: u8) -> usize {
    MAP.iter().position(|p| p.level == Some(index)).unwrap_or(0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn levels_unlock_one_after_another() {
        assert!(is_unlocked(0, 0));
        assert!(!is_unlocked(0, 1));
        assert!(is_unlocked(0b1, 1));
        assert!(!is_unlocked(ALL_CLEARED, ALL.len() as u8), "no level past the last");
        assert_eq!(frontier(0), 0);
        assert_eq!(frontier(0b1), 1);
        assert_eq!(frontier(ALL_CLEARED), ALL.len() as u8 - 1);
    }

    #[test]
    fn roads_join_each_place_to_the_next() {
        for (i, road) in ROADS.iter().enumerate() {
            assert_eq!(road[0], (MAP[i].x, MAP[i].y));
            assert_eq!(road[road.len() - 1], (MAP[i + 1].x, MAP[i + 1].y));
            assert!(road.windows(2).all(|s| s[0].0 == s[1].0 || s[0].1 == s[1].1), "road {i} has a slant");
        }
    }

    #[test]
    fn a_walk_follows_the_road() {
        assert_eq!(walk(0, 1, 0, 72), (36, 96));
        // 72 pixels of road: 12 up, 20 across, then 40 up to the Trenches.
        assert_eq!(walk(0, 1, 12, 72), (36, 84));
        assert_eq!(walk(0, 1, 22, 72), (46, 84));
        assert_eq!(walk(0, 1, 72, 72), (56, 44));
        assert_eq!(walk(0, 2, 72, 72), (MAP[2].x, MAP[2].y));
    }

    #[test]
    fn places_show_cleared_open_locked_and_soon() {
        use PlaceStatus::*;
        let status = |cleared| MAP.each_ref().map(|p| p.status(cleared));
        let studio = if cfg!(feature = "studio") { Locked } else { Soon };
        assert_eq!(status(0), [Open, Locked, studio, studio, studio]);
        assert_eq!(status(0b1), [Cleared, Open, studio, studio, studio]);
        if cfg!(feature = "studio") {
            assert_eq!(status(0b11), [Cleared, Cleared, Open, Locked, Locked], "clearing level 2 unlocks Sol City");
            assert_eq!(status(0b111), [Cleared, Cleared, Cleared, Open, Locked], "and Sol City unlocks Ethereum City");
            assert_eq!(status(0b1111), [Cleared, Cleared, Cleared, Cleared, Open], "and Ethereum City unlocks Satoshi Canyon");
            assert_eq!(status(0b11111), [Cleared, Cleared, Cleared, Cleared, Cleared]);
        } else {
            assert_eq!(status(0b11), [Cleared, Cleared, Upcoming, Soon, Soon], "Sol City needs the studio ROM");
        }
        assert!(!MAP[1].playable(0) && MAP[1].playable(0b1));
    }
}
