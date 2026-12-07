//! The dialogue box, drawn on its own background layer with its metal and neon in
//! [`DIALOG_PALETTE`] and painted once at boot from flat fills and repeating patterns,
//! so most of its cells share tiles; and the world map's markers.

use alloc::{boxed::Box, vec, vec::Vec};

use agb::{
    display::{
        GraphicsFrame, Palette16, Priority, WIDTH,
        object::{DynamicSprite16, Object, Size, SpriteVram},
        tiled::{DynamicTile16, RegularBackground, TileEffect},
    },
    fixnum::vec2,
};
use diamond_hands_logic::talk;

use super::{TileCache, rgb};
use crate::font;

/// Background palette slot for these layers.
pub const UI_PALETTE: u8 = 2;
/// Background palette slot for the dialogue box's colours.
pub const DIALOG_SLOT: u8 = 3;

/// The dialogue box's colours: gunmetal and night purple, lit by magenta neon, with a
/// hazard-yellow nameplate.
pub static DIALOG_PALETTE: Palette16 = Palette16::new([
    rgb(0, 0, 0),
    rgb(3, 1, 6),
    rgb(7, 3, 13),
    rgb(5, 2, 10),
    rgb(9, 6, 15),
    rgb(15, 11, 21),
    rgb(23, 19, 28),
    rgb(31, 5, 21),
    rgb(31, 21, 29),
    rgb(29, 28, 25),
    rgb(31, 25, 5),
    rgb(25, 14, 2),
    rgb(20, 4, 17),
    rgb(14, 2, 13),
    rgb(0, 0, 0),
    rgb(0, 0, 0),
]);

/// [`DIALOG_PALETTE`] indices.
mod pal {
    pub const CLEAR: u8 = 0;
    /// Outlines, the text's shadow and the name.
    pub const INK: u8 = 1;
    /// The text panel, and every other row of it a shade darker: scanlines.
    pub const PANEL: u8 = 2;
    pub const SCAN: u8 = 3;
    pub const STEEL_DARK: u8 = 4;
    pub const STEEL: u8 = 5;
    pub const STEEL_LIGHT: u8 = 6;
    pub const NEON: u8 = 7;
    pub const NEON_LIGHT: u8 = 8;
    pub const TEXT: u8 = 9;
    pub const PLATE: u8 = 10;
    pub const PLATE_DARK: u8 = 11;
    /// Behind the portrait, scanlined like the panel.
    pub const SCREEN: u8 = 12;
    pub const SCREEN_SCAN: u8 = 13;
}

/// The dialogue box spans the top of the screen, clear of everyone standing below.
pub const BOX_HEIGHT: i32 = 56;
/// The box's map holds two copies, 256 rows apart: the portrait frame on the left
/// (the wassie talking) and on the right (anyone else). The renderer scrolls to one.
pub const BOX_SCROLL_RIGHT: i32 = 256;

/// The portrait's metal frame, 44x44 with chamfered corners, and the 32x32 portrait
/// inside it.
const FRAME_SIZE: i32 = 44;
const FRAME_TOP: i32 = 4;
const PORTRAIT_INSET: i32 = 6;
/// The text panel's top and bottom; the nameplate and a vented header sit on its rim.
const PANEL_TOP: i32 = 8;
const PANEL_BOTTOM: i32 = 54;

/// Where things go with the portrait on one side: left for the wassie, right for
/// everyone else.
#[derive(Clone, Copy)]
struct Layout {
    frame_x: i32,
    panel: (i32, i32),
    text_x: i32,
}

const fn layout(right: bool) -> Layout {
    if right {
        Layout { frame_x: WIDTH - 4 - FRAME_SIZE, panel: (2, 190), text_x: 8 }
    } else {
        Layout { frame_x: 4, panel: (50, WIDTH - 2), text_x: 56 }
    }
}

/// Where a 32x32 portrait sits on screen with the frame on the right or the left.
pub const fn portrait_pos(right: bool) -> (i32, i32) {
    (layout(right).frame_x + PORTRAIT_INSET, FRAME_TOP + PORTRAIT_INSET)
}

/// The first row of text, and the step between rows: the dialogue font is 7 pixels
/// tall, 8 with its shadow. Three rows sit centred in the panel's glass.
const ROWS_Y: i32 = 17;
const ROW_STEP: i32 = 10;
/// The name's top, inside the nameplate.
const NAME_Y: i32 = 4;
/// Dialogue font glyph size and advance.
const GLYPH_W: i32 = 5;
const ADVANCE: i32 = 6;

