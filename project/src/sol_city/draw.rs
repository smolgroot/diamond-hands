//! Draws a frame of the game from the studio's room and sprite sheets: the room under
//! the camera, then the actors, shots, effects, the wassie, the HUD and the dialogue.
//! agb puts objects shown first on top, so the frame is shown front to back.

use agb::{
    display::{
        Graphics, GraphicsFrame, Priority,
        object::{DynamicSprite16, Object, Size},
    },
    fixnum::vec2,
    interrupt::VBlank,
};
use alloc::vec::Vec;
use diamond_hands_logic::{
    Game, PlayerState, Scene, SCREEN_H, SCREEN_W,
    block::BlockLook,
    boss::{APE_DYING_FRAMES, BossState, CRAB_DYING_FRAMES, HALO_LIVE_FRAMES, INSCRIBER_DYING_FRAMES, SPRAY_TELL_FRAMES},
    enemy::{Actor, ActorKind, COP_TELL_FRAMES, CRAB_SNAP_FRAMES, DINO_ROAR_FRAMES, state},
    fx::FxKind,
    level::{BossKind, DoorLook, Level, Theme, Tile},
    physics::Rect,
    player::{Aim, HOVER_FRAMES, POUND_HANG_FRAMES},
    rig::{LEVER_COOLDOWN, WagonLook},
    shot::{MAX_SHOTS, ShotKind},
    talk::Speaker,
    world::{CHARGE_FRAMES, DOOR_FADE_FRAMES, SHIELD_MAX, WARP_FRAMES},
};
use pecten_studio_rt::{
    data::World,
    debug::{self, GameState},
    gfx::{SpriteSheet, WorldView},
    physics::Body,
};

use agb::display::object::SpriteVram;

use crate::{
    art::{self, LIFE_CELLS, studio, ui as box_ui},
    data::{EntityKind, room},
    font::Font,
    gfx,
    screens::{self, HudArt},
};

/// Frames of the `ui` sheet after the font.
mod ui {
    pub const UP: usize = 51;
    pub const ALERT: usize = 52;
}

/// Frames of the `fx` sheet.
mod fx {
    pub const BOLT_H: usize = 6;
    pub const BOLT_DU: usize = 7;
    pub const BOLT_V: usize = 8;
    pub const BOLT_DD: usize = 9;
    pub const BEAM_H: usize = 10;
    pub const BEAM_V: usize = 12;
    pub const BEAM_DU: usize = 14;
    pub const BEAM_DD: usize = 16;
    pub const BULLET: usize = 18;
    pub const BOMB: usize = 19;
    pub const IMPACT: usize = 20;
    pub const EXPLOSION: usize = 23;
    pub const GLINT: usize = 27;
    pub const SPARKS: usize = 30;
    pub const PUFF: usize = 32;
    pub const DUST: usize = 34;
    pub const KICK: usize = 37;
    pub const MUZZLE: usize = 40;
}

/// Frames of the wassie's sheet (`studio/sprites/wassie.json`).
mod pose {
    pub const STAND: usize = 0;
    pub const RECOIL: usize = 1;
    pub const IDLE: [usize; 3] = [2, 3, 4];
    pub const RUN: [usize; 6] = [5, 6, 7, 8, 9, 10];
    pub const JUMP: usize = 11;
    pub const FALL: usize = 12;
    pub const HURT: usize = 13;
    pub const LANDING: usize = 14;
    pub const BRAKING: usize = 15;
    pub const SAG: usize = 16;
    pub const LYING: usize = 17;
}

/// Where the gear sits on the wassie, from the top-left of its 32x32 frame, facing
/// right: as the code-drawn ROM places it (`game/src/art/wassie.rs`).
const CENTRE_COL: i32 = 14;
const BLASTER_SHIFT: i32 = 8;
const BLASTER_UP_RAISE: i32 = 14;
const RECOIL_BLASTER: i32 = 2;
const DROPPED_AT: (i32, i32) = (9, 8);
const JETPACK_AT: (i32, i32) = (1, 15);
const FLAME_AT: (i32, i32) = (1, 29);
/// The falling streaks on the `effects-8x16` sheet.
const SPEED_LINES: usize = 2;

/// Tells GBA-Studio that the game is somewhere it has no map of (the menus, the world
/// map, the levels drawn in code), so its overlays have nothing to draw. The block can
/// only be published, not cleared, so this parks the camera far from every room
/// instead of leaving the last place in Sol City on the screen.
// Only the full game has such screens: the Sol City ROM never calls it.
#[allow(dead_code)]
pub fn publish_away() {
    const FAR: i32 = -1_000_000;
    let mut shown = GameState::new();
    (shown.camera_x, shown.camera_y) = (FAR, FAR);
    debug::publish(&shown);
}

pub struct Screen {
    /// The level painted in the studio that this screen draws.
    theme: Theme,
    /// The studio's map, and a view of its rooms that share the tileset of the room on
    /// screen. `None` for the frame between dropping one tileset's view and making the
    /// next: their tiles don't fit in VRAM together.
    world: &'static World<'static>,
    view: Option<WorldView<'static>>,
    /// The room whose backgrounds are behind the view.
    backdrop: usize,
    /// The font, HUD, pickups and dialogue box every other level shows.
    font: Font,
    life_caps: [SpriteVram; 2],
    life: [[SpriteVram; LIFE_CELLS]; 9],
    diamond: [SpriteVram; 2],
    heal: SpriteVram,
    /// The wassie's portrait: bill shut, then half and wide open.
    wassie_face: [SpriteVram; 3],
    /// The gold coin beside the diamonds in the HUD, in a level that has coins.
    coin: SpriteVram,
    /// The dialogue box as sprites (the room's backgrounds use all four layers), made on
    /// the level card or else when first needed, and the page last painted into it.
    dialog: Option<box_ui::DialogText>,
    dialog_painted: Option<(u8, u16, Option<i32>)>,
    /// The room's top-left in world pixels: the level's coordinates start there.
    origin: (i32, i32),
    /// Where the view's camera was last put, in world pixels; `None` before the first frame.
    camera: Option<(i32, i32)>,
    /// How dark the whole screen is, 0 to 16 (black): it fades out before a swap of
    /// tilesets and back in after (see [`Screen::prepare`]).
    fade: u8,
    /// Black frames left before the next tileset's view is made: agb keeps the last two
    /// frames' sprites, so its sprite cache is emptied only once two have gone by blank.
    blank: u8,
    /// The level's ambient life (pigeons, taxis, passers-by...), read from its rooms on
    /// the first frame; `None` before that.
    decor: Option<Vec<Decor>>,
    /// Satoshi Canyon's signers lit as of the last frame, `None` before the first, and
    /// frames left of the news that another one signed.
    signed: Option<u32>,
    key_news: u8,
    /// How dark a doorway has the screen, 0 to 16: the darker of this and `fade` shows.
    door: u8,
    /// Backgrounds just changed, or the view is still filling: set the camera again
    /// even if it hasn't moved.
    pending: bool,
    /// The whole view was filled this frame, which takes more than one: the commit
    /// must wait for the next vblank.
    filled: bool,
    /// Frames of the little jolt left as the park gate creaks open.
    creak: u8,
    /// Sol City's gear owned as of the last frame (`None` before the first), and its
    /// power gates' creaking open.
    owned: Option<(bool, bool)>,
    gates: Gates,
    /// A hint under the screen after a bolt clanked off a block it can't break, and
    /// frames left of it.
    hint: Option<(Hint, u8)>,
    /// The strip behind a banner or a hint, made when first needed.
    strip: Option<SpriteVram>,
    /// What outlives this screen: see [`Kept`].
    kept: Kept,
    /// `SOUNDCNT_H` as it was before the music was muted for a long fill: see
    /// [`Screen::mute_music`].
    muted: Option<u16>,
}

/// What a Sol City screen must remember when it is made again after the pause menu:
/// the ambient life starts afresh, but these shouldn't. Cleared as a level starts.
#[derive(Clone, Copy, Default)]
pub struct Kept {
    /// The park gate's leaves that have swung open, a bit for each piece of decor.
    park_open: u128,
    /// The gear being announced, and frames left of its banner.
    banner: Option<(Gear, u8)>,
}

/// Sol City's gear, as the banner and the HUD name it.
#[derive(Clone, Copy)]
enum Gear {
    Cannonball,
    Bass,
}

/// Why a bolt clanked off: what the block is, and whether the wassie has the gear for it.
#[derive(Clone, Copy)]
enum Hint {
    Cracked(bool),
    Chrome(bool),
}

/// Sol City's power gates are drawn shut until first seen with the power on, then
/// creak open: the power comes back far from them.
#[derive(Clone, Copy, Default)]
struct Gates {
    /// A bit for each actor slot holding a gate that has been seen open.
    seen: [u32; 8],
    /// The slots creaking open, and the frame each began.
    creaking: [Option<(u8, u32)>; 2],
}

impl Gates {
    /// A gate that already stands open was seen to open.
    fn open_already(game: &Game) -> Self {
        let mut gates = Self::default();
        for (slot, a) in game.world.actors.iter().enumerate() {
            if a.kind == ActorKind::Gate && a.state == state::LIT {
                gates.see(slot);
            }
        }
        gates
    }

    fn seen(&self, slot: usize) -> bool {
        self.seen[slot / 32 % 8] >> (slot % 32) & 1 == 1
    }

    fn see(&mut self, slot: usize) {
        self.seen[slot / 32 % 8] |= 1 << (slot % 32);
    }

    /// Frames since the gate in `slot` began to open, long past if it was open already.
    fn age(&self, slot: usize, tick: u32) -> u32 {
        let began = self.creaking.iter().flatten().find(|&&(s, _)| s as usize == slot);
        began.map_or(OPEN_LONG_AGO, |&(_, at)| tick.wrapping_sub(at).min(OPEN_LONG_AGO))
    }
}

/// What a piece of decor is: studio entity types that the game's rules never see
/// (`logic/build.rs` DECOR), drawn here only.
#[derive(Clone, Copy, PartialEq, Eq)]
enum DecorKind {
    Pigeon,
    Taxi,
    Pedestrian,
    Rat,
    Bat,
    Flag,
    Steam,
    // Satoshi Canyon's.
    Vulture,
    Tumbleweed,
    Roadrunner,
    Lizard,
    PrairieDog,
    Chicken,
    Horse,
    Cowfolk,
    Windmill,
    Campfire,
    Butterfly,
    Balloon,
    Glowfly,
    Mole,
    BtcFlag,
    MinerWorker,
    Drip,
    // Sol City's.
    Seagull,
    Flamingo,
    BeachBall,
    SandCrab,
    Fish,
    Compy,
    Convertible,
    TourJeep,
    Jetski,
    SolFolk,
    Pterodactyl,
    Blimp,
    Dolphin,
    ParkGate,
    Pelican,
    Parrot,
    Sunbather,
    Volleyball,
    Dancer,
    DiscoBall,
    SpeakerStack,
    NeonSign,
    SolFlag,
    TikiTorch,
    Brazier,
    Bronto,
    IceCart,
    WaterGlint,
}

impl DecorKind {
    /// Sol City's pieces that stay where they were put: nothing to work out for one
    /// that is off screen.
    fn stays(self) -> bool {
        use DecorKind::*;
        matches!(
            self,
            ParkGate | Pelican | Parrot | Sunbather | Volleyball | Dancer | DiscoBall | SpeakerStack | NeonSign | SolFlag | TikiTorch | Brazier | Bronto | IceCart | WaterGlint
        )
    }
}

/// A piece of decor, where it was placed in the level's pixels (its feet; a bat's
/// perch), its properties, and what it is up to.
#[derive(Clone, Copy)]
struct Decor {
    kind: DecorKind,
    x: i32,
    y: i32,
    /// How far it goes, in pixels (taxi, passer-by, rat and the canyon's wanderers).
    span: u16,
    /// Taxi and passer-by speed.
    speed: u8,
    /// A passer-by's look, 0-3; a vehicle's first direction, -1 or 1; frames between a
    /// vent's puffs, a drip's drops, a burrower's peeks or a dolphin's leaps; which
    /// leaf of the park gate, -1 left or 1 right.
    arg: i16,
    /// How far a drip falls before it splashes, in pixels.
    fall: u16,
    /// Frames into a pigeon's flight (0: pecking), how stirred up a bat is, how far a
    /// startled critter has got, how long a burrower stays down, or how far the park
    /// gate has swung.
    t: u8,
    /// A pigeon or critter making off (rather than coming back), and which way.
    away: bool,
    dir: i8,
}

/// At most this many pieces of decor per level, and drawn in a frame: they are drawn
/// last, so they're the first dropped when the console runs out of objects.
const MAX_DECOR: usize = 128;
const MAX_DECOR_SHOWN: usize = 20;
/// How close the wassie comes before a pigeon takes off or a bat stirs, and how far it
/// goes before a pigeon comes back.
const SPOOK: i32 = 40;
const SETTLE: i32 = 96;
/// Frames of a pigeon's flight off screen (it comes back as slowly).
const FLIGHT: u8 = 100;
/// Doorways drawn in a frame.
const MAX_DOORS_SHOWN: usize = 6;
/// How near a shot passes to startle a critter.
const SHOT_SPOOK: i32 = 28;
/// Frames the HUD announces a signer's key.
const KEY_NEWS_FRAMES: u8 = 150;

/// How close a beach ball is when the wassie kicks it, across and down.
const KICK_REACH: (i32, i32) = (14, 24);
/// Frames a kicked beach ball bounces before it lies still.
const BOUNCE_FRAMES: i32 = 48;
/// Frames a dolphin is in the air, and a splash lasts (their sprite's animations).
const LEAP_FRAMES: u32 = 50;
const SPLASH_FRAMES: u32 = 15;
/// Frames the park gate takes to creak open (its sprite's `opening` animation), how far
/// across and up or down the wassie sets it off, and how long the jolt lasts.
const PARK_OPENING: u8 = 78;
const PARK_REACH_Y: i32 = 80;
const PARK_JOLT: u8 = 14;
/// Pieces of Sol City's decor that sit behind the room's front tiles, drawn in a frame.
const MAX_BACK_SHOWN: usize = 8;
/// Tiles of sprite memory Sol City's decor may take on one screen (a 16x16 frame is 4, a
/// 64x32 one 32): sprite memory is 1024 tiles, shared with the wassie, the shots, the
/// people, the HUD and the dialogue box, and holds the last two frames' sprites, so a
/// crowd of big pieces runs it out ("have space for sprites") long before OAM fills.
const MAX_DECOR_TILES: usize = 140;
/// The same while someone talks: the dialogue box and its portrait take a quarter of
/// sprite memory themselves.
const MAX_DECOR_TILES_TALKING: usize = 90;
/// A power gate's age when it was open before it was ever seen.
const OPEN_LONG_AGO: u32 = 1000;
/// Frames a new piece of gear is announced, and a hint stays up.
/// The level pixel where the Wormhole building's room begins (column 300): a gate to its
/// right is the building's, to its left the zoo's.
const HQ_FIRST_X: i32 = 300 * 8;

const BANNER_FRAMES: u8 = 240;
const HINT_FRAMES: u8 = 100;
/// The top of the banner's strip, and of a hint's, whose lower half is off screen.
const BANNER_Y: i32 = 40;
const HINT_Y: i32 = 146;
/// Frames the screen jumps up and down after a Cannonball slam lands.
const THUD_FRAMES: u8 = 9;

/// How much darker (or lighter) the screen gets each frame of a swap's fade: out in 6
/// frames, then in in 6.
const FADE_STEP: u8 = 3;

