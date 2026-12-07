//! Blocks the wassie can shoot apart: sand on the beach, crates on the dock, soil in
//! the zoo, adobe bricks in Satoshi Canyon's town and gold ore in its mines, and old GPU
//! mining rigs in Ethereum City. Ethereum City's plasma-glass crates are blocks too, but
//! bolts clank off them: only the plasma shield's bubble shatters one (see
//! [`BlockLook::shot_proof`] and `World`'s crate rule). Sol City adds two more that
//! shots clank off, each for one piece of gear: cracked tiles for the Cannonball slam
//! ([`BlockLook::poundable`]) and chrome for the Bass Cannon
//! ([`BlockLook::bass_breaks`]).
//!
//! A block is a 16x16 solid that moves: the map only holds its marker (`n`, `u`, `y`,
//! `1`, `2`, `9`, `0`, `(` or `)`, air like any marker) at its bottom-left tile, and
//! [`Map`] lays the blocks still standing over the map wherever they are now. Each one
//! is also an actor ([`crate::enemy::ActorKind::Block`]), drawn as a sprite since the
//! background can't change under it, and kept broken through a respawn or a saved game
//! by the run's taken mask.
//!
//! Blocks fall: one with nothing under it, rock or another block, drops under gravity
//! until it lands ([`Blocks::fall`]). Blocks only ever move straight down, so the
//! columns they cover are known when the level starts, and [`Map`] only looks at the
//! blocks in those columns.
//!
//! In a forgiving level ([`Level::rest`]) a broken or fallen block is put back where it
//! rests as the level starts, once nobody is looking (see `World`'s regrowth). A
//! lasting block ([`BlockLook::lasting`]) broken there stays broken, and whatever rested
//! on it comes to rest lower for good ([`Blocks::rehome`]).

use crate::{
    FX, TILE,
    level::{Level, Terrain, Tile},
    physics::Rect,
    player::{GRAVITY_FX, MAX_FALL_FX},
    rig::Wagons,
};

/// Most breakable blocks in one level, for the bits of a `u64`.
pub const MAX_BLOCKS: usize = 64;
const _: () = assert!(MAX_BLOCKS <= u64::BITS as usize);
/// A block's side in pixels.
pub const BLOCK: i32 = 16;
/// Map columns [`Blocks::columns`] can mark; a block further right is checked anyway.
const COLUMN_BITS: usize = 512;

/// What a block is made of: only its look, its toughness and the dust it makes differ.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum BlockLook {
    /// A block of packed sand on the beach.
    Sand,
    /// A wooden crate on the dock.
    Crate,
    /// A clod of soil in the zoo's paddocks.
    Soil,
    /// An adobe brick in Satoshi Canyon's town: the jail's wall.
    Brick,
    /// A block of gold ore in the Satoshi mines.
    Ore,
    /// An old GPU mining rig, left over from proof of work, in Ethereum City.
    Rig,
    /// A pink plasma-glass crate in Ethereum City: bolts and beams clank off it, and
    /// the plasma shield's bubble shatters it for a charge, pushed into from the side or
    /// bumped from below. Stood on, it is a step like any block.
    Plasma,
    /// A cracked deco tile in Sol City: bolts and beams, the Bass Cannon's too, clank
    /// off it; only a Cannonball slam (or a fall onto someone) breaks it, for good.
    Cracked,
    /// A block of mirror chrome in Sol City: bolts, plain beams and the slam do nothing
    /// to it; only the Bass Cannon's beam (or a fall onto someone) shatters it, for
    /// good.
    Chrome,
}

impl BlockLook {
    /// The look whose marker is `c`.
    pub fn from_marker(c: u8) -> Option<BlockLook> {
        Some(match c {
            b'n' => BlockLook::Sand,
            b'u' => BlockLook::Crate,
            b'y' => BlockLook::Soil,
            b'1' => BlockLook::Brick,
            b'2' => BlockLook::Ore,
            b'9' => BlockLook::Rig,
            b'0' => BlockLook::Plasma,
            b'(' => BlockLook::Cracked,
            b')' => BlockLook::Chrome,
            _ => return None,
        })
    }