/// A glowing neon tube, 3 pixels thick, from `(x, y)` running `len` pixels across or
/// down; `(along, across)` is the pixel's position on it. Rounded ends.
fn tube(along: i32, across: i32, len: i32) -> Option<u8> {
    if !(0..len).contains(&along) || !(0..3).contains(&across) {
        return None;
    }
    let end = along == 0 || along == len - 1;
    match (across, end) {
        (1, true) => Some(pal::NEON),
        (_, true) => None,
        (1, false) => Some(pal::NEON_LIGHT),
        _ => Some(pal::NEON),
    }
}

/// The portrait frame at `(fx, fy)` from its corner: a dark rim, a bevel lit from the
/// top left, gunmetal with rivets, an inner lip, then a scanlined magenta screen.
fn frame_pixel(fx: i32, fy: i32) -> Option<u8> {
    let s = FRAME_SIZE;
    if !(0..s).contains(&fx) || !(0..s).contains(&fy) {
        return None;
    }
    let (cx, cy) = (fx.min(s - 1 - fx), fy.min(s - 1 - fy));
    if cx + cy < 4 {
        return None;
    }
    let depth = cx.min(cy).min(cx + cy - 4);
    Some(match depth {
        0 => pal::INK,
        1 if fx + fy < s => pal::STEEL_LIGHT,
        1 => pal::STEEL_DARK,
        2 if (cx, cy) == (2, 9) || (cx, cy) == (9, 2) => pal::STEEL_LIGHT,
        2 => pal::STEEL,
        3 => pal::STEEL_DARK,
        4 => pal::INK,
        _ if fy & 1 == 1 => pal::SCREEN_SCAN,
        _ => pal::SCREEN,
    })
}

/// The text panel at `(px, py)` from its corner, `w` wide: a bevelled metal rim with a
/// vent grille along the bottom, around dark scanlined glass.
fn panel_pixel(px: i32, py: i32, w: i32) -> Option<u8> {
    let h = PANEL_BOTTOM - PANEL_TOP;
    if !(0..w).contains(&px) || !(0..h).contains(&py) {
        return None;
    }
    let (cx, cy) = (px.min(w - 1 - px), py.min(h - 1 - py));
    if cx + cy < 3 {
        return None;
    }
    let depth = cx.min(cy).min(cx + cy - 3);
    let lit = if cy <= cx { py < h / 2 } else { px < w / 2 };
    let grille = py >= h - 3 && (px - w / 2).abs() < 24;
    Some(match depth {
        0 => pal::INK,
        1 | 2 if grille => {
            if px & 1 == 0 { pal::INK } else { pal::STEEL_DARK }
        }
        1 if lit => pal::STEEL_LIGHT,
        1 => pal::STEEL_DARK,
        2 => pal::STEEL,
        3 => pal::INK,
        _ if py & 1 == 1 => pal::SCAN,
        _ => pal::PANEL,
    })
}

/// The raised header on the panel's top rim, at its far end, with magenta hazard
/// stripes. Its ends slope out towards the panel.
fn header_pixel(x: i32, y: i32, (_, x1): (i32, i32)) -> Option<u8> {
    const TOP: i32 = 2;
    if !(TOP..PANEL_TOP).contains(&y) {
        return None;
    }
    let slope = PANEL_TOP - y;
    let (left, right) = (x1 - 72 + slope, x1 - 8 - slope);
    if !(left..right).contains(&x) {
        return None;
    }
    Some(match () {
        _ if y == TOP || x == left || x == right - 1 => pal::INK,
        _ if y == TOP + 1 => pal::STEEL_LIGHT,
        _ if x >= right - 34 && x < right - 4 && y > TOP + 1 && (x + y) & 7 < 4 => pal::NEON,
        _ => pal::STEEL,
    })
}