/// A sprite held back to be shown behind the others.
#[derive(Clone, Copy)]
struct Shown {
    s: &'static SpriteSheet,
    index: usize,
    x: i32,
    y: i32,
    flip: bool,
    priority: Priority,
}

/// The dark strip behind a banner's words, edged in neon: one 64x32 piece, shown side
/// by side across the screen. `None` if sprite memory has no room for it.
fn banner_strip() -> Option<SpriteVram> {
    // Colours of the dialogue box's palette.
    const INK: u8 = 1;
    const PANEL: u8 = 2;
    const NEON: u8 = 7;
    const NEON_LIGHT: u8 = 8;
    let mut strip = DynamicSprite16::new(Size::S64x32);
    for y in 0..32 {
        let colour = match y {
            0 | 31 => INK,
            1 | 30 => NEON,
            2 => NEON_LIGHT,
            3 | 29 => INK,
            _ => PANEL,
        };
        for x in 0..64 {
            strip.set_pixel(x, y, colour);
        }
    }
    strip.try_to_vram(&box_ui::DIALOG_PALETTE).ok()
}

/// A frame of a sheet with its top-left at screen pixel (x, y), unless well off screen.
/// Frames between the sheen sweeps over a breakable block, and how long one lasts (its
/// sprite's `sheen` animation: 8 steps of 3 frames).
/// Shield icons in the HUD: each holds two of the plasma shield's charges.
const SHIELD_ICONS: u8 = SHIELD_MAX.div_ceil(2);
const SHEEN_EVERY: u32 = 120;
const SHEEN_FRAMES: u32 = 24;

fn put(frame: &mut GraphicsFrame, sheet: &'static SpriteSheet, index: usize, x: i32, y: i32, flip: bool) {
    put_behind(frame, sheet, index, x, y, flip, Priority::P0);
}

/// [`put`], in front of only the backgrounds of `priority` and further back: P2 is
/// behind the room's front tile layer.
fn put_behind(frame: &mut GraphicsFrame, sheet: &'static SpriteSheet, index: usize, x: i32, y: i32, flip: bool, priority: Priority) {
    let (w, h) = (sheet.width as i32, sheet.height as i32);
    if x + w < 0 || y + h < 0 || x >= SCREEN_W || y >= SCREEN_H {
        return;
    }
    let mut object = Object::new(&sheet.frames[index.min(sheet.frames.len() - 1)]);
    object.set_pos(vec2(x, y)).set_hflip(flip).set_priority(priority);
    object.show(frame);
}

/// Back and forth over `span` pixels, `t` pixels along, resting `rest` at each end:
/// how far from the start it is and which way it's going (0 at rest).
fn sweep(t: u32, span: u32, rest: u32) -> (i32, i32) {
    if span == 0 {
        return (0, 0);
    }
    let t = t % (2 * (span + rest));
    if t < span {
        (t as i32, 1)
    } else if t < span + rest {
        (span as i32, 0)
    } else if t < 2 * span + rest {
        ((2 * span + rest - t) as i32, -1)
    } else {
        (0, 0)
    }
}

/// A triangle wave over a byte's turn, -16 to 16: a cheap circle for a bat's swirl.
fn wave(a: u32) -> i32 {
    let a = (a & 255) as i32;
    (if a < 128 { a - 64 } else { 192 - a }) / 4
}

/// The sine of `a` 256ths of a turn, -256 to 256.
fn sine(a: u32) -> i32 {
    const QUARTER: [i16; 17] = [0, 25, 50, 74, 98, 121, 142, 162, 181, 198, 213, 226, 237, 245, 251, 255, 256];
    let a = a & 255;
    let (half, q) = (a / 128, a % 128);
    let q = if q > 64 { 128 - q } else { q };
    // Between the table's steps of four, a straight line.
    let (i, f) = ((q / 4) as usize, (q % 4) as i32);
    let v = QUARTER[i] as i32 + (QUARTER[(i + 1).min(16)] as i32 - QUARTER[i] as i32) * f / 4;
    if half == 0 { v } else { -v }
}

/// How far under pixel `(x, y)` the first floor or water is, at most `limit` pixels.
fn drop_to(level: &Level, x: i32, y: i32, limit: i32) -> i32 {
    let mut ty = y.div_euclid(8) + 1;
    while ty * 8 - y < limit && matches!(level.tile(x.div_euclid(8), ty), Tile::Empty) {
        ty += 1;
    }
    (ty * 8 - y).min(limit)
}

/// A frame of a sheet with its anchor at screen pixel (x, y): mirrored around it when
/// flipped.
fn at(frame: &mut GraphicsFrame, sheet: &'static SpriteSheet, index: usize, x: i32, y: i32, flip: bool) {
    let (w, ax, ay) = (sheet.width as i32, sheet.anchor.0 as i32, sheet.anchor.1 as i32);
    let left = if flip { x - (w - ax) } else { x - ax };
    put(frame, sheet, index, left, y - ay, flip);
}

/// The frame an animation of a sheet shows at `tick`, or 0 if it has none of that name.
fn anim(sheet: &'static SpriteSheet, name: &str, tick: u32) -> usize {
    sheet.animation(name).map_or(0, |a| a.frame_at(tick))
}

/// The first frame of an animation of a sheet, or 0 if it has none of that name.
fn first_of(sheet: &'static SpriteSheet, name: &str) -> usize {
    anim(sheet, name, 0)
}

/// The sound mixer's output control, whose DirectSound A and B bits (8, 9, 12, 13) send
/// the music to the speakers.
const SOUNDCNT_H: *mut u16 = 0x0400_0082 as *mut u16;
const MUSIC_OUT: u16 = 0b11 << 8 | 0b11 << 12;

/// Silences the music, until [`Screen::unmute_music`], for a fill that takes several
/// frames: the main loop can't refill the mixer's buffers meanwhile, and the hardware
/// would play the last two over and over as a stuttering buzz.
fn mute_music(muted: &mut Option<u16>) {
    if muted.is_none() {
        // SAFETY: an always-mapped sound register; only agb's mixer and `Sfx` write it,
        // and not while this runs.
        unsafe {
            let was = SOUNDCNT_H.read_volatile();
            SOUNDCNT_H.write_volatile(was & !MUSIC_OUT);
            *muted = Some(was);
        }
    }
}

impl Drop for Screen {
    fn drop(&mut self) {
        self.unmute_music();
    }
}

impl Screen {
    /// Brings the music back after a fill: call right after the mixer's `frame()`, which
    /// has refilled its buffers by then.
    pub fn unmute_music(&mut self) {
        if let Some(was) = self.muted.take() {
            // Bits 11 and 15 reset the DirectSound FIFOs: they read back as 0, but be sure.
            // SAFETY: as in `mute_music`.
            unsafe { SOUNDCNT_H.write_volatile(was & !(1 << 11 | 1 << 15)) };
        }
    }

    /// `world` is the studio's map, read once at boot (`data::world()`); `theme` is the
    /// studio level to draw.
    pub fn new(world: &'static World<'static>, theme: Theme) -> Self {
        // The level's map starts at the top-left of its top-left room: Sol City's beach,
        // Ethereum City's Wormhole office, Satoshi Canyon's canyon.
        let first = match theme {
            Theme::EthCity => room::ETH_OFFICE,
            Theme::SatoshiCanyon => room::BTC_CANYON,
            _ => room::BEACH,
        };
        let origin = world.origin(first).unwrap_or((0, 0));
        use studio::{hud_8x8 as hud, pickups, wassie_talk};
        let [half, wide] = wassie_talk::portrait_talk();
        Self {
            theme,
            world,
            view: None,
            backdrop: first,
            origin,
            camera: None,
            fade: 0,
            blank: 0,
            decor: None,
            signed: None,
            key_news: 0,
            door: 0,
            pending: false,
            filled: false,
            creak: 0,
            owned: None,
            gates: Gates::default(),
            hint: None,
            strip: None,
            kept: Kept::default(),
            muted: None,
            font: Font::new(),
            life_caps: hud::life_caps(),
            life: [
                hud::life_0(),
                hud::life_1(),
                hud::life_2(),
                hud::life_3(),
                hud::life_4(),
                hud::life_5(),
                hud::life_6(),
                hud::life_7(),
                hud::life_8(),
            ],
            diamond: pickups::diamond(),
            heal: pickups::heal(),
            wassie_face: [wassie_talk::portrait(), half, wide],
            coin: SpriteVram::from(&gfx::SPRITE_CASINO_8X8.frames[0]),
            dialog: None,
            dialog_painted: None,
        }
    }

    /// The level this screen draws.
    // Only the full game swaps levels: the Sol City ROM never asks.
    #[allow(dead_code)]
    pub fn theme(&self) -> Theme {
        self.theme
    }

    /// What to hand the next screen of this level, once this one goes.
    // Only the full game drops its screen for the pause menu.
    #[allow(dead_code)]
    pub fn kept(&self) -> Kept {
        self.kept
    }

    /// Takes over from an earlier screen of this level.
    #[allow(dead_code)]
    pub fn restore(&mut self, kept: Kept) {
        self.kept = kept;
    }

    /// Puts the rooms the camera is in on the backgrounds: call before taking the
    /// frame. Into a room of another tileset (two tilesets' tiles and palettes don't
    /// fit together), the screen fades to black over the old view, the old view goes,
    /// leaving a black frame, the new one is made on the next call, and the screen
    /// fades back in over it. Within a tileset, only the backgrounds behind change.
    /// Call [`Screen::apply_fade`] after committing the frame.
    pub fn prepare(&mut self, game: &Game, graphics: &mut Graphics) {
        if self.decor.is_none() {
            self.decor = Some(self.read_decor(game));
            self.gates = Gates::open_already(game);
        }
        if self.theme == Theme::SolCity {
            self.watch(game);
        }
        let world = &game.world;
        // Black by the frame before the wassie moves to the other door, as that is
        // when the next frame's tiles and palettes go in.
        self.door = match world.door_passage() {
            Some(p) if !p.arrived() => ((p.timer + 1) * 16 / DOOR_FADE_FRAMES).min(16) as u8,
            _ => world.door_fade(),
        };
        let (x, y) = (self.origin.0 + world.camera_x + SCREEN_W / 2, self.origin.1 + world.camera_y + SCREEN_H / 2);
        let Some(room) = self.world.room_at_screen(x.div_euclid(SCREEN_W), y.div_euclid(SCREEN_H)) else {
            return;
        };
        let swapping = self.view.as_ref().is_some_and(|view| !view.shows(room));
        self.fade = if swapping { (self.fade + FADE_STEP).min(16) } else { self.fade.saturating_sub(FADE_STEP) };
        // A doorway has the screen black already: the old view can go at once.
        if swapping && self.door >= 16 {
            self.fade = 16;
        }
        match &mut self.view {
            // Still fading out: the old view stays up, the new room blank in it.
            Some(_) if swapping && self.fade < 16 => {}
            Some(_) if swapping => {
                self.view = None;
                self.camera = None;
                self.fade = 16;
                self.blank = 2;
            }
            Some(view) if room != self.backdrop => {
                view.set_backgrounds(room, graphics);
                self.backdrop = room;
                self.pending = true;
            }
            Some(_) => {}
            // A second black frame, so no sprite of the old view is still shown...
            None if self.blank > 1 => self.blank -= 1,
            None => {
                // ...and none is held in sprite VRAM: what's cached is scattered between
                // the frames that were on screen, and a 64x64 frame (the shield, a boss)
                // may not find room among them.
                if self.blank > 0 {
                    self.blank = 0;
                    art::flush_sprite_cache();
                }
                mute_music(&mut self.muted);
                self.view = Some(WorldView::new(self.world, gfx::ART, room, graphics));
                self.backdrop = room;
                self.camera = None;
                self.filled = true;
            }
        }
    }

    /// Darkens the whole screen (every background, the sprites and the backdrop) while
    /// a swap of tilesets or the way through a doorway fades. agb's blend reaches only
    /// the backgrounds it is given and sprites in alpha mode, and the view's layers are
    /// its own, so this writes the blend registers itself: call it right after
    /// `frame.commit()`, which writes them in vblank, so these hold for the frame. Does
    /// nothing when there's no fade, which leaves the frame's own blend (a dialogue's
    /// dim, a dimmed room) alone.
    pub fn apply_fade(&self) {
        let fade = self.fade.max(self.door);
        if fade == 0 {
            return;
        }
        // BLDCNT: BG0-3, objects and the backdrop as first target, brightness down.
        // BLDY: by fade/16.
        const BLDCNT: *mut u16 = 0x0400_0050 as *mut u16;
        const BLDY: *mut u16 = 0x0400_0054 as *mut u16;
        // SAFETY: the GBA's blend registers, written in vblank after agb wrote them.
        unsafe {
            BLDCNT.write_volatile(0b11 << 6 | 0b11_1111);
            BLDY.write_volatile(fade.min(16) as u16);
        }
    }

    /// Keeps up with what Sol City's screen announces: gear just picked up, a bolt
    /// clanking off a block, a power gate coming into view with the power on.
    fn watch(&mut self, game: &Game) {
        let world = &game.world;
        let owned = (world.has_pound(), world.has_bass());
        if game.scene == Scene::Intro {
            // A level starting over: nothing carried from before.
            self.kept = Kept::default();
            self.hint = None;
            self.gates = Gates::open_already(game);
            for d in self.decor.iter_mut().flatten().filter(|d| d.kind == DecorKind::ParkGate) {
                d.t = 0;
            }
        } else if let Some(before) = self.owned {
            let found = if owned.1 && !before.1 {
                Some(Gear::Bass)
            } else {
                (owned.0 && !before.0).then_some(Gear::Cannonball)
            };
            if let Some(gear) = found {
                self.kept.banner = Some((gear, BANNER_FRAMES));
                self.hint = None;
            }
        }
        self.owned = Some(owned);
        if game.scene != Scene::Play {
            return;
        }
        self.kept.banner = self.kept.banner.and_then(|(gear, left)| (left > 1).then(|| (gear, left - 1)));
        self.hint = self.hint.and_then(|(hint, left)| (left > 1).then(|| (hint, left - 1)));
        // A hint goes once it is being followed.
        self.hint = self.hint.filter(|&(hint, _)| match hint {
            Hint::Cracked(true) => !world.player.pounding(),
            Hint::Chrome(true) => !world.fx.active().any(|e| e.kind == FxKind::Ring),
            _ => true,
        });
        // A clank leaves fresh sparks inside the block.
        for e in world.fx.active().filter(|e| e.kind == FxKind::Sparks && e.age <= 1) {
            let hit = world.near_actors().find_map(|(_, a)| {
                let r = a.rect();
                let inside = a.alive && e.x >= r.x && e.x < r.right() && e.y >= r.y && e.y < r.bottom();
                match a.kind {
                    ActorKind::Block(BlockLook::Cracked) if inside => Some(Hint::Cracked(owned.0)),
                    ActorKind::Block(BlockLook::Chrome) if inside => Some(Hint::Chrome(owned.1)),
                    _ => None,
                }
            });
            if let Some(hit) = hit {
                self.hint = Some((hit, HINT_FRAMES));
            }
        }
        let (cx, cy) = (world.camera_x, world.camera_y);
        for (slot, a) in world.near_actors() {
            if a.kind != ActorKind::Gate || a.state != state::LIT || self.gates.seen(slot) {
                continue;
            }
            let r = a.rect();
            if r.right() > cx + 8 && r.x < cx + SCREEN_W - 8 && r.bottom() > cy + 8 && r.y < cy + SCREEN_H - 8 {
                self.gates.see(slot);
                self.gates.creaking = [Some((slot as u8, game.frame)), self.gates.creaking[0]];
            }
        }
    }