    /// Shots it takes to break: one laser bolt does 1, a charged beam more. A shot-proof
    /// block takes no shots at all ([`BlockLook::shot_proof`]): whatever does break it
    /// breaks it at once.
    pub fn hp(self) -> i32 {
        match self {
            BlockLook::Plasma | BlockLook::Cracked | BlockLook::Chrome => 1,
            BlockLook::Sand | BlockLook::Brick => 2,
            BlockLook::Soil | BlockLook::Ore | BlockLook::Rig => 3,
            BlockLook::Crate => 4,
        }
    }

    /// Bolts and plain beams clank off it without a scratch: a plasma crate (for the
    /// plasma shield's bubble), a cracked tile (for the Cannonball) and chrome (for the
    /// Bass Cannon).
    pub fn shot_proof(self) -> bool {
        matches!(self, BlockLook::Plasma | BlockLook::Cracked | BlockLook::Chrome)
    }

    /// A Cannonball slam coming down on it breaks it: all but plasma and chrome.
    pub fn poundable(self) -> bool {
        !matches!(self, BlockLook::Plasma | BlockLook::Chrome)
    }

    /// The Bass Cannon's beam breaks it outright: all but plasma, and cracked tiles,
    /// which are the slam's alone.
    pub fn bass_breaks(self) -> bool {
        !matches!(self, BlockLook::Plasma | BlockLook::Cracked)
    }

    /// Broken, it stays broken even in a forgiving level ([`Level::rest`]): it is saved
    /// with the run and never grows back.
    pub fn lasting(self) -> bool {
        matches!(self, BlockLook::Cracked | BlockLook::Chrome)
    }
}

/// The level's breakable blocks: where each is, how fast it falls, which actor slot is
/// it, and which are broken.
#[derive(Clone, Copy, Debug)]
pub struct Blocks {
    /// Left tile column of each block.
    cols: [i16; MAX_BLOCKS],
    /// Top edge of each block, in 1/256 pixels.
    y_fx: [i32; MAX_BLOCKS],
    /// Falling speed, in 1/256 pixels a frame.
    vy_fx: [i32; MAX_BLOCKS],
    /// The actor slot of each block.
    slots: [u8; MAX_BLOCKS],
    /// The top edge of each block where it rests as the level starts, in pixels.
    homes: [i16; MAX_BLOCKS],
    len: usize,
    /// One bit per block, in order.
    broken: u64,
    /// One bit per map column some block covers.
    columns: [u32; COLUMN_BITS / 32],
    /// Nothing moved on the last frame of gravity, and nothing has changed since: no
    /// block can fall, so [`Blocks::fall`] has nothing to look for.
    still: bool,
}

impl Blocks {
    pub const EMPTY: Blocks = Blocks {
        cols: [0; MAX_BLOCKS],
        y_fx: [0; MAX_BLOCKS],
        vy_fx: [0; MAX_BLOCKS],
        slots: [0; MAX_BLOCKS],
        homes: [0; MAX_BLOCKS],
        len: 0,
        broken: 0,
        columns: [0; COLUMN_BITS / 32],
        still: false,
    };

    /// Adds the block whose marker is at tile `(tx, ty)`, its actor in `slot`. Returns
    /// false when the list is full.
    pub fn add(&mut self, tx: i32, ty: i32, slot: usize) -> bool {
        if self.len == MAX_BLOCKS {
            return false;
        }
        self.cols[self.len] = tx as i16;
        self.y_fx[self.len] = ((ty + 1) * TILE - BLOCK) * FX;
        self.slots[self.len] = slot as u8;
        self.homes[self.len] = ((ty + 1) * TILE - BLOCK) as i16;
        self.len += 1;
        self.still = false;
        for col in tx..tx + 2 {
            if (0..COLUMN_BITS as i32).contains(&col) {
                self.columns[col as usize / 32] |= 1 << (col % 32);
            }
        }
        true
    }

    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    /// The actor slots of the blocks, in order.
    pub fn slots(&self) -> &[u8] {
        &self.slots[..self.len]
    }