/// The box's colour at (x, y) on screen, with the portrait frame on the right side or
/// the left.
fn box_pixel(x: i32, y: i32, right: bool) -> u8 {
    let l = layout(right);
    let (x0, x1) = l.panel;
    let fy = y - FRAME_TOP;
    // Neon tubes: on the frame's outer side and under it, and on the panel's far end
    // and bottom rim.
    let frame_side = if right { l.frame_x + FRAME_SIZE } else { l.frame_x - 3 };
    let panel_side = if right { x0 - 1 } else { x1 - 2 };
    let tubes = [
        tube(y - 18, x - frame_side, 16),
        tube(x - (l.frame_x + 12), y - (FRAME_TOP + FRAME_SIZE + 1), 20),
        tube(y - 22, x - panel_side, 16),
        tube(x - (x1 - 44), y - (PANEL_BOTTOM - 2), 24),
    ];
    tubes
        .into_iter()
        .flatten()
        .next()
        .or_else(|| header_pixel(x, y, l.panel))
        .or_else(|| frame_pixel(x - l.frame_x, fy))
        .or_else(|| panel_pixel(x - x0, y - PANEL_TOP, x1 - x0))
        .unwrap_or(pal::CLEAR)
}

/// The metal frame and scanlined panel, painted once at boot in both copies.
pub fn paint_dialog_box(bg: &mut RegularBackground) {
    let pixel = |x: i32, y: i32| box_pixel(x, y % BOX_SCROLL_RIGHT, y >= BOX_SCROLL_RIGHT);
    let mut cache = TileCache::new();
    for base in [0, BOX_SCROLL_RIGHT / 8] {
        for ty in base..base + BOX_HEIGHT / 8 {
            for tx in 0..32 {
                cache.paint(bg, (tx, ty), DIALOG_SLOT, &pixel);
            }
        }
    }
}

/// The cells holding the panel's changing parts: the nameplate, the text and the
/// prompt. The same tiles sit at a different column in each copy of the box: right
/// of the frame on the left, and left of it on the right.
const TEXT_COLS: i32 = 24;
const TEXT_ROWS: i32 = BOX_HEIGHT / 8;
const TEXT_W: usize = TEXT_COLS as usize * 8;
const TEXT_H: usize = TEXT_ROWS as usize * 8;

const fn first_col(right: bool) -> i32 {
    if right { 0 } else { WIDTH / 8 - TEXT_COLS }
}

/// One page of dialogue as shown: who speaks, the rows typed so far, and the bob of
/// the continue arrow once the line is done.
#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Page<'a> {
    pub name: &'a str,
    pub rows: [&'a str; talk::MAX_ROWS],
    pub arrow: Option<i32>,
}

/// The dialogue's text, painted into tiles of the box's own background rather than
/// drawn as objects: there is no room left in sprite VRAM for a second font, and it
/// leaves the GBA's 128 objects to the scene. Repainting stamps the page into a copy
/// of the box's pixels and writes only the tiles that changed, so typing a character
/// touches a tile or two.
pub struct DialogText {
    /// One tile per cell, row by row, shown in both copies of the box.
    tiles: Vec<DynamicTile16>,
    /// The box's own pixels under the cells, frame on the left then on the right.
    base: [Vec<u8>; 2],
    /// The pixels being composed, and those in the tiles now.
    next: Vec<u8>,
    shown: Vec<u8>,
    /// The page in `next`, and which side it was painted for.
    last: Option<(bool, Page<'static>)>,
    /// Set when the box is drawn as sprites ([`DialogText::for_sprites`]): the text's
    /// tiles go into them instead of `tiles`.
    sprites: Option<Box<BoxSprites>>,
}

/// Sprites across the box: 64 pixels wide each, as many as cover the screen.
const BOX_SPRITES: usize = (WIDTH as usize).div_ceil(64);

/// The box's columns outside the text cells: the portrait frame's strip.
const STRIP_W: usize = WIDTH as usize - TEXT_W;

/// The dialogue box as a row of 64x64 sprites over the top of the screen, for a level
/// whose backgrounds are all taken (a room painted in the studio fills all four). Only
/// the portrait frame's strip is kept here; [`DialogText`] writes the text cells.
struct BoxSprites {
    /// The portrait frame's strip, on the left then on the right, a pixel a byte.
    strips: [Vec<u8>; 2],
    /// The box as it should show now, and the side its frame is on.
    now: [DynamicSprite16; BOX_SPRITES],
    side: Option<bool>,
    /// Each sprite in VRAM, re-sent when its bit in `dirty` is set.
    vram: [Option<SpriteVram>; BOX_SPRITES],
    dirty: u8,
    /// Set by a turn: the box lets go of every sprite and sits out a frame before it
    /// sends the new ones (see [`BoxSprites::show`]).
    turned: bool,
    /// A blank 64x64 sprite, sent twice to check there is room before the box is.
    spare: DynamicSprite16,
}

/// The screen column the portrait frame's strip starts at.
const fn strip_x(right: bool) -> usize {
    if right { TEXT_W } else { 0 }
}

/// Writes one 4-bit pixel into a 64x64 sprite's tiles.
fn sprite_pixel(sprite: &mut DynamicSprite16, x: usize, y: usize, colour: u8) {
    let byte = ((y / 8) * 8 + x / 8) * 32 + (y % 8) * 4 + (x % 8) / 2;
    let shift = (x % 2) * 4;
    let data = sprite.data_mut();
    data[byte] = (data[byte] & !(0xF << shift)) | (colour << shift);
}

impl BoxSprites {
    fn new() -> Self {
        let strips = [false, true].map(|right| {
            let mut pixels = vec![0; STRIP_W * BOX_HEIGHT as usize];
            for (i, p) in pixels.iter_mut().enumerate() {
                let (x, y) = (strip_x(right) + i % STRIP_W, i / STRIP_W);
                *p = box_pixel(x as i32, y as i32, right);
            }
            pixels
        });
        let now = core::array::from_fn(|_| DynamicSprite16::new(Size::S64x64));
        let spare = DynamicSprite16::new(Size::S64x64);
        Self { strips, now, side: None, vram: [const { None }; BOX_SPRITES], dirty: 0, turned: false, spare }
    }