    /// Tells GBA-Studio where the game is, for the Play panel's overlays: the room the
    /// wassie is in, the camera and the wassie's body, in the studio's world pixels (the level's
    /// coordinates plus the room it starts in). Call it once a frame, after the game
    /// has stepped. A build without the debug map does nothing with it.
    pub fn publish(&self, game: &Game) {
        let world = &game.world;
        let (ox, oy) = self.origin;
        let player = &world.player;
        let r = player.body.rect();
        let (x, y) = (ox + r.x, oy + r.y);
        let room = self.world.room_at_screen((x + r.w / 2).div_euclid(SCREEN_W), (y + r.h / 2).div_euclid(SCREEN_H)).unwrap_or(self.backdrop);
        let mut body = Body::new(x, y, r.w, r.h);
        // The game's speeds are in 1/256 pixel a frame, as the studio's are.
        (body.vx, body.vy, body.on_ground) = (player.body.vx_fx, player.body.vy_fx, player.grounded);
        let mut shown = GameState::new();
        shown.frame = game.frame;
        shown.room = room as u32;
        (shown.camera_x, shown.camera_y) = (ox + world.camera_x, oy + world.camera_y);
        shown.player = body;
        debug::publish(&shown);
    }

    /// Builds the frame; commit it straight after.
    pub fn draw(&mut self, game: &Game, frame: &mut GraphicsFrame) {
        self.compose(game, frame);
        // Filling a view takes several frames' time, and agb's commit then goes ahead
        // at once, wherever the beam is: behind a fade the picture would flash
        // undarkened until [`Screen::apply_fade`] caught up. So after a fill, wait
        // for the vblank here, and the commit follows straight on.
        if core::mem::take(&mut self.filled) {
            VBlank::get().wait_for_vblank();
        }
    }

    fn compose(&mut self, game: &Game, frame: &mut GraphicsFrame) {
        let world = &game.world;
        // Between two tilesets' views, the screen goes black for a frame.
        let Some(view) = &mut self.view else {
            return;
        };
        // A shake jolts the whole picture a pixel or two.
        let jolt = if world.shake > 0 {
            ((game.frame % 2) as i32 * 2 - 1) * 2
        } else if world.kick > 0 {
            (game.frame % 2) as i32 * 2 - 1
        } else if self.creak > 0 {
            (game.frame / 2 % 2) as i32
        } else {
            0
        };
        self.creak = self.creak.saturating_sub(1);
        // A Cannonball landing thumps it up and down too.
        let thud = if world.fx.active().any(|e| e.kind == FxKind::Shock && e.age < THUD_FRAMES) {
            if (game.frame / 2).is_multiple_of(2) { 2 } else { -1 }
        } else {
            0
        };
        // Never off the top or bottom of the room, where there is nothing to show.
        let thud = if thud == 0 {
            0
        } else {
            let top = self.world.origin(self.backdrop).map_or(0, |o| o.1) - self.origin.1;
            let bottom = top + self.world.room(self.backdrop).rows() as i32 * 8 - SCREEN_H;
            (world.camera_y + thud).clamp(top.min(world.camera_y), bottom.max(world.camera_y)) - world.camera_y
        };
        let (cx, cy) = (world.camera_x + jolt, world.camera_y + thud);
        let camera = (self.origin.0 + cx, self.origin.1 + cy);
        match self.camera {
            Some(last) if self.door < 16 && (camera.0 - last.0).abs() < SCREEN_W && (camera.1 - last.1).abs() < SCREEN_H => {
                if camera != last || self.pending {
                    self.pending = !view.set_camera(camera.0, camera.1);
                }
            }
            // The first frame, a jump (a respawn, a cut into another zone) or the black
            // inside a doorway: fill the whole view at once.
            last => {
                // Not the black inside a doorway, when nothing moves.
                let fills = last != Some(camera);
                if fills {
                    mute_music(&mut self.muted);
                }
                view.load(camera.0, camera.1);
                self.pending = false;
                self.filled |= fills;
            }
        }
        self.camera = Some(camera);

        // Front to back.
        let font = &self.font;
        match game.scene {
            Scene::Intro => screens::level_card(font, game, frame),
            // Only the standalone Sol City ROM gets here: the full game's renderer draws
            // its pause menu and map.
            Scene::Paused => {
                font.draw_centred(frame, "PAUSED", 60, true);
                font.draw_centred(frame, "START TO PLAY ON", 80, false);
            }
            Scene::LevelClear => {
                let r = world.player.body.rect();
                screens::level_clear(font, &self.diamond, game, frame, (r.centre_x() - cx, r.centre_y() - cy));
            }
            Scene::Map => {
                font.draw_centred(frame, "NEXT STOP: ETHEREUM CITY", 56, false);
                font.draw_centred(frame, "COMING SOON", 72, false);
                font.draw_centred(frame, "START TO PLAY SOL CITY AGAIN", 96, false);
            }
            _ => {}
        }
        if self.theme == Theme::SolCity && game.scene == Scene::Play && !game.talking() {
            self.news(frame);
        }
        if game.talking() {
            self.dialogue(game, frame);
        } else {
            self.dialog_painted = None;
            // Making the box takes a good many frames' work: do it on the level card,
            // where it can't be seen, rather than when someone first speaks.
            if game.scene == Scene::Intro && game.scene_frames() > 8 && self.dialog.is_none() {
                self.dialog = Some(box_ui::DialogText::for_sprites());
            }
        }
        if matches!(game.scene, Scene::Play | Scene::Intro) {
            let art = HudArt { life_caps: &self.life_caps, life: &self.life, diamond: &self.diamond };
            // Satoshi Canyon pays in gold coins too: their count beside the diamonds.
            let coin = (self.theme == Theme::SatoshiCanyon).then_some(&self.coin);
            screens::hud(&self.font, &art, coin, game, frame);
            self.shield_hud(game, frame);
            if self.theme == Theme::SatoshiCanyon {
                self.key_hud(game, frame);
            }
            if self.theme == Theme::SolCity {
                self.gear_hud(game, frame);
            }
            self.boss_bar(game, frame);
        }
        // Title cards stand alone, on black.
        if !matches!(game.scene, Scene::Map | Scene::LevelClear | Scene::Intro) {
            self.prompts(game, frame, cx, cy);
            self.effects(game, frame, cx, cy);
            self.shots(game, frame, cx, cy);
            // Wagons in front of the wassie, who rides inside them.
            self.wagons(game, frame, cx, cy);
            self.wassie(game, frame, cx, cy);
            self.boss(game, frame, cx, cy);
            self.actors(game, frame, cx, cy);
            self.draw_decor(game, frame, cx, cy);
            if let Some(view) = &self.view {
                view.show(frame);
            }
        }
    }

    /// The speaker's portrait in the dialogue box across the top, as every level shows
    /// it: the wassie on the left, anyone else on the right.
    fn dialogue(&mut self, game: &Game, frame: &mut GraphicsFrame) {
        let Some(line) = game.talk_lines().get(game.talk_line as usize) else {
            return;
        };
        let shown = game.talk_shown as usize;
        let typing = shown < line.len();
        let right = line.speaker != Speaker::Wassie;
        // The speaker bobs, and flaps their bill or jaw, while the words come out.
        let bob = (typing && (game.frame / 4).is_multiple_of(2)) as i32;
        let mouth = match (typing, (game.frame / 5) % 4) {
            (true, 1 | 3) => 1,
            (true, 2) => 2,
            _ => 0,
        };
        let (px, py) = box_ui::portrait_pos(right);
        match line.speaker {
            Speaker::Wassie => screens::show(frame, &self.wassie_face[mouth], px, py - bob),
            // The studio's portrait sheet: the zookeeper, then the cosmonaut, each shut
            // then talking.
            Speaker::Keeper => put(frame, &gfx::SPRITE_PORTRAITS, (mouth > 0) as usize, px, py - bob, false),
            Speaker::Cosmo => put(frame, &gfx::SPRITE_PORTRAITS, 2 + (mouth > 0) as usize, px, py - bob, false),
            Speaker::Cl207 => put(frame, &gfx::SPRITE_CL207_PORTRAIT, mouth, px, py - bob, false),
            // Cut from their sprites (`tools/crab-boss-sheet.py`): one face each, so
            // they only bob while they talk.
            Speaker::CrabBot => put(frame, &gfx::SPRITE_CRAB_BOT_BOSS_PORTRAIT, 0, px, py - bob, false),
            Speaker::Smolsnip => put(frame, &gfx::SPRITE_SMOLSNIP_PORTRAIT, 0, px, py - bob, false),
            Speaker::Ape => put(frame, &gfx::SPRITE_APE_BOSS_PORTRAIT, 0, px, py - bob, false),
            Speaker::Puppet => put(frame, &gfx::SPRITE_BTC_PUPPET_PORTRAIT, 0, px, py - bob, false),
            Speaker::Inscriber => put(frame, &gfx::SPRITE_INSCRIBER_PORTRAIT, 0, px, py - bob, false),
            // Sol City's new faces: shut then talking, each in turn.
            Speaker::Lifeguard | Speaker::Dj | Speaker::Surfer => {
                let npc = match line.speaker {
                    Speaker::Lifeguard => 0,
                    Speaker::Dj => 1,
                    _ => 2,
                };
                put(frame, &gfx::SPRITE_SOL_PORTRAITS, 2 * npc + (mouth > 0) as usize, px, py - bob, false);
            }
            // Satoshi Canyon's townsfolk: shut then talking, each in turn.
            Speaker::Sheriff | Speaker::Barkeep | Speaker::Prospector | Speaker::Cowgirl => {
                let npc = match line.speaker {
                    Speaker::Sheriff => 0,
                    Speaker::Barkeep => 1,
                    Speaker::Prospector => 2,
                    _ => 3,
                };
                put(frame, &gfx::SPRITE_WESTERN_PORTRAITS, 2 * npc + (mouth > 0) as usize, px, py - bob, false);
            }
            // Ethereum City's folk: shut then talking, each in turn.
            Speaker::Vendor | Speaker::Doorman | Speaker::Degen | Speaker::Miner => {
                let npc = match line.speaker {
                    Speaker::Vendor => 0,
                    Speaker::Doorman => 1,
                    Speaker::Degen => 2,
                    _ => 3,
                };
                put(frame, &gfx::SPRITE_ETH_CITIZENS_PORTRAIT, 2 * npc + (mouth > 0) as usize, px, py - bob, false);
            }
            _ => {}
        }

        let arrow = (shown >= line.len()).then(|| ((game.frame / 8) % 2) as i32);
        let key = (game.talk_line, game.talk_shown, arrow);
        if self.dialog_painted != Some(key) {
            self.dialog_painted = Some(key);
            let mut rows = [""; diamond_hands_logic::talk::MAX_ROWS];
            for (slot, row) in rows.iter_mut().zip(line.visible(shown)) {
                *slot = row;
            }
            self.dialog
                .get_or_insert_with(box_ui::DialogText::for_sprites)
                .paint(right, &box_ui::Page { name: line.speaker.name(), rows, arrow });
        }
        if let Some(dialog) = &mut self.dialog {
            dialog.show_sprites(frame);
        }
    }

    /// The plasma shield's charge under the life bar, once CL207 has handed it over: a
    /// shield for every two charges, whole, half or spent, as the life bar's hearts.
    fn shield_hud(&self, game: &Game, frame: &mut GraphicsFrame) {
        let world = &game.world;
        if !world.has_shield() {
            return;
        }
        let s = &gfx::SPRITE_SHIELD_HUD;
        // The last half left blinks, as a warning.
        let warn = world.shield == 1 && (game.frame / 16).is_multiple_of(2);
        for i in 0..SHIELD_ICONS {
            let charges = if warn { 0 } else { world.shield.saturating_sub(2 * i).min(2) };
            let name = ["spent", "half", "whole"][charges as usize];
            put(frame, s, first_of(s, name), 8 + 9 * i as i32, 14, false);
        }
    }

    /// Sol City's two pieces of gear under the life bar: an empty socket until found.
    fn gear_hud(&self, game: &Game, frame: &mut GraphicsFrame) {
        let s = &gfx::SPRITE_SOL_GEAR_HUD;
        let world = &game.world;
        // Past the plasma shield's icons, which a replay of the level can start with.
        let left = if world.has_shield() { 8 + 9 * SHIELD_ICONS as i32 + 4 } else { 8 };
        for (i, (has, name)) in [(world.has_pound(), "cannonball"), (world.has_bass(), "bass")].into_iter().enumerate() {
            put(frame, s, first_of(s, if has { name } else { "empty" }), left + 10 * i as i32, 14, false);
        }
    }

    /// Sol City's news: a banner across the middle that teaches a new piece of gear, or
    /// else a hint along the bottom after a clank. Text first, so it is in front of
    /// its strip.
    fn news(&mut self, frame: &mut GraphicsFrame) {
        let y = if let Some((gear, left)) = self.kept.banner {
            // Blinking as it goes.
            if left < 40 && (left / 4).is_multiple_of(2) {
                return;
            }
            let (name, how) = match gear {
                Gear::Cannonball => ("CANNONBALL!", "DOWN+A IN MIDAIR"),
                Gear::Bass => ("BASS CANNON!", "HOLD B: BREAK CHROME"),
            };
            self.font.draw_centred(frame, name, BANNER_Y + 4, true);
            self.font.draw_centred(frame, how, BANNER_Y + 21, false);
            BANNER_Y
        } else if let Some((hint, _)) = self.hint {
            let text = match hint {
                Hint::Cracked(false) => "CRACKED: NEEDS THE CANNONBALL",
                Hint::Cracked(true) => "CRACKED: JUMP, THEN DOWN+A",
                Hint::Chrome(false) => "CHROME: NEEDS THE BASS CANNON",
                Hint::Chrome(true) => "CHROME: HOLD B, THEN LET GO",
            };
            self.font.draw_centred(frame, text, HINT_Y + 3, false);
            HINT_Y
        } else {
            self.strip = None;
            return;
        };
        if self.strip.is_none() {
            self.strip = banner_strip();
        }
        if let Some(strip) = &self.strip {
            for i in 0..SCREEN_W.div_euclid(64) + 1 {
                screens::show(frame, strip, 64 * i, y);
            }
        }
    }

    /// Satoshi Canyon's three keys under the score, one lit for each signer, and the
    /// news across the screen for a while after one signs.
    fn key_hud(&mut self, game: &Game, frame: &mut GraphicsFrame) {
        let (lit, total) = game.world.signed();
        if self.signed.is_some_and(|before| lit > before) {
            self.key_news = KEY_NEWS_FRAMES;
        }
        self.signed = Some(lit);
        let s = &gfx::SPRITE_CANYON_KEYS;
        for i in 0..total.min(3) {
            let name = if i < lit { "full" } else { "empty" };
            put(frame, s, first_of(s, name), SCREEN_W - 4 - 9 * (total.min(3) - i) as i32, 14, false);
        }
        if self.key_news > 0 && game.scene == Scene::Play {
            self.key_news -= 1;
            // Blinking as it goes.
            if self.key_news > 40 || (self.key_news / 4).is_multiple_of(2) {
                let text = match lit {
                    1 => "KEY 1 OF 3 SIGNED!",
                    2 => "KEY 2 OF 3 SIGNED!",
                    _ => "THE VAULT IS OPEN!",
                };
                self.font.draw_centred(frame, text, 28, false);
            }
        }
    }