    /// Marks block `i` broken or standing.
    pub fn set_broken(&mut self, i: usize, broken: bool) {
        if broken != self.is_broken(i) {
            self.broken ^= 1 << i;
            self.still = false;
        }
    }

    pub fn is_broken(&self, i: usize) -> bool {
        self.broken & (1 << i) != 0
    }

    /// Block `i` where it is now, in level pixels.
    pub fn rect(&self, i: usize) -> Rect {
        Rect::new(self.cols[i] as i32 * TILE, self.y_fx[i] >> 8, BLOCK, BLOCK)
    }

    /// Block `i` where it rests as the level starts.
    pub fn home(&self, i: usize) -> Rect {
        Rect::new(self.cols[i] as i32 * TILE, self.homes[i] as i32, BLOCK, BLOCK)
    }

    /// Notes where each block comes to rest as the level starts, for [`Blocks::home`]:
    /// one placed over nothing rests where it falls to.
    pub fn record_homes(&mut self, level: &Level) {
        self.rehome(level, self.broken);
    }

    /// Moves homes down to where the blocks come to rest with those in `gone` (one bit
    /// each) out of the way for good: what rested on a lasting block that broke is at
    /// home on whatever is under it now. Where the blocks are now doesn't change. A
    /// block with nothing left to rest on keeps its old home, which nothing holds up.
    pub fn rehome(&mut self, level: &Level, gone: u64) {
        // Lowest home first, so each lands on blocks already at rest. Blocks only move
        // down, so none can come to rest on one that started above it.
        let mut order = [0u8; MAX_BLOCKS];
        for i in 0..self.len {
            let mut k = i;
            while k > 0 && self.homes[order[k - 1] as usize] < self.homes[i] {
                order[k] = order[k - 1];
                k -= 1;
            }
            order[k] = i as u8;
        }
        let mut resting = 0u64;
        for &i in &order[..self.len] {
            let i = i as usize;
            if gone & (1 << i) != 0 {
                continue;
            }
            let col = self.cols[i] as i32;
            let mut bottom = self.homes[i] as i32 + BLOCK;
            while bottom - BLOCK <= level.px_height() {
                let floor = bottom.rem_euclid(TILE) == 0 && (col..col + 2).any(|tx| level.is_floor(tx, bottom / TILE));
                let block = (0..self.len).any(|j| {
                    resting & (1 << j) != 0 && (self.cols[j] as i32 - col).abs() < 2 && self.homes[j] as i32 == bottom
                });
                if floor || block {
                    self.homes[i] = (bottom - BLOCK) as i16;
                    resting |= 1 << i;
                    break;
                }
                // Tile by tile: floors and resting blocks are all on the 8 px grid.
                bottom = (bottom.div_euclid(TILE) + 1) * TILE;
            }
        }
    }

    /// Whether blocks `i` and `j`, where they are now, share a stretch of an edge: side
    /// by side or one on the other, not just corner to corner.
    pub fn touching(&self, i: usize, j: usize) -> bool {
        let (a, b) = (self.rect(i), self.rect(j));
        let across = a.x < b.right() && b.x < a.right();
        let down = a.y < b.bottom() && b.y < a.bottom();
        (across && (a.bottom() == b.y || b.bottom() == a.y)) || (down && (a.right() == b.x || b.right() == a.x))
    }