    /// Turns the box to the side with the frame `right`: clears it and paints that
    /// side's frame strip, leaving the text cells to be written. Returns whether it
    /// changed.
    fn turn(&mut self, right: bool) -> bool {
        if self.side == Some(right) {
            return false;
        }
        for sprite in &mut self.now {
            sprite.clear(pal::CLEAR as usize);
        }
        let x0 = strip_x(right);
        for (i, &colour) in self.strips[right as usize].iter().enumerate() {
            let (x, y) = (x0 + i % STRIP_W, i / STRIP_W);
            sprite_pixel(&mut self.now[x / 64], x % 64, y, colour);
        }
        self.side = Some(right);
        self.dirty = u8::MAX;
        self.turned = true;
        true
    }

    /// Writes the 8x8 tile at screen cell `(tx, ty)`, as words of a row each.
    fn write_tile(&mut self, tx: usize, ty: usize, rows: impl Iterator<Item = u32>) {
        let (index, col) = (tx / 8, tx % 8);
        let Some(sprite) = self.now.get_mut(index) else {
            return;
        };
        let start = (ty * 8 + col) * 32;
        for (row, word) in rows.enumerate() {
            sprite.data_mut()[start + row * 4..start + row * 4 + 4].copy_from_slice(&word.to_le_bytes());
        }
        self.dirty |= 1 << index;
    }