    /// The boss's name and health along the bottom of the screen while it fights, as
    /// every level shows it.
    fn boss_bar(&self, game: &Game, frame: &mut GraphicsFrame) {
        let world = &game.world;
        if !world.boss.is_active() || world.boss.is_beaten() {
            return;
        }
        let y = 148;
        let name = world.level.boss_name;
        self.font.draw(frame, name, 4, y, false);
        let bar_x = (8 + Font::width(name, false) + 4).max(56);
        let full = world.boss.hp * 64 / world.boss.max_hp();
        for i in 0..8 {
            let filled = (full - i * 8).clamp(0, 8);
            put(frame, &gfx::SPRITE_HUD_8X8_2, filled as usize, bar_x + i * 8, y, false);
        }
    }

    /// The Big Crab Bot, from its sheet (`studio/sprites/crab-bot-boss.json`): one row
    /// of the author's mockup per attack. It faces the wassie; the sheet rushes right.
    fn boss(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let boss = &game.world.boss;
        if !boss.present {
            return;
        }
        if boss.kind == BossKind::Ape {
            self.ape(game, frame, cx, cy);
            return;
        }
        if boss.kind == BossKind::Inscriber {
            self.inscriber(game, frame, cx, cy);
            return;
        }
        let s = &gfx::SPRITE_CRAB_BOT_BOSS;
        let r = boss.rect();
        if r.right() < cx - 32 || r.x > cx + SCREEN_W + 32 || r.bottom() < cy || r.y > cy + SCREEN_H + 48 {
            return;
        }
        let tick = game.frame;
        let first = |name| s.animation(name).map_or(0, |a| a.frame_at(0));
        let index = match boss.state {
            BossState::Dying => anim(s, "death", (CRAB_DYING_FRAMES - boss.timer) as u32),
            // The wreck stays where it fell: the last frame of its death.
            BossState::Defeated => first("death") + 5,
            _ if boss.flash > 0 => first("hit") + (6 - boss.flash.min(6) as usize) / 2,
            // Dazed against the wall after a Rush: its eyes gone orange.
            BossState::Stunned => first("hit") + 2,
            // Crouched, kicking up sand, then the charge itself.
            BossState::Telegraph => first("rush") + (tick / 6 % 2) as usize,
            BossState::Charge => first("rush") + 2 + (tick / 4 % 3) as usize,
            // The cannons tilt, then the jets leave them as the volley goes.
            BossState::Spray => match boss.timer {
                0..=4 => first("water") + 4,
                5..=8 => first("water") + 3,
                t => first("water") + ((SPRAY_TELL_FRAMES.saturating_sub(t)) / 6).min(2) as usize,
            },
            // The ring gathers, crackles, then dies down.
            BossState::Halo if boss.timer > HALO_LIVE_FRAMES => first("halo") + 1,
            BossState::Halo if boss.timer > 8 => first("halo") + 2 + (tick / 4 % 3) as usize,
            BossState::Halo => first("halo") + 5,
            BossState::Walk if boss.body.vx_fx != 0 => anim(s, "move", (r.x.unsigned_abs() / 2) * 6),
            _ => anim(s, "idle", tick),
        };
        if boss.flash > 0 && boss.state != BossState::Dying && (tick / 2).is_multiple_of(2) {
            return;
        }
        at(frame, s, index, r.centre_x() - cx, r.bottom() - cy, boss.facing < 0);
        // "!" over it when an attack is coming, as over any villain.
        let tell = matches!(boss.state, BossState::Telegraph | BossState::Spray)
            || (boss.state == BossState::Halo && boss.timer > HALO_LIVE_FRAMES);
        if tell && game.scene == Scene::Play {
            put(frame, &gfx::SPRITE_UI, ui::ALERT, r.centre_x() - 4 - cx, r.y - 22 - cy, false);
        }
    }

    /// BORED KONG, from its sheet (`studio/sprites/ape-boss.json`), facing right there.
    fn ape(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let boss = &game.world.boss;
        let s = &gfx::SPRITE_APE_BOSS;
        let r = boss.rect();
        if r.right() < cx - 32 || r.x > cx + SCREEN_W + 32 || r.bottom() < cy || r.y > cy + SCREEN_H + 64 {
            return;
        }
        let tick = game.frame;
        let first = |name| s.animation(name).map_or(0, |a| a.frame_at(0));
        let index = match boss.state {
            BossState::Dying => anim(s, "death", (APE_DYING_FRAMES - boss.timer) as u32),
            BossState::Defeated => first("death") + 2,
            _ if boss.flash > 0 => first("hit"),
            BossState::Stunned => first("stunned"),
            BossState::Windup | BossState::Intro => anim(s, "pound", tick),
            BossState::Leap => first("leap"),
            BossState::Recover if boss.timer > 12 => first("slam"),
            BossState::Recover => first("crouch"),
            // The masonry held back, then flung.
            BossState::Throw if boss.timer > 8 => first("throw"),
            BossState::Throw => first("throw") + 1,
            BossState::Telegraph => first("crouch"),
            BossState::Charge => anim(s, "charge", tick),
            BossState::Walk if boss.body.vx_fx != 0 => anim(s, "walk", (r.x.unsigned_abs() / 2) * 4),
            _ => anim(s, "idle", tick),
        };
        if boss.flash > 0 && boss.state != BossState::Dying && (tick / 2).is_multiple_of(2) {
            return;
        }
        at(frame, s, index, r.centre_x() - cx, r.bottom() - cy, boss.facing < 0);
        let tell = matches!(boss.state, BossState::Windup | BossState::Telegraph) || (boss.state == BossState::Throw && boss.timer > 8);
        if tell && game.scene == Scene::Play {
            put(frame, &gfx::SPRITE_UI, ui::ALERT, r.centre_x() - 4 - cx, r.y - 22 - cy, false);
        }
    }

    /// THE INSCRIBER, from its sheet (`studio/sprites/inscriber.json`), facing right there.
    fn inscriber(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let boss = &game.world.boss;
        let s = &gfx::SPRITE_INSCRIBER;
        let r = boss.rect();
        if r.right() < cx - 32 || r.x > cx + SCREEN_W + 32 || r.bottom() < cy || r.y > cy + SCREEN_H + 64 {
            return;
        }
        let tick = game.frame;
        let index = match boss.state {
            BossState::Dying => anim(s, "death", (INSCRIBER_DYING_FRAMES - boss.timer) as u32),
            BossState::Defeated => first_of(s, "death") + 2,
            _ if boss.flash > 0 => first_of(s, "hit"),
            // The Halving: glitching, its top half sliding off its bottom half.
            BossState::Overload => anim(s, "halving", tick),
            BossState::Gaze => anim(s, "gaze", tick),
            BossState::Laser => anim(s, "laser", tick),
            BossState::Inscribe => anim(s, "inscribe", tick),
            BossState::Windup => first_of(s, "raise"),
            // The pickaxe buried in the rock: the slam's frame first, then tugging.
            BossState::Stunned if boss.timer % 48 > 40 => first_of(s, "slam"),
            BossState::Stunned => first_of(s, "stuck"),
            BossState::Walk if boss.body.vx_fx != 0 => anim(s, "walk", (r.x.unsigned_abs() / 2) * 4),
            _ => anim(s, "idle", tick),
        };
        if boss.flash > 0 && boss.state != BossState::Dying && (tick / 2).is_multiple_of(2) {
            return;
        }
        at(frame, s, index, r.centre_x() - cx, r.bottom() - cy, boss.facing < 0);
        let tell = matches!(boss.state, BossState::Gaze | BossState::Inscribe | BossState::Windup);
        if tell && game.scene == Scene::Play {
            put(frame, &gfx::SPRITE_UI, ui::ALERT, r.centre_x() - 4 - cx, r.y - 22 - cy, false);
        }
    }

    /// "^" where Up does something, and "!" over a villain about to attack.
    fn prompts(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let world = &game.world;
        if game.scene == Scene::Play
            && let Some((x, y)) = world.up_prompt().or_else(|| world.talk_prompt()).or_else(|| world.door_prompt())
        {
            let bob = (game.frame / 12 % 2) as i32;
            put(frame, &gfx::SPRITE_UI, ui::UP, x - 4 - cx, y - 8 - bob - cy, false);
        }
        for (_, a) in world.near_actors().filter(|(_, a)| a.is_threat() && a.state == state::AIM) {
            let r = a.rect();
            put(frame, &gfx::SPRITE_UI, ui::ALERT, r.centre_x() - 4 - cx, r.y - 12 - cy, false);
        }
    }

    fn effects(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let sheet = &gfx::SPRITE_FX;
        for e in game.world.fx.active() {
            let (first, count) = match e.kind {
                FxKind::Impact => (fx::IMPACT, 3),
                FxKind::Explosion => (fx::EXPLOSION, 4),
                FxKind::Glint => (fx::GLINT, 3),
                FxKind::Sparks => (fx::SPARKS, 2),
                FxKind::Puff => (fx::PUFF, 2),
                FxKind::Dust => (fx::DUST, 3),
                FxKind::Kick => (fx::KICK, 3),
                // The Cannonball's shockwave along the floor, and the Bass Cannon's boom
                // ringing out of each block it shatters.
                FxKind::Shock | FxKind::Ring => {
                    let (s, name) = if e.kind == FxKind::Shock {
                        (&gfx::SPRITE_SOL_SHOCK, "burst")
                    } else {
                        (&gfx::SPRITE_SOL_BASS_RING, "ring")
                    };
                    at(frame, s, anim(s, name, e.age as u32), e.x - cx, e.y - cy, false);
                    continue;
                }
                FxKind::Wreck => {
                    // A beaten sentry kneels, then lies there until it fades.
                    let s = &gfx::SPRITE_SENTRY;
                    let name = if e.age < 20 { "kneel" } else { "down" };
                    at(frame, s, anim(s, name, 0), e.x - cx, e.y - cy, e.flip);
                    continue;
                }
                FxKind::CopWreck => {
                    // Down behind its shield, smoking, then it blinks out.
                    let s = &gfx::SPRITE_BAD_COP;
                    if e.age > 66 && e.age % 4 < 2 {
                        continue;
                    }
                    at(frame, s, anim(s, "defeat", e.age as u32), e.x - cx, e.y - cy, e.flip);
                    continue;
                }
                FxKind::CrabWreck => {
                    // Sputters, slumps flat and smokes, then blinks out.
                    let s = &gfx::SPRITE_CRAB_BOT;
                    if e.age > 66 && e.age % 4 < 2 {
                        continue;
                    }
                    at(frame, s, anim(s, "death", e.age as u32), e.x - cx, e.y - cy, false);
                    continue;
                }
                // The Big Crab Bot's water jets burst into droplets where they land.
                FxKind::Splat => (fx::GLINT, 3),
                // A gold coin flips up and falls back, spinning: from the Puppet's tip,
                // a smashed cart or THE INSCRIBER's hoard.
                FxKind::CoinPop => {
                    let s = &gfx::SPRITE_CASINO_8X8;
                    let t = e.age as i32;
                    let y = e.y - 4 - (t * (22 - t)) / 6;
                    put(frame, s, anim(s, "coin", e.age as u32 * 3), e.x - 4 - cx, y - cy, false);
                    continue;
                }
                // The casino's ninja: in no studio level.
                FxKind::NinjaWreck => continue,
            };
            at(frame, sheet, first + e.frame(count), e.x - cx, e.y - cy, false);
        }
    }

    fn shots(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let sheet = &gfx::SPRITE_FX;
        for s in game.world.shots.iter().filter(|s| s.active) {
            let r = s.rect();
            let (x, y) = (r.centre_x() - cx, r.centre_y() - cy);
            let (left, up, down) = (s.vx_fx < 0, s.vy_fx < 0, s.vy_fx > 0);
            match s.kind {
                ShotKind::Bolt => {
                    let index = match (s.vx_fx != 0, up, down) {
                        (true, true, _) => fx::BOLT_DU,
                        (true, _, true) => fx::BOLT_DD,
                        (true, ..) => fx::BOLT_H,
                        _ => fx::BOLT_V,
                    };
                    at(frame, sheet, index, x, y, left);
                }
                // The Bass Cannon's: a train of sound rings along its line, the big one
                // ahead, pumping on the beat.
                ShotKind::Bass => {
                    let ring = &gfx::SPRITE_SOL_BASS_RING;
                    let step = if s.vx_fx != 0 && s.vy_fx != 0 { 7 } else { 10 };
                    let (dx, dy) = (s.vx_fx.signum() * step, s.vy_fx.signum() * step);
                    let beat = game.frame / 2 % 2;
                    // Ticks into the ring's animation: wide, middling, small.
                    for (along, age) in [(1, 9 - 3 * beat), (0, 6), (-1, 3 + 3 * beat)] {
                        at(frame, ring, anim(ring, "ring", age), x + dx * along, y + dy * along, false);
                    }
                }
                ShotKind::Beam => {
                    // Two halves along its line: the tail, then the ringed head.
                    let (first, dx, dy) = match (s.vx_fx != 0, up, down) {
                        (true, true, _) => (fx::BEAM_DU, 6, -6),
                        (true, _, true) => (fx::BEAM_DD, 6, 6),
                        (true, ..) => (fx::BEAM_H, 8, 0),
                        _ => (fx::BEAM_V, 0, if up { -8 } else { 8 }),
                    };
                    let sx = if left { -dx } else { dx };
                    // The vertical pair is drawn heading down: going up, swap them.
                    let (tail, head) = if s.vx_fx == 0 && up { (first + 1, first) } else { (first, first + 1) };
                    at(frame, sheet, tail, x - sx, y - dy, left);
                    at(frame, sheet, head, x + sx, y + dy, left);
                }
                ShotKind::Bomb => at(frame, sheet, fx::BOMB, x, y, false),
                // The Big Crab Bot's Water Cannons lob jets (the code's thrown kind, as
                // SAM's cucumbers are), and its halo throws sparks along the floor.
                ShotKind::Cucumber => at(frame, sheet, fx::GLINT + 1 + (game.frame / 4 % 2) as usize, x, y, false),
                ShotKind::Shockwave => at(frame, sheet, fx::SPARKS + (game.frame / 3 % 2) as usize, x, y, false),
                // A Bad Cop's canister spins as it arcs; BORED KONG's masonry tumbles.
                ShotKind::Canister => {
                    let s = &gfx::SPRITE_BAD_COP_CANISTER;
                    at(frame, s, anim(s, "spin", game.frame), x, y, false);
                }
                ShotKind::Rubble => {
                    let s = &gfx::SPRITE_APE_RUBBLE;
                    at(frame, s, anim(s, "spin", game.frame), x, y, false);
                }
                // THE INSCRIBER's Laser Eyes raking along the floor, its flare ahead.
                ShotKind::EyeLaser => {
                    let s = &gfx::SPRITE_INSCRIBER_LASER;
                    at(frame, s, anim(s, "burn", game.frame), x, y, left);
                }
                ShotKind::Sat => {
                    let s = &gfx::SPRITE_SAT_GLYPH;
                    at(frame, s, anim(s, "spin", game.frame), x, y, false);
                }
                _ => at(frame, sheet, fx::BULLET, x, y, left),
            }
        }
    }