    /// Whether block `i` covers any of tile row `row` within pixel columns `x0..x1`:
    /// what a wassie standing on that row's top stands on.
    pub fn under(&self, i: usize, x0: i32, x1: i32, row: i32) -> bool {
        let r = self.rect(i);
        !self.is_broken(i) && x0 < r.right() && r.x < x1 && (r.y.div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE)).contains(&row)
    }

    /// Whether block `i` is broken, or no longer at home.
    pub fn displaced(&self, i: usize) -> bool {
        self.is_broken(i) || self.y_fx[i] != self.homes[i] as i32 * FX
    }

    /// Puts block `i` back at home, whole and still.
    pub fn go_home(&mut self, i: usize) {
        self.y_fx[i] = self.homes[i] as i32 * FX;
        self.vy_fx[i] = 0;
        self.set_broken(i, false);
        self.still = false;
    }

    /// Whether block `i` is on its way down.
    pub fn falling(&self, i: usize) -> bool {
        self.vy_fx[i] > 0
    }

    /// The standing block covering pixel `(x, y)`, if one does.
    pub fn at_px(&self, x: i32, y: i32) -> Option<usize> {
        (0..self.len).find(|&i| {
            let r = self.rect(i);
            !self.is_broken(i) && (r.x..r.right()).contains(&x) && (r.y..r.bottom()).contains(&y)
        })
    }

    /// Whether any standing block overlaps tile `(tx, ty)`.
    fn covers(&self, tx: i32, ty: i32) -> bool {
        if (0..COLUMN_BITS as i32).contains(&tx) && self.columns[tx as usize / 32] & (1 << (tx % 32)) == 0 {
            return false;
        }
        (0..self.len).any(|i| {
            // Across first: most blocks are nowhere near the column.
            let col = self.cols[i] as i32;
            if tx < col || tx >= col + BLOCK / TILE || self.is_broken(i) {
                return false;
            }
            let y = self.y_fx[i] >> 8;
            (y.div_euclid(TILE)..=(y + BLOCK - 1).div_euclid(TILE)).contains(&ty)
        })
    }

    /// Whether block `i` rests on something: a floor of the map right under it, or the
    /// top of another standing block.
    fn supported(&self, level: &Level, i: usize) -> bool {
        let r = self.rect(i);
        let bottom = r.bottom();
        let col = self.cols[i] as i32;
        if bottom.rem_euclid(TILE) == 0 {
            let row = bottom / TILE;
            if (col..col + 2).any(|tx| level.is_floor(tx, row)) {
                return true;
            }
        }
        // Across first: most blocks are nowhere near the column.
        (0..self.len).any(|j| {
            (self.cols[j] as i32 - col).abs() < 2 && j != i && !self.is_broken(j) && self.rect(j).y == bottom
        })
    }

    /// One frame of gravity: every standing block with nothing under it falls, a pixel
    /// at a time, until it lands. Lower blocks go first, so a stack comes down
    /// together. A block that falls out of the map breaks. Calls `moved` with each
    /// block that moved this frame.
    pub fn fall(&mut self, level: &Level, mut moved: impl FnMut(usize)) {
        if self.still {
            return;
        }
        let mut any = false;
        // Bottom first: insertion sort of the blocks by their top, lowest first. A map
        // lists them top down, so taken last first each lands in place at once.
        let mut order = [0u8; MAX_BLOCKS];
        for n in 0..self.len {
            let i = self.len - 1 - n;
            let mut k = n;
            while k > 0 && self.y_fx[order[k - 1] as usize] < self.y_fx[i] {
                order[k] = order[k - 1];
                k -= 1;
            }
            order[k] = i as u8;
        }
        for &i in &order[..self.len] {
            let i = i as usize;
            if self.is_broken(i) {
                continue;
            }
            if self.supported(level, i) {
                self.vy_fx[i] = 0;
                continue;
            }
            self.vy_fx[i] = (self.vy_fx[i] + GRAVITY_FX).min(MAX_FALL_FX);
            let target = self.y_fx[i] + self.vy_fx[i];
            // Whole pixels, so a block never sinks past a floor or another block's top.
            while self.y_fx[i] < target {
                let next = ((self.y_fx[i] >> 8) + 1) * FX;
                self.y_fx[i] = next.min(target);
                if self.y_fx[i] & 0xFF == 0 && self.supported(level, i) {
                    self.vy_fx[i] = 0;
                    break;
                }
            }
            if self.y_fx[i] >> 8 > level.px_height() {
                self.set_broken(i, true);
            }
            any = true;
            moved(i);
        }
        self.still = !any;
    }

    /// Lets every block fall until all have landed, as when a saved run comes back
    /// with blocks broken under others.
    pub fn settle(&mut self, level: &Level) {
        for _ in 0..level.px_height() {
            let mut any = false;
            self.fall(level, |_| any = true);
            if !any {
                break;
            }
        }
    }
}