    /// Re-sends each changed sprite. The new copy is allocated while the old one is
    /// still held (by `vram` and by the last frame's objects), and agb only drops its
    /// cached static sprites when VRAM runs out, so after a busy fight (the crab's
    /// frames scattered through VRAM) there may be no 2 KB gap left. Then the sprite
    /// lets go of its old copy and sits out a frame: once the last frame's objects
    /// are released the space is free, and it is sent again on the next.
    ///
    /// A turn changes all four sprites at once. Sending them while the old ones are
    /// still held would need 16 KB of sprite VRAM for the box alone, and a boss fight
    /// can't spare that: BORED KONG's frames and the plasma shield's bubble beside it
    /// left a static frame with no room ("have space for sprites"). So on a turn the box
    /// drops every old copy and is hidden for one frame; it is sent whole on the next.
    ///
    /// A new page by the same speaker changes all four sprites too, and the world's
    /// sprites are drawn after the box in the same frame: taking 8 KB for the new box
    /// while the old one is still held left no 64x64 gap for the plasma shield's next
    /// bubble frame ("have space for sprites" turning a page of the Doorman's talk). So
    /// the box re-sends only while two 64x64 blocks are still free beside it, which
    /// it checks by holding two spare blocks while it sends. Without that room it lets
    /// go of every old copy and sits out (as on a turn) until the room is back.
    fn show(&mut self, frame: &mut GraphicsFrame) {
        if core::mem::take(&mut self.turned) {
            self.vram = [const { None }; BOX_SPRITES];
            return;
        }
        let wanted = (0..BOX_SPRITES).filter(|&i| self.dirty & (1 << i) != 0 || self.vram[i].is_none()).fold(0u8, |m, i| m | 1 << i);
        if wanted != 0 {
            let spare = [(); 2].map(|_| self.spare.try_to_vram(&DIALOG_PALETTE).ok());
            if spare.iter().all(Option::is_some) {
                let mut failed = 0;
                for (i, (vram, sprite)) in self.vram.iter_mut().zip(&self.now).enumerate() {
                    if wanted & (1 << i) != 0 {
                        *vram = sprite.try_to_vram(&DIALOG_PALETTE).ok();
                        if vram.is_none() {
                            failed |= 1 << i;
                        }
                    }
                }
                self.dirty = failed;
            } else {
                self.vram = [const { None }; BOX_SPRITES];
                self.dirty = u8::MAX;
            }
        }
        for (i, vram) in self.vram.iter().enumerate() {
            if let Some(vram) = vram {
                Object::new(vram.clone()).set_pos(vec2(i as i32 * 64, 0)).set_priority(Priority::P0).show(frame);
            }
        }
    }
}

/// Points every text cell, in both copies of the box, at `tile(index)`.
fn set_text_cells<'t>(bg: &mut RegularBackground, tile: impl Fn(usize) -> &'t DynamicTile16) {
    for ty in 0..TEXT_ROWS {
        for tx in 0..TEXT_COLS {
            let tile = tile((ty * TEXT_COLS + tx) as usize);
            for right in [false, true] {
                let base = if right { BOX_SCROLL_RIGHT / 8 } else { 0 };
                let effect = TileEffect::new(false, false, DIALOG_SLOT);
                bg.set_tile_dynamic16((first_col(right) + tx, base + ty), tile, effect);
            }
        }
    }
}

/// A fresh, clear tile for each text cell, placed in the box.
fn text_tiles(bg: &mut RegularBackground) -> Vec<DynamicTile16> {
    let tiles: Vec<_> = (0..TEXT_COLS * TEXT_ROWS)
        .map(|_| DynamicTile16::new().fill_with(pal::CLEAR))
        .collect();
    set_text_cells(bg, |i| &tiles[i]);
    tiles
}

impl DialogText {
    pub fn new(bg: &mut RegularBackground) -> Self {
        Self::with_tiles(text_tiles(bg), None)
    }

    /// The box and its text as sprites, shown with [`Self::show_sprites`]: for a level
    /// with no background layer to spare. Painting the box takes a few frames' work.
    pub fn for_sprites() -> Self {
        Self::with_tiles(Vec::new(), Some(Box::new(BoxSprites::new())))
    }

    /// Shows the box made by [`Self::for_sprites`], with the page last painted.
    pub fn show_sprites(&mut self, frame: &mut GraphicsFrame) {
        if let Some(sprites) = &mut self.sprites {
            sprites.show(frame);
        }
    }

    fn with_tiles(tiles: Vec<DynamicTile16>, sprites: Option<Box<BoxSprites>>) -> Self {
        let base = [false, true].map(|right| {
            let x0 = first_col(right) * 8;
            let mut pixels = vec![0; TEXT_W * TEXT_H];
            for (i, p) in pixels.iter_mut().enumerate() {
                let (x, y) = ((i % TEXT_W) as i32, (i / TEXT_W) as i32);
                *p = box_pixel(x0 + x, y, right);
            }
            pixels
        });
        Self {
            tiles,
            base,
            next: vec![0; TEXT_W * TEXT_H],
            // Matches no colour, so the first paint writes every tile.
            shown: vec![u8::MAX; TEXT_W * TEXT_H],
            last: None,
            sprites,
        }
    }

    fn put(&mut self, x: i32, y: i32, colour: u8) {
        if (0..TEXT_W as i32).contains(&x) && (0..TEXT_H as i32).contains(&y) {
            self.next[y as usize * TEXT_W + x as usize] = colour;
        }
    }