    /// The wassie and its gear: the cannon, the jetpack and its flame, the muzzle flash.
    fn wassie(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let world = &game.world;
        let p = &world.player;
        // Into a doorway and gone for the second half of the fade out.
        if world.door_passage().is_some_and(|p| !p.arrived() && p.timer >= DOOR_FADE_FRAMES / 2) {
            return;
        }
        // The shield's bubble, in front of the wassie: shown even while it blinks after
        // the bubble soaked up a hit.
        self.shield_bubble(game, frame, cx, cy);
        let blinking = p.invuln > 0 && !p.is_dead() && (game.frame / 3).is_multiple_of(2);
        if blinking {
            return;
        }
        let r = p.body.rect();
        if world.warp > 0 {
            // Drawn in by the portal: it spins away, then is gone.
            let t = world.warp as u32;
            if t < WARP_FRAMES as u32 / 2 && (t / 2) % 2 == 0 {
                at(frame, &gfx::SPRITE_WASSIE, pose::JUMP, r.centre_x() - cx, r.bottom() - cy - (t as i32 / 4), (t / 4) % 2 == 1);
            }
            return;
        }
        let left = p.facing < 0;
        let x = r.centre_x() - if left { 31 - CENTRE_COL } else { CENTRE_COL } - cx;
        let y = r.bottom() - 32 - cy;
        let part = |(ox, oy): (i32, i32), w: i32| (x + if left { 32 - ox - w } else { ox }, y + oy);

        let (mx, my) = p.muzzle();
        if p.pounding() {
            self.pound_pose(game, frame, x, y, left);
            return;
        }
        if p.recoil > 0 {
            let late = (p.recoil < 4) as usize;
            at(frame, &gfx::SPRITE_FX, fx::MUZZLE + late, mx - cx, my - cy, left);
        } else if p.charge >= CHARGE_FRAMES && world.has_bass() {
            // The Bass Cannon, charged: rings pulsing at the muzzle.
            let ring = &gfx::SPRITE_SOL_BASS_RING;
            at(frame, ring, anim(ring, "ring", 3 + game.frame % 9), mx - cx, my - cy, false);
        } else if p.charge >= CHARGE_FRAMES || (p.charge > 12 && (game.frame / 2).is_multiple_of(2)) {
            at(frame, &gfx::SPRITE_FX, fx::IMPACT + (game.frame / 4 % 2) as usize, mx - cx, my - cy, false);
        }

        let down = p.state == PlayerState::Dead && p.grounded;
        let aim = if matches!(p.state, PlayerState::Hurt | PlayerState::Dead) { Aim::Forward } else { p.aim };
        let (kx, ky) = if p.recoil > 2 {
            let (dx, dy) = aim.dir();
            (-dx * RECOIL_BLASTER, -dy * RECOIL_BLASTER)
        } else {
            (0, 0)
        };
        let (bframe, (ox, oy)) = if down {
            (5, DROPPED_AT)
        } else {
            (aim as usize, (kx, ky - if aim == Aim::Up { BLASTER_UP_RAISE } else { 0 }))
        };
        let (bx, by) = part((BLASTER_SHIFT, 0), 32);
        let blaster = (bx + ox * p.facing, by + oy);
        let behind = down || aim == Aim::Up;
        if !behind {
            put(frame, &gfx::SPRITE_BLASTER, bframe, blaster.0, blaster.1, left);
        }

        let alive = !matches!(p.state, PlayerState::Dead | PlayerState::Hurt);
        if alive && (p.hovering || (!p.grounded && p.hover_fuel < HOVER_FRAMES)) {
            let (jx, jy) = part(JETPACK_AT, 8);
            put(frame, &gfx::SPRITE_JETPACK, 0, jx, jy, left);
            if p.hovering {
                let name = if p.hover_fuel > 10 { "burn" } else { "sputter" };
                let (fx_, fy) = part(FLAME_AT, 8);
                put(frame, &gfx::SPRITE_FLAME, anim(&gfx::SPRITE_FLAME, name, game.frame), fx_, fy, left);
            }
        }

        let firing = p.recoil > 2;
        let step = (r.x.unsigned_abs() / 2 / 6 % 6) as usize;
        let body = match p.state {
            PlayerState::Hurt => pose::HURT,
            PlayerState::Dead if !p.grounded => pose::HURT,
            PlayerState::Dead if p.dead_timer > diamond_hands_logic::world::DEATH_FRAMES - 14 => pose::SAG,
            PlayerState::Dead => pose::LYING,
            PlayerState::Idle | PlayerState::Run if p.land > 0 && !firing => pose::LANDING,
            PlayerState::Run if p.braking && !firing => pose::BRAKING,
            PlayerState::Run => pose::RUN[step],
            PlayerState::Idle if firing => pose::RECOIL,
            PlayerState::Idle => match game.frame / 12 % 4 {
                0 => pose::STAND,
                n => pose::IDLE[n as usize - 1],
            },
            PlayerState::Jump | PlayerState::Hover => pose::JUMP,
            // The slam has a pose of its own: see `Screen::pound_pose`.
            PlayerState::Fall | PlayerState::Pound => pose::FALL,
        };
        let pushed = if firing && !matches!(p.state, PlayerState::Idle) { -2 * p.facing } else { 0 };
        put(frame, &gfx::SPRITE_WASSIE, body, x + pushed, y, left);
        if behind {
            put(frame, &gfx::SPRITE_BLASTER, bframe, blaster.0, blaster.1, left);
        }
    }

    /// The Cannonball: curled up and tumbling while it hangs, then dropping tucked
    /// with the air streaking past it. The blaster and the jetpack are put away.
    fn pound_pose(&self, game: &Game, frame: &mut GraphicsFrame, x: i32, y: i32, left: bool) {
        let p = &game.world.player;
        if p.slamming() {
            let lines = &gfx::SPRITE_EFFECTS_8X16;
            let flicker = (game.frame % 2) as i32;
            for (ox, oy) in [(3, -9), (12, -15 + 3 * flicker), (21, -9)] {
                put(frame, lines, SPEED_LINES, x + ox, y + oy - flicker, false);
            }
            put(frame, &gfx::SPRITE_WASSIE, pose::LANDING, x, y, left);
        } else {
            // A somersault in the hang, faked with the poses: crouched, flung back,
            // upside down.
            let hung = POUND_HANG_FRAMES.saturating_sub(p.pound.unwrap_or(0));
            let (body, flip) = match hung / 2 {
                0 => (pose::LANDING, left),
                1 => (pose::LYING, left),
                2 => (pose::LYING, !left),
                _ => (pose::SAG, left),
            };
            put(frame, &gfx::SPRITE_WASSIE, body, x, y, flip);
        }
    }

    /// CL207's plasma shield around the wassie while it has charges: a humming ring, a
    /// bright flash when it soaks up a hit or takes an emerald, flickering on its last
    /// charge.
    fn shield_bubble(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let world = &game.world;
        let p = &world.player;
        if world.warp > 0 || p.is_dead() || (world.shield == 0 && world.shield_flash == 0) {
            return;
        }
        let s = &gfx::SPRITE_PLASMA_SHIELD;
        let index = if world.shield_flash > 0 {
            first_of(s, "hit") + (world.shield_flash / 3 % 2) as usize
        } else {
            if world.shield == 1 && (game.frame / 4) % 3 == 0 {
                return;
            }
            anim(s, "hum", game.frame)
        };
        let r = p.body.rect();
        at(frame, s, index, r.centre_x() - cx, r.centre_y() - 1 - cy, false);
    }

    /// The decor in the level's rooms: every room of the studio's map that lies inside
    /// the level's box, placed in the level's pixels.
    fn read_decor(&self, game: &Game) -> Vec<Decor> {
        let level = &game.world.level;
        let (w, h) = (level.width() * 8, level.height() * 8);
        let mut list = Vec::new();
        for room in self.world.rooms() {
            let Some((rx, ry)) = self.world.origin(room.index()) else {
                continue;
            };
            let (rx, ry) = (rx - self.origin.0, ry - self.origin.1);
            if rx < 0 || ry < 0 || rx >= w || ry >= h {
                continue;
            }
            for e in room.entities() {
                let kind = match EntityKind::of(&e) {
                    Some(EntityKind::Pigeon) => DecorKind::Pigeon,
                    Some(EntityKind::Taxi) => DecorKind::Taxi,
                    Some(EntityKind::Pedestrian) => DecorKind::Pedestrian,
                    Some(EntityKind::Rat) => DecorKind::Rat,
                    Some(EntityKind::Bat) => DecorKind::Bat,
                    Some(EntityKind::EthFlag) => DecorKind::Flag,
                    Some(EntityKind::SteamVent) => DecorKind::Steam,
                    Some(EntityKind::Vulture) => DecorKind::Vulture,
                    Some(EntityKind::Tumbleweed) => DecorKind::Tumbleweed,
                    Some(EntityKind::Roadrunner) => DecorKind::Roadrunner,
                    Some(EntityKind::Lizard) => DecorKind::Lizard,
                    Some(EntityKind::PrairieDog) => DecorKind::PrairieDog,
                    Some(EntityKind::Chicken) => DecorKind::Chicken,
                    Some(EntityKind::Horse) => DecorKind::Horse,
                    Some(EntityKind::Cowfolk) => DecorKind::Cowfolk,
                    Some(EntityKind::Windmill) => DecorKind::Windmill,
                    Some(EntityKind::Campfire) => DecorKind::Campfire,
                    Some(EntityKind::Butterfly) => DecorKind::Butterfly,
                    Some(EntityKind::Balloon) => DecorKind::Balloon,
                    Some(EntityKind::Glowfly) => DecorKind::Glowfly,
                    Some(EntityKind::Mole) => DecorKind::Mole,
                    Some(EntityKind::BtcFlag) => DecorKind::BtcFlag,
                    Some(EntityKind::MinerWorker) => DecorKind::MinerWorker,
                    Some(EntityKind::Drip) => DecorKind::Drip,
                    Some(EntityKind::Seagull) => DecorKind::Seagull,
                    Some(EntityKind::Flamingo) => DecorKind::Flamingo,
                    Some(EntityKind::BeachBall) => DecorKind::BeachBall,
                    Some(EntityKind::SandCrab) => DecorKind::SandCrab,
                    Some(EntityKind::Fish) => DecorKind::Fish,
                    Some(EntityKind::Compy) => DecorKind::Compy,
                    Some(EntityKind::Convertible) => DecorKind::Convertible,
                    Some(EntityKind::TourJeep) => DecorKind::TourJeep,
                    Some(EntityKind::Jetski) => DecorKind::Jetski,
                    Some(EntityKind::SolFolk) => DecorKind::SolFolk,
                    Some(EntityKind::Pterodactyl) => DecorKind::Pterodactyl,
                    Some(EntityKind::Blimp) => DecorKind::Blimp,
                    Some(EntityKind::Dolphin) => DecorKind::Dolphin,
                    Some(EntityKind::ParkGate) => DecorKind::ParkGate,
                    Some(EntityKind::Pelican) => DecorKind::Pelican,
                    Some(EntityKind::Parrot) => DecorKind::Parrot,
                    Some(EntityKind::Sunbather) => DecorKind::Sunbather,
                    Some(EntityKind::Volleyball) => DecorKind::Volleyball,
                    Some(EntityKind::Dancer) => DecorKind::Dancer,
                    Some(EntityKind::DiscoBall) => DecorKind::DiscoBall,
                    Some(EntityKind::SpeakerStack) => DecorKind::SpeakerStack,
                    Some(EntityKind::NeonSign) => DecorKind::NeonSign,
                    Some(EntityKind::SolFlag) => DecorKind::SolFlag,
                    Some(EntityKind::TikiTorch) => DecorKind::TikiTorch,
                    Some(EntityKind::Brazier) => DecorKind::Brazier,
                    Some(EntityKind::Bronto) => DecorKind::Bronto,
                    Some(EntityKind::IceCart) => DecorKind::IceCart,
                    Some(EntityKind::WaterGlint) => DecorKind::WaterGlint,
                    _ => continue,
                };
                if list.len() == MAX_DECOR {
                    return list;
                }
                let int = |name, default: i32| e.int(name).unwrap_or(default);
                let arg = match kind {
                    DecorKind::Pedestrian | DecorKind::SolFolk => int("look", 0).clamp(0, 3),
                    DecorKind::Taxi | DecorKind::Convertible | DecorKind::TourJeep | DecorKind::Jetski => if int("dir", 1) < 0 { -1 } else { 1 },
                    DecorKind::ParkGate => if int("side", -1) > 0 { 1 } else { -1 },
                    DecorKind::Dolphin => int("every", 180).clamp(30, 600).max((LEAP_FRAMES + SPLASH_FRAMES) as i32),
                    DecorKind::Steam => int("every", 90).clamp(1, 600),
                    DecorKind::Cowfolk => int("look", 0).clamp(0, 2),
                    DecorKind::Drip | DecorKind::PrairieDog | DecorKind::Mole => int("every", 120).clamp(60, 600),
                    _ => 0,
                };
                let (x, y) = (rx + e.x as i32, ry + e.y as i32);
                let fall = if kind == DecorKind::Drip { drop_to(level, x, y, 160) } else { 0 };
                list.push(Decor {
                    kind,
                    x,
                    y,
                    span: int("span", 0).clamp(0, 4096) as u16,
                    speed: int("speed", 1).clamp(1, 4) as u8,
                    arg: arg as i16,
                    fall: fall as u16,
                    t: 0,
                    away: false,
                    dir: 1,
                });
            }
        }
        list
    }