/// The level as the wassie has left it: the blocks still standing are rock where they
/// are now, and the wagons' decks are platforms where they are.
#[derive(Clone, Copy)]
pub struct Map<'a> {
    pub level: &'a Level,
    pub blocks: &'a Blocks,
    pub wagons: &'a Wagons,
}

impl Terrain for Map<'_> {
    fn tile(&self, tx: i32, ty: i32) -> Tile {
        let tile = self.level.tile(tx, ty);
        if tile != Tile::Solid && self.blocks.covers(tx, ty) {
            return Tile::Solid;
        }
        tile
    }

    fn platform(&self, x0: i32, x1: i32, from_bottom: i32, to_bottom: i32) -> Option<i32> {
        self.wagons.platform(x0, x1, from_bottom, to_bottom)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    static ROWS: [&str; 6] = ["......", "......", "......", "......", "......", "######"];
    static LEVEL: Level = Level { rows: &ROWS, ..Level::BASE };

    /// Two blocks stacked at columns 2-3 on the floor of row 5: markers at row 4 and 2.
    fn stack() -> Blocks {
        let mut blocks = Blocks::EMPTY;
        assert!(blocks.add(2, 4, 0));
        assert!(blocks.add(2, 2, 1));
        blocks
    }

    #[test]
    fn a_block_is_rock_until_it_breaks() {
        let mut blocks = stack();
        let map = Map { level: &LEVEL, blocks: &blocks, wagons: &Wagons::EMPTY };
        assert!((1..5).all(|ty| (2..4).all(|tx| map.tile(tx, ty) == Tile::Solid)));
        assert_eq!(map.tile(1, 4), Tile::Empty);
        assert_eq!(blocks.at_px(20, 36), Some(0));
        blocks.set_broken(0, true);
        let map = Map { level: &LEVEL, blocks: &blocks, wagons: &Wagons::EMPTY };
        assert_eq!(map.tile(2, 4), Tile::Empty, "broken, it is air");
        assert_eq!(map.tile(2, 5), Tile::Solid, "the floor under it stays");
    }

    #[test]
    fn a_block_with_nothing_under_it_falls_and_lands() {
        let mut blocks = stack();
        blocks.fall(&LEVEL, |_| panic!("a stack on the floor stays put"));
        blocks.set_broken(0, true);
        let mut frames = 0;
        while frames < 60 {
            let mut moved = false;
            blocks.fall(&LEVEL, |_| moved = true);
            if !moved {
                break;
            }
            frames += 1;
        }
        assert!(frames > 1 && frames < 60, "it drops over a few frames: {frames}");
        assert_eq!(blocks.rect(1).bottom(), 5 * TILE, "on the floor");
        assert!(!blocks.falling(1));
    }

    #[test]
    fn a_stack_at_rest_is_not_looked_at_again_until_something_changes() {
        let mut blocks = stack();
        blocks.fall(&LEVEL, |_| panic!("a stack on the floor stays put"));
        assert!(blocks.still);
        blocks.set_broken(0, false);
        assert!(blocks.still, "no change");
        blocks.set_broken(0, true);
        assert!(!blocks.still);
        blocks.settle(&LEVEL);
        assert!(blocks.still && blocks.displaced(1));
        blocks.go_home(0);
        blocks.go_home(1);
        assert!(!blocks.displaced(0) && !blocks.displaced(1));
        blocks.fall(&LEVEL, |_| panic!("home again, they stay"));
    }

    #[test]
    fn a_block_placed_over_nothing_is_at_home_where_it_lands() {
        let mut blocks = Blocks::EMPTY;
        blocks.add(2, 1, 0);
        blocks.record_homes(&LEVEL);
        assert_eq!(blocks.home(0), Rect::new(16, 24, BLOCK, BLOCK), "on the floor");
        assert!(blocks.displaced(0), "still up where it was placed");
        blocks.settle(&LEVEL);
        assert!(!blocks.displaced(0));
    }

    #[test]
    fn more_than_thirty_two_blocks_keep_their_own_bits() {
        let mut blocks = Blocks::EMPTY;
        for i in 0..MAX_BLOCKS {
            assert!(blocks.add(2 * i as i32, 4, i));
        }
        assert!(!blocks.add(0, 2, 0), "full");
        for i in [0, 31, 32, 33, MAX_BLOCKS - 1] {
            blocks.set_broken(i, true);
            assert!((0..MAX_BLOCKS).all(|j| blocks.is_broken(j) == (j == i)), "block {i} alone");
            blocks.set_broken(i, false);
        }
    }

    #[test]
    fn homes_move_down_past_a_block_gone_for_good() {
        let mut blocks = stack();
        blocks.record_homes(&LEVEL);
        assert_eq!((blocks.home(0).y, blocks.home(1).y), (24, 8));
        blocks.rehome(&LEVEL, 1);
        assert_eq!(blocks.home(1).y, 24, "the upper one rests on the floor now");
        assert_eq!(blocks.home(0).y, 24, "the one gone keeps its home");
        // Where they are hasn't changed: the upper one is displaced until it falls.
        assert!(blocks.displaced(1));
        blocks.set_broken(0, true);
        blocks.settle(&LEVEL);
        assert!(!blocks.displaced(1), "gravity agrees");
    }

    #[test]
    fn homes_agree_with_gravity_for_a_tall_offset_pile() {
        // A zigzag pile with a ledge under part of it, listed top down as a map would.
        static ROWS: [&str; 12] = [
            "........", "........", "........", "........", "........", "........",
            "........", "......##", "........", "........", "........", "########",
        ];
        static PILE: Level = Level { rows: &ROWS, ..Level::BASE };
        let place = |blocks: &mut Blocks| {
            for (n, (tx, ty)) in [(1, 1), (5, 2), (2, 4), (5, 5), (1, 8), (3, 9)].into_iter().enumerate() {
                assert!(blocks.add(tx, ty, n));
            }
        };
        for gone in 0..64u64 {
            let mut walked = Blocks::EMPTY;
            place(&mut walked);
            walked.rehome(&PILE, gone);
            let mut fallen = Blocks::EMPTY;
            place(&mut fallen);
            for i in 0..fallen.len() {
                fallen.set_broken(i, gone & (1 << i) != 0);
            }
            fallen.settle(&PILE);
            for i in (0..fallen.len()).filter(|&i| !fallen.is_broken(i)) {
                assert_eq!(walked.home(i), fallen.rect(i), "block {i} with {gone:#b} gone");
            }
        }
    }

    #[test]
    fn touching_is_by_an_edge_not_a_corner() {
        let mut blocks = Blocks::EMPTY;
        // Two side by side, one on the first, one off its corner.
        blocks.add(0, 4, 0);
        blocks.add(2, 4, 1);
        blocks.add(0, 2, 2);
        blocks.add(4, 2, 3);
        assert!(blocks.touching(0, 1) && blocks.touching(1, 0) && blocks.touching(0, 2));
        assert!(!blocks.touching(1, 2), "corner to corner");
        assert!(!blocks.touching(1, 3), "corner to corner");
        assert!(!blocks.touching(0, 3));
    }

    #[test]
    fn each_gear_breaks_its_own_blocks() {
        use BlockLook::*;
        for look in [Sand, Crate, Soil, Brick, Ore, Rig] {
            assert!(!look.shot_proof() && look.poundable() && look.bass_breaks() && !look.lasting(), "{look:?}");
        }
        assert!(Plasma.shot_proof() && !Plasma.poundable() && !Plasma.bass_breaks() && !Plasma.lasting());
        assert!(Cracked.shot_proof() && Cracked.poundable() && !Cracked.bass_breaks() && Cracked.lasting());
        assert!(Chrome.shot_proof() && !Chrome.poundable() && Chrome.bass_breaks() && Chrome.lasting());
        assert_eq!((BlockLook::from_marker(b'('), BlockLook::from_marker(b')')), (Some(Cracked), Some(Chrome)));
    }

    #[test]
    fn a_block_half_on_another_stays_up() {
        let mut blocks = Blocks::EMPTY;
        blocks.add(1, 4, 0);
        blocks.add(2, 2, 1);
        blocks.fall(&LEVEL, |_| panic!("it rests on the block's right half"));
    }
}