    /// Stamps `text` in the 5x7 dialogue font at `(x, y)` in cell pixels, with a drop
    /// shadow if given.
    fn stamp(&mut self, text: &str, x: i32, y: i32, colour: u8, shadow: Option<u8>) {
        let layers = [shadow.map(|s| (1, s)), Some((0, colour))];
        for (offset, colour) in layers.into_iter().flatten() {
            for (i, byte) in text.bytes().enumerate() {
                let Some(rows) = font::dialog_glyph(byte) else {
                    continue;
                };
                let gx = x + i as i32 * ADVANCE + offset;
                for (dy, bits) in rows.iter().enumerate() {
                    for dx in 0..GLYPH_W {
                        if bits & (0b10000 >> dx) != 0 {
                            self.put(gx + dx, y + offset + dy as i32, colour);
                        }
                    }
                }
            }
        }
    }

    /// The speaker's name on a hazard-yellow plate across the panel's top rim, its
    /// right end slanted, trailed by three chevrons.
    fn nameplate(&mut self, name: &str, text_x: i32) {
        let (x0, x1) = (text_x - 4, text_x + name.len() as i32 * ADVANCE + 2);
        for y in 2..14 {
            let right = x1 + (13 - y) / 2;
            for x in x0..=right {
                let colour = match () {
                    _ if y == 2 || y == 13 || x == x0 || x == right => pal::INK,
                    _ if y == 12 => pal::PLATE_DARK,
                    _ => pal::PLATE,
                };
                self.put(x, y, colour);
            }
            if (3..9).contains(&y) {
                for k in 0..3 {
                    let bx = right + 3 + k * 5;
                    for x in bx..bx + 3 {
                        self.put(x, y, if k == 2 { pal::PLATE_DARK } else { pal::PLATE });
                    }
                }
            }
        }
        self.stamp(name, text_x, NAME_Y, pal::INK, None);
    }

    /// A small downward arrow at the end of the last row: more to come.
    fn arrow(&mut self, x: i32, y: i32) {
        for r in 0..4 {
            for dx in r..7 - r {
                self.put(x + dx + 1, y + r + 1, pal::INK);
            }
        }
        for r in 0..4 {
            for dx in r..7 - r {
                self.put(x + dx, y + r, if r == 0 { pal::NEON_LIGHT } else { pal::NEON });
            }
        }
    }

    /// Paints `page`, with the frame on the right side or the left. Typing on from the
    /// last page stamps only the new characters, and a bob redraws only the arrow; a
    /// new line or speaker repaints everything. Either way, only the tiles whose pixels
    /// changed are written.
    pub fn paint(&mut self, right: bool, page: &Page<'static>) {
        if self.tiles.is_empty() && self.sprites.is_none() {
            return;
        }
        if self.sprites.as_mut().is_some_and(|s| s.turn(right)) {
            // The sprites went back to the empty box: every text tile is new.
            self.shown.fill(u8::MAX);
        }
        let text_x = layout(right).text_x - first_col(right) * 8;
        let follows = self.last.as_ref().is_some_and(|(was_right, old)| {
            *was_right == right
                && old.name == page.name
                && old.rows.iter().zip(&page.rows).all(|(o, n)| n.starts_with(o))
        });
        let mut dirty = Dirty::NONE;
        if let (true, Some((_, old))) = (follows, self.last) {
            for (i, (o, n)) in old.rows.iter().zip(&page.rows).enumerate() {
                if n.len() > o.len() {
                    let (x, y) = (text_x + o.len() as i32 * ADVANCE, row_y(i));
                    self.stamp(&n[o.len()..], x, y, pal::TEXT, Some(pal::INK));
                    dirty.add(x, y, text_x + n.len() as i32 * ADVANCE, y + ROW_STEP);
                }
            }
            if old.arrow != page.arrow {
                let (x, y) = ARROW;
                for py in y..y + 6 {
                    let r = py as usize * TEXT_W + x as usize..py as usize * TEXT_W + x as usize + 8;
                    self.next[r.clone()].copy_from_slice(&self.base[right as usize][r]);
                }
                if let Some(bob) = page.arrow {
                    self.arrow(x, y + bob);
                }
                dirty.add(x, y, x + 8, y + 6);
            }
        } else {
            self.next.copy_from_slice(&self.base[right as usize]);
            self.nameplate(page.name, text_x);
            for (i, row) in page.rows.iter().enumerate() {
                self.stamp(row, text_x, row_y(i), pal::TEXT, Some(pal::INK));
            }
            if let Some(bob) = page.arrow {
                let (x, y) = ARROW;
                self.arrow(x, y + bob);
            }
            dirty = Dirty::ALL;
        }
        self.last = Some((right, *page));
        self.flush(dirty);
    }