    /// The level's ambient life, after everything else so it's the first to go when
    /// the console runs out of objects: pigeons pecking (and flying off from the
    /// wassie), taxis driving behind the street's front, passers-by, rats, bats, flags
    /// and steam.
    fn draw_decor(&mut self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let sol = self.theme == Theme::SolCity;
        let Some(list) = &mut self.decor else {
            return;
        };
        let tick = game.frame;
        let p = game.world.player.body.rect();
        let (px, py) = (p.centre_x(), p.centre_y());
        // The shots in flight, which startle critters as the wassie does.
        let mut shots = [Rect::new(0, 0, 0, 0); MAX_SHOTS];
        let mut shot_count = 0;
        for s in game.world.shots.iter().filter(|s| s.active) {
            shots[shot_count] = s.rect();
            shot_count += 1;
        }
        let shots = &shots[..shot_count];
        let mut shown = 0;
        // The middle of the screen, in the level's pixels.
        let (mx, my) = (cx + SCREEN_W / 2, cy + SCREEN_H / 2);
        // Sprites that go behind the room's front tiles are shown after all the rest:
        // the console draws wrong when an earlier object sits further back than a
        // later one it overlaps.
        let mut back: [Option<Shown>; MAX_BACK_SHOWN] = [None; MAX_BACK_SHOWN];
        let mut back_count = 0;
        let mut tiles = 0;
        let budget = if game.talking() { MAX_DECOR_TILES_TALKING } else { MAX_DECOR_TILES };
        for (n, d) in list.iter_mut().enumerate() {
            // Nowhere near the screen, wherever it may have wandered: nothing to do.
            if (d.x - mx).abs() > d.span as i32 + SCREEN_W + 16 || (d.y - my).abs() > SCREEN_H + 64 {
                continue;
            }
            let (dx, dy) = (d.x - px, d.y - 8 - py);
            let near = dx.abs() < SPOOK && dy.abs() < SPOOK;
            let phase = (d.x * 7 + d.y * 13).unsigned_abs();
            // Whether a shot is passing close by.
            let shot_at = || shots.iter().any(|r| (r.centre_x() - d.x).abs() < SHOT_SPOOK && (r.centre_y() - (d.y - 6)).abs() < SHOT_SPOOK);
            // Pigeons, bats and the canyon's critters keep their state even off screen.
            match d.kind {
                DecorKind::Chicken | DecorKind::Roadrunner | DecorKind::Lizard => {
                    // Startled, it makes off away from the wassie, and comes back once
                    // left alone.
                    if (near || shot_at()) && (d.t == 0 || !d.away) {
                        d.away = true;
                        d.dir = if dx >= 0 { 1 } else { -1 };
                    }
                    if d.away {
                        d.t = (d.t + 1).min(FLIGHT);
                        if d.t == FLIGHT && (dx.abs() > SETTLE || dy.abs() > SETTLE) {
                            d.away = false;
                        }
                    } else {
                        d.t = d.t.saturating_sub(1);
                    }
                }
                DecorKind::PrairieDog | DecorKind::Mole => {
                    // Down its hole while anyone is about, and a while after.
                    if (dx.abs() < SPOOK * 3 / 2 && dy.abs() < SPOOK) || shot_at() {
                        d.t = 60;
                    } else {
                        d.t = d.t.saturating_sub(1);
                    }
                }
                DecorKind::Flamingo | DecorKind::BeachBall => {
                    // A ball has to be touched; a flamingo only neared.
                    let close = if d.kind == DecorKind::Flamingo { near } else { dx.abs() < KICK_REACH.0 && dy.abs() < KICK_REACH.1 };
                    if (close || shot_at()) && (d.t == 0 || !d.away) {
                        d.away = true;
                        d.dir = if dx >= 0 { 1 } else { -1 };
                    }
                    if d.away {
                        d.t = (d.t + 1).min(FLIGHT);
                        if d.t == FLIGHT && (dx.abs() > SETTLE || dy.abs() > SETTLE) {
                            d.away = false;
                        }
                    } else {
                        d.t = d.t.saturating_sub(1);
                    }
                }
                DecorKind::ParkGate => {
                    // Both leaves measure from the middle of the gate, so they swing
                    // together; once open it stays open, past the pause menu too.
                    if d.t == 0 {
                        if self.kept.park_open >> n & 1 == 1 {
                            d.t = PARK_OPENING + 1;
                        } else {
                            let middle = d.x - d.arg as i32 * 16;
                            let reach = if d.span == 0 { 64 } else { d.span as i32 };
                            if (px - middle).abs() < reach && (py - (d.y - 24)).abs() < PARK_REACH_Y && game.scene == Scene::Play {
                                d.t = 1;
                                self.kept.park_open |= 1 << n;
                                self.creak = PARK_JOLT;
                            }
                        }
                    } else if d.t <= PARK_OPENING {
                        d.t += 1;
                    }
                }
                DecorKind::Pigeon | DecorKind::Seagull => {
                    if near && (d.t == 0 || !d.away) {
                        // Off, away from the wassie.
                        d.away = true;
                        d.dir = if dx >= 0 { 1 } else { -1 };
                    }
                    if d.away {
                        d.t = (d.t + 1).min(FLIGHT);
                        if d.t == FLIGHT && (dx.abs() > SETTLE || dy.abs() > SETTLE) {
                            d.away = false;
                        }
                    } else {
                        d.t = d.t.saturating_sub(1);
                    }
                }
                DecorKind::Bat => d.t = if near { (d.t + 1).min(16) } else { d.t.saturating_sub(1) },
                _ => {}
            }
            if shown >= MAX_DECOR_SHOWN && !(sol && d.kind == DecorKind::ParkGate) {
                continue;
            }
            // Most of Sol City's pieces never move: off screen, there's nothing more.
            if d.kind.stays() && ((d.x - mx).abs() > SCREEN_W / 2 + 32 || (d.y - 32 - my).abs() > SCREEN_H / 2 + 40) {
                continue;
            }
            // A second sprite, in front of the first: a dolphin's splash.
            let mut extra = None;
            // Where it is now, its sheet, frame and facing, and how far back it sits.
            let (x, y, s, index, flip, priority) = match d.kind {
                DecorKind::Pigeon | DecorKind::Seagull => {
                    let s = if d.kind == DecorKind::Seagull { &gfx::SPRITE_SOL_SEAGULL } else { &gfx::SPRITE_PIGEON };
                    if d.t == 0 {
                        (d.x, d.y, s, anim(s, "peck", tick + phase), phase & 64 != 0, Priority::P0)
                    } else {
                        // Up and away on a rising diagonal; back down the same line,
                        // facing home. The sheet faces right.
                        let t = d.t as i32;
                        let flip = (d.dir > 0) != d.away;
                        (d.x + d.dir as i32 * t * 3 / 2, d.y - t, s, anim(s, "fly", tick), flip, Priority::P0)
                    }
                }
                DecorKind::Taxi => {
                    // In front of the street's tiles: behind them (P2), the shop windows
                    // and lamp posts stamped on the Ground layer cut a passing taxi up.
                    // Drawn after the people, it still passes behind them.
                    let s = &gfx::SPRITE_TAXI;
                    let (along, going) = sweep(tick * d.speed as u32 + phase, d.span as u32, 0);
                    let dir = d.arg as i32;
                    (d.x + dir * along, d.y, s, anim(s, "drive", tick), going * dir < 0, Priority::P0)
                }
                DecorKind::Pedestrian => {
                    let s = &gfx::SPRITE_ETH_CITIZENS;
                    let name = ["walk0", "walk1", "walk2", "walk3"][d.arg as usize & 3];
                    let (along, going) = sweep((tick + phase) * d.speed as u32 / 2, d.span as u32, 24);
                    let index = if going == 0 { first_of(s, name) } else { anim(s, name, tick) };
                    // The sheet faces right; at rest, it faces back the way it came.
                    let flip = going < 0 || (going == 0 && along > 0);
                    (d.x + along, d.y, s, index, flip, Priority::P0)
                }
                DecorKind::Rat => {
                    let s = &gfx::SPRITE_RAT;
                    let (along, going) = sweep((tick + phase) * 2, d.span as u32, 90);
                    let index = if going == 0 { first_of(s, "run") } else { anim(s, "run", tick) };
                    // The sheet faces right; at rest, it faces back the way it came.
                    (d.x + along, d.y, s, index, going < 0 || (going == 0 && along > 0), Priority::P0)
                }
                DecorKind::Bat => {
                    let s = &gfx::SPRITE_BAT;
                    if d.t == 0 {
                        (d.x, d.y, s, anim(s, "hang", tick), false, Priority::P0)
                    } else {
                        // Swirling under its perch, wider the more it's stirred up.
                        let a = tick * 4 + phase;
                        let r = d.t as i32;
                        let (ox, oy) = (wave(a) * r / 16, (12 + wave(a + 64) / 2) * r / 16);
                        (d.x + ox, d.y + oy, s, anim(s, "flap", tick), wave(a + 64) > 0, Priority::P0)
                    }
                }
                DecorKind::Flag => {
                    let s = &gfx::SPRITE_ETH_FLAG;
                    (d.x, d.y, s, anim(s, "wave", tick + phase), false, Priority::P0)
                }
                DecorKind::Steam => {
                    let s = &gfx::SPRITE_STEAM_PUFF;
                    let age = (tick + phase) % d.arg.max(1) as u32;
                    if age >= 24 {
                        continue;
                    }
                    (d.x, d.y - age as i32 / 2, s, anim(s, "rise", age), false, Priority::P0)
                }
                DecorKind::Chicken => {
                    let s = &gfx::SPRITE_CHICKEN;
                    if d.t == 0 {
                        // Pecking about a little either side of where it was put.
                        let (along, going) = sweep((tick + phase) / 3, d.span.min(24) as u32, 40);
                        let flip = going < 0 || (going == 0 && along > 0);
                        (d.x + along, d.y, s, anim(s, "peck", tick + phase), flip, Priority::P0)
                    } else {
                        // A flapping hop away, then a wait there; the same hop back.
                        let t = (d.t as i32).min(40);
                        let flip = (d.dir > 0) != d.away;
                        let index = if t < 40 { anim(s, "fly", tick) } else { anim(s, "peck", tick) };
                        (d.x + d.dir as i32 * t * 5 / 4, d.y - t * (40 - t) / 20, s, index, flip, Priority::P0)
                    }
                }
                DecorKind::Roadrunner | DecorKind::Lizard => {
                    let (s, still) = if d.kind == DecorKind::Roadrunner {
                        (&gfx::SPRITE_ROADRUNNER, "stand")
                    } else {
                        (&gfx::SPRITE_LIZARD, "rest")
                    };
                    if d.t == 0 {
                        (d.x, d.y, s, anim(s, still, tick + phase), phase & 64 != 0, Priority::P0)
                    } else {
                        // Gone in a blur, over to the far end of its run.
                        let far = (d.span as i32).max(24);
                        let run = (d.t as i32 * 3).min(far);
                        let index = if run < far { anim(s, "run", tick * 2) } else { anim(s, still, tick) };
                        let flip = (d.dir > 0) != d.away;
                        (d.x + d.dir as i32 * run, d.y, s, index, flip, Priority::P0)
                    }
                }
                DecorKind::PrairieDog | DecorKind::Mole => {
                    let s = if d.kind == DecorKind::Mole { &gfx::SPRITE_MOLE } else { &gfx::SPRITE_PRAIRIE_DOG };
                    let every = d.arg.max(60) as u32;
                    let age = (tick + phase) % every;
                    let index = if d.t > 0 || age > every * 2 / 3 {
                        first_of(s, "hole")
                    } else if age < 16 || age > every * 2 / 3 - 16 {
                        first_of(s, "peek")
                    } else {
                        anim(s, "up", tick)
                    };
                    (d.x, d.y, s, index, (phase / 7) & 1 != 0, Priority::P0)
                }
                DecorKind::Horse => {
                    let s = &gfx::SPRITE_HORSE;
                    let name = if ((tick + phase * 3) / 200) % 3 == 2 { "graze" } else { "idle" };
                    (d.x, d.y, s, anim(s, name, tick + phase), phase & 32 != 0, Priority::P0)
                }
                DecorKind::Cowfolk => {
                    let s = &gfx::SPRITE_COWFOLK;
                    let name = ["walk0", "walk1", "walk2"][(d.arg as usize).min(2)];
                    let (along, going) = sweep((tick + phase) * d.speed as u32 / 2, d.span as u32, 48);
                    let index = if going == 0 { first_of(s, name) } else { anim(s, name, tick) };
                    (d.x + along, d.y, s, index, going < 0 || (going == 0 && along > 0), Priority::P0)
                }
                DecorKind::Vulture => {
                    // Wide, lazy loops, flapping now and then.
                    let s = &gfx::SPRITE_VULTURE;
                    let a = (tick * d.speed as u32 / 2 + phase) & 255;
                    let r = (d.span as i32 / 2).max(24);
                    let (x, y) = (d.x + sine(a) * r / 256, d.y + sine(a + 64) * (r / 5) / 256);
                    let flapping = ((tick + phase) / 96) % 4 == 0;
                    let index = if flapping { anim(s, "flap", tick) } else { first_of(s, "glide") };
                    (x, y, s, index, sine(a + 64) < 0, Priority::P0)
                }
                DecorKind::Tumbleweed => {
                    // Rolling one way across its stretch in little hops, then round again.
                    let s = &gfx::SPRITE_TUMBLEWEED;
                    let span = (d.span as u32).max(64);
                    let along = ((tick * d.speed as u32 + phase) % (span + 96)) as i32;
                    if along >= span as i32 {
                        continue;
                    }
                    let hop = sine((along as u32 * 3) % 128).abs() * 10 / 256;
                    (d.x + along, d.y - hop, s, anim(s, "roll", along as u32 / 2), false, Priority::P0)
                }
                DecorKind::Balloon => {
                    let s = &gfx::SPRITE_BALLOON;
                    let (along, _) = sweep((tick + phase) * d.speed as u32 / 8, d.span as u32, 20);
                    (d.x + along, d.y + sine(tick / 2 + phase) * 4 / 256, s, anim(s, "drift", tick), false, Priority::P0)
                }
                DecorKind::Butterfly => {
                    let s = &gfx::SPRITE_BUTTERFLY;
                    let r = (d.span as i32 / 2).max(8);
                    let a = tick + phase;
                    let x = d.x + sine(a) * r / 256;
                    let y = d.y + sine(a * 3) * 6 / 256 + sine(a * 7) * 3 / 256;
                    (x, y, s, anim(s, "flap", tick + phase), sine(a + 64) < 0, Priority::P0)
                }
                DecorKind::Glowfly => {
                    let s = &gfx::SPRITE_GLOWFLY;
                    let r = (d.span as i32 / 2).max(6);
                    let a = tick / 2 + phase;
                    (d.x + sine(a) * r / 256, d.y + sine(a * 2 + 32) * 8 / 256, s, anim(s, "glow", tick + phase), false, Priority::P0)
                }
                DecorKind::Windmill => {
                    let s = &gfx::SPRITE_WINDMILL;
                    (d.x, d.y, s, anim(s, "spin", tick), false, Priority::P0)
                }
                DecorKind::Campfire => {
                    let s = &gfx::SPRITE_CAMPFIRE;
                    (d.x, d.y, s, anim(s, "burn", tick + phase), false, Priority::P0)
                }
                DecorKind::BtcFlag => {
                    let s = &gfx::SPRITE_BTC_FLAG;
                    (d.x, d.y, s, anim(s, "wave", tick + phase), false, Priority::P0)
                }
                DecorKind::MinerWorker => {
                    let s = &gfx::SPRITE_MINER_WORKER;
                    (d.x, d.y, s, anim(s, "work", tick + phase), false, Priority::P0)
                }
                DecorKind::Flamingo => {
                    let s = &gfx::SPRITE_SOL_FLAMINGO;
                    if d.t == 0 {
                        (d.x, d.y, s, anim(s, "stand", tick + phase), phase & 64 != 0, Priority::P0)
                    } else {
                        // Strutting off to the far end of its run, in a huff.
                        let far = (d.span as i32).max(24);
                        let run = (d.t as i32 * (d.speed as i32 + 1) / 2).min(far);
                        let index = if run < far { anim(s, "run", tick) } else { anim(s, "stand", tick) };
                        let flip = (d.dir > 0) != d.away;
                        (d.x + d.dir as i32 * run, d.y, s, index, flip, Priority::P0)
                    }
                }
                DecorKind::BeachBall => {
                    let s = &gfx::SPRITE_SOL_BEACH_BALL;
                    if d.t == 0 {
                        (d.x, d.y, s, anim(s, "peck", tick + phase), false, Priority::P0)
                    } else {
                        // Kicked: three bounces, each lower, then it lies where it
                        // stopped; later it bounces home.
                        let far = (d.span as i32).max(24);
                        let t = (d.t as i32).min(BOUNCE_FRAMES);
                        let along = (t * (d.speed as i32 + 1) / 2).min(far);
                        let hop = sine((t * 8 % 128) as u32).abs() * (BOUNCE_FRAMES - t) * 28 / (BOUNCE_FRAMES * 256);
                        let index = if t < BOUNCE_FRAMES { anim(s, "fly", tick) } else { anim(s, "peck", tick) };
                        let flip = (d.dir > 0) != d.away;
                        (d.x + d.dir as i32 * along, d.y - hop, s, index, flip, Priority::P0)
                    }
                }
                DecorKind::SandCrab | DecorKind::Compy | DecorKind::Fish => {
                    // Scurrying (or swimming) along its stretch, resting at each end;
                    // a fish drifts slower and bobs.
                    let (s, along, going, bob) = match d.kind {
                        DecorKind::SandCrab => {
                            let (along, going) = sweep(tick + phase, d.span as u32, 60);
                            (&gfx::SPRITE_SOL_SAND_CRAB, along, going, 0)
                        }
                        DecorKind::Compy => {
                            let (along, going) = sweep((tick + phase) * 2, d.span as u32, 70);
                            (&gfx::SPRITE_SOL_COMPY, along, going, 0)
                        }
                        _ => {
                            let (along, going) = sweep((tick + phase) / 2, d.span as u32, 12);
                            (&gfx::SPRITE_SOL_FISH, along, going, sine(tick * 2 + phase) * 3 / 256)
                        }
                    };
                    let index = if going == 0 && d.kind != DecorKind::Fish { first_of(s, "run") } else { anim(s, "run", tick + phase) };
                    (d.x + along, d.y + bob, s, index, going < 0 || (going == 0 && along > 0), Priority::P0)
                }
                DecorKind::Convertible | DecorKind::TourJeep | DecorKind::Jetski => {
                    let dir = d.arg as i32;
                    let (along, going) = sweep(tick * d.speed as u32 + phase, d.span as u32, 0);
                    let (s, name, bob) = match d.kind {
                        DecorKind::Convertible => (&gfx::SPRITE_SOL_CONVERTIBLE, "drive", 0),
                        // With nowhere to go, it stands with its lamps winking.
                        DecorKind::TourJeep if d.span == 0 => (&gfx::SPRITE_SOL_TOUR_JEEP, "parked", 0),
                        DecorKind::TourJeep => (&gfx::SPRITE_SOL_TOUR_JEEP, "drive", 0),
                        _ => (&gfx::SPRITE_SOL_JETSKI, "drive", (tick / 8 % 2) as i32),
                    };
                    let flip = if going == 0 { dir < 0 } else { going * dir < 0 };
                    (d.x + dir * along, d.y + bob, s, anim(s, name, tick + phase), flip, Priority::P0)
                }
                DecorKind::SolFolk => {
                    let s = &gfx::SPRITE_SOL_FOLK;
                    let name = ["walk0", "walk1", "walk2", "walk3"][d.arg as usize & 3];
                    let (along, going) = sweep((tick + phase) * d.speed as u32 / 2, d.span as u32, 24);
                    let index = if going == 0 { first_of(s, name) } else { anim(s, name, tick) };
                    // The sheet faces right; at rest, it faces back the way it came.
                    (d.x + along, d.y, s, index, going < 0 || (going == 0 && along > 0), Priority::P0)
                }
                DecorKind::Pterodactyl => {
                    // Wide loops overhead, flapping now and then.
                    let s = &gfx::SPRITE_SOL_PTERODACTYL;
                    let a = (tick * d.speed as u32 / 2 + phase) & 255;
                    let r = (d.span as i32 / 2).max(24);
                    let (x, y) = (d.x + sine(a) * r / 256, d.y + sine(a + 64) * (r / 5) / 256);
                    let flapping = ((tick + phase) / 80).is_multiple_of(3);
                    let index = if flapping { anim(s, "flap", tick) } else { first_of(s, "glide") };
                    (x, y, s, index, sine(a + 64) < 0, Priority::P2)
                }
                DecorKind::Blimp => {
                    // Far off, behind the buildings; never mirrored, for its banner.
                    let s = &gfx::SPRITE_SOL_BLIMP;
                    let (along, _) = sweep((tick + phase) * d.speed as u32 / 8, d.span as u32, 20);
                    (d.x + along, d.y + sine(tick / 2 + phase) * 3 / 256, s, anim(s, "drift", tick), false, Priority::P3)
                }
                DecorKind::Dolphin => {
                    // Every so often an arc out of the water and back, one way and then
                    // the other, with a splash at both ends.
                    let s = &gfx::SPRITE_SOL_DOLPHIN;
                    let every = d.arg.max(1) as u32;
                    let clock = tick + phase;
                    let (age, rightward) = (clock % every, (clock / every).is_multiple_of(2));
                    let span = d.span as i32;
                    let (from, to) = if rightward { (d.x, d.x + span) } else { (d.x + span, d.x) };
                    if age < SPLASH_FRAMES {
                        extra = Some((from, d.y, anim(s, "splash", age)));
                    } else if (LEAP_FRAMES..LEAP_FRAMES + SPLASH_FRAMES).contains(&age) {
                        extra = Some((to, d.y, anim(s, "splash", age - LEAP_FRAMES)));
                    }
                    if age >= LEAP_FRAMES {
                        match extra.take() {
                            Some((x, y, index)) => (x, y, s, index, false, Priority::P0),
                            None => continue,
                        }
                    } else {
                        let (t, whole) = (age as i32, LEAP_FRAMES as i32);
                        let high = (span / 3).clamp(24, 48);
                        let x = from + (to - from) * t / whole;
                        let y = d.y - 4 * high * t * (whole - t) / (whole * whole);
                        (x, y, s, anim(s, "leap", age), !rightward, Priority::P0)
                    }
                }
                DecorKind::ParkGate => {
                    let s = &gfx::SPRITE_SOL_PARK_GATE;
                    let index = match d.t {
                        0 => first_of(s, "closed"),
                        t if t <= PARK_OPENING => anim(s, "opening", t as u32 - 1),
                        _ => first_of(s, "open"),
                    };
                    // The sheet is the left leaf.
                    (d.x, d.y, s, index, d.arg > 0, Priority::P2)
                }
                // The rest stand where they are and play their loop, each in its own
                // time but for the club's, which keeps the beat.
                DecorKind::Pelican
                | DecorKind::Parrot
                | DecorKind::Sunbather
                | DecorKind::Volleyball
                | DecorKind::Dancer
                | DecorKind::DiscoBall
                | DecorKind::SpeakerStack
                | DecorKind::NeonSign
                | DecorKind::SolFlag
                | DecorKind::TikiTorch
                | DecorKind::Brazier
                | DecorKind::Bronto
                | DecorKind::IceCart
                | DecorKind::WaterGlint => {
                    let (s, offset, priority) = match d.kind {
                        DecorKind::Pelican => (&gfx::SPRITE_SOL_PELICAN, phase, Priority::P0),
                        DecorKind::Parrot => (&gfx::SPRITE_SOL_PARROT, phase, Priority::P0),
                        DecorKind::Sunbather => (&gfx::SPRITE_SOL_SUNBATHER, phase, Priority::P0),
                        DecorKind::Volleyball => (&gfx::SPRITE_SOL_VOLLEYBALL, 0, Priority::P0),
                        DecorKind::Dancer => (&gfx::SPRITE_SOL_DANCER, 0, Priority::P0),
                        DecorKind::DiscoBall => (&gfx::SPRITE_SOL_DISCO_BALL, 0, Priority::P0),
                        DecorKind::SpeakerStack => (&gfx::SPRITE_SOL_SPEAKER_STACK, 0, Priority::P0),
                        DecorKind::NeonSign => (&gfx::SPRITE_SOL_NEON_SIGN, phase, Priority::P2),
                        DecorKind::SolFlag => (&gfx::SPRITE_SOL_FLAG, phase, Priority::P0),
                        DecorKind::TikiTorch => (&gfx::SPRITE_SOL_TIKI_TORCH, phase, Priority::P0),
                        DecorKind::Brazier => (&gfx::SPRITE_SOL_BRAZIER, phase, Priority::P0),
                        // Grazing back among the trees.
                        DecorKind::Bronto => (&gfx::SPRITE_SOL_BRONTO, phase, Priority::P2),
                        DecorKind::IceCart => (&gfx::SPRITE_SOL_ICE_CART, phase, Priority::P0),
                        _ => (&gfx::SPRITE_SOL_WATER_GLINT, phase, Priority::P0),
                    };
                    (d.x, d.y, s, anim(s, "loop", tick + offset), false, priority)
                }
                DecorKind::Drip => {
                    // A drop swells, falls and splashes on whatever is below.
                    let s = &gfx::SPRITE_DRIP;
                    let age = (tick + phase) % d.arg.max(60) as u32;
                    let fallen = (age * age / 12) as i32;
                    let h = d.fall as i32 - 4;
                    if fallen < h {
                        (d.x, d.y + fallen, s, first_of(s, "fall"), false, Priority::P0)
                    } else {
                        // Frames since it landed: about when `fallen` reached `h`.
                        let landed = (h.max(0) as u32 * 12).isqrt();
                        let since = age.saturating_sub(landed);
                        if since >= 12 {
                            continue;
                        }
                        (d.x, d.y + h, s, anim(s, "splash", since), false, Priority::P0)
                    }
                }
            };
            let (sx, sy) = (x - cx, y - cy);
            if !(-64..=SCREEN_W + 64).contains(&sx) || !(-64..=SCREEN_H + 64).contains(&sy) {
                continue;
            }
            let (w, h) = (s.width as i32, s.height as i32);
            let (ax, ay) = (s.anchor.0 as i32, s.anchor.1 as i32);
            let left = if flip { sx - (w - ax) } else { sx - ax };
            if let Some((x, y, index)) = extra {
                at(frame, s, index, x - cx, y - cy, false);
                shown += 1;
            }
            // Sol City's crowded screens count only what is really on them.
            if sol && (left + w <= 0 || left >= SCREEN_W || sy - ay + h <= 0 || sy - ay >= SCREEN_H) {
                continue;
            }
            let cost = (w * h / 64) as usize;
            if sol && tiles + cost > budget && d.kind != DecorKind::ParkGate {
                continue;
            }
            tiles += cost;
            if priority == Priority::P0 {
                put_behind(frame, s, index, left, sy - ay, flip, priority);
                shown += 1;
            } else if back_count < MAX_BACK_SHOWN {
                back[back_count] = Some(Shown { s, index, x: left, y: sy - ay, flip, priority });
                back_count += 1;
            }
        }
        // Nearest first.
        for layer in [Priority::P2, Priority::P3] {
            for b in back.iter().flatten().filter(|b| b.priority == layer) {
                put_behind(frame, b.s, b.index, b.x, b.y, b.flip, b.priority);
            }
        }
    }

