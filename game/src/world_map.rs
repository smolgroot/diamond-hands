//! The world map's picture: four islands joined by bridges, between a bar for the title
//! and one for the chosen place. `tools/world-map/draw-map.py` draws it.

use agb::display::{Palette16, WIDTH, tiled::RegularBackground};

/// Background palette slot for the map's colours, loaded each time it opens.
pub const SLOT: u8 = 15;

agb::include_background_gfx!(mod gfx, MAP => deduplicate "../project/generated/backgrounds/world-map.png");

// The importer always hands out 16 palettes: the colours must all have gone into the
// first, leaving the second empty.
const _: () = {
    let mut i = 0;
    while i < 16 {
        assert!(gfx::PALETTES[1].colour(i).0 == 0, "the world map has one palette");
        i += 1;
    }
};

/// The map's colours, for [`SLOT`].
pub fn palette() -> &'static Palette16 {
    &gfx::PALETTES[0]
}

/// Lays the map's tiles into `bg`.
pub fn paint(bg: &mut RegularBackground) {
    let map = &gfx::MAP;
    for (i, setting) in map.tile_settings.iter().enumerate() {
        let cell = (i as i32 % (WIDTH / 8), i as i32 / (WIDTH / 8));
        bg.set_tile(cell, &map.tiles, setting.palette(SLOT));
    }
}