    /// Gives the text's tiles back to VRAM while the box is hidden (the pause menu
    /// needs the room), pointing its cells at `blank`. [`Self::restore`] undoes it.
    pub fn release(&mut self, bg: &mut RegularBackground, blank: &DynamicTile16) {
        if self.tiles.is_empty() {
            return;
        }
        set_text_cells(bg, |_| blank);
        self.tiles.clear();
        self.last = None;
    }

    /// Takes tiles again after [`Self::release`]; the next page paints in full.
    pub fn restore(&mut self, bg: &mut RegularBackground) {
        if !self.tiles.is_empty() {
            return;
        }
        self.tiles = text_tiles(bg);
        self.shown.fill(u8::MAX);
        self.last = None;
    }

    /// Writes the tiles under `dirty` whose pixels changed.
    fn flush(&mut self, dirty: Dirty) {
        let cols = TEXT_COLS as usize;
        for ty in dirty.y0.max(0) / 8..(dirty.y1.min(TEXT_H as i32) + 7) / 8 {
            for tx in dirty.x0.max(0) / 8..(dirty.x1.min(TEXT_W as i32) + 7) / 8 {
                let (cx, cy) = (tx as usize * 8, ty as usize * 8);
                let rows = (cy..cy + 8).map(|y| y * TEXT_W + cx..y * TEXT_W + cx + 8);
                if rows.clone().all(|r| self.next[r.clone()] == self.shown[r]) {
                    continue;
                }
                // A whole row of the tile per word, a nibble a pixel, leftmost lowest.
                let mut words = [0u32; 8];
                for (word, r) in words.iter_mut().zip(rows) {
                    let pixels = &self.next[r.clone()];
                    *word = pixels.iter().rev().fold(0, |acc, &p| acc << 4 | u32::from(p));
                    self.shown[r.clone()].copy_from_slice(pixels);
                }
                if let Some(sprites) = &mut self.sprites {
                    let right = self.last.is_some_and(|(right, _)| right);
                    sprites.write_tile((first_col(right) + tx) as usize, ty as usize, words.into_iter());
                } else {
                    self.tiles[ty as usize * cols + tx as usize].data_mut().copy_from_slice(&words);
                }
            }
        }
    }
}

/// The top of row `i` of text.
const fn row_y(i: usize) -> i32 {
    ROWS_Y + i as i32 * ROW_STEP
}

/// Where the continue arrow sits, before its bob: the panel's far end, level with
/// the last row. The same cell pixel on either side.
const ARROW: (i32, i32) = (TEXT_W as i32 - 16, row_y(talk::MAX_ROWS - 1));

/// A rectangle of cell pixels to flush, `x1` and `y1` exclusive.
#[derive(Clone, Copy)]
struct Dirty {
    x0: i32,
    y0: i32,
    x1: i32,
    y1: i32,
}

impl Dirty {
    const NONE: Self = Self { x0: i32::MAX, y0: i32::MAX, x1: i32::MIN, y1: i32::MIN };
    const ALL: Self = Self { x0: 0, y0: 0, x1: TEXT_W as i32, y1: TEXT_H as i32 };

    /// Grows to cover `(x0, y0)..(x1, y1)` and a pixel more right and down for shadows.
    fn add(&mut self, x0: i32, y0: i32, x1: i32, y1: i32) {
        *self = Self {
            x0: self.x0.min(x0),
            y0: self.y0.min(y0),
            x1: self.x1.max(x1 + 1),
            y1: self.y1.max(y1 + 1),
        };
    }
}

/// Marker for a place whose level is still being built: a steel beacon with a "?".
pub fn soon_marker() -> SpriteVram {
    super::studio::map_markers_16x16::soon()
}

/// Marker for a built place that is still locked: a steel padlock with a magenta
/// keyhole.
pub fn lock_marker() -> SpriteVram {
    super::studio::map_markers_16x16::locked()
}

/// Badge on a cleared place's marker: a white tick on a teal disc.
pub fn clear_badge() -> SpriteVram {
    super::studio::map_markers_8x8::clear_badge()
}