    fn actors(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let world = &game.world;
        // The doorways stand behind everyone: shown last.
        let mut doors = [0u8; MAX_DOORS_SHOWN];
        let mut door_count = 0;
        for (slot, a) in world.near_actors() {
            if !a.alive || (a.flash > 0 && (game.frame / 2).is_multiple_of(2)) {
                continue;
            }
            let r = a.rect();
            // Off screen first: the console wraps sprite positions, so one far away
            // would show up somewhere on screen.
            if r.right() < cx - 32 || r.x > cx + SCREEN_W + 32 || r.bottom() < cy - 64 || r.y > cy + SCREEN_H + 64 {
                continue;
            }
            // People are numbered in map order, whoever they are, as the level's lines are.
            let speaker = a
                .kind
                .is_person()
                .then(|| world.person_number(slot))
                .flatten()
                .and_then(|n| world.level.npcs.get(n))
                .and_then(|lines| lines.iter().map(|l| l.speaker).find(|&s| s != Speaker::Wassie));
            match a.kind {
                // Mostly still, with a glint now and then, as in every level.
                ActorKind::Diamond => {
                    let glint = (game.frame + r.x as u32) % 48 < 6;
                    screens::show(frame, &self.diamond[glint as usize], r.x - 4 - cx, r.y - 4 - cy);
                    continue;
                }
                ActorKind::Heal => {
                    screens::show(frame, &self.heal, r.x - 3 - cx, r.y - 3 - cy);
                    continue;
                }
                // A gold coin, spinning and bobbing a pixel.
                ActorKind::Coin => {
                    let s = &gfx::SPRITE_CASINO_8X8;
                    let bob = (game.frame / 16 % 2) as i32;
                    put(frame, s, anim(s, "coin", game.frame + r.x as u32), r.x - cx, r.y - bob - cy, false);
                    continue;
                }
                // The diamond, cut in green: still, with the same glint now and then,
                // and bobbing a pixel so it reads as the shield's fuel.
                ActorKind::Emerald => {
                    let s = &gfx::SPRITE_EMERALD;
                    let bob = (game.frame / 20 % 2) as i32;
                    put(frame, s, anim(s, "glint", game.frame + r.x as u32), r.x - 3 - cx, r.y - 3 - bob - cy, false);
                    continue;
                }
                // A piece of gear, bobbing, with a glint circling it.
                ActorKind::GearCannonball | ActorKind::GearBass => {
                    let s = &gfx::SPRITE_SOL_GEAR;
                    let name = if a.kind == ActorKind::GearBass { "bass" } else { "cannonball" };
                    let (x, feet) = (r.centre_x() - cx, r.bottom() - cy);
                    let a = game.frame * 4;
                    let spark = (x + sine(a) * 13 / 256, feet - 12 + sine(a + 64) * 7 / 256);
                    at(frame, &gfx::SPRITE_FX, fx::GLINT + (game.frame / 5 % 3) as usize, spark.0, spark.1, false);
                    at(frame, s, anim(s, name, game.frame), x, feet - 2 + sine(game.frame * 3) * 3 / 256, false);
                    continue;
                }
                ActorKind::Door => {
                    if door_count < MAX_DOORS_SHOWN {
                        doors[door_count] = slot as u8;
                        door_count += 1;
                    }
                    continue;
                }
                _ => {}
            }
            self.actor(game, frame, slot, a, speaker, r.centre_x() - cx, r.bottom() - cy);
        }
        let s = &gfx::SPRITE_SOL_DOOR;
        for &slot in &doors[..door_count] {
            let slot = slot as usize;
            let r = world.actors[slot].rect();
            let (shut, open) = match world.door_look(slot) {
                DoorLook::Deco => ("deco", "deco_open"),
                DoorLook::Club => ("club", "club_open"),
                DoorLook::Glass => ("glass", "glass_open"),
                DoorLook::Metal => ("metal", "metal_open"),
                DoorLook::Hatch => ("hatch", "hatch_open"),
                DoorLook::Pipe => ("pipe", "pipe_open"),
            };
            let name = if world.door_open(slot) { open } else { shut };
            // Their lamps and glints out of step with one another.
            let index = anim(s, name, game.frame + r.x as u32);
            at(frame, s, index, r.centre_x() - cx, r.bottom() - cy, false);
        }
    }

    /// The wagons: carts, lifts and tram gondolas, each anchored at the middle of its
    /// deck's underside.
    fn wagons(&self, game: &Game, frame: &mut GraphicsFrame, cx: i32, cy: i32) {
        let world = &game.world;
        // Every wagon, near or not when last listed: one sent along can roll into view
        // at any moment.
        for w in world.wagons.iter() {
            let slot = w.slot as usize;
            let a = &world.actors[slot];
            let Some((look, moving)) = world.wagon(slot) else {
                continue;
            };
            let r = a.rect();
            if r.right() < cx - 16 || r.x > cx + SCREEN_W + 16 || r.bottom() < cy - 16 || r.y > cy + SCREEN_H + 40 {
                continue;
            }
            let s = match look {
                WagonLook::Cart => &gfx::SPRITE_CANYON_WAGON,
                WagonLook::Lift if self.theme == Theme::SolCity => &gfx::SPRITE_SOL_LIFT,
                WagonLook::Lift => &gfx::SPRITE_CANYON_LIFT,
                WagonLook::Bucket => &gfx::SPRITE_CANYON_BUCKET,
                WagonLook::Boat => &gfx::SPRITE_SOL_BOAT,
            };
            let index = if moving { anim(s, "roll", game.frame) } else { first_of(s, "parked") };
            at(frame, s, index, r.centre_x() - cx, r.bottom() - cy, false);
        }
    }

    /// One actor, with its feet at (x, feet) on screen.
    #[allow(clippy::too_many_arguments)]
    fn actor(&self, game: &Game, frame: &mut GraphicsFrame, slot: usize, a: &Actor, speaker: Option<Speaker>, x: i32, feet: i32) {
        let tick = game.frame;
        let sol = self.theme == Theme::SolCity;
        let walk = (a.body.x().unsigned_abs() / 4) as u32;
        let lit = a.state == state::LIT;
        match a.kind {
            ActorKind::Diamond | ActorKind::Heal | ActorKind::Emerald | ActorKind::Coin => {}
            ActorKind::Checkpoint => {
                let s = &gfx::SPRITE_BEACON;
                at(frame, s, anim(s, if lit { "lit" } else { "off" }, tick), x, feet, false);
            }
            ActorKind::Sentry | ActorKind::Blockade => {
                let s = &gfx::SPRITE_SENTRY;
                let name = match a.state {
                    _ if a.flash > 0 => "hit",
                    state::AIM if a.timer > 8 => "aim",
                    state::AIM => "charge",
                    state::RECOIL => "aim",
                    _ if a.kind == ActorKind::Blockade => "aim",
                    _ => "walk",
                };
                at(frame, s, anim(s, name, walk * 2), x, feet, a.facing < 0);
            }
            ActorKind::Crawler => at(frame, &gfx::SPRITE_CRAWLER, anim(&gfx::SPRITE_CRAWLER, "crawl", walk * 2), x, feet, a.facing > 0),
            ActorKind::Drone => at(frame, &gfx::SPRITE_DRONE, anim(&gfx::SPRITE_DRONE, "hover", tick), x, feet, a.facing > 0),
            ActorKind::Mine => at(frame, &gfx::SPRITE_MINE, anim(&gfx::SPRITE_MINE, "idle", tick), x, feet, false),
            ActorKind::Dino => {
                let s = &gfx::SPRITE_CLAY_DINO;
                let index = match a.state {
                    _ if a.flash > 0 => anim(s, "hit", 6u32.saturating_sub(a.flash as u32)),
                    state::AIM => anim(s, "roar", DINO_ROAR_FRAMES.saturating_sub(a.timer) as u32),
                    state::LUNGE => anim(s, "run", tick * 2),
                    _ => anim(s, "walk", walk * 2),
                };
                // The clay dino faces right in its sheet.
                at(frame, s, index, x, feet, a.facing < 0);
            }
            ActorKind::Crab => {
                let s = &gfx::SPRITE_CRAB_BOT;
                let index = match a.state {
                    _ if a.flash > 0 => anim(s, "hit", 6u32.saturating_sub(a.flash as u32) * 2),
                    // Claws up: the tell, held until the snap.
                    state::AIM => anim(s, "snap", 4),
                    state::LUNGE => anim(s, "snap", 8 + CRAB_SNAP_FRAMES.saturating_sub(a.timer) as u32),
                    _ if a.body.vx_fx == 0 => anim(s, "idle", tick),
                    _ => anim(s, "walk", walk * 2),
                };
                // Facing the wassie in its sheet; it snaps toward its facing side.
                at(frame, s, index, x, feet, a.facing < 0);
            }
            // Smolsnip, the Big Crab Bot's prisoner, facing out of its cell.
            ActorKind::Prisoner => at(frame, &gfx::SPRITE_SMOLSNIP, 0, x, feet, false),
            ActorKind::Cop => {
                let s = &gfx::SPRITE_BAD_COP;
                let index = match a.state {
                    _ if a.flash > 0 => anim(s, "hit", 6u32.saturating_sub(a.flash as u32) * 2),
                    // The wind-up, shield coming down, then the throw held a moment.
                    state::AIM => anim(s, "attack", (COP_TELL_FRAMES.saturating_sub(a.timer) as u32) * 25 / COP_TELL_FRAMES as u32),
                    state::RECOIL => first_of(s, "attack") + 5,
                    _ if a.body.vx_fx == 0 => anim(s, "idle", tick),
                    _ => anim(s, "walk", walk * 2),
                };
                // Its sheet faces right, shield forward.
                at(frame, s, index, x, feet, a.facing < 0);
            }
            // CL207 in the hazmat suit: the top half over the legs, facing the wassie.
            ActorKind::Mentor => {
                let s = &gfx::SPRITE_CL207;
                let (w, flip) = (s.width as i32, a.facing > 0);
                put(frame, s, 1, x - w / 2, feet - 16, flip);
                put(frame, s, 0, x - w / 2, feet - 32, flip);
            }
            ActorKind::Npc => {
                let (s, name): (&'static SpriteSheet, &str) = match speaker {
                    Some(Speaker::Cosmo) => (&gfx::SPRITE_COSMONAUT_WASSIE, "idle"),
                    // Ethereum City's folk share one sheet: each idles, and talks while
                    // their own line is up.
                    Some(who @ (Speaker::Vendor | Speaker::Doorman | Speaker::Degen | Speaker::Miner)) => {
                        let talking = game.scene == Scene::Dialog && game.talk_lines().get(game.talk_line as usize).is_some_and(|l| l.speaker == who);
                        let name = match (who, talking) {
                            (Speaker::Vendor, false) => "vendor_idle",
                            (Speaker::Vendor, true) => "vendor_talk",
                            (Speaker::Doorman, false) => "doorman_idle",
                            (Speaker::Doorman, true) => "doorman_talk",
                            (Speaker::Degen, false) => "degen_idle",
                            (Speaker::Degen, true) => "degen_talk",
                            (_, false) => "miner_idle",
                            (_, true) => "miner_talk",
                        };
                        (&gfx::SPRITE_ETH_CITIZENS, name)
                    }
                    // Satoshi Canyon's townsfolk, one sheet for all four.
                    Some(who @ (Speaker::Sheriff | Speaker::Barkeep | Speaker::Prospector | Speaker::Cowgirl)) => {
                        let talking = game.scene == Scene::Dialog && game.talk_lines().get(game.talk_line as usize).is_some_and(|l| l.speaker == who);
                        let name = match (who, talking) {
                            (Speaker::Sheriff, false) => "sheriff_idle",
                            (Speaker::Sheriff, true) => "sheriff_talk",
                            (Speaker::Barkeep, false) => "barkeep_idle",
                            (Speaker::Barkeep, true) => "barkeep_talk",
                            (Speaker::Prospector, false) => "prospector_idle",
                            (Speaker::Prospector, true) => "prospector_talk",
                            (_, false) => "cowgirl_idle",
                            (_, true) => "cowgirl_talk",
                        };
                        (&gfx::SPRITE_WESTERN_FOLK, name)
                    }
                    // Sol City's new faces share a sheet too.
                    Some(who @ (Speaker::Lifeguard | Speaker::Dj | Speaker::Surfer)) => {
                        let talking = game.scene == Scene::Dialog && game.talk_lines().get(game.talk_line as usize).is_some_and(|l| l.speaker == who);
                        let name = match (who, talking) {
                            (Speaker::Lifeguard, false) => "lifeguard_idle",
                            (Speaker::Lifeguard, true) => "lifeguard_talk",
                            (Speaker::Dj, false) => "dj_idle",
                            (Speaker::Dj, true) => "dj_talk",
                            (_, false) => "surfer_idle",
                            (_, true) => "surfer_talk",
                        };
                        (&gfx::SPRITE_SOL_NPC, name)
                    }
                    _ => (&gfx::SPRITE_ZOOKEEPER, if game.scene == Scene::Dialog { "talk" } else { "idle" }),
                };
                at(frame, s, anim(s, name, tick), x, feet, a.facing < 0);
            }
            ActorKind::Portal => {
                let s = &gfx::SPRITE_WORMHOLE_PORTAL;
                // Spinning faster once it lets the wassie in.
                let speed = if game.world.portal_open() { 2 } else { 1 };
                at(frame, s, anim(s, "spin", tick * speed), x, feet, false);
            }
            ActorKind::Terminal => {
                let s = &gfx::SPRITE_ZOO_BREAKER;
                at(frame, s, anim(s, if lit { "on" } else { "off" }, tick), x, feet, false);
            }
            // The zoo's is a great timber gate, creaking up once it is seen powered.
            ActorKind::Gate if sol && a.body.x() < HQ_FIRST_X => {
                let s = &gfx::SPRITE_SOL_ZOO_GATE;
                let index = if lit && self.gates.seen(slot) {
                    anim(s, "open", self.gates.age(slot, tick))
                } else {
                    first_of(s, "shut")
                };
                at(frame, s, index, x, feet, false);
            }
            // The Wormhole building's lift gate (Sol City) and the other levels' are steel
            // grilles with status lights; the building's creaks up once seen powered too.
            ActorKind::Gate => {
                let s = &gfx::SPRITE_POWER_GATE;
                let index = if sol && lit && self.gates.seen(slot) {
                    anim(s, "open", self.gates.age(slot, tick))
                } else if sol {
                    first_of(s, "shut")
                } else {
                    if lit { 2 } else { 0 }
                };
                at(frame, s, index, x, feet, false);
            }
            ActorKind::Block(look) => {
                let s = match look {
                    BlockLook::Sand => &gfx::SPRITE_SAND_BLOCK_SHEEN,
                    BlockLook::Crate => &gfx::SPRITE_DOCK_CRATE_SHEEN,
                    BlockLook::Soil => &gfx::SPRITE_SOIL_BLOCK_SHEEN,
                    BlockLook::Brick => &gfx::SPRITE_BRICK_BLOCK_SHEEN,
                    BlockLook::Ore => &gfx::SPRITE_ORE_BLOCK_SHEEN,
                    BlockLook::Rig => &gfx::SPRITE_GPU_RIG_SHEEN,
                    BlockLook::Plasma => &gfx::SPRITE_PLASMA_CRATE_SHEEN,
                    BlockLook::Cracked => &gfx::SPRITE_CRACKED_BLOCK_SHEEN,
                    BlockLook::Chrome => &gfx::SPRITE_CHROME_BLOCK_SHEEN,
                };
                // A band of light sweeps across it now and then, as on a loading
                // skeleton, to say it can be shot apart. Neighbours sweep at different
                // times; where it stood, so a falling block keeps its rhythm.
                let (hx, hy) = a.home;
                let phase = (tick + (hx / 16 * 29 + hy / 16 * 13).unsigned_abs()) % SHEEN_EVERY;
                let index = if phase < SHEEN_FRAMES { anim(s, "sheen", phase) } else { anim(s, "block", tick) };
                at(frame, s, index, x, feet, false);
            }
            // A stalactite hangs from the rock (its top on the actor's), shakes as it
            // cracks, then drops.
            // In Sol City, a bunch of coconuts that falls the same way.
            ActorKind::Stalactite => {
                let s = if sol { &gfx::SPRITE_SOL_COCONUT } else { &gfx::SPRITE_STALACTITE };
                let (index, shake) = match a.state {
                    state::AIM => (anim(s, "crack", tick), if (tick / 2).is_multiple_of(2) { 1 } else { -1 }),
                    state::LUNGE => (first_of(s, "crack") + 1, 0),
                    _ => (anim(s, "hang", tick), 0),
                };
                put(frame, s, index, x - 8 + shake, feet - a.body.h, false);
            }
            // A mine cart: parked, rattling (the tell), then rolling with sparks behind.
            ActorKind::Cart => {
                let s = &gfx::SPRITE_MINE_CART;
                let (index, rattle) = match a.state {
                    state::AIM => (anim(s, "parked", tick * 4), (tick / 2 % 2) as i32),
                    state::LUNGE => (anim(s, "roll", tick * 2), 0),
                    _ => (anim(s, "parked", tick), 0),
                };
                at(frame, s, index, x + rattle, feet, a.facing < 0);
            }
            // The Bitcoin Puppet: waiting in its cell, cheering once it's free.
            ActorKind::Hostage => {
                let s = &gfx::SPRITE_BTC_PUPPET;
                at(frame, s, anim(s, if lit { "cheer" } else { "idle" }, tick), x, feet, false);
            }
            // A zoo fence post: dark while the power is cut. Live, its lamps come on and
            // the lightning crackles up it, reshuffled every couple of frames like the
            // Trenches' fences.
            ActorKind::Fence => {
                let s = &gfx::SPRITE_ZOO_FENCE;
                let live = game.world.powered();
                if live {
                    let l = &gfx::SPRITE_FENCE_8X8;
                    for piece in 0..2u32 {
                        let h = (a.home.0 as u32).wrapping_mul(73_856_093) ^ piece.wrapping_mul(19_349_663) ^ (tick / 2).wrapping_mul(83_492_791);
                        let h = h ^ (h >> 13);
                        let index = first_of(l, "lightning_short") + (h % 4) as usize;
                        put(frame, l, index, x - 4, feet - 21 + 8 * piece as i32, h & 16 != 0);
                    }
                }
                at(frame, s, first_of(s, if live { "live" } else { "dead" }), x, feet, false);
            }
            // BORED KONG's laser grid: the emitter on the floor, the cap on the ceiling
            // and the curtain crackling between them, a 16 px segment at a time.
            ActorKind::Grid => {
                let s = &gfx::SPRITE_LASER_GRID;
                let top = feet - a.body.h;
                // Ends first: they sit over the curtain's ends.
                at(frame, s, anim(s, "emitter", tick), x, feet, false);
                at(frame, s, anim(s, "cap", tick), x, top + 16, false);
                // The curtain from 8 px under the cap's top down to 8 px over the floor,
                // the last segment pulled up to end there. Only the segments on screen
                // (a 20-tile grid would be 18 of them), each a step out of phase with
                // the one above so it shimmers.
                let (from, to) = (top + 8, feet - 8);
                if to - from >= 16 {
                    let first = if from < -16 { (-16 - from) / 16 } else { 0 };
                    let mut k = first;
                    loop {
                        let y = (from + 16 * k).min(to - 16);
                        if y >= SCREEN_H {
                            break;
                        }
                        put(frame, s, anim(s, "beam", tick + 3 * k as u32), x - 8, y, false);
                        if y + 16 >= to {
                            break;
                        }
                        k += 1;
                    }
                } else if to > from {
                    put(frame, s, anim(s, "beam", tick), x - 8, to - 16, false);
                }
            }
            // A gas pump: idling, then pumping plasma while it refills the shield.
            ActorKind::Pump => {
                let s = &gfx::SPRITE_GAS_PUMP;
                at(frame, s, anim(s, if a.timer > 0 { "fill" } else { "idle" }, tick), x, feet, false);
            }
            // A lever, pulled over for a moment as it flips.
            ActorKind::Lever => {
                let s = if sol { &gfx::SPRITE_SOL_LEVER } else { &gfx::SPRITE_CANYON_LEVER };
                let name = if a.timer > LEVER_COOLDOWN - 6 {
                    "flip"
                } else if lit {
                    "on"
                } else {
                    "off"
                };
                at(frame, s, anim(s, name, tick), x, feet, false);
            }
            // A signer's console, blazing for a moment after it signs.
            ActorKind::Signer => {
                let s = &gfx::SPRITE_CANYON_SIGNER;
                let index = match (lit, a.timer < 90) {
                    (false, _) => first_of(s, "off"),
                    (true, true) => anim(s, "on", tick * 3),
                    (true, false) => anim(s, "on", tick),
                };
                at(frame, s, index, x, feet, false);
            }
            // The vault door: a lamp lit for each key signed, then it swings open.
            ActorKind::Vault => {
                let s = &gfx::SPRITE_CANYON_VAULT;
                let index = if !lit {
                    first_of(s, ["lamps0", "lamps1", "lamps2"][(game.world.signed().0 as usize).min(2)])
                } else if a.timer < 60 {
                    anim(s, "opening", a.timer as u32)
                } else {
                    first_of(s, "open")
                };
                at(frame, s, index, x, feet, false);
            }
            ActorKind::IronGate => {
                let s = if sol { &gfx::SPRITE_SOL_GATE } else { &gfx::SPRITE_CANYON_GATE };
                let name = if a.timer < 8 {
                    "opening"
                } else if lit {
                    "open"
                } else {
                    "shut"
                };
                at(frame, s, anim(s, name, tick), x, feet, false);
            }
            // Drawn in front of the wassie: see `Screen::wagons`.
            ActorKind::Wagon => {}
            // Casino and Badlands things: not in a studio level.
            ActorKind::Part | ActorKind::Jetpack | ActorKind::Dealer | ActorKind::Guard => {}
            // Drawn by `Screen::actors`.
            ActorKind::Door | ActorKind::GearCannonball | ActorKind::GearBass => {}
        }
    }
}
