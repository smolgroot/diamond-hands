//! One playthrough of a level: the wassie, the villains, the shots, the boss, and how
//! they interact.

use alloc::{boxed::Box, vec, vec::Vec};

use crate::{
    FX, SCREEN_H, SCREEN_W, TILE,
    boss::{Boss, BossCtx},
    enemy::{self, Actor, ActorKind, ActorSet, Ctx, MAX_ACTORS},
    fx::{FxKind, FxPool},
    game::{Progress, keys},
    block::{BlockLook, Blocks, MAX_BLOCKS, Map},
    level::{ARENA_TILES, DoorLook, Level, Terrain, Tile},
    levels,
    physics::{Body, Rect},
    player::{
        Aim, DIAGONAL, GRAVITY_FX, HOVER_FRAMES, LAND_FRAMES, MAX_FALL_FX, MAX_HP, PLAYER_H, PLAYER_W, Player,
        PlayerState, RUN_MAX_FX, STOMP_BOUNCE_FX,
    },
    rig::{self, Rig, WagonLook, Wagons},
    rng::Rng,
    shot::{self, MAX_SHOTS, Shot, ShotKind},
};

/// Frames B must be held for the charged beam.
pub const CHARGE_FRAMES: u16 = 45;
/// Frames between blaster bolts.
pub const FIRE_COOLDOWN: u8 = 10;
pub const BEAM_COOLDOWN: u8 = 24;
/// Bolts the wassie may have in flight at once.
pub const MAX_PLAYER_SHOTS: usize = 3;
const BOLT_FX: i32 = 4 * FX;
const BEAM_FX: i32 = 6 * FX;
/// Frames the knocked-out pose shows before respawning.
pub const DEATH_FRAMES: u16 = 90;
/// Frames an ordinary shot jolts the screen for, a pixel each way.
pub const KICK_FRAMES: u8 = 4;
/// How fast a knocked-out wassie skids to a stop on the floor, per frame.
const DEAD_SKID_FX: i32 = 24;
/// Frames between falling into a pit and respawning.
pub const PIT_FRAMES: u16 = 30;
pub const SPIKE_DAMAGE: i32 = 2;
/// Electric fences run on a cycle: dead, a warning blink, then live for a few seconds.
/// Live, a fence's curtain of lightning is a wall from its emitters up to the rock
/// above: touching it shocks, and nothing gets through until it goes dead again.
const FENCE_CYCLE: u32 = 360;
const FENCE_WARN: u32 = 60;
const FENCE_LIVE: u32 = 150;

/// The fences' state at a frame: 0 dead, 1 warning blink, 2 live.
pub fn fence_state(frames: u32) -> u8 {
    let t = frames % FENCE_CYCLE;
    let dead = FENCE_CYCLE - FENCE_WARN - FENCE_LIVE;
    if t < dead {
        0
    } else if t < dead + FENCE_WARN {
        (t / 6 % 2) as u8
    } else {
        2
    }
}
/// Frames until a fence goes live again, or 0 while it is warning or live.
pub fn fence_open_for(frames: u32) -> u32 {
    let t = frames % FENCE_CYCLE;
    (FENCE_CYCLE - FENCE_WARN - FENCE_LIVE).saturating_sub(t)
}

pub const PIT_DAMAGE: i32 = 2;
pub const HEAL_AMOUNT: i32 = 2;
/// The camera keeps the wassie's centre inside this band of the screen.
const CAMERA_BAND: (i32, i32) = (96, 136);
/// And vertically, in a level taller than the screen: a little above the middle, so
/// more shows below than above when dropping down a shaft.
const CAMERA_BAND_Y: (i32, i32) = (56, 100);
/// How fast the camera pans to another storey of a level built in storeys, in pixels
/// a frame: faster than the wassie falls.
const CAMERA_PAN: i32 = 10;
/// How far the camera slides per frame, each way, from one camera zone to the next.
const ZONE_PAN: i32 = 6;
/// How far from the elevator's car its terminal may stand for the car's call button
/// to work it, in pixels. A terminal further off (a breaker somewhere else) has to be
/// switched on where it stands.
const CALL_REACH: i32 = 64;
/// The bit of the file's part mask that records the jetpack, found in a level that
/// hides it. The other bits are CL207's plasma cells.
pub const GEAR_JETPACK: u16 = 1 << 15;
/// The bit of the file's part mask that records CL207's plasma shield, handed over in
/// Ethereum City.
pub const GEAR_SHIELD: u16 = 1 << 14;
/// Hits a fully charged plasma shield soaks up. Each costs a charge; an emerald puts one
/// back. The HUD shows them two to a shield icon, so an emerald fills half an icon.
pub const SHIELD_MAX: u8 = 6;
/// Frames the wassie blinks after the shield soaks up a hit, and the bubble flashes.
pub const SHIELD_INVULN: u16 = 40;
pub const SHIELD_FLASH: u8 = 12;
/// Charges the plasma shield spends to phase through one of BORED KONG's laser grids,
/// once a crossing.
pub const GRID_COST: u8 = 2;

/// The plasma cells in a part mask, without the gear bits.
pub fn cells(parts: u16) -> u16 {
    parts & !(GEAR_JETPACK | GEAR_SHIELD)
}
/// Actors wake once this close to the screen edges.
const WAKE_MARGIN: i32 = 16;
/// Frames between jetpack exhaust puffs.
const PUFF_EVERY: u32 = 6;
/// Most shots that can strike a block in one frame.
const MAX_BLOCK_HITS: usize = 8;
/// How far beyond the stretch where actors act ([`WAKE_MARGIN`] and half a screen round
/// the view) the list of near actors reaches, in pixels; how far the camera may move
/// before it is listed again; and how many frames it may go without.
const NEAR_SLACK: i32 = 64;
const NEAR_DRIFT: i32 = 32;
const NEAR_EVERY: u8 = 32;
/// Damage a falling block does to whoever it lands on.
const CRUSH_DAMAGE: i32 = 2;
/// In a forgiving level ([`Level::rest`]): how far off screen a broken or fallen block's
/// places must both be before it goes back, in pixels, and how often (in frames) the
/// blocks are looked over for it.
pub const REGROW_MARGIN: i32 = 48;
const REGROW_EVERY: u32 = 8;
/// Frames the screen takes to fade out going into a doorway, and to fade in coming out of
/// its partner.
pub const DOOR_FADE_FRAMES: u16 = 12;
/// Frames it stays black between: the wassie is already at the other door, so the
/// renderer may swap tilesets.
pub const DOOR_HOLD_FRAMES: u16 = 12;
/// Frames a whole passage through a doorway takes.
pub const DOOR_FRAMES: u16 = 2 * DOOR_FADE_FRAMES + DOOR_HOLD_FRAMES;
/// How near across a doorway's middle the wassie's must be to step in, in pixels.
pub const DOOR_REACH: i32 = 8;
/// Damage a Cannonball slam does a boss it comes down on, and how it throws the wassie
/// back up off it, blinking this long.
pub const POUND_BOSS_DAMAGE: i32 = 3;
const POUND_BOUNCE_FX: i32 = -9 * FX / 2;
const POUND_BOUNCE_GRACE: u16 = 30;
/// The shockwave where a slam ends: its damage, and how far from the wassie's middle it
/// reaches villains on the same floor, in pixels.
pub const SHOCKWAVE_DAMAGE: i32 = 2;
pub const SHOCKWAVE_REACH: i32 = 24;
/// How far a slam that broke a block slips sideways, in pixels, to follow it down when
/// only a toe is left on what is beside it: a block's hole is barely wider than the
/// wassie.
pub const POUND_SLIP: i32 = 4;
/// Frames between dust puffs kicked up by running and braking.
const DUST_EVERY: u32 = 10;
const SKID_EVERY: u32 = 4;

/// Buttons for one frame: what is held and what went down this frame.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Input {
    pub held: u16,
    pub pressed: u16,
}

impl Input {
    /// Maps this frame's and last frame's held buttons to game input. The ROM and the
    /// emulator harness both use this, so they agree on what a frame's keys mean.
    pub fn from_keys(held: u16, previous: u16) -> Self {
        Self {
            held,
            pressed: held & !previous,
        }
    }

    /// -1, 0 or 1. Holding both directions cancels out.
    pub fn dir_x(&self) -> i32 {
        (self.held & keys::RIGHT != 0) as i32 - (self.held & keys::LEFT != 0) as i32
    }

    pub fn up(&self) -> bool {
        self.held & keys::UP != 0
    }

    pub fn down(&self) -> bool {
        self.held & keys::DOWN != 0
    }

    /// Stand still and aim with the d-pad.
    pub fn plant(&self) -> bool {
        self.held & keys::PLANT != 0
    }

    pub fn jump_pressed(&self) -> bool {
        self.pressed & keys::JUMP != 0
    }

    pub fn jump_held(&self) -> bool {
        self.held & keys::JUMP != 0
    }

    pub fn fire_pressed(&self) -> bool {
        self.pressed & keys::FIRE != 0
    }

    pub fn fire_held(&self) -> bool {
        self.held & keys::FIRE != 0
    }

    pub fn start_pressed(&self) -> bool {
        self.pressed & keys::START != 0
    }

    /// Up went down this frame: works a terminal or calls the elevator.
    pub fn up_pressed(&self) -> bool {
        self.pressed & keys::UP != 0
    }
}

/// Things that happened during a step, for sound effects and saving.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Events(pub u64);

impl Events {
    pub const JUMP: Events = Events(1 << 0);
    pub const SHOOT: Events = Events(1 << 1);
    pub const BEAM: Events = Events(1 << 2);
    /// The wassie took damage.
    pub const HIT: Events = Events(1 << 3);
    pub const DIE: Events = Events(1 << 4);
    pub const ENEMY_DOWN: Events = Events(1 << 5);
    pub const PICKUP: Events = Events(1 << 6);
    pub const CHECKPOINT: Events = Events(1 << 7);
    pub const BOSS_START: Events = Events(1 << 8);
    pub const BOSS_HIT: Events = Events(1 << 9);
    pub const BOSS_DOWN: Events = Events(1 << 10);
    pub const LEVEL_CLEAR: Events = Events(1 << 11);
    pub const RESPAWN: Events = Events(1 << 12);
    /// Progress or an option changed and should be written to SRAM.
    pub const SAVE: Events = Events(1 << 13);
    /// The boss slammed the ground.
    pub const SLAM: Events = Events(1 << 14);
    /// The wassie touched down from a real fall.
    pub const LAND: Events = Events(1 << 15);
    /// Menus: the cursor moved, something was picked, the menu backed out, or the
    /// pick isn't allowed (a locked place on the map).
    pub const MENU_MOVE: Events = Events(1 << 16);
    pub const MENU_OK: Events = Events(1 << 17);
    pub const MENU_BACK: Events = Events(1 << 18);
    pub const MENU_DENY: Events = Events(1 << 19);
    /// A gold coin, picked up or paid out as a bounty.
    pub const COIN: Events = Events(1 << 20);
    /// A plasma cell for CL207's shield.
    pub const PART: Events = Events(1 << 21);
    /// The elevator terminal powered up.
    pub const POWER: Events = Events(1 << 22);
    /// The elevator doors opened, or it set off.
    pub const LIFT: Events = Events(1 << 23);
    /// SAM swung the Cucumber Hit.
    pub const SWING: Events = Events(1 << 24);
    /// The electric fences went live with one on screen.
    pub const FENCE_ON: Events = Events(1 << 25);
    /// A live fence shocked the wassie.
    pub const SHOCK: Events = Events(1 << 26);
    /// The wassie picked up a piece of gear (the jetpack).
    pub const GEAR: Events = Events(1 << 27);
    /// The wassie stepped into the Wormhole portal.
    pub const WARP: Events = Events(1 << 28);
    /// The wassie fell in the water.
    pub const SPLASH: Events = Events(1 << 29);
    /// A block, a crate or a clod of soil was shot apart.
    pub const BREAK: Events = Events(1 << 30);
    /// The plasma shield soaked up a hit.
    pub const SHIELD: Events = Events(1 << 31);
    /// A bolt clanged off a Bad Cop's riot shield, or a hostage's cell wall.
    pub const BLOCKED: Events = Events(1 << 32);
    /// THE INSCRIBER's Laser Eyes fired.
    pub const ZAP: Events = Events(1 << 33);
    /// The plasma shield phased through a laser grid (with [`Events::SHIELD`]).
    pub const GRID: Events = Events(1 << 34);
    /// A gas pump topped the plasma shield back up.
    pub const PUMP: Events = Events(1 << 35);
    /// A shot flipped a lever.
    pub const SWITCH: Events = Events(1 << 36);
    /// A signer signed: the run is saved with it.
    pub const SIGN: Events = Events(1 << 37);
    /// Every signer has signed: the vault door opens.
    pub const VAULT: Events = Events(1 << 38);
    /// The wassie stepped into a doorway.
    pub const DOOR: Events = Events(1 << 39);
    /// A Cannonball slam began.
    pub const POUND: Events = Events(1 << 40);
    /// A slam came to rest, with its shockwave.
    pub const POUND_LAND: Events = Events(1 << 41);
    /// The Bass Cannon fired (with [`Events::BEAM`]).
    pub const BASS: Events = Events(1 << 42);
    /// The Bass Cannon's sonic boom shattered a block (or a wall of chrome).
    pub const BOOM: Events = Events(1 << 43);
    /// The Cannonball or the Bass Cannon was picked up (with [`Events::GEAR`]): the run
    /// is saved with it.
    pub const ABILITY: Events = Events(1 << 44);

    pub fn contains(self, other: Events) -> bool {
        self.0 & other.0 == other.0 && other.0 != 0
    }

    pub fn insert(&mut self, other: Events) {
        self.0 |= other.0;
    }
}

/// Picked in the options screen and saved with the best score.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[repr(u8)]
pub enum Difficulty {
    /// Half damage, slower enemy fire.
    Chill,
    #[default]
    Normal,
    /// Double damage, faster enemy fire.
    Degen,
}

impl Difficulty {
    pub const ALL: [Difficulty; 3] = [Difficulty::Chill, Difficulty::Normal, Difficulty::Degen];

    pub fn damage(self, base: i32) -> i32 {
        match self {
            Difficulty::Chill => (base + 1) / 2,
            Difficulty::Normal => base,
            Difficulty::Degen => base * 2,
        }
    }

    /// Scales a delay between enemy shots.
    pub fn fire_interval(self, base: u16) -> u16 {
        match self {
            Difficulty::Chill => base * 3 / 2,
            Difficulty::Normal => base,
            Difficulty::Degen => base * 2 / 3,
        }
    }

    pub fn from_u8(value: u8) -> Option<Difficulty> {
        Difficulty::ALL.get(value as usize).copied()
    }

    pub fn next(self) -> Difficulty {
        Difficulty::ALL[(self as usize + 1) % Difficulty::ALL.len()]
    }

    pub fn previous(self) -> Difficulty {
        Difficulty::ALL[(self as usize + Difficulty::ALL.len() - 1) % Difficulty::ALL.len()]
    }
}

/// The wassie on its way through a doorway: the world waits.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DoorPassage {
    /// The actor slots of the doorway it stepped into and of its partner.
    pub from: u8,
    pub to: u8,
    /// Frames since it stepped in, below [`DOOR_FRAMES`]. From [`DOOR_FADE_FRAMES`] on
    /// it is at the partner.
    pub timer: u16,
}

impl DoorPassage {
    /// How dark the screen is, from 0 (as drawn) to 16 (black).
    pub fn fade(&self) -> u8 {
        let t = self.timer.min(DOOR_FRAMES);
        let dark = t.min(DOOR_FRAMES - t).min(DOOR_FADE_FRAMES);
        (dark * 16 / DOOR_FADE_FRAMES) as u8
    }

    /// Whether the wassie is at the partner door already.
    pub fn arrived(&self) -> bool {
        self.timer >= DOOR_FADE_FRAMES
    }
}

/// What block `b` of `blocks`, whose actors are `actors`, is made of.
fn look_of(actors: &[Actor], blocks: &Blocks, b: usize) -> BlockLook {
    match actors[blocks.slots()[b] as usize].kind {
        ActorKind::Block(look) => look,
        _ => unreachable!("a block's actor is a block"),
    }
}

/// A blank actor table, made on the heap without passing through the stack. The table
/// is 5 KB, and on the GBA the stack shares 32 KB of IWRAM with the sound mixer:
/// building worlds with it inline overflowed there.
fn new_actors() -> Box<[Actor; MAX_ACTORS]> {
    let table: Box<[Actor]> = vec![Actor::EMPTY; MAX_ACTORS].into_boxed_slice();
    match table.try_into() {
        Ok(table) => table,
        Err(_) => unreachable!("the vec has MAX_ACTORS entries"),
    }
}

/// The tile a beacon whose flag is at `flag` stands in: where a respawn puts the wassie.
fn beacon_tile(flag: &Rect) -> (i32, i32) {
    (flag.centre_x().div_euclid(TILE), (flag.bottom() - 1).div_euclid(TILE))
}

/// Whether the wassie, with hitbox `r`, can work the terminal at `t`: standing at it,
/// within a few pixels either side, rather than having to overlap its narrow kiosk.
fn reaches_terminal(r: &crate::physics::Rect, t: &crate::physics::Rect) -> bool {
    (r.centre_x() - t.centre_x()).abs() <= t.w / 2 + 10 && r.bottom() > t.y && r.y < t.bottom()
}

/// Coins SAM's stash spills when he goes down.
pub const BOSS_STASH: u32 = 10;
/// The elevator car: 3 tiles wide and 4 tall.
pub const LIFT_W: i32 = 24;
pub const LIFT_H: i32 = 32;
/// Frames the terminal takes to bring the power up, the doors to slide, and the ride.
pub const LIFT_POWER_FRAMES: u16 = 90;
pub const LIFT_DOOR_FRAMES: u16 = 16;
pub const LIFT_RIDE_FRAMES: u16 = 72;
/// Sealed walls the camera can be held between.
const MAX_SEALS: usize = 4;
/// How near someone the wassie must come for them to speak up, in pixels across.
const TALK_REACH: i32 = 28;
/// Someone standing this near a portal sends the wassie in once they've had their say.
const PORTAL_KEEPER_REACH: i32 = 96;
/// Frames the portal takes to swallow the wassie before the level is clear.
pub const WARP_FRAMES: u16 = 80;
/// People a level may have, for the bits of [`World::heard`].
const MAX_NPCS: usize = 16;
/// Zoo fences a level may have.
pub const MAX_FENCES: usize = 16;
/// Diamonds a prisoner hands over once freed and heard out.
pub const PRISONER_REWARD: u32 = 50;
/// Gold coins a hostage tips the wassie once its guards are beaten.
pub const HOSTAGE_TIP: u32 = 10;
/// Bad Cops guard a hostage when they start out this near it, across and up or down.
pub const GUARD_REACH: (i32, i32) = (20 * TILE, 8 * TILE);
/// Blocks this near a guarded hostage, across and up or down, hold: its cell stays shut.
const CELL_REACH: (i32, i32) = (6 * TILE, 4 * TILE);
/// Whether a block at `block` is part of the cell of a hostage at `hostage`.
fn in_cell(block: &Rect, hostage: &Rect) -> bool {
    (block.centre_x() - hostage.centre_x()).abs() <= CELL_REACH.0 && (block.bottom() - hostage.bottom()).abs() <= CELL_REACH.1
}
/// What THE INSCRIBER's hoard spills when it goes down: diamonds and gold coins.
pub const HOARD_DIAMONDS: u32 = 21;
pub const HOARD_COINS: u32 = 21;
/// The bit of [`World::taken`] that says the boss is beaten, in a level it doesn't end:
/// the last one, past every actor slot.
const BOSS_BEATEN: usize = crate::enemy::ActorSet::CAPACITY - 1;
const _: () = assert!(BOSS_BEATEN >= MAX_ACTORS);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum LiftState {
    /// No power: the terminal is off.
    Dark,
    /// The terminal is on and the lights come up floor by floor.
    Powering,
    Opening,
    /// Waiting with its doors open for the wassie to step in and press Up.
    Open,
    /// The wassie is in; the doors shut.
    Closing,
    /// Going up. Halfway, the car arrives at the top.
    Riding,
    /// The doors open on the upper floor.
    Arriving,
    /// Done: the wassie has stepped out upstairs.
    Done,
}

/// The elevator between the casino floor and the floors above.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Lift {
    /// Left edge and floor of the car downstairs, and of the one it arrives at.
    pub car: (i32, i32),
    pub dest: (i32, i32),
    pub state: LiftState,
    /// Frames into the state.
    pub timer: u16,
}

impl Lift {
    /// Whether the wassie is inside, out of sight and out of control.
    pub fn riding(&self) -> bool {
        matches!(self.state, LiftState::Closing | LiftState::Riding | LiftState::Arriving)
    }

    /// How far the doors of the car at `dest` (or downstairs) are open, 0 shut to 16.
    pub fn doors(&self, upstairs: bool) -> u16 {
        let t = self.timer.min(LIFT_DOOR_FRAMES);
        match (self.state, upstairs) {
            (LiftState::Opening, false) => t,
            (LiftState::Open, false) => LIFT_DOOR_FRAMES,
            (LiftState::Closing, false) => LIFT_DOOR_FRAMES - t,
            (LiftState::Arriving, true) => t,
            (LiftState::Done, true) => LIFT_DOOR_FRAMES,
            _ => 0,
        }
    }

    /// Whether the wassie stands in the doorway of the car downstairs.
    fn at_door(&self, r: &crate::physics::Rect) -> bool {
        let (x, feet) = self.car;
        (x + 4..x + LIFT_W - 4).contains(&r.centre_x()) && (feet - 4..=feet).contains(&r.bottom())
    }

    /// Whether a terminal at `t` stands by the car downstairs, where the car's call
    /// button can work it.
    fn beside(&self, t: &crate::physics::Rect) -> bool {
        let (x, feet) = self.car;
        (t.centre_x() - (x + LIFT_W / 2)).abs() <= CALL_REACH && (t.bottom() - feet).abs() <= TILE
    }
}

#[derive(Clone, Debug)]
pub struct World {
    pub level: &'static Level,
    pub level_index: u8,
    pub difficulty: Difficulty,
    pub player: Player,
    /// On the heap, filled there: see `new_actors`.
    pub actors: Box<[Actor; MAX_ACTORS]>,
    /// The breakable blocks among the actors, and which are broken.
    pub blocks: Blocks,
    /// The rideable wagons among the actors, and where each is on its line.
    pub wagons: Wagons,
    /// The actor slots of the levers, signers and doors, run every frame ([`rig`]).
    rigged: Vec<u8>,
    /// The slots of the actors near enough to the screen to move, be touched or shot, or
    /// be drawn, in slot order: all a frame's loops walk, since a level holds far more
    /// actors than are about, in slow memory. Listed by [`World::refresh_near`].
    near: Vec<u8>,
    /// Where the camera and the wassie were when `near` was listed, and frames since.
    near_at: (i32, i32),
    near_wassie: (i32, i32),
    near_age: u8,
    /// The slots of the kinds a frame asks after wherever they are, in slot order:
    /// people, Bad Cops, terminals, hostages, and the portal.
    folk: Vec<u8>,
    cops: Vec<u8>,
    terminals: Vec<u8>,
    hostages: Vec<u8>,
    portal_slot: Option<u8>,
    /// The slots of the doorways, and of the gear lying in wait.
    doorways: Vec<u8>,
    gear: Vec<u8>,
    /// Going through a doorway.
    passage: Option<DoorPassage>,
    /// A lasting block broke in a forgiving level, and the homes of those that rested on
    /// it have yet to move down ([`Blocks::rehome`]).
    homes_stale: bool,
    /// Slots of `actors` the map filled, from the first; those after stay empty. The
    /// per-frame loops stop there instead of walking all of them in slow EWRAM.
    used: usize,
    pub shots: [Shot; MAX_SHOTS],
    pub boss: Boss,
    pub fx: FxPool,
    /// Frames of screen shake left: kept for big hits, not every shot.
    pub shake: u8,
    /// Frames of the light jolt each ordinary shot gives the screen.
    pub kick: u8,
    /// Left edge of the screen in level pixels.
    pub camera_x: i32,
    /// Top edge of the screen in level pixels: 0 in a level one screen tall.
    pub camera_y: i32,
    /// The camera zone ([`Level::zones`]) the camera is kept in; `None` in a level without zones.
    pub zone: Option<usize>,
    /// The camera is still sliding into [`World::zone`] after a doorway.
    pub zone_pan: bool,
    /// Where the camera's top settles in the boss arena.
    pub arena_y: i32,
    /// The level hides the jetpack: the wassie starts without it.
    pub jetpack_here: bool,
    /// Tile the wassie respawns on, and how many checkpoints have been lit.
    pub checkpoint: (i32, i32),
    pub checkpoints_lit: u8,
    /// The boss arena has closed behind the wassie.
    pub arena: bool,
    /// The boss has words for the wassie once the camera settles on the arena.
    pub talk_due: bool,
    /// The boss has had its say this visit, so a retry goes straight to the fight.
    pub talked: bool,
    pub diamonds: u32,
    /// Gold coins picked up and paid out in this level.
    pub coins: u32,
    /// Shield parts this file owns, one bit each, including any picked up here.
    pub parts: u16,
    /// Charges left in the plasma shield, 0 to [`SHIELD_MAX`]; 0 without it.
    pub shield: u8,
    /// Frames left of the bubble's flash after it soaked up a hit.
    pub shield_flash: u8,
    /// The actor slot of the laser grid the shield has paid to cross: the wassie passes
    /// freely until it is out of that curtain.
    pub grid_pass: Option<u8>,
    pub kills: u32,
    pub lift: Option<Lift>,
    /// Someone has words for the wassie: their number among the level's people.
    pub npc_due: Option<u8>,
    /// The people who've had their say this visit, one bit each.
    pub heard: u16,
    /// Walking itself into the portal, after its keeper's send-off.
    pub walk_in: bool,
    /// Frames since the portal took the wassie, or 0.
    pub warp: u16,
    /// Sealed walls, as (first column, column after), left to right.
    seals: [(i32, i32); MAX_SEALS],
    /// Frames played, for the clear time.
    pub frames: u32,
    pub cleared: bool,
    /// Test helper: the wassie takes no damage.
    pub god: bool,
    rng: Rng,
}

impl World {
    pub fn new(level_index: u8, difficulty: Difficulty) -> Self {
        Self::with_level(levels::get(level_index), level_index, difficulty)
    }

    pub fn with_level(level: &'static Level, level_index: u8, difficulty: Difficulty) -> Self {
        // One pass over the map's markers for its actors and the places that matter.
        let mut actors = new_actors();
        let mut count = 0;
        let mut blocks = Blocks::EMPTY;
        let mut wagons = Wagons::EMPTY;
        let mut rigged = Vec::new();
        let (mut start, mut car, mut dest, mut jetpack, mut boss_row) = (None, None, None, false, None);
        for (c, tx, ty) in level.markers() {
            match c {
                b'P' if start.is_none() => start = Some((tx, ty)),
                b'L' if car.is_none() => car = Some((tx, ty)),
                b'l' if dest.is_none() => dest = Some((tx, ty)),
                b'J' => jetpack = true,
                b'B' if boss_row.is_none() => boss_row = Some(ty),
                _ => {}
            }
            if let Some(kind) = ActorKind::from_marker(c)
                && count < MAX_ACTORS
            {
                if let ActorKind::Block(_) = kind
                    && !blocks.add(tx, ty, count)
                {
                    // More than the list holds: leave it as rock rather than a block
                    // that never breaks.
                    continue;
                }
                let mut actor = Actor::spawn_in(level, kind, tx, ty);
                if matches!(kind, ActorKind::Lever | ActorKind::Wagon | ActorKind::IronGate) {
                    // Unwired (on a test map), a lever or gate is on channel 1 and a
                    // wagon goes nowhere.
                    let unwired = Rig { col: tx, row: ty, channel: 1, dx: 0, dy: 0, look: WagonLook::Cart };
                    let wired = level.rig_at(tx, ty).copied().unwrap_or(unwired);
                    actor.channel = wired.channel;
                    if kind == ActorKind::Wagon && !wagons.add(&wired, count) {
                        // More than a level may have: left out.
                        continue;
                    }
                }
                if kind.is_rigged() && kind != ActorKind::Wagon {
                    rigged.push(count as u8);
                }
                actors[count] = actor;
                count += 1;
            }
        }
        if level.rest {
            blocks.record_homes(level);
        }
        let start = start.unwrap_or((2, level.height() - 2));
        let lift = car.map(|(tx, ty)| {
            let dest = dest.unwrap_or((tx, ty));
            Lift {
                car: (tx * TILE, (ty + 1) * TILE),
                dest: (dest.0 * TILE, (dest.1 + 1) * TILE),
                state: LiftState::Dark,
                timer: 0,
            }
        });
        let mut seals = [(i32::MAX, i32::MAX); MAX_SEALS];
        let mut sealed = 0;
        let mut tx = 0;
        while tx < level.width() && sealed < MAX_SEALS {
            if level.sealed(tx) {
                let start = tx;
                while tx < level.width() && level.sealed(tx) {
                    tx += 1;
                }
                seals[sealed] = (start, tx);
                sealed += 1;
            }
            tx += 1;
        }
        let slots = |wanted: fn(ActorKind) -> bool| (0..count).filter(|&i| wanted(actors[i].kind)).map(|i| i as u8).collect::<Vec<u8>>();
        let folk = slots(ActorKind::is_person);
        let cops = slots(|k| k == ActorKind::Cop);
        let terminals = slots(|k| k == ActorKind::Terminal);
        let hostages = slots(|k| k == ActorKind::Hostage);
        let portal_slot = slots(|k| k == ActorKind::Portal).first().copied();
        let doorways = slots(|k| k == ActorKind::Door);
        let gear = slots(|k| matches!(k, ActorKind::GearCannonball | ActorKind::GearBass));
        let mut world = Self {
            near: Vec::with_capacity(count),
            near_at: (0, 0),
            near_wassie: (0, 0),
            near_age: 0,
            folk,
            cops,
            terminals,
            hostages,
            portal_slot,
            doorways,
            gear,
            passage: None,
            homes_stale: false,
            level,
            level_index,
            difficulty,
            player: Player::new(Body::standing_on_tile(start.0, start.1, PLAYER_W, PLAYER_H)),
            actors,
            blocks,
            wagons,
            rigged,
            used: count,
            shots: [Shot::EMPTY; MAX_SHOTS],
            boss: Boss::new(level),
            fx: FxPool::new(),
            shake: 0,
            kick: 0,
            camera_x: 0,
            camera_y: 0,
            zone: None,
            zone_pan: false,
            arena_y: 0,
            jetpack_here: jetpack,
            checkpoint: start,
            checkpoints_lit: 0,
            arena: false,
            talk_due: false,
            talked: false,
            diamonds: 0,
            coins: 0,
            parts: 0,
            shield: 0,
            shield_flash: 0,
            grid_pass: None,
            kills: 0,
            lift,
            npc_due: None,
            heard: 0,
            walk_in: false,
            warp: 0,
            seals,
            frames: 0,
            cleared: false,
            god: false,
            rng: Rng::new(0x5EED ^ level_index as u32),
        };
        world.player.jetpack = !world.jetpack_here;
        if let Some(ty) = boss_row {
            // The arena's floor sits four rows above the bottom of the screen, as in a
            // level one screen tall.
            world.arena_y = ((ty + 5) * TILE - SCREEN_H).clamp(0, world.max_camera_y());
        }
        world.settle_rig();
        world.snap_camera();
        world
    }

    /// Marks the blocks whose actors are broken, so they are air to everything that
    /// moves.
    fn sync_blocks(&mut self) {
        for i in 0..self.blocks.len() {
            let slot = self.blocks.slots()[i] as usize;
            self.blocks.set_broken(i, self.actors[slot].killed);
        }
    }

    /// Puts each block's actor where its block is now.
    fn place_blocks(&mut self) {
        for i in 0..self.blocks.len() {
            let slot = self.blocks.slots()[i] as usize;
            self.actors[slot].body.y_fx = self.blocks.rect(i).y * FX;
        }
    }

    /// The level as it stands now, with the blocks the wassie has broken gone and the
    /// wagons where they are.
    pub fn map(&self) -> Map<'_> {
        Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons }
    }

    /// Whether channel `ch` is on: some lever of it is lit. Channel 0 (a shuttle's) and
    /// numbers past 15 never are.
    pub fn channel_on(&self, ch: u8) -> bool {
        ch < 16 && rig::channels(&self.actors[..], &self.rigged) & (1 << ch) != 0
    }

    /// The wagon whose actor is in `slot`: what to draw it as, and whether it is under
    /// way. Where it is, is its actor's body: its deck.
    pub fn wagon(&self, slot: usize) -> Option<(WagonLook, bool)> {
        self.wagons.in_slot(slot).map(|w| (w.look, w.moving()))
    }

    /// The signers: how many have signed, and how many the level has.
    pub fn signed(&self) -> (u32, u32) {
        rig::signed(&self.actors[..], &self.rigged)
    }

    /// The lever or signer whose marker is at tile `(col, row)`.
    pub fn switch_at(&self, col: i32, row: i32) -> Option<&Actor> {
        self.rigged.iter().map(|&slot| &self.actors[slot as usize]).find(|a| {
            let (w, h) = a.kind.size();
            let stood = Body::standing_on_tile(col, row, w, h);
            matches!(a.kind, ActorKind::Lever | ActorKind::Signer) && a.home == (stood.x(), stood.y())
        })
    }

    /// The wagon (its index in [`World::wagons`]) the wassie stands on and would be
    /// carried by: the one under its middle, or one under a foot with nothing else
    /// holding it up.
    pub fn riding(&self) -> Option<usize> {
        let p = &self.player;
        if p.is_dead() || !p.grounded || self.wagons.is_empty() {
            return None;
        }
        let r = p.body.rect();
        let on = |w: &rig::Wagon| {
            let d = w.deck();
            d.y == r.bottom() && d.x < r.right() && r.x < d.right()
        };
        let middle = |w: &rig::Wagon| on(w) && (w.deck().x..w.deck().right()).contains(&r.centre_x());
        self.wagons.iter().position(middle).or_else(|| {
            let fixed = Map { level: self.level, blocks: &self.blocks, wagons: &Wagons::EMPTY };
            if p.body.standing(&fixed) { None } else { self.wagons.iter().position(on) }
        })
    }

    /// Whether wagon `i` has stopped where its channel wants it.
    pub fn wagon_settled(&self, i: usize) -> bool {
        self.wagons.get(i).is_some_and(|w| w.settled(self.channel_on(w.channel)))
    }

    /// Puts each wagon's actor where its deck is now.
    fn place_wagons(&mut self) {
        for w in self.wagons.iter() {
            let deck = w.deck();
            let body = &mut self.actors[w.slot as usize].body;
            body.x_fx = deck.x * FX;
            body.y_fx = deck.y * FX;
        }
    }

    /// Settles the machinery as the levers and signers have it, with nothing in motion:
    /// as a level starts, and after a respawn or a resumed run.
    fn settle_rig(&mut self) {
        rig::settle(&mut self.actors[..], &self.rigged);
        self.wagons.snap(rig::channels(&self.actors[..], &self.rigged));
        self.place_wagons();
    }

    /// One frame for the wagons, wherever the camera is, taking along the wassie that
    /// stands on one.
    fn step_wagons(&mut self) {
        if self.wagons.is_empty() {
            return;
        }
        // Found before they move.
        let rider = self.riding();
        self.wagons.step(rig::channels(&self.actors[..], &self.rigged));
        self.place_wagons();
        if let Some(i) = rider {
            self.carry(i);
        }
    }

    /// Moves a wassie standing on wagon `i` with it: across, as far as rock lets it, and
    /// up or down so its feet stay on the deck. Rock overhead, or a floor in the way
    /// down, holds it back, and the wagon goes on without it.
    fn carry(&mut self, i: usize) {
        let Some(&wagon) = self.wagons.get(i) else {
            return;
        };
        let (dx, dy) = wagon.moved();
        if (dx, dy) == (0, 0) {
            return;
        }
        let map = Map { level: self.level, blocks: &self.blocks, wagons: &Wagons::EMPTY };
        let r = self.player.body.rect();
        let deck = wagon.deck().y;
        let columns = r.x.div_euclid(TILE)..=(r.right() - 1).div_euclid(TILE);
        let mut feet = deck;
        if deck < r.bottom() {
            let mut rows = (deck - r.h).div_euclid(TILE)..r.y.div_euclid(TILE);
            if let Some(ty) = rows.rfind(|&ty| columns.clone().any(|tx| map.tile(tx, ty) == Tile::Solid)) {
                feet = ((ty + 1) * TILE + r.h).min(r.bottom());
            }
        } else if deck > r.bottom() {
            let mut rows = (r.bottom() + TILE - 1).div_euclid(TILE)..=(deck - 1).div_euclid(TILE);
            let floor = |ty: i32| columns.clone().any(|tx| matches!(map.tile(tx, ty), Tile::Solid | Tile::OneWay));
            if let Some(ty) = rows.find(|&ty| floor(ty)) {
                feet = ty * TILE;
            }
        }
        let mut x = r.x + dx;
        if dx != 0 {
            let lead = (if dx > 0 { x + r.w - 1 } else { x }).div_euclid(TILE);
            let mut rows = (feet - r.h).div_euclid(TILE)..=(feet - 1).div_euclid(TILE);
            if rows.any(|ty| map.tile(lead, ty) == Tile::Solid) {
                x = if dx > 0 { (lead * TILE - r.w).max(r.x) } else { ((lead + 1) * TILE).min(r.x) };
            }
        }
        let body = &mut self.player.body;
        // Whole pixels across, keeping the fraction the wassie's own walk left.
        body.x_fx += (x - r.x) * FX;
        body.y_fx = (feet - r.h) * FX;
        body.vy_fx = 0;
    }

    /// Whether block `b` was broken out of the cell of a hostage since freed: the way
    /// stays open.
    fn cell_opened(&self, b: usize) -> bool {
        self.blocks.is_broken(b) && self.freed_cell(b)
    }

    /// Whether block `b`'s home is in the cell of a hostage that is free.
    fn freed_cell(&self, b: usize) -> bool {
        let home = self.blocks.home(b);
        self.actors[..self.used]
            .iter()
            .any(|a| a.kind == ActorKind::Hostage && a.state == enemy::state::LIT && in_cell(&home, &a.rect()))
    }

    /// Whether block `b` is a lasting one that is broken: it stays that way.
    fn lasting_broken(&self, b: usize) -> bool {
        self.blocks.is_broken(b) && look_of(&self.actors[..], &self.blocks, b).lasting()
    }

    /// Moves homes down past the lasting blocks broken since they were last worked out.
    fn flush_homes(&mut self) {
        if !core::mem::take(&mut self.homes_stale) {
            return;
        }
        let gone = (0..self.blocks.len()).filter(|&b| self.lasting_broken(b)).fold(0u64, |gone, b| gone | 1 << b);
        self.blocks.rehome(self.level, gone);
    }

    /// Block `b` back at home, whole, with its actor to match.
    fn revive_block(&mut self, b: usize) {
        let a = &mut self.actors[self.blocks.slots()[b] as usize];
        a.killed = false;
        a.reset();
        self.blocks.go_home(b);
    }

    /// In a forgiving level, puts broken and fallen blocks back at home once both that
    /// and where they are now are well off screen. A stack goes back together: each
    /// block only with a floor or a block under it at home, and clear of the wassie and
    /// of whatever stays where it is.
    fn regrow(&mut self) {
        if !self.level.rest || self.frames % REGROW_EVERY != 0 {
            return;
        }
        self.flush_homes();
        // The screen, and all within the margin of it.
        let near = REGROW_MARGIN + 1;
        let view = Rect::new(self.camera_x - near, self.camera_y - near, SCREEN_W + 2 * near, SCREEN_H + 2 * near);
        let wassie = self.player.body.rect();
        let count = self.blocks.len();
        // Those that might go back, one bit each; then, until it holds, drop those that
        // can't while the others stay where they are.
        let mut going = 0u64;
        for b in 0..count {
            if !self.blocks.displaced(b) || self.lasting_broken(b) {
                continue;
            }
            let (home, now) = (self.blocks.home(b), self.blocks.rect(b));
            if !view.overlaps(&home) && !view.overlaps(&now) && !home.overlaps(&wassie) && !self.cell_opened(b) {
                going |= 1 << b;
            }
        }
        while going != 0 {
            let before = going;
            for b in 0..count {
                if going & (1 << b) == 0 {
                    continue;
                }
                let home = self.blocks.home(b);
                let across = |r: &Rect| r.x < home.right() && home.x < r.right();
                let mut held = home.bottom() % TILE == 0
                    && (home.x / TILE..home.right() / TILE).any(|tx| self.level.is_floor(tx, home.bottom() / TILE));
                let mut clash = false;
                for other in (0..count).filter(|&o| o != b) {
                    if going & (1 << other) != 0 {
                        let there = self.blocks.home(other);
                        held |= there.y == home.bottom() && across(&there);
                    } else if !self.blocks.is_broken(other) {
                        let there = self.blocks.rect(other);
                        held |= there.y == home.bottom() && across(&there);
                        // In the way, or resting on this one where it is now.
                        let now = self.blocks.rect(b);
                        let leaning = !self.blocks.is_broken(b)
                            && there.bottom() == now.y
                            && there.x < now.right()
                            && now.x < there.right();
                        clash |= there.overlaps(&home) || leaning;
                    }
                }
                if clash || !held {
                    going &= !(1 << b);
                }
            }
            if going == before {
                break;
            }
        }
        if going == 0 {
            return;
        }
        for b in 0..count {
            if going & (1 << b) != 0 {
                self.revive_block(b);
            }
        }
        self.place_blocks();
        // A block moved back may be near now.
        self.refresh_near();
    }

    /// The actors the map placed: every slot that can hold one.
    pub fn placed_actors(&self) -> &[Actor] {
        &self.actors[..self.used]
    }

    fn max_camera_y(&self) -> i32 {
        (self.level.px_height() - SCREEN_H).max(0)
    }

    /// Whether the wassie owns the jetpack in this level.
    pub fn has_jetpack(&self) -> bool {
        !self.jetpack_here || self.parts & GEAR_JETPACK != 0
    }

    /// The actors taken so far, one bit per actor slot: pickups collected (gear too),
    /// villains beaten for good, beacons lit, terminals on, levers thrown and signers
    /// signed. Saved with the run so an explorable level comes back exactly as it was
    /// left. A forgiving level's broken blocks aren't, since they come back, except the
    /// lasting ones.
    pub fn taken(&self) -> ActorSet {
        let mut taken = ActorSet::EMPTY;
        for (i, a) in self.actors[..self.used].iter().enumerate() {
            let regrows = self.level.rest && matches!(a.kind, ActorKind::Block(look) if !look.lasting());
            if (a.killed && !regrows) || (a.kind.keeps_state() && a.state == enemy::state::LIT) {
                taken.insert(i);
            }
        }
        if self.boss.present && self.boss.state == crate::boss::BossState::Defeated {
            taken.insert(BOSS_BEATEN);
        }
        taken
    }

    pub fn score(&self) -> u32 {
        Self::score_for(self.diamonds, self.coins, self.kills, self.boss.is_beaten())
    }

    pub fn score_for(diamonds: u32, coins: u32, kills: u32, boss_beaten: bool) -> u32 {
        let boss = if boss_beaten { 1000 } else { 0 };
        (diamonds + coins) * 10 + kills * 50 + boss
    }

    /// Whether a gear pickup of `kind` has been taken: the wassie owns it for the rest
    /// of this run of the level. Saved with what was taken, and found afresh on a
    /// replay.
    fn has_gear(&self, kind: ActorKind) -> bool {
        self.gear.iter().any(|&i| {
            let a = &self.actors[i as usize];
            a.kind == kind && a.killed
        })
    }

    /// Whether the wassie has the Cannonball: Down and A in the air slams.
    pub fn has_pound(&self) -> bool {
        self.has_gear(ActorKind::GearCannonball)
    }

    /// Whether the wassie has the Bass Cannon: its charged beam shatters chrome.
    pub fn has_bass(&self) -> bool {
        self.has_gear(ActorKind::GearBass)
    }

    /// Whether the wassie has CL207's plasma shield.
    pub fn has_shield(&self) -> bool {
        self.parts & GEAR_SHIELD != 0
    }

    /// The file already owns the parts in `mask`: those here are gone from the map. A
    /// file with the plasma shield starts the level with it fully charged, and CL207
    /// has nothing more to hand over.
    pub fn own_parts(&mut self, mask: u16) {
        self.parts |= mask;
        if mask & GEAR_SHIELD != 0 {
            self.shield = SHIELD_MAX;
            for a in self.actors[..self.used].iter_mut().filter(|a| a.kind == ActorKind::Mentor) {
                a.state = enemy::state::LIT;
            }
        }
        if mask & GEAR_JETPACK != 0 {
            for a in self.actors[..self.used].iter_mut().filter(|a| a.kind == ActorKind::Jetpack) {
                a.alive = false;
                a.killed = true;
            }
        }
        self.player.jetpack = self.has_jetpack();
        let base = self.level.parts_base;
        for (n, a) in self.actors[..self.used].iter_mut().filter(|a| a.kind == ActorKind::Part).enumerate() {
            if mask & (1 << (base as usize + n)) != 0 {
                a.alive = false;
                a.killed = true;
            }
        }
    }

    /// Shield parts this level holds, and how many of them the file owns.
    pub fn parts_here(&self) -> (u32, u32) {
        let total = self.actors[..self.used].iter().filter(|a| a.kind == ActorKind::Part).count() as u32;
        let base = self.level.parts_base as u32;
        let mask = ((1u32 << total) - 1) << base;
        (total, (self.parts as u32 & mask).count_ones())
    }

    /// The level of a saved run, picked up at its last beacon. Everything that started
    /// behind the beacon was dealt with on the way: pickups and villains there are gone,
    /// and the beacons there are lit.
    pub fn resume(progress: &Progress, difficulty: Difficulty) -> Self {
        let mut world = Self::new(progress.level, difficulty);
        world.restore(progress);
        world
    }

    /// Takes a freshly made world to where `progress` left it.
    fn restore(&mut self, progress: &Progress) {
        self.pick_up(progress);
        if self.level.rest {
            // Broken blocks aren't saved, but a freed hostage's cell stays open.
            for b in 0..self.blocks.len() {
                if self.freed_cell(b) {
                    let a = &mut self.actors[self.blocks.slots()[b] as usize];
                    a.alive = false;
                    a.killed = true;
                }
            }
        }
        self.sync_blocks();
        // Lasting blocks broken last time stay out of the way: homes move down past them.
        if self.level.rest {
            self.homes_stale = true;
            self.flush_homes();
        }
        // Blocks broken under others: those come down before the level shows.
        self.blocks.settle(self.level);
        self.place_blocks();
        self.settle_rig();
        self.refresh_near();
    }

    fn pick_up(&mut self, progress: &Progress) {
        let Some((tx, ty)) = progress.checkpoint else {
            return;
        };
        let edge = if self.level.explore {
            // No left-to-right order to go by: put back exactly what was taken.
            for (i, a) in self.actors[..self.used].iter_mut().enumerate() {
                if !progress.taken.contains(i) {
                    continue;
                }
                if a.kind.keeps_state() {
                    a.state = enemy::state::LIT;
                } else {
                    a.alive = false;
                    a.killed = true;
                }
            }
            if progress.taken.contains(BOSS_BEATEN) && self.boss.present {
                self.boss.state = crate::boss::BossState::Defeated;
            }
            i32::MIN
        } else {
            (tx + 1) * TILE
        };
        let rest = self.level.rest;
        if rest && !self.level.explore {
            // Broken for good, wherever the beacon is.
            for (i, a) in self.actors[..self.used].iter_mut().enumerate() {
                if matches!(a.kind, ActorKind::Block(look) if look.lasting()) && progress.taken.contains(i) {
                    a.alive = false;
                    a.killed = true;
                }
            }
        }
        for a in self.actors[..self.used].iter_mut().filter(|a| a.alive) {
            let stays = a.kind == ActorKind::Door || (rest && matches!(a.kind, ActorKind::Block(_)));
            if a.home.0 + a.kind.size().0 / 2 >= edge || stays {
                continue;
            }
            if a.kind.keeps_state() {
                a.state = enemy::state::LIT;
            } else {
                a.alive = false;
                a.killed = true;
            }
        }
        self.checkpoint = (tx, ty);
        self.checkpoints_lit = progress.beacons;
        self.diamonds = progress.diamonds;
        self.coins = progress.coins;
        self.kills = progress.kills;
        self.frames = progress.frames;
        if let Some(mut lift) = self.lift {
            let powered = self.actors[..self.used].iter().any(|a| a.kind == ActorKind::Terminal && a.state == enemy::state::LIT);
            if self.level.explore {
                // Upstairs, it was ridden; downstairs with its power on, it waits open.
                if self.upstairs(&lift, tx * TILE + TILE / 2, (ty + 1) * TILE) {
                    lift.state = LiftState::Done;
                } else if powered {
                    lift.state = LiftState::Open;
                    lift.timer = LIFT_DOOR_FRAMES;
                }
            } else if edge > lift.car.0 {
                // A beacon past the elevator: it was ridden on the way.
                lift.state = if edge > lift.dest.0 { LiftState::Done } else { LiftState::Open };
            }
            self.lift = Some(lift);
        }
        self.place_player(MAX_HP);
        self.snap_camera();
    }

    pub fn player_shots(&self) -> usize {
        self.shots
            .iter()
            .filter(|s| s.active && s.kind.from_player())
            .count()
    }

    pub fn step(&mut self, input: &Input) -> Events {
        let mut events = Events::default();
        if self.cleared {
            return events;
        }
        self.frames += 1;
        self.fx.update();
        self.shield_flash = self.shield_flash.saturating_sub(1);
        self.shake = self.shake.saturating_sub(1);
        self.kick = self.kick.saturating_sub(1);

        if self.player.is_dead() {
            // The count only starts once the body has come down: a wassie knocked out
            // in the air drops to the ground first, and only then lies still.
            if self.fall_out(&mut events) {
                self.player.dead_timer = self.player.dead_timer.saturating_sub(1);
            }
            if self.player.dead_timer == 0 {
                self.respawn(&mut events);
            }
            return events;
        }
        // Going through a doorway comes first: Up held on the way must not work what it
        // comes out beside.
        if self.step_door(input, &mut events) {
            return events;
        }
        if self.step_lift(input, &mut events) {
            return events;
        }
        if self.warp > 0 {
            // The portal has the wassie: the world waits while it is drawn in.
            self.warp += 1;
            if self.warp >= WARP_FRAMES {
                self.cleared = true;
                events.insert(Events::LEVEL_CLEAR);
            }
            return events;
        }
        let walk;
        let input = if self.walk_in { walk = self.walk_in_keys(); &walk } else { input };

        rig::tick(&mut self.actors[..], &self.rigged);
        // Before the wassie moves, so it moves from where its ride has taken it.
        self.step_wagons();
        let ride = self.riding();
        self.player.cannonball = self.has_pound();
        let contacts =
            self.player.update(input, &Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons }, &mut events);
        if let Some(w) = ride.and_then(|i| self.wagons.get(i))
            && events.contains(Events::JUMP)
        {
            // Jumping off a moving wagon keeps its way, so a hop on it comes down on it.
            let vx = &mut self.player.body.vx_fx;
            *vx = (*vx + w.velocity_x()).clamp(-RUN_MAX_FX, RUN_MAX_FX);
        }
        self.hold_gates();
        self.cross_grids(&mut events);
        self.bubble_crates(input, &contacts, &mut events);
        if self.player.hovering && self.frames % PUFF_EVERY == 0 {
            let r = self.player.body.rect();
            self.fx.spawn(FxKind::Puff, r.centre_x() - self.player.facing * 9, r.bottom() - 4);
        }
        self.kick_up_dust(&events);
        self.work_terminals(input, &mut events);
        self.enter_arena(&mut events);
        self.fire(input, &mut events);
        self.update_camera();
        self.update_actors();
        let player_rect = self.player.body.rect();
        events.insert(self.boss.update(&mut BossCtx {
            level: self.level,
            player: player_rect,
            shots: &mut self.shots,
            rng: &mut self.rng,
            difficulty: self.difficulty,
        }));
        if events.contains(Events::LEVEL_CLEAR) {
            self.cleared = true;
            return events;
        }
        if self.arena && self.boss.state == crate::boss::BossState::Defeated {
            // A boss that doesn't end the level: its arena opens again.
            self.arena = false;
        }
        if events.contains(Events::SLAM) {
            self.shake = self.shake.max(10);
        }
        let hoard = self.boss.kind == crate::level::BossKind::Inscriber;
        // The boss comes apart in a string of blasts while it goes down; in a casino,
        // or from THE INSCRIBER's hoard, coins and diamonds spill out between them.
        if self.boss.state == crate::boss::BossState::Dying && self.boss.timer % 5 == 0 {
            let r = self.boss.rect();
            let x = r.x + self.rng.below(r.w as u32) as i32;
            let y = r.y + self.rng.below(r.h as u32) as i32;
            if self.boss.timer % 10 == 0 {
                self.fx.spawn(FxKind::Explosion, x, y);
            } else if self.level.coins || hoard {
                self.fx.spawn(FxKind::CoinPop, x, y);
                if hoard {
                    self.fx.spawn(FxKind::Glint, x, y - 8);
                }
            }
        }
        // Shots into a standing block, to be dealt once the shots have all moved.
        let mut block_hits = [(0u8, ShotKind::Bolt); MAX_BLOCK_HITS];
        let mut block_hit_count = 0;
        let map = Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons };
        // While a boss fight is on, the blocks hold (a prisoner's cell stays shut).
        let blocks_hold = self.arena && !self.boss.is_beaten();
        // A hostage's cell holds too while its guards stand.
        let cell = self.guarded_hostage().map(|i| self.actors[i].rect());
        for s in self.shots.iter_mut().filter(|s| s.active) {
            s.update(&map);
            let r = s.rect();
            // In a forgiving level a shut door stops shots too: no signing a key
            // through the bars.
            if self.level.rest && s.active && s.kind.from_player() {
                let shut = self.near.iter().map(|&i| &self.actors[i as usize]).any(|a| a.kind.is_door() && a.state != enemy::state::LIT && a.rect().overlaps(&r));
                if shut {
                    self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
                    events.insert(Events::BLOCKED);
                    s.active = false;
                    continue;
                }
            }
            // Levers and signers, near the camera or not.
            if !self.rigged.is_empty()
                && s.kind.from_player()
                && rig::strike(&mut self.actors[..], &self.rigged, s, &map, &mut self.fx, &mut events)
            {
                s.active = false;
                continue;
            }
            if !s.active && s.kind.from_player() && s.life > 0 {
                // Ran into rock, or into a block.
                self.fx.spawn(FxKind::Impact, r.centre_x(), r.centre_y());
                let held_cell = |b: usize| cell.is_some_and(|c| in_cell(&self.blocks.rect(b), &c));
                // A plasma crate, a cracked tile, or chrome: no bolt or plain beam so
                // much as scratches it. The Bass Cannon's beam does for chrome.
                let bass = s.kind == ShotKind::Bass;
                let shot_proof = |b: usize| {
                    let look = look_of(&self.actors[..], &self.blocks, b);
                    if bass { !look.bass_breaks() } else { look.shot_proof() }
                };
                let block = self.blocks.at_px(r.centre_x(), r.centre_y());
                if let Some(b) = block
                    && (held_cell(b) || shot_proof(b))
                {
                    // A hostage's cell, while its guards stand, or a block this shot
                    // can't scratch: it clanks off.
                    self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
                    events.insert(Events::BLOCKED);
                } else if let Some(b) = block
                    && block_hit_count < MAX_BLOCK_HITS
                    && !blocks_hold
                {
                    block_hits[block_hit_count] = (b as u8, s.kind);
                    block_hit_count += 1;
                }
            }
            if !s.active && matches!(s.kind, ShotKind::Cucumber | ShotKind::MegaCucumber) {
                self.fx.spawn(FxKind::Splat, r.centre_x(), r.centre_y());
            }
            // A canister bursts into smoke, masonry into grit, where it lands.
            if !s.active && matches!(s.kind, ShotKind::Canister | ShotKind::Rubble | ShotKind::Sat) {
                self.fx.spawn(FxKind::Puff, r.centre_x(), r.centre_y());
                self.fx.spawn(FxKind::Impact, r.centre_x(), r.centre_y());
            }
            let off_side = r.right() < self.camera_x - 16 || r.x > self.camera_x + SCREEN_W + 16;
            // Well above or below the screen too, in a tall level.
            let off_end = r.bottom() < self.camera_y - SCREEN_H || r.y > self.camera_y + 2 * SCREEN_H;
            if off_side || off_end {
                s.active = false;
            }
        }
        // The doors answer to the levers and signers the shots just worked.
        if rig::sync_doors(&mut self.actors[..], &self.rigged, &mut events) {
            // A gate that shut on the wassie lets it out.
            self.hold_gates();
        }
        for &(b, kind) in &block_hits[..block_hit_count] {
            if kind == ShotKind::Bass {
                self.sonic_boom(b as usize, cell, &mut events);
            } else {
                self.hit_block(b as usize, kind.damage(), &mut events);
            }
        }
        self.drop_blocks(&mut events);
        self.collide(&mut events);
        self.land_pound(&mut events);
        // The wassie's shots are what bring a boss down, so this comes after they hit.
        if events.contains(Events::BOSS_DOWN) {
            self.shake = 24;
            if self.level.coins {
                self.coins += BOSS_STASH;
                events.insert(Events::COIN);
            }
            if hoard {
                // THE INSCRIBER's hoard: the diamonds and gold it guarded.
                self.diamonds += HOARD_DIAMONDS;
                self.coins += HOARD_COINS;
                events.insert(Events::COIN);
            }
        }
        self.hazards(&mut events);
        self.meet_people(input, &mut events);
        self.enter_portal(&mut events);
        self.regrow();
        events
    }

    /// Whether a terminal has brought the power back.
    pub fn powered(&self) -> bool {
        self.terminals.iter().any(|&i| self.actors[i as usize].state == enemy::state::LIT)
    }

    /// The people on the map, in the order of [`Level::npcs`].
    pub fn people(&self) -> impl Iterator<Item = &Actor> {
        self.folk.iter().map(|&i| &self.actors[i as usize])
    }

    /// Whether person `a` can speak: a prisoner says nothing while its jailer stands,
    /// nor a hostage while any of its guards does.
    fn free_to_talk(&self, a: &Actor) -> bool {
        match a.kind {
            ActorKind::Prisoner => !self.boss.present || self.boss.state == crate::boss::BossState::Defeated,
            ActorKind::Hostage => self.guards(a).next().is_none(),
            _ => true,
        }
    }

    /// The Bad Cops guarding hostage `h` still standing: those that started out near it.
    pub fn guards<'a>(&'a self, h: &'a Actor) -> impl Iterator<Item = &'a Actor> + 'a {
        self.cops.iter().map(|&i| &self.actors[i as usize]).filter(move |c| {
            c.alive
                && (c.home.0 - h.home.0).abs() <= GUARD_REACH.0
                && (c.home.1 + c.body.h - (h.home.1 + h.body.h)).abs() <= GUARD_REACH.1
        })
    }

    /// The slot of a hostage some guard still stands over, if any.
    pub fn guarded_hostage(&self) -> Option<usize> {
        self.hostages.iter().map(|&i| i as usize).find(|&i| {
            let a = &self.actors[i];
            a.state != enemy::state::LIT && self.guards(a).next().is_some()
        })
    }

    /// Whether a hostage has been freed: it opens the gates.
    pub fn freed(&self) -> bool {
        self.hostages.iter().any(|&i| self.actors[i as usize].state == enemy::state::LIT)
    }

    /// Person `n` has had their say. A freed prisoner hands over its reward, and CL207
    /// the plasma shield, once: saved with the run, so it is never paid twice.
    /// Returns whether it paid (or, for a hostage, whether it is free), so the run can
    /// be saved.
    pub fn heard_out(&mut self, n: u8, events: &mut Events) -> bool {
        let Some(&i) = self.folk.get(n as usize) else {
            return false;
        };
        let i = i as usize;
        let a = &mut self.actors[i];
        if a.kind == ActorKind::Hostage {
            // Freed and paid when it spoke up: the run is saved with that now.
            return a.state == enemy::state::LIT;
        }
        if !matches!(a.kind, ActorKind::Prisoner | ActorKind::Mentor) || a.state == enemy::state::LIT {
            return false;
        }
        a.state = enemy::state::LIT;
        if a.kind == ActorKind::Mentor {
            // The plasma shield, fully charged, comes on around the wassie.
            self.parts |= GEAR_SHIELD;
            self.shield = SHIELD_MAX;
            self.shield_flash = SHIELD_FLASH;
            let r = self.player.body.rect();
            self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
            self.fx.spawn(FxKind::Glint, r.centre_x(), r.y);
            events.insert(Events::GEAR);
            return true;
        }
        self.diamonds += PRISONER_REWARD;
        let r = a.rect();
        for (dx, dy) in [(-12, -8), (0, -16), (12, -8), (-6, -24), (6, -24)] {
            self.fx.spawn(FxKind::Glint, r.centre_x() + dx, r.y + dy);
        }
        events.insert(Events::PICKUP);
        true
    }

    /// Whether the wassie stands near person `a`, on their floor.
    fn beside(&self, a: &Actor) -> bool {
        let (r, ar) = (self.player.body.rect(), a.rect());
        (r.centre_x() - ar.centre_x()).abs() <= TALK_REACH && (r.bottom() - ar.bottom()).abs() <= TILE && self.player.grounded
    }

    /// Someone speaks up the first time the wassie comes near; Up near them again
    /// hears them out once more. A hostage is freed the moment it speaks up: it opens
    /// the gates and tips the wassie, once (its state is saved with the run).
    fn meet_people(&mut self, input: &Input, events: &mut Events) {
        if self.player.is_dead() || self.player.hurt > 0 || self.walk_in {
            return;
        }
        let found = self
            .people()
            .enumerate()
            .find(|(_, a)| self.beside(a) && self.free_to_talk(a))
            .map(|(n, _)| n.min(MAX_NPCS - 1));
        if let Some(n) = found
            && (self.heard & (1 << n) == 0 || input.up_pressed())
            && n < self.level.npcs.len()
        {
            self.heard |= 1 << n;
            self.npc_due = Some(n as u8);
            self.player.body.vx_fx = 0;
            let hostage = self.people().nth(n).filter(|a| a.kind == ActorKind::Hostage && a.state != enemy::state::LIT).map(|a| a.home);
            if let Some(home) = hostage {
                for a in self.actors[..self.used].iter_mut().filter(|a| a.kind == ActorKind::Hostage && a.home == home) {
                    a.state = enemy::state::LIT;
                    let r = a.rect();
                    for (dx, dy) in [(-10, -8), (0, -16), (10, -8)] {
                        self.fx.spawn(FxKind::CoinPop, r.centre_x() + dx, r.y + dy);
                    }
                }
                self.coins += HOSTAGE_TIP;
                events.insert(Events::COIN);
            }
        }
    }

    /// Where Up would hear someone out again, for the prompt over them.
    pub fn talk_prompt(&self) -> Option<(i32, i32)> {
        let a = self.people().enumerate().find(|(n, a)| self.heard & (1 << n) != 0 && self.beside(a))?.1;
        let r = a.rect();
        Some((r.centre_x(), r.y - 4))
    }

    /// The portal, if the level has one.
    fn portal(&self) -> Option<&Actor> {
        self.portal_slot.map(|i| &self.actors[i as usize]).filter(|a| a.alive)
    }

    /// Whether person `n` minds the portal: their say ends with the wassie sent in.
    pub fn keeps_portal(&self, n: u8) -> bool {
        let (Some(portal), Some(person)) = (self.portal(), self.people().nth(n as usize)) else {
            return false;
        };
        (portal.rect().centre_x() - person.rect().centre_x()).abs() <= PORTAL_KEEPER_REACH
    }

    /// Whether the portal lets the wassie in: its keeper, if it has one, has spoken.
    pub fn portal_open(&self) -> bool {
        let keepers = self.people().enumerate().filter(|&(n, _)| self.keeps_portal(n as u8));
        keepers.into_iter().all(|(n, _)| self.heard & (1 << n) != 0)
    }

    /// After the keeper's send-off: the wassie walks itself into the portal.
    pub fn start_walk_in(&mut self) {
        self.walk_in = self.portal().is_some();
    }

    fn walk_in_keys(&self) -> Input {
        let Some(portal) = self.portal() else {
            return Input::default();
        };
        let dx = portal.rect().centre_x() - self.player.body.rect().centre_x();
        let held = if dx > 2 { keys::RIGHT } else if dx < -2 { keys::LEFT } else { 0 };
        Input { held, pressed: 0 }
    }

    /// Into the portal: its middle, once it is open.
    fn enter_portal(&mut self, events: &mut Events) {
        if self.player.is_dead() || !self.portal_open() {
            return;
        }
        let Some(portal) = self.portal() else {
            return;
        };
        let (r, pr) = (self.player.body.rect(), portal.rect());
        if r.overlaps(&pr) && (r.centre_x() - pr.centre_x()).abs() <= 4 {
            self.warp = 1;
            self.walk_in = false;
            self.player.body.vx_fx = 0;
            self.shots = [Shot::EMPTY; MAX_SHOTS];
            self.fx.spawn(FxKind::Glint, pr.centre_x(), r.centre_y());
            events.insert(Events::WARP);
        }
    }

    /// A shut gate, vault door or iron gate is a wall: the wassie is put back on the
    /// side it came from. One caught inside a vault door or iron gate (an iron gate can
    /// shut on it) goes out the nearer side, or the other where that side is rock.
    fn hold_gates(&mut self) {
        let r = self.player.body.rect();
        for a in self.near.iter().map(|&i| &self.actors[i as usize]).filter(|a| a.kind.is_door() && a.state != enemy::state::LIT) {
            let g = a.rect();
            if !r.overlaps(&g) {
                continue;
            }
            let mut left = r.centre_x() < g.centre_x();
            if a.kind != ActorKind::Gate {
                let map = Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons };
                let out = Rect::new(if left { g.x - r.w } else { g.right() }, r.y, r.w, r.h);
                if crate::physics::tiles_in(&out).any(|(tx, ty)| map.tile(tx, ty) == Tile::Solid) {
                    left = !left;
                }
            }
            let body = &mut self.player.body;
            if left {
                body.x_fx = (g.x - r.w) * FX;
                body.vx_fx = body.vx_fx.min(0);
            } else {
                body.x_fx = g.right() * FX;
                body.vx_fx = body.vx_fx.max(0);
            }
            return;
        }
    }

    /// BORED KONG's laser grids. With [`GRID_COST`] charges in the plasma shield, the
    /// wassie phases through a curtain, paying once a crossing (the charges go straight
    /// from the shield, so god mode pays too). Without, it is thrown back out the side
    /// it came in by, shocked unless still blinking from the last jolt.
    fn cross_grids(&mut self, events: &mut Events) {
        let r = self.player.body.rect();
        if let Some(slot) = self.grid_pass {
            if self.actors[slot as usize].rect().overlaps(&r) {
                return;
            }
            self.grid_pass = None;
        }
        let Some(i) = self.near.iter().map(|&i| i as usize).find(|&i| {
            let a = &self.actors[i];
            a.kind == ActorKind::Grid && a.alive && a.rect().overlaps(&r)
        }) else {
            return;
        };
        let g = self.actors[i].rect();
        if self.has_shield() && self.shield >= GRID_COST {
            self.shield -= GRID_COST;
            self.shield_flash = SHIELD_FLASH;
            self.grid_pass = Some(i as u8);
            self.fx.spawn(FxKind::Sparks, g.centre_x(), r.centre_y());
            events.insert(Events::SHIELD);
            events.insert(Events::GRID);
            return;
        }
        let body = &mut self.player.body;
        if r.centre_x() < g.centre_x() {
            body.x_fx = (g.x - r.w - 1) * FX;
            body.vx_fx = body.vx_fx.min(0);
        } else {
            body.x_fx = (g.right() + 1) * FX;
            body.vx_fx = body.vx_fx.max(0);
        }
        if self.player.invuln == 0 && self.knock_player(SPIKE_DAMAGE, g.centre_x(), true, events) {
            events.insert(Events::SHOCK);
        }
    }

    /// The plasma shield's bubble against Ethereum City's plasma-glass crates: pushing
    /// into one's side, or bumping it from below on the way up, shatters it for a
    /// charge. Standing on one never does: it is a step. One a frame, and none while a
    /// boss fight holds the blocks.
    fn bubble_crates(&mut self, input: &Input, contacts: &crate::physics::Contacts, events: &mut Events) {
        if !self.has_shield() || self.shield == 0 || self.blocks.is_empty() || self.player.hurt > 0 {
            return;
        }
        if self.arena && !self.boss.is_beaten() {
            return;
        }
        let r = self.player.body.rect();
        let push = if self.player.grounded && input.plant() { 0 } else { input.dir_x() };
        let side = Rect::new(r.x - 2, r.y, r.w + 4, r.h);
        let head = Rect::new(r.x, r.y - 2, r.w, 2);
        let rising = self.player.body.vy_fx < 0 || contacts.ceiling;
        let hit = (0..self.blocks.len()).find(|&b| {
            let look = self.actors[self.blocks.slots()[b] as usize].kind;
            if self.blocks.is_broken(b) || self.blocks.falling(b) || look != ActorKind::Block(crate::block::BlockLook::Plasma) {
                return false;
            }
            let br = self.blocks.rect(b);
            let pushed = push != 0 && side.overlaps(&br) && (br.centre_x() - r.centre_x()).signum() == push;
            let bumped = rising && head.overlaps(&br);
            pushed || bumped
        });
        let Some(b) = hit else {
            return;
        };
        self.shield -= 1;
        self.shield_flash = SHIELD_FLASH;
        let br = self.blocks.rect(b);
        self.fx.spawn(FxKind::Sparks, (br.centre_x() + r.centre_x()) / 2, (br.centre_y() + r.centre_y()) / 2);
        events.insert(Events::SHIELD);
        self.break_block(b, events);
    }

    /// The way through under way, for the renderer.
    pub fn door_passage(&self) -> Option<DoorPassage> {
        self.passage
    }

    /// How dark the screen is going through a doorway, from 0 (as drawn, or not going
    /// through one) to 16 (black).
    pub fn door_fade(&self) -> u8 {
        self.passage.map_or(0, |p| p.fade())
    }

    /// Whether the doorway in `slot` stands open: the one the wassie is going into or
    /// coming out of.
    pub fn door_open(&self, slot: usize) -> bool {
        self.passage.is_some_and(|p| slot == p.from as usize || slot == p.to as usize)
    }

    /// The slot of the doorway that the one in `slot` leads to: the other of its link.
    pub fn door_partner(&self, slot: usize) -> Option<usize> {
        let a = self.actors.get(slot).filter(|a| a.kind == ActorKind::Door && a.channel != 0)?;
        self.doorways.iter().map(|&i| i as usize).find(|&i| i != slot && self.actors[i].channel == a.channel)
    }

    /// What the doorway in `slot` is drawn as.
    pub fn door_look(&self, slot: usize) -> DoorLook {
        // Its middle is within its marker's column, and its feet at the foot of the row.
        let a = &self.actors[slot];
        let (col, row) = ((a.home.0 + a.body.w / 2).div_euclid(TILE), (a.home.1 + a.body.h).div_euclid(TILE) - 1);
        self.level.door_at(col, row).map_or_else(DoorLook::default, |d| d.look)
    }

    /// Where Up would take the wassie through a doorway, for the prompt over it. Not
    /// part of [`World::up_prompt`]: the route bot only goes through one when told to.
    pub fn door_prompt(&self) -> Option<(i32, i32)> {
        let (from, _) = self.doorway_here()?;
        let r = self.actors[from].rect();
        Some((r.centre_x(), r.y - 4))
    }

    /// The doorway the wassie could step into now, and the one it leads to: it stands in
    /// front of it, free to go, with no boss's arena shut, nobody about to talk and
    /// nothing else for Up to work there. A door with a blockade bot in it is jammed,
    /// as is one whose far side is walled up by a block that shots can't break (or that
    /// is held).
    fn doorway_here(&self) -> Option<(usize, usize)> {
        let p = &self.player;
        let riding = self.lift.is_some_and(|l| l.riding());
        let busy = self.passage.is_some() || self.arena || self.walk_in || riding || self.warp > 0 || self.npc_due.is_some();
        if self.doorways.is_empty() || busy || p.is_dead() || p.hurt > 0 || !p.grounded {
            return None;
        }
        let r = p.body.rect();
        let from = self.doorways.iter().map(|&i| i as usize).find(|&i| {
            let d = self.actors[i].rect();
            (r.centre_x() - d.centre_x()).abs() <= DOOR_REACH && (r.bottom() - d.bottom()).abs() <= TILE
        })?;
        let to = self.door_partner(from)?;
        let d = self.actors[from].rect();
        let mut about = self.near.iter().map(|&i| &self.actors[i as usize]);
        let jammed = about.any(|a| a.kind == ActorKind::Blockade && a.alive && a.rect().overlaps(&d));
        if jammed || self.up_prompt().is_some() {
            return None;
        }
        let out = self.door_arrival(to).rect();
        let cell = self.guarded_hostage().map(|i| self.actors[i].rect());
        let walled = (0..self.blocks.len()).any(|b| {
            let br = self.blocks.rect(b);
            !self.blocks.is_broken(b)
                && br.overlaps(&out)
                && (look_of(&self.actors[..], &self.blocks, b).shot_proof() || cell.is_some_and(|c| in_cell(&br, &c)))
        });
        (!walled).then_some((from, to))
    }

    /// The wassie as it comes out of the doorway in `slot`: on its feet, in the middle.
    fn door_arrival(&self, slot: usize) -> Body {
        let d = self.actors[slot].rect();
        Body {
            x_fx: (d.centre_x() - PLAYER_W / 2) * FX,
            y_fx: (d.bottom() - PLAYER_H) * FX,
            w: PLAYER_W,
            h: PLAYER_H,
            ..Body::default()
        }
    }

    /// Runs the way through a doorway: a fresh Up in front of one starts it, the screen
    /// fades out, the wassie moves to the partner door while it is black, and it fades
    /// back in. Returns true while it is under way, when nothing else moves.
    fn step_door(&mut self, input: &Input, events: &mut Events) -> bool {
        if let Some(mut passage) = self.passage {
            passage.timer += 1;
            if passage.timer == DOOR_FADE_FRAMES {
                self.come_out(passage.to as usize, events);
            }
            self.passage = (passage.timer < DOOR_FRAMES).then_some(passage);
            return true;
        }
        // A press, so Up held on the way out doesn't take it straight back; and not with
        // the feet planted (L or R), when Up only aims.
        if !input.up_pressed() || input.plant() {
            return false;
        }
        let Some((from, to)) = self.doorway_here() else {
            return false;
        };
        self.passage = Some(DoorPassage { from: from as u8, to: to as u8, timer: 0 });
        let p = &mut self.player;
        p.body.vx_fx = 0;
        p.body.vy_fx = 0;
        p.state = PlayerState::Idle;
        p.aim = Aim::Forward;
        p.charge = 0;
        p.recoil = 0;
        events.insert(Events::DOOR);
        true
    }

    /// Out of the doorway in `slot`, with the screen black: shots and effects are gone,
    /// a block standing in the way is knocked apart, and the camera is there at once.
    fn come_out(&mut self, slot: usize, events: &mut Events) {
        let body = self.door_arrival(slot);
        let out = body.rect();
        self.player.stand_at(body);
        self.shots = [Shot::EMPTY; MAX_SHOTS];
        self.fx.clear();
        self.grid_pass = None;
        for b in 0..self.blocks.len() {
            if !self.blocks.is_broken(b) && self.blocks.rect(b).overlaps(&out) {
                self.break_block(b, events);
            }
        }
        self.zone = None;
        self.zone_pan = false;
        self.snap_camera();
    }

    /// Runs the elevator. Returns true while the wassie rides it, when nothing else
    /// moves.
    fn step_lift(&mut self, input: &Input, events: &mut Events) -> bool {
        let Some(mut lift) = self.lift else {
            return false;
        };
        lift.timer = lift.timer.saturating_add(1);
        let next = |lift: &mut Lift, state| {
            lift.state = state;
            lift.timer = 0;
        };
        let r = self.player.body.rect();
        match lift.state {
            LiftState::Dark => {
                let on = self.actors[..self.used].iter().any(|a| a.kind == ActorKind::Terminal && a.state == enemy::state::LIT);
                if on {
                    next(&mut lift, LiftState::Powering);
                }
            }
            LiftState::Powering if lift.timer >= LIFT_POWER_FRAMES => {
                next(&mut lift, LiftState::Opening);
                // Its doors are heard only near it, not from a breaker far away.
                let (x, feet) = lift.car;
                let (cx, cy) = (self.camera_x + SCREEN_W / 2, self.camera_y + SCREEN_H / 2);
                if (x - cx).abs() < SCREEN_W && (feet - cy).abs() < SCREEN_H {
                    events.insert(Events::LIFT);
                }
            }
            LiftState::Opening if lift.timer >= LIFT_DOOR_FRAMES => next(&mut lift, LiftState::Open),
            // Up held counts too, so walking in while aiming up still boards.
            LiftState::Open if input.up() && self.player.grounded && self.player.hurt == 0 && lift.at_door(&r) =>
            {
                next(&mut lift, LiftState::Closing);
                // Step to the middle of the car, facing out.
                let (x, feet) = lift.car;
                self.player.body.x_fx = (x + LIFT_W / 2 - PLAYER_W / 2) * FX;
                self.player.body.y_fx = (feet - PLAYER_H) * FX;
                self.player.body.vx_fx = 0;
                self.player.body.vy_fx = 0;
                self.player.state = PlayerState::Idle;
                self.player.charge = 0;
                self.shots = [Shot::EMPTY; MAX_SHOTS];
                events.insert(Events::LIFT);
            }
            LiftState::Closing if lift.timer >= LIFT_DOOR_FRAMES => next(&mut lift, LiftState::Riding),
            LiftState::Riding => {
                if lift.timer == LIFT_RIDE_FRAMES / 2 {
                    // Out of sight, the car reaches the top.
                    let (x, feet) = lift.dest;
                    self.player.body.x_fx = (x + LIFT_W / 2 - PLAYER_W / 2) * FX;
                    self.player.body.y_fx = (feet - PLAYER_H) * FX;
                    self.player.facing = 1;
                    self.fx.clear();
                    self.snap_camera();
                }
                if lift.timer >= LIFT_RIDE_FRAMES {
                    next(&mut lift, LiftState::Arriving);
                    events.insert(Events::LIFT);
                }
            }
            LiftState::Arriving if lift.timer >= LIFT_DOOR_FRAMES => {
                next(&mut lift, LiftState::Done);
                // Upstairs is where the wassie comes back after a fall now, unless a
                // beacon further on is lit: a respawn on the casino floor would leave
                // it below a lift it has already taken.
                let arrived = ((lift.dest.0 + LIFT_W / 2).div_euclid(TILE), lift.dest.1.div_euclid(TILE) - 1);
                let (cx, cy) = self.checkpoint;
                let further = if self.level.explore {
                    self.upstairs(&lift, cx * TILE + TILE / 2, (cy + 1) * TILE)
                } else {
                    cx >= arrived.0
                };
                if !further {
                    self.checkpoint = arrived;
                }
            }
            // Back downstairs after the ride (a resumed run, say): the car waits open again.
            LiftState::Done if self.level.explore && !self.upstairs(&lift, r.centre_x(), r.bottom()) => {
                lift.state = LiftState::Open;
                lift.timer = LIFT_DOOR_FRAMES;
            }
            LiftState::Done if !self.level.explore && r.centre_x() < lift.dest.0 && lift.car.0 < lift.dest.0 => {
                lift.state = LiftState::Open;
                lift.timer = LIFT_DOOR_FRAMES;
            }
            _ => {}
        }
        let riding = lift.riding();
        self.lift = Some(lift);
        riding
    }

    /// Whether a wassie with its centre at `x` and feet at `feet` is up where the
    /// elevator goes. In a level that runs left to right that is past the car; in an
    /// explorable one, the floor it arrives on and above, from the car's column on.
    fn upstairs(&self, lift: &Lift, x: i32, feet: i32) -> bool {
        if self.level.explore {
            feet <= lift.dest.1 && x + TILE >= lift.dest.0
        } else {
            x >= lift.dest.0
        }
    }

    /// Up at a dark terminal switches it on, whether pressed there or held on the way.
    /// So does Up at the dark elevator's door, if its terminal stands by the car: the
    /// call button works it too.
    fn work_terminals(&mut self, input: &Input, events: &mut Events) {
        if !input.up() || self.player.hurt > 0 {
            return;
        }
        let r = self.player.body.rect();
        let dark_car = self
            .lift
            .filter(|l| l.state == LiftState::Dark && self.player.grounded && l.at_door(&r));
        let mut switched_on = false;
        for &i in &self.terminals {
            let a = &mut self.actors[i as usize];
            let called = dark_car.is_some_and(|l| l.beside(&a.rect()));
            if a.alive
                && a.state != enemy::state::LIT
                && (called || reaches_terminal(&r, &a.rect()))
            {
                a.state = enemy::state::LIT;
                let ar = a.rect();
                self.fx.spawn(FxKind::Sparks, ar.centre_x(), ar.y + 4);
                events.insert(Events::POWER);
                switched_on = true;
            }
        }
        if switched_on {
            // The zoo's fences come on: the keepers have every loose dino back in its
            // pen, out of the wassie's way, while it is down here.
            for a in self.actors[..self.used].iter_mut().filter(|a| a.kind == ActorKind::Dino && a.alive) {
                a.go_home();
            }
            self.refresh_near();
        }
    }

    /// Whether the wassie stands where Up would do something: a dark terminal, or the
    /// open elevator. For the prompt over it.
    pub fn up_prompt(&self) -> Option<(i32, i32)> {
        let r = self.player.body.rect();
        let dark = |a: &&Actor| a.kind == ActorKind::Terminal && a.alive && a.state != enemy::state::LIT;
        if let Some(a) = self.terminals.iter().map(|&i| &self.actors[i as usize]).filter(dark).find(|a| reaches_terminal(&r, &a.rect())) {
            let ar = a.rect();
            return Some((ar.centre_x(), ar.y - 4));
        }
        let lift = self.lift?;
        let callable = |a: &Actor| dark(&a) && lift.beside(&a.rect());
        let ready = lift.state == LiftState::Open || (lift.state == LiftState::Dark && self.actors[..self.used].iter().any(callable));
        (ready && lift.at_door(&r)).then_some((lift.car.0 + LIFT_W / 2, lift.car.1 - LIFT_H - 4))
    }

    /// Whether the wassie stands by the dark elevator with no terminal there to power
    /// it: its power is switched on somewhere else. For the sign on the car.
    pub fn lift_unpowered(&self) -> bool {
        let Some(lift) = self.lift else {
            return false;
        };
        let r = self.player.body.rect();
        let (x, feet) = lift.car;
        let near = (r.centre_x() - (x + LIFT_W / 2)).abs() <= 48 && (r.bottom() - feet).abs() <= 2 * TILE;
        let terminal_here = self.actors[..self.used].iter().any(|a| a.kind == ActorKind::Terminal && lift.beside(&a.rect()));
        lift.state == LiftState::Dark && near && !terminal_here
    }

    /// Dust at the wassie's feet: a burst on take-off and on a hard landing, a puff
    /// behind the heel every few strides, and a spray in front while skidding.
    fn kick_up_dust(&mut self, events: &Events) {
        let p = &self.player;
        let r = p.body.rect();
        let (x, feet) = (r.centre_x(), r.bottom() - 3);
        if events.contains(Events::JUMP) || events.contains(Events::LAND) {
            self.fx.spawn(FxKind::Kick, x, feet);
        } else if p.braking && self.frames % SKID_EVERY == 0 {
            let ahead = p.body.vx_fx.signum();
            self.fx.spawn(FxKind::Dust, x + ahead * 6, feet);
        } else if p.state == PlayerState::Run
            && p.body.vx_fx.abs() >= RUN_MAX_FX
            && self.frames % DUST_EVERY == 0
        {
            let behind = -p.body.vx_fx.signum();
            self.fx.spawn(FxKind::Dust, x + behind * 6, feet);
        }
    }

    fn enter_arena(&mut self, events: &mut Events) {
        if !self.boss.present {
            return;
        }
        let (left, _) = self.boss.arena;
        // In a tall level, other floors may run under the arena: it closes only on
        // the wassie up on its own floor.
        let centre = self.player.body.rect().centre_y();
        let level_with_it = (self.arena_y..self.arena_y + SCREEN_H).contains(&centre);
        // And only inside it across, so other rooms may lie to its east on those rows.
        let inside = (left + 2 * TILE..left + ARENA_TILES * TILE).contains(&self.player.body.x());
        if !self.arena && !self.boss.is_beaten() && level_with_it && inside {
            self.arena = true;
            self.talk_due = !self.talked && !self.level.boss_talk.is_empty();
            self.boss.wake();
            events.insert(Events::BOSS_START);
        }
        if self.arena && self.player.body.x() < left {
            self.player.body.x_fx = left * FX;
            self.player.body.vx_fx = self.player.body.vx_fx.max(0);
        }
    }

    fn fire(&mut self, input: &Input, events: &mut Events) {
        let bass = self.has_bass();
        let p = &mut self.player;
        if p.hurt > 0 || p.pounding() {
            return;
        }
        let (ax, ay) = p.aim.dir();
        let (dx, dy) = (ax * p.facing, ay);
        let speed = |base: i32| if p.aim.diagonal() { base * DIAGONAL / FX } else { base };
        // The muzzle reaches past the body: pressed against a wall or a block, a shot
        // starts where the barrel meets it rather than on its far side.
        let muzzle = {
            let (mx, my) = p.muzzle();
            let r = p.body.rect();
            let (sx, sy) = (r.centre_x(), if dy == 0 { my } else { r.centre_y() });
            let map = Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons };
            let steps = ((mx - sx).abs().max((my - sy).abs()) / 2).max(1);
            (1..=steps)
                .map(|k| (sx + (mx - sx) * k / steps, sy + (my - sy) * k / steps))
                // Likewise against a lever or a signer, rather than past it.
                .find(|&at| map.solid_px(at.0, at.1) || rig::target_at(&self.actors[..], &self.rigged, at, &r, (dx, dy)))
                .unwrap_or((mx, my))
        };

        if input.fire_held() {
            p.charge = p.charge.saturating_add(1);
        }
        let release = !input.fire_held() && p.charge > 0;
        if release && p.charge >= CHARGE_FRAMES && p.fire_cooldown == 0 {
            let fired = shot::spawn(
                &mut self.shots,
                if bass { ShotKind::Bass } else { ShotKind::Beam },
                muzzle.0,
                muzzle.1,
                dx * speed(BEAM_FX),
                dy * speed(BEAM_FX),
            );
            if fired {
                p.fire_cooldown = BEAM_COOLDOWN;
                p.recoil = 10;
                self.shake = self.shake.max(if bass { 6 } else { 4 });
                events.insert(Events::BEAM);
                if bass {
                    events.insert(Events::BASS);
                }
            }
        }
        if release {
            p.charge = 0;
        }

        let in_flight = self
            .shots
            .iter()
            .filter(|s| s.active && s.kind == ShotKind::Bolt)
            .count();
        if input.fire_pressed()
            && p.fire_cooldown == 0
            && in_flight < MAX_PLAYER_SHOTS
            && shot::spawn(
                &mut self.shots,
                ShotKind::Bolt,
                muzzle.0,
                muzzle.1,
                dx * speed(BOLT_FX),
                dy * speed(BOLT_FX),
            )
        {
            p.fire_cooldown = FIRE_COOLDOWN;
            p.recoil = 6;
            self.kick = KICK_FRAMES;
            events.insert(Events::SHOOT);
        }
    }

    /// Where the camera's top starts in `level`: on the wassie standing at its start.
    pub fn start_camera_y(level: &Level) -> i32 {
        let (tx, ty) = level.find(b'P').unwrap_or((2, level.height() - 2));
        let r = Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H).rect();
        let (lo, hi) = Self::camera_y_range(level, r.centre_y());
        let y = (r.centre_y() - (CAMERA_BAND_Y.0 + CAMERA_BAND_Y.1) / 2).clamp(lo, hi);
        match level.zone_at(r.centre_x(), r.centre_y()) {
            Some(z) => Self::clamp_to_zone(level, z, 0, y).1,
            None => y,
        }
    }

    /// `(x, y)` as a camera's top-left kept inside zone `z` of `level`.
    fn clamp_to_zone(level: &Level, z: usize, x: i32, y: i32) -> (i32, i32) {
        let (l, t, r, b) = level.zones[z];
        let (l, t, r, b) = (l * TILE, t * TILE, r * TILE, b * TILE);
        (x.clamp(l, (r - SCREEN_W).max(l)), y.clamp(t, (b - SCREEN_H).max(t)))
    }

    /// The zone the wassie is in, kept when it stands where no zone is.
    fn zone_now(&self) -> Option<usize> {
        let r = self.player.body.rect();
        self.level.zone_at(r.centre_x(), r.centre_y()).or(self.zone)
    }

    /// The tops the camera may take with the wassie's centre at pixel row `y`: the
    /// whole level, or in a level built in storeys ([`Level::bands`]), the storey it
    /// is in.
    pub fn camera_y_range(level: &Level, y: i32) -> (i32, i32) {
        let max = (level.px_height() - SCREEN_H).max(0);
        if level.bands.is_empty() {
            return (0, max);
        }
        let (top, bottom) = level.band(y);
        let lo = (top * TILE).min(max);
        (lo, (bottom * TILE - SCREEN_H).clamp(lo, max))
    }

    /// Lists the actors near the screen, or near the wassie (who can fall faster than
    /// the camera follows), afresh.
    fn refresh_near(&mut self) {
        let mx = WAKE_MARGIN + SCREEN_W / 2 + NEAR_SLACK;
        let my = WAKE_MARGIN + SCREEN_H / 2 + NEAR_SLACK;
        let (left, right) = (self.camera_x - mx, self.camera_x + SCREEN_W + mx);
        let (top, bottom) = (self.camera_y - my, self.camera_y + SCREEN_H + my);
        let p = self.player.body.rect();
        let wassie = p.inset(-NEAR_SLACK);
        self.near.clear();
        for (i, a) in self.actors[..self.used].iter().enumerate() {
            let r = a.rect();
            if (r.right() > left && r.x < right && r.bottom() > top && r.y < bottom) || r.overlaps(&wassie) {
                self.near.push(i as u8);
            }
        }
        self.near_at = (self.camera_x, self.camera_y);
        self.near_wassie = (p.x, p.y);
        self.near_age = 0;
    }

    /// Lists the near actors again once the camera or the wassie has moved a way, or
    /// after a while (a falling block moves on its own).
    fn keep_near(&mut self) {
        self.near_age = self.near_age.saturating_add(1);
        let p = self.player.body.rect();
        let drift = |(x, y): (i32, i32), (ax, ay): (i32, i32)| (x - ax).abs().max((y - ay).abs());
        let moved = drift((self.camera_x, self.camera_y), self.near_at).max(drift((p.x, p.y), self.near_wassie));
        if moved > NEAR_DRIFT || self.near_age >= NEAR_EVERY {
            self.refresh_near();
        }
    }

    /// The actors near the screen, with their slots, in slot order: every one that can
    /// be seen is among them.
    pub fn near_actors(&self) -> impl Iterator<Item = (usize, &Actor)> {
        self.near.iter().map(|&i| (i as usize, &self.actors[i as usize]))
    }

    /// Which of the level's people the actor in `slot` is, counting from 0 as
    /// [`Level::npcs`] does.
    pub fn person_number(&self, slot: usize) -> Option<usize> {
        self.folk.iter().position(|&i| i as usize == slot)
    }

    fn snap_camera(&mut self) {
        let r = self.player.body.rect();
        self.camera_x = r.centre_x() - (CAMERA_BAND.0 + CAMERA_BAND.1) / 2;
        self.camera_y = r.centre_y() - (CAMERA_BAND_Y.0 + CAMERA_BAND_Y.1) / 2;
        self.clamp_camera();
        let (lo, hi) = Self::camera_y_range(self.level, r.centre_y());
        self.camera_y = self.camera_y.clamp(lo, hi);
        self.refresh_near();
    }

    /// The stretch of level the camera may show: up to and including the sealed walls
    /// either side of the wassie.
    pub fn view_bounds(&self) -> (i32, i32) {
        let x = self.player.body.rect().centre_x();
        let mut bounds = (0, self.level.px_width());
        for &(start, end) in self.seals.iter().take_while(|s| s.0 != i32::MAX) {
            if end * TILE <= x {
                bounds.0 = start * TILE;
            } else if start * TILE >= x {
                bounds.1 = bounds.1.min(end * TILE);
            }
        }
        bounds
    }

    fn clamp_camera(&mut self) {
        let (lo, hi) = self.view_bounds();
        let max = (hi - SCREEN_W).max(lo);
        self.camera_x = self.camera_x.clamp(lo, max);
        self.camera_y = self.camera_y.clamp(0, self.max_camera_y());
        if let Some(z) = self.zone_now() {
            self.zone = Some(z);
            (self.camera_x, self.camera_y) = Self::clamp_to_zone(self.level, z, self.camera_x, self.camera_y);
        }
    }

    fn update_camera(&mut self) {
        if self.arena {
            let target = self.boss.arena.0;
            self.camera_x += (target - self.camera_x).clamp(-3, 3);
            self.camera_y += (self.arena_y - self.camera_y).clamp(-3, 3);
            return;
        }
        // Through a doorway into another zone, the camera slides over to it (the two
        // rooms are one stitched map, so there is nothing to hide with a cut).
        if self.zone_now() != self.zone {
            self.zone = self.zone_now();
            self.zone_pan = self.zone.is_some();
        }
        if self.zone_pan {
            let (x, y) = (self.camera_x, self.camera_y);
            self.snap_camera();
            let (tx, ty) = (self.camera_x, self.camera_y);
            self.camera_x = x + (tx - x).clamp(-ZONE_PAN, ZONE_PAN);
            self.camera_y = y + (ty - y).clamp(-ZONE_PAN, ZONE_PAN);
            self.zone_pan = (self.camera_x, self.camera_y) != (tx, ty);
            return;
        }
        let r = self.player.body.rect();
        let centre = r.centre_x();
        if centre < self.camera_x + CAMERA_BAND.0 {
            self.camera_x = centre - CAMERA_BAND.0;
        } else if centre > self.camera_x + CAMERA_BAND.1 {
            self.camera_x = centre - CAMERA_BAND.1;
        }
        let middle = r.centre_y();
        let mut target = self.camera_y;
        if middle < target + CAMERA_BAND_Y.0 {
            target = middle - CAMERA_BAND_Y.0;
        } else if middle > target + CAMERA_BAND_Y.1 {
            target = middle - CAMERA_BAND_Y.1;
        }
        // Into another storey, the camera pans over to it.
        let (lo, hi) = Self::camera_y_range(self.level, middle);
        let target = target.clamp(lo, hi);
        self.camera_y += (target - self.camera_y).clamp(-CAMERA_PAN, CAMERA_PAN);
        self.clamp_camera();
    }

    fn update_actors(&mut self) {
        self.keep_near();
        let power = self.powered();
        let freed = self.freed();
        // The zoo's fences, live once the power is back.
        let mut fences = [Rect::default(); MAX_FENCES];
        let mut live = 0;
        if power {
            for a in self.actors[..self.used].iter().filter(|a| a.kind == ActorKind::Fence && a.alive).take(MAX_FENCES) {
                fences[live] = a.rect();
                live += 1;
            }
        }
        let mut ctx = Ctx {
            level: self.level,
            map: Map { level: self.level, blocks: &self.blocks, wagons: &self.wagons },
            player: self.player.body.rect(),
            shots: &mut self.shots,
            difficulty: self.difficulty,
            camera_x: self.camera_x,
            power,
            fences: &fences[..live],
            freed,
        };
        let view = (self.camera_x - WAKE_MARGIN, self.camera_x + SCREEN_W + WAKE_MARGIN);
        let view_y = (self.camera_y - WAKE_MARGIN, self.camera_y + SCREEN_H + WAKE_MARGIN);
        let actors = &mut self.actors;
        // While the fight is on, the arena's edge, and the rows its screen covers.
        let arena_edge = (self.arena && self.boss.present).then_some((self.boss.arena.0, self.arena_y, self.arena_y + SCREEN_H));
        for &i in &self.near {
            let a = &mut actors[i as usize];
            if !a.alive {
                continue;
            }
            let r = a.rect();
            let visible = r.right() > view.0 && r.x < view.1 && r.bottom() > view_y.0 && r.y < view_y.1;
            if !a.awake && visible {
                a.awake = true;
            }
            // Villains far off screen stop, so the CPU and object budget stay bounded.
            let far = r.right() < view.0 - SCREEN_W / 2
                || r.x > view.1 + SCREEN_W / 2
                || r.bottom() < view_y.0 - SCREEN_H / 2
                || r.y > view_y.1 + SCREEN_H / 2;
            if a.awake && !far {
                a.update(&mut ctx);
                // A stalactite that hit the floor bursts into grit; a cart that hit a
                // wall smashes to bits.
                if !a.alive && a.state == enemy::state::RETURN {
                    let r = a.rect();
                    match a.kind {
                        ActorKind::Stalactite => {
                            self.fx.spawn(FxKind::Dust, r.centre_x() - 4, r.bottom() - 4);
                            self.fx.spawn(FxKind::Dust, r.centre_x() + 4, r.bottom() - 4);
                            self.fx.spawn(FxKind::Impact, r.centre_x(), r.bottom() - 6);
                        }
                        ActorKind::Cart => {
                            self.fx.spawn(FxKind::Explosion, r.centre_x(), r.centre_y());
                            self.fx.spawn(FxKind::CoinPop, r.centre_x(), r.y);
                            self.shake = self.shake.max(6);
                        }
                        _ => {}
                    }
                }
                // While the fight is on, a Bad Cop's beat ends at the arena's edge: none
                // follows the wassie onto the roof. Only cops: the older levels' villains
                // keep their ways, which their screens' sprite budgets were measured
                // with (one held at SAM's arena edge leaves too little sprite VRAM for
                // the dialogue box there).
                if let Some((edge, top, bottom)) = arena_edge
                    && a.kind == ActorKind::Cop
                    && a.home.0 < edge
                    && a.rect().right() > edge
                    && a.rect().bottom() > top
                    && a.rect().y < bottom
                {
                    a.body.x_fx = (edge - a.body.w) * FX;
                    a.facing = -1;
                }
            }
        }
    }

    /// A shot struck block `b`: it cracks, or comes apart in a burst of dust and
    /// becomes air.
    fn hit_block(&mut self, b: usize, damage: i32, events: &mut Events) {
        if self.blocks.is_broken(b) {
            return;
        }
        if self.actors[self.blocks.slots()[b] as usize].damage(damage) {
            self.break_block(b, events);
        }
    }

    /// Block `b` is air from now on (until it grows back); whatever stood on it falls.
    /// Returns where it was.
    fn remove_block(&mut self, b: usize) -> Rect {
        let a = &mut self.actors[self.blocks.slots()[b] as usize];
        a.alive = false;
        a.killed = true;
        self.blocks.set_broken(b, true);
        self.homes_stale |= self.level.rest && look_of(&self.actors[..], &self.blocks, b).lasting();
        self.blocks.rect(b)
    }

    /// The Bass Cannon's beam striking block `b`: it shatters, and if it is chrome, so
    /// does every block of chrome touching it, and touching those. Blocks in a guarded
    /// hostage's `cell` hold.
    fn sonic_boom(&mut self, b: usize, cell: Option<Rect>, events: &mut Events) {
        if self.blocks.is_broken(b) {
            return;
        }
        // The blocks to shatter, and those among them whose neighbours are yet to be
        // looked at.
        let mut caught = [0u8; MAX_BLOCKS];
        let mut mask = 1u64 << b;
        let (mut next, mut count) = (0, 1);
        caught[0] = b as u8;
        let chrome = |w: &World, i: usize| look_of(&w.actors[..], &w.blocks, i) == BlockLook::Chrome;
        let spreads = chrome(self, b);
        while spreads && next < count {
            let from = caught[next] as usize;
            next += 1;
            for i in 0..self.blocks.len() {
                if mask & (1 << i) == 0
                    && !self.blocks.is_broken(i)
                    && self.blocks.touching(from, i)
                    && chrome(self, i)
                    && !cell.is_some_and(|c| in_cell(&self.blocks.rect(i), &c))
                {
                    mask |= 1 << i;
                    caught[count] = i as u8;
                    count += 1;
                }
            }
        }
        for &i in &caught[..count] {
            let r = self.remove_block(i as usize);
            self.fx.spawn(FxKind::Ring, r.centre_x(), r.centre_y());
        }
        self.shake = self.shake.max(8);
        events.insert(Events::BREAK);
        events.insert(Events::BOOM);
    }

    /// Block `b` comes apart in a burst of dust and becomes air; whatever stood on it
    /// falls.
    fn break_block(&mut self, b: usize, events: &mut Events) {
        let r = self.remove_block(b);
        self.fx.spawn(FxKind::Explosion, r.centre_x(), r.centre_y());
        self.fx.spawn(FxKind::Dust, r.x + 4, r.bottom() - 4);
        self.fx.spawn(FxKind::Dust, r.right() - 4, r.bottom() - 4);
        self.shake = self.shake.max(4);
        events.insert(Events::BREAK);
    }

    /// Gravity for the blocks: those with nothing under them fall. One that comes
    /// down on the wassie or a villain shatters on them and hurts them.
    fn drop_blocks(&mut self, events: &mut Events) {
        if self.blocks.is_empty() {
            return;
        }
        let mut moved = 0u64;
        self.blocks.fall(self.level, |i| moved |= 1 << i);
        self.place_blocks();
        if moved == 0 {
            return;
        }
        for i in 0..self.blocks.len() {
            if self.blocks.is_broken(i) {
                // A lasting block that fell out of the map is broken for good.
                if moved & (1 << i) != 0 && look_of(&self.actors[..], &self.blocks, i).lasting() {
                    self.remove_block(i);
                }
                continue;
            }
            let r = self.blocks.rect(i);
            if moved & (1 << i) != 0 && self.blocks.falling(i) {
                let mut shatter = false;
                if !self.player.is_dead() && r.overlaps(&self.player.body.rect()) {
                    self.knock_player(CRUSH_DAMAGE, r.centre_x(), false, events);
                    shatter = true;
                }
                for a in self.actors[..self.used].iter_mut() {
                    if a.alive && a.kind.is_enemy() && a.kind != ActorKind::Blockade && r.overlaps(&a.rect()) {
                        shatter = true;
                        let ar = a.rect();
                        if a.damage(CRUSH_DAMAGE) {
                            self.kills += 1;
                            self.fx.spawn(FxKind::Explosion, ar.centre_x(), ar.centre_y());
                            events.insert(Events::ENEMY_DOWN);
                        }
                    }
                }
                if shatter {
                    self.break_block(i, events);
                }
            }
        }
    }

    /// A villain beaten where it stood, at `r`, facing `facing`: its wreck or a blast,
    /// the kill counted and its bounty paid.
    fn beaten(&mut self, kind: ActorKind, r: Rect, facing: i32, events: &mut Events) {
        self.kills += 1;
        if let Some(wreck) = kind.wreck() {
            self.fx.spawn_facing(wreck, r.centre_x(), r.bottom(), facing < 0);
            self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
        } else {
            self.fx.spawn(FxKind::Explosion, r.centre_x(), r.centre_y());
        }
        events.insert(Events::ENEMY_DOWN);
        if self.level.coins {
            self.coins += kind.bounty();
            self.fx.spawn(FxKind::CoinPop, r.centre_x(), r.y);
            events.insert(Events::COIN);
        }
    }

    /// A Cannonball slam that has touched down. Every block under the wassie's feet that
    /// a slam breaks comes apart (none during a boss fight, nor in a guarded hostage's
    /// cell); if that leaves nothing under it, the slam carries on down. Else it ends
    /// here, with a jolt, dust and a shockwave along the floor.
    fn land_pound(&mut self, events: &mut Events) {
        if !self.player.pounding() || !self.player.grounded || self.player.is_dead() {
            return;
        }
        let r = self.player.body.rect();
        let row = r.bottom().div_euclid(TILE);
        let mut broke = false;
        let blocks_hold = self.arena && !self.boss.is_beaten();
        if !blocks_hold {
            let cell = self.guarded_hostage().map(|i| self.actors[i].rect());
            for b in 0..self.blocks.len() {
                if self.blocks.under(b, r.x, r.right(), row)
                    && look_of(&self.actors[..], &self.blocks, b).poundable()
                    && !cell.is_some_and(|c| in_cell(&self.blocks.rect(b), &c))
                {
                    self.break_block(b, events);
                    broke = true;
                }
            }
        }
        if broke && (!self.player.body.standing(&self.map()) || self.slip_into_gap()) {
            // Through, and on down.
            self.player.grounded = false;
            self.player.pound = Some(0);
            return;
        }
        self.player.pound = None;
        self.player.land = LAND_FRAMES;
        self.player.state = PlayerState::Idle;
        self.shake = self.shake.max(10);
        let (x, feet) = (r.centre_x(), r.bottom());
        self.fx.spawn(FxKind::Shock, x, feet);
        self.fx.spawn(FxKind::Kick, x - 10, feet - 3);
        self.fx.spawn(FxKind::Kick, x + 10, feet - 3);
        events.insert(Events::POUND_LAND);
        for n in 0..self.near.len() {
            let a = &mut self.actors[self.near[n] as usize];
            let ar = a.rect();
            // From the wassie's middle to the villain's nearer side.
            let across = (ar.x - x).max(x - ar.right()).max(0);
            if a.is_threat() && across <= SHOCKWAVE_REACH && (ar.bottom() - feet).abs() <= TILE {
                self.fx.spawn(FxKind::Impact, ar.centre_x(), ar.centre_y());
                if a.damage(SHOCKWAVE_DAMAGE) {
                    let (kind, facing) = (a.kind, a.facing);
                    self.beaten(kind, ar, facing, events);
                }
            }
        }
    }

    /// Moves the wassie up to [`POUND_SLIP`] pixels sideways off what its toe is on,
    /// into the gap beside it, if that leaves it clear of rock with nothing under it.
    /// Returns whether it did.
    fn slip_into_gap(&mut self) -> bool {
        let map = self.map();
        let gap = (1..=POUND_SLIP).flat_map(|d| [-d, d]).find_map(|dx| {
            let mut body = self.player.body;
            body.x_fx += dx * FX;
            let clear = !crate::physics::tiles_in(&body.rect()).any(|(tx, ty)| map.tile(tx, ty) == Tile::Solid);
            (clear && !body.standing(&map)).then_some(body)
        });
        if let Some(body) = gap {
            self.player.body = body;
        }
        gap.is_some()
    }

    fn collide(&mut self, events: &mut Events) {
        // The wassie's shots against villains and the boss. Only the few villains awake
        // can be hit: listed once, in slot order, rather than every shot walking every
        // slot. A villain a shot downs is still listed, so each one is checked again.
        let mut threats = [0u8; MAX_ACTORS];
        let mut count = 0;
        for &i in &self.near {
            if self.actors[i as usize].is_threat() {
                threats[count] = i;
                count += 1;
            }
        }
        for s in self.shots.iter_mut().filter(|s| s.active && s.kind.from_player()) {
            let r = s.rect();
            for &i in &threats[..count] {
                let (a, i) = (&mut self.actors[i as usize], i as usize);
                if !a.is_threat() || !r.overlaps(&a.rect()) || s.hits.contains(i) {
                    continue;
                }
                let ar = a.rect();
                // A Bad Cop's riot shield stops a bolt from the front; a charged beam
                // burns through it.
                if !s.kind.pierces() && a.shield_stops(s.vx_fx) {
                    self.fx.spawn(FxKind::Sparks, ar.centre_x() + a.facing * 8, r.centre_y());
                    events.insert(Events::BLOCKED);
                    s.active = false;
                    break;
                }
                self.fx.spawn(FxKind::Impact, r.centre_x(), r.centre_y());
                if a.damage(s.kind.damage()) {
                    self.kills += 1;
                    if let Some(wreck) = a.kind.wreck() {
                        // It goes down where it stood, with a burst of sparks.
                        self.fx.spawn_facing(wreck, ar.centre_x(), ar.bottom(), a.facing < 0);
                        self.fx.spawn(FxKind::Sparks, ar.centre_x(), ar.centre_y());
                    } else {
                        self.fx.spawn(FxKind::Explosion, ar.centre_x(), ar.centre_y());
                    }
                    events.insert(Events::ENEMY_DOWN);
                    if self.level.coins {
                        self.coins += a.kind.bounty();
                        self.fx.spawn(FxKind::CoinPop, ar.centre_x(), ar.y);
                        events.insert(Events::COIN);
                    }
                }
                if s.kind.pierces() {
                    s.hits.insert(i);
                } else {
                    s.active = false;
                    break;
                }
            }
            if s.active && !s.hit_boss && self.boss.vulnerable() && r.overlaps(&self.boss.rect()) {
                self.fx.spawn(FxKind::Impact, r.centre_x(), r.centre_y());
                self.boss.damage(s.kind.damage(), events);
                if s.kind.pierces() {
                    s.hit_boss = true;
                } else {
                    s.active = false;
                }
            }
        }

        let player = self.player.body.rect();
        let mut hurt: Option<(i32, i32, bool)> = None;

        // Plasma rounds, bombs, shockwaves, missiles and cucumbers against the wassie.
        for s in self.shots.iter_mut().filter(|s| s.active && !s.kind.from_player()) {
            let r = s.rect();
            if r.overlaps(&player.inset(1)) && self.player.invuln == 0 {
                hurt = Some((s.kind.damage(), r.centre_x() - s.vx_fx.signum() * 16, s.kind.heavy()));
                s.active = false;
                if matches!(s.kind, ShotKind::Cucumber | ShotKind::MegaCucumber) {
                    self.fx.spawn(FxKind::Splat, r.centre_x(), r.centre_y());
                    if s.kind.heavy() {
                        self.shake = self.shake.max(12);
                    }
                }
            }
        }

        // Touching villains, pickups and checkpoints.
        let mut checkpoint_reached = None;
        // In a forgiving level, a beacon lit before, touched again.
        let mut beacon_back = None;
        let mut at_beacon = false;
        let rest = self.level.rest;
        let mut part_taken = None;
        let mut shocked = false;
        // Villains a Cannonball slam came down on, to be smashed after.
        let mut smashed = [0u8; 8];
        let mut smash_count = 0;
        let power = self.powered();
        let worth = self.level.worth;
        for &slot in &self.near {
            let i = slot as usize;
            let a = &mut self.actors[i];
            if !a.alive || !player.overlaps(&a.rect()) {
                continue;
            }
            // A pickup's marker stands in the tile at its centre, where it was placed.
            let (tx, ty) = (a.rect().centre_x().div_euclid(TILE), a.rect().centre_y().div_euclid(TILE));
            match a.kind {
                ActorKind::Diamond => {
                    a.alive = false;
                    a.killed = true;
                    self.diamonds += worth.of(a.kind, tx, ty);
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    events.insert(Events::PICKUP);
                }
                ActorKind::Emerald => {
                    a.alive = false;
                    a.killed = true;
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    if self.parts & GEAR_SHIELD != 0 {
                        let charge = self.shield as u32 + worth.of(a.kind, tx, ty);
                        self.shield = charge.min(SHIELD_MAX as u32) as u8;
                        self.shield_flash = SHIELD_FLASH / 2;
                    }
                    events.insert(Events::PICKUP);
                }
                ActorKind::Heal => {
                    a.alive = false;
                    a.killed = true;
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    self.player.hp = (self.player.hp + worth.of(a.kind, tx, ty) as i32).min(MAX_HP);
                    events.insert(Events::PICKUP);
                }
                ActorKind::Coin => {
                    a.alive = false;
                    a.killed = true;
                    self.coins += worth.of(a.kind, tx, ty);
                    let r = a.rect();
                    self.fx.spawn(FxKind::CoinPop, r.centre_x(), r.centre_y());
                    events.insert(Events::COIN);
                }
                ActorKind::Part => {
                    a.alive = false;
                    a.killed = true;
                    part_taken = Some(i);
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    events.insert(Events::PART);
                }
                ActorKind::Jetpack => {
                    a.alive = false;
                    a.killed = true;
                    self.parts |= GEAR_JETPACK;
                    self.player.jetpack = true;
                    self.player.hover_fuel = HOVER_FRAMES;
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
                    events.insert(Events::GEAR);
                }
                ActorKind::GearCannonball | ActorKind::GearBass => {
                    a.alive = false;
                    a.killed = true;
                    // The Cannonball works from this very moment, in the air too.
                    self.player.cannonball |= a.kind == ActorKind::GearCannonball;
                    let r = a.rect();
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.centre_y());
                    self.fx.spawn(FxKind::Glint, r.centre_x(), r.y - 8);
                    self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
                    events.insert(Events::GEAR);
                    events.insert(Events::ABILITY);
                }
                ActorKind::Terminal | ActorKind::Npc | ActorKind::Mentor | ActorKind::Portal | ActorKind::Gate | ActorKind::Block(_) | ActorKind::Grid | ActorKind::Door => {}
                // A gas pump fills the plasma shield right back up, again and again.
                ActorKind::Pump => {
                    if self.parts & GEAR_SHIELD != 0 && self.shield < SHIELD_MAX {
                        self.shield = SHIELD_MAX;
                        self.shield_flash = SHIELD_FLASH;
                        a.timer = enemy::PUMP_FILL_FRAMES;
                        let r = a.rect();
                        self.fx.spawn(FxKind::Glint, r.centre_x(), r.y + 6);
                        self.fx.spawn(FxKind::Sparks, player.centre_x(), player.centre_y());
                        events.insert(Events::PUMP);
                    }
                }
                // A live zoo fence: thrown back out the side it came in by, shocked or
                // not, so a wassie still blinking from the last jolt can't slip through.
                ActorKind::Fence if power && !self.player.is_dead() => {
                    let f = a.rect();
                    let body = &mut self.player.body;
                    if player.centre_x() < f.centre_x() {
                        body.x_fx = (f.x - player.w - 1) * FX;
                        body.vx_fx = body.vx_fx.min(0);
                    } else {
                        body.x_fx = (f.right() + 1) * FX;
                        body.vx_fx = body.vx_fx.max(0);
                    }
                    if self.player.invuln == 0 {
                        hurt = Some((SPIKE_DAMAGE, f.centre_x(), true));
                        shocked = true;
                    }
                }
                ActorKind::Checkpoint => {
                    if a.state != enemy::state::LIT {
                        a.state = enemy::state::LIT;
                        checkpoint_reached = Some(i);
                    } else if rest {
                        let tile = beacon_tile(&a.rect());
                        if tile == self.checkpoint {
                            at_beacon = true;
                        } else {
                            beacon_back = Some(tile);
                        }
                    }
                }
                // Only a villain hurts to touch: people (Smolsnip, the Bitcoin Puppet and
                // the rest) are friends, and anything new is harmless until it says
                // otherwise in `is_enemy`.
                _ if !a.is_threat() => {}
                // A Cannonball slam on a villain, or hanging over one: no harm to the
                // wassie, and the villain is done for.
                _ if self.player.pounding() && (self.player.slamming() || player.centre_y() < a.rect().centre_y()) => {
                    if smash_count < smashed.len() {
                        smashed[smash_count] = slot;
                        smash_count += 1;
                    }
                }
                _ => {
                    let falling = self.player.body.vy_fx > 0;
                    let stomp = falling && player.bottom() - a.rect().y <= 8;
                    if stomp {
                        let ar = a.rect();
                        self.fx.spawn(FxKind::Impact, player.centre_x(), player.bottom());
                        if a.damage(2) {
                            self.kills += 1;
                            self.fx.spawn(FxKind::Explosion, ar.centre_x(), ar.centre_y());
                            events.insert(Events::ENEMY_DOWN);
                            if self.level.coins {
                                self.coins += a.kind.bounty();
                                events.insert(Events::COIN);
                            }
                        }
                        self.player.body.vy_fx = STOMP_BOUNCE_FX;
                        // A stomp relights the jetpack, for chaining bounces.
                        self.player.hovering = false;
                        self.player.hover_fuel = HOVER_FRAMES;
                    } else if self.player.invuln == 0 {
                        hurt = Some((a.kind.contact_damage(), a.rect().centre_x(), false));
                    }
                }
            }
        }
        for &i in &smashed[..smash_count] {
            let a = &mut self.actors[i as usize];
            let (kind, r, facing) = (a.kind, a.rect(), a.facing);
            a.destroy();
            self.fx.spawn(FxKind::Impact, r.centre_x(), r.y);
            self.shake = self.shake.max(6);
            self.beaten(kind, r, facing, events);
        }
        if let Some(i) = part_taken {
            let n = self.actors[..i].iter().filter(|a| a.kind == ActorKind::Part).count();
            self.parts |= 1 << (self.level.parts_base as usize + n);
        }
        if let Some(i) = checkpoint_reached {
            self.checkpoint = beacon_tile(&self.actors[i].rect());
            self.checkpoints_lit += 1;
            events.insert(Events::CHECKPOINT);
            if rest {
                self.refill_shield();
            }
        } else if let Some(tile) = beacon_back.filter(|_| !at_beacon) {
            // Quietly: a glint, and it is where the wassie comes back to again.
            self.checkpoint = tile;
            self.fx.spawn(FxKind::Glint, tile.0 * TILE + TILE / 2, tile.1 * TILE - 2 * TILE);
            self.refill_shield();
        }

        if self.player.pounding() && !self.player.is_dead() && self.boss.vulnerable() && player.overlaps(&self.boss.rect()) {
            // A slam on the boss hurts it and throws the wassie back up.
            self.boss.damage(POUND_BOSS_DAMAGE, events);
            self.fx.spawn(FxKind::Impact, player.centre_x(), player.bottom());
            self.shake = self.shake.max(10);
            let p = &mut self.player;
            p.pound = None;
            p.body.vy_fx = POUND_BOUNCE_FX;
            p.grounded = false;
            p.hover_fuel = HOVER_FRAMES;
            p.invuln = p.invuln.max(POUND_BOUNCE_GRACE);
        } else if let Some((damage, heavy)) = self.boss.contact()
            && player.overlaps(&self.boss.hurt_zone())
        {
            hurt = Some((damage, self.boss.rect().centre_x(), heavy));
        }

        if let Some((damage, from_x, heavy)) = hurt
            && self.knock_player(damage, from_x, heavy, events)
            && shocked
        {
            events.insert(Events::SHOCK);
        }
    }

    /// The plasma shield, if the wassie has it, back to full.
    fn refill_shield(&mut self) {
        if self.has_shield() && self.shield < SHIELD_MAX {
            self.shield = SHIELD_MAX;
            self.shield_flash = SHIELD_FLASH;
        }
    }

    #[cfg(test)]
    fn hurt_player(&mut self, damage: i32, from_x: i32, events: &mut Events) {
        self.knock_player(damage, from_x, false, events);
    }

    /// Hurts and throws the wassie unless it is still blinking from the last hit.
    /// Returns whether it was hurt.
    fn knock_player(&mut self, damage: i32, from_x: i32, heavy: bool, events: &mut Events) -> bool {
        if self.god {
            return false;
        }
        if self.shield > 0 && self.player.invuln == 0 && !self.player.is_dead() {
            // The plasma shield soaks it up: a charge gone, no harm done, and a moment's
            // grace so one blast doesn't drain it twice.
            self.shield -= 1;
            self.shield_flash = SHIELD_FLASH;
            self.player.invuln = SHIELD_INVULN;
            let r = self.player.body.rect();
            let side = if from_x < r.centre_x() { -1 } else { 1 };
            self.fx.spawn(FxKind::Sparks, r.centre_x() + side * 14, r.centre_y());
            events.insert(Events::SHIELD);
            return true;
        }
        if !self.player.knocked(self.difficulty.damage(damage), from_x, heavy) {
            return false;
        }
        let r = self.player.body.rect();
        self.fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
        events.insert(Events::HIT);
        if self.player.hp <= 0 {
            self.die(DEATH_FRAMES, events);
        }
        true
    }

    /// A knocked-out wassie under gravity: it keeps the knockback's arc, skids to a
    /// stop once down, and stays inside a closed arena. Whether it is down: on the
    /// floor, or out of the bottom of the level.
    fn fall_out(&mut self, events: &mut Events) -> bool {
        let level = self.level;
        let p = &mut self.player;
        if p.body.rect().y > level.px_height() {
            return true;
        }
        let was_down = p.grounded;
        let body = &mut p.body;
        body.vy_fx = (body.vy_fx + GRAVITY_FX).min(MAX_FALL_FX);
        if was_down {
            body.vx_fx = crate::player::approach(body.vx_fx, 0, DEAD_SKID_FX);
        }
        let contacts = body.step(&Map { level, blocks: &self.blocks, wagons: &self.wagons });
        if self.arena && body.x() < self.boss.arena.0 {
            body.x_fx = self.boss.arena.0 * FX;
            body.vx_fx = 0;
        }
        p.grounded = contacts.ground;
        if p.grounded && !was_down {
            let r = p.body.rect();
            self.fx.spawn(FxKind::Kick, r.centre_x(), r.bottom() - 3);
            self.shake = self.shake.max(4);
            events.insert(Events::LAND);
        }
        p.grounded
    }

    fn die(&mut self, frames: u16, events: &mut Events) {
        self.player.hp = self.player.hp.max(0);
        self.player.state = PlayerState::Dead;
        self.player.dead_timer = frames;
        self.player.pound = None;
        // Keep the knockback: the body is thrown, then falls. A grounded death still
        // pops up off the floor and lands again.
        self.player.grounded = false;
        self.player.body.vx_fx = self.player.body.vx_fx.clamp(-2 * FX, 2 * FX);
        let r = self.player.body.rect();
        self.fx.spawn(FxKind::Explosion, r.centre_x(), r.centre_y());
        self.shake = self.shake.max(6);
        events.insert(Events::DIE);
    }

    fn hazards(&mut self, events: &mut Events) {
        let r = self.player.body.rect();
        // Studio levels have no timed electric fences, and looking for them walks down
        // the player's columns to the ground every frame.
        let live = !self.level.studio && fence_state(self.frames) == 2;
        if let Some((x0, x1)) = live.then(|| self.level.fence_hit(r.x, r.y, r.w, r.h)).flatten().filter(|_| !self.player.is_dead()) {
            // Thrown back out the side it came in by, shocked or not: a wassie still
            // blinking from the last jolt can't slip through either.
            let mid = (x0 + x1) / 2;
            let body = &mut self.player.body;
            if r.centre_x() < mid {
                body.x_fx = (x0 - r.w - 1) * FX;
                body.vx_fx = body.vx_fx.min(0);
            } else {
                body.x_fx = (x1 + 1) * FX;
                body.vx_fx = body.vx_fx.max(0);
            }
            if self.knock_player(SPIKE_DAMAGE, mid, true, events) {
                events.insert(Events::SHOCK);
            }
        }
        // The current coming on, heard only with a fence in view.
        let switched_on = live && self.frames > 0 && fence_state(self.frames - 1) != 2;
        if switched_on && self.level.fence_between(self.camera_x, self.camera_x + SCREEN_W) {
            events.insert(Events::FENCE_ON);
        }
        let r = self.player.body.rect();
        let drowned = !self.player.is_dead() && self.level.water_hit(r.x, r.y, r.w, r.h);
        if drowned {
            self.fx.spawn(FxKind::Kick, r.centre_x(), r.bottom() - 4);
            events.insert(Events::SPLASH);
        }
        if (r.y > self.level.px_height() || drowned) && !self.player.is_dead() {
            if !self.god {
                self.player.hp -= self.difficulty.damage(PIT_DAMAGE);
            }
            events.insert(Events::HIT);
            // Out of the pit at the checkpoint with what health is left, or knocked out.
            let frames = if self.player.hp > 0 { PIT_FRAMES } else { DEATH_FRAMES };
            self.die(frames, events);
        }
    }

    /// Where a fresh wassie stands at the last checkpoint: its centre x and feet.
    pub fn start_feet(&self) -> (i32, i32) {
        let (tx, ty) = self.checkpoint;
        let r = Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H).rect();
        (r.centre_x(), r.bottom())
    }

    /// A fresh wassie at full health on the last checkpoint.
    pub fn reset_player(&mut self) {
        self.place_player(MAX_HP);
    }

    /// A fresh wassie with `hp`, standing on the last checkpoint.
    fn place_player(&mut self, hp: i32) {
        let (tx, ty) = self.checkpoint;
        self.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        self.player.hp = hp;
        self.player.jetpack = self.has_jetpack();
        self.player.cannonball = self.has_pound();
    }

    /// Back to the last checkpoint. A knockout restores full health; a pit keeps what
    /// was left. Living villains return to their posts, and wagons go where their
    /// channels want them. A forgiving level puts its blocks back too (but not lasting
    /// ones that broke), and refills the plasma shield.
    fn respawn(&mut self, events: &mut Events) {
        let hp = if self.player.hp > 0 { self.player.hp } else { MAX_HP };
        self.place_player(hp);
        self.player.invuln = crate::player::INVULN_FRAMES;
        self.grid_pass = None;
        self.passage = None;
        for a in self.actors[..self.used].iter_mut() {
            a.reset();
        }
        if self.level.rest {
            self.flush_homes();
            for b in 0..self.blocks.len() {
                if !self.cell_opened(b) && !self.lasting_broken(b) {
                    self.revive_block(b);
                }
            }
            // Any left over a cell that stays open come down at once.
            self.blocks.settle(self.level);
            self.refill_shield();
        }
        // Blocks that aren't put back stay where they fell.
        self.place_blocks();
        self.settle_rig();
        self.shots = [Shot::EMPTY; MAX_SHOTS];
        self.fx.clear();
        self.walk_in = false;
        if self.arena {
            self.arena = false;
            self.talk_due = false;
            self.boss.reset();
        }
        self.snap_camera();
        events.insert(Events::RESPAWN);
    }
}

#[cfg(test)]
mod gear_tests;
#[cfg(test)]
mod rig_tests;

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{boss::BossState, enemy::state};
    use crate::player::Player;

    static RANGE: Level = Level {
        rows: &[
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "....................................................................",
            "...P.....o..+.....C.........b.....................^^...........s....",
            "#############################...#########################.#########",
            "#############################...#########################.#########",
            "#############################...#########################.#########",
            "#############################...#########################.#########",
        ],
        ..Level::BASE
    };

    fn world() -> World {
        let mut w = World::with_level(&RANGE, 0, Difficulty::Normal);
        w.step(&Input::default());
        w
    }

    fn hold(w: &mut World, keys: u16, frames: usize) -> Events {
        let mut events = Events::default();
        for _ in 0..frames {
            events.insert(w.step(&Input::from_keys(keys, keys)));
        }
        events
    }

    /// Presses `keys` (on top of `before`, held from the frame before) and holds them.
    fn press(w: &mut World, keys: u16, before: u16, frames: usize) -> Events {
        let mut events = w.step(&Input::from_keys(keys, before));
        events.insert(hold(w, keys, frames.saturating_sub(1)));
        events
    }

    fn tap(w: &mut World, keys: u16) -> Events {
        let events = w.step(&Input::from_keys(keys, 0));
        w.step(&Input::default());
        events
    }

    #[test]
    fn a_resumed_run_starts_at_its_beacon_with_whats_behind_it_gone() {
        let mut w = world();
        w.pick_up(&Progress {
            checkpoint: Some((18, 15)),
            beacons: 1,
            diamonds: 1,
            kills: 2,
            ..Progress::default()
        });
        assert_eq!(w.player.body.rect().centre_x().div_euclid(TILE), 18);
        assert_eq!(w.player.hp, MAX_HP);
        assert_eq!((w.checkpoints_lit, w.diamonds, w.kills), (1, 1, 2));
        let of = |kind| w.actors.iter().find(|a| a.kind == kind).unwrap();
        assert!(of(ActorKind::Diamond).killed && of(ActorKind::Heal).killed);
        assert_eq!(of(ActorKind::Checkpoint).state, state::LIT);
        assert!(of(ActorKind::Sentry).alive, "villains ahead of the beacon stay");
    }

    #[test]
    fn collects_sats_and_heals_and_lights_checkpoints() {
        let mut w = world();
        w.god = true;
        w.player.hp = 3;
        let events = hold(&mut w, keys::RIGHT, 120);
        assert!(events.contains(Events::PICKUP));
        assert!(events.contains(Events::CHECKPOINT));
        assert_eq!(w.diamonds, 1);
        assert_eq!(w.player.hp, 3 + HEAL_AMOUNT);
        assert_eq!(w.checkpoints_lit, 1);
        assert_eq!(w.checkpoint, (18, 15));
        assert!(w.actors.iter().any(|a| a.kind == ActorKind::Checkpoint && a.state == state::LIT));
    }

    /// A level whose pickups are worth what its studio says: a diamond is worth 5, a coin 2,
    /// a heal 1, and the second diamond was placed with a value of 9 of its own.
    static DEAR: Level = Level {
        rows: &[
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "...P.....o..+..o..$.....................",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
        ],
        worth: &crate::level::Worth { diamond: 5, coin: 2, heal: 1, emerald: 1, placed: &[(15, 15, 9)] },
        ..Level::BASE
    };

    #[test]
    fn pickups_pay_what_the_level_says_they_are_worth() {
        let mut w = World::with_level(&DEAR, 0, Difficulty::Normal);
        w.step(&Input::default());
        w.god = true;
        w.player.hp = 3;
        let events = hold(&mut w, keys::RIGHT, 120);
        assert!(events.contains(Events::PICKUP) && events.contains(Events::COIN));
        assert_eq!(w.diamonds, 5 + 9, "a diamond is worth 5, the one placed with its own value 9");
        assert_eq!(w.coins, 2);
        assert_eq!(w.player.hp, 3 + 1, "a heal gives back one heart here");
    }

    #[test]
    fn a_levels_drawn_in_code_pay_one_and_the_heal_amount() {
        let mut w = world();
        w.god = true;
        w.player.hp = 3;
        hold(&mut w, keys::RIGHT, 120);
        assert_eq!((w.diamonds, w.player.hp), (1, 3 + HEAL_AMOUNT));
    }

    #[test]
    fn camera_follows_and_clamps() {
        let mut w = world();
        assert_eq!(w.camera_x, 0);
        w.god = true;
        hold(&mut w, keys::RIGHT, 200);
        let centre = w.player.body.rect().centre_x();
        assert!(w.camera_x > 0);
        assert!((CAMERA_BAND.0..=CAMERA_BAND.1).contains(&(centre - w.camera_x)));
        hold(&mut w, keys::LEFT, 400);
        assert_eq!(w.camera_x, 0);
    }

    #[test]
    fn bolts_fire_with_a_cooldown_and_a_cap() {
        let mut w = world();
        assert!(tap(&mut w, keys::B).contains(Events::SHOOT));
        assert!(!tap(&mut w, keys::B).contains(Events::SHOOT), "cooling down");
        hold(&mut w, 0, FIRE_COOLDOWN as usize);
        assert!(tap(&mut w, keys::B).contains(Events::SHOOT));
        assert_eq!(w.player_shots(), 2);
        let bolt = w.shots.iter().find(|s| s.active).unwrap();
        assert!(bolt.vx_fx > 0, "fires the way the wassie faces");
    }

    #[test]
    fn up_aims_the_blaster_skyward() {
        let mut w = world();
        tap(&mut w, keys::UP | keys::B);
        let bolt = w.shots.iter().find(|s| s.active).unwrap();
        assert_eq!(bolt.vx_fx, 0);
        assert!(bolt.vy_fx < 0);
    }

    #[test]
    fn up_and_forward_fires_diagonally_at_the_same_speed() {
        let mut w = world();
        tap(&mut w, keys::UP | keys::RIGHT | keys::B);
        let bolt = w.shots.iter().find(|s| s.active).unwrap();
        assert!(bolt.vx_fx > 0 && bolt.vy_fx < 0);
        assert_eq!(bolt.vx_fx, -bolt.vy_fx);
        let speed_sq = 2 * bolt.vx_fx * bolt.vx_fx;
        assert!((speed_sq - BOLT_FX * BOLT_FX).abs() < BOLT_FX * BOLT_FX / 50, "{speed_sq}");
        let (w_, h) = (bolt.rect().w, bolt.rect().h);
        assert_eq!(w_, h, "diagonal lasers have a square hitbox");
    }

    #[test]
    fn down_aims_fire_from_the_air() {
        let mut w = world();
        tap(&mut w, keys::A);
        w.step(&Input::from_keys(keys::DOWN | keys::LEFT | keys::B, 0));
        let bolt = w.shots.iter().find(|s| s.active).unwrap();
        assert!(bolt.vx_fx < 0 && bolt.vy_fx > 0, "down and back the way it faces");
    }

    #[test]
    fn down_aims_fire_from_the_ground() {
        let mut w = world();
        hold(&mut w, 0, 5);
        assert!(w.player.grounded);
        let events = w.step(&Input::from_keys(keys::DOWN | keys::B, keys::DOWN));
        assert!(events.contains(Events::SHOOT), "standing, the blaster fires straight down");
        assert_eq!(w.player.aim, crate::player::Aim::Down);
    }

    #[test]
    fn hovering_leaves_a_trail_of_exhaust() {
        let mut w = world();
        tap(&mut w, keys::A);
        let mut puffs = 0;
        for _ in 0..60 {
            w.step(&Input::from_keys(keys::A, keys::A));
            puffs += w.fx.active().filter(|f| f.kind == FxKind::Puff && f.age == 0).count();
        }
        assert!(puffs >= 4, "{puffs} puffs");
    }

    #[test]
    fn stomping_refuels_the_jetpack() {
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        let r = w.actors[sentry].rect();
        w.actors[sentry].awake = true;
        w.player.hover_fuel = 0;
        w.player.body.x_fx = r.x * FX;
        w.player.body.y_fx = (r.y - PLAYER_H + 4) * FX;
        w.player.body.vy_fx = 2 * FX;
        w.collide(&mut Events::default());
        assert_eq!(w.player.hover_fuel, HOVER_FRAMES);
    }

    #[test]
    fn holding_b_charges_a_piercing_beam() {
        let mut w = world();
        hold(&mut w, keys::B, CHARGE_FRAMES as usize + 5);
        let events = w.step(&Input::from_keys(0, keys::B));
        assert!(events.contains(Events::BEAM));
        assert!(w.shots.iter().any(|s| s.active && s.kind == ShotKind::Beam));
        assert_eq!(w.player.charge, 0);
    }

    #[test]
    fn sentry_is_shot_down_and_counts() {
        let mut w = world();
        w.god = true;
        // Walk up to the sentry and keep firing.
        let mut events = Events::default();
        for i in 0..400 {
            let keys = if w.player.body.x() < 170 { keys::RIGHT } else { 0 };
            let fire = if i % 2 == 0 { keys::B } else { 0 };
            events.insert(w.step(&Input::from_keys(keys | fire, if fire == 0 { keys::B } else { 0 })));
        }
        assert!(events.contains(Events::ENEMY_DOWN));
        assert_eq!(w.kills, 1);
        assert_eq!(w.score(), w.diamonds * 10 + 50);
    }

    #[test]
    fn a_beaten_sentry_leaves_a_wreck_facing_its_way() {
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        w.actors[sentry].awake = true;
        w.actors[sentry].hp = 1;
        w.actors[sentry].facing = -1;
        let r = w.actors[sentry].rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), FX, 0);
        w.collide(&mut Events::default());
        let wreck = w.fx.active().find(|f| f.kind == FxKind::Wreck).expect("a wreck");
        assert_eq!((wreck.x, wreck.y, wreck.flip), (r.centre_x(), r.bottom(), true));
        assert!(w.fx.active().all(|f| f.kind != FxKind::Explosion));
    }

    #[test]
    fn sentry_fires_from_its_cannon_then_recoils() {
        use crate::enemy::{SENTRY_MUZZLE, SENTRY_RECOIL_FRAMES, state};
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        let a = &mut w.actors[sentry];
        a.awake = true;
        a.state = state::AIM;
        a.timer = 1;
        a.facing = -1;
        w.player.body.x_fx = (a.rect().x - 60) * FX;
        w.step(&Input::default());
        let a = w.actors[sentry];
        assert_eq!(a.state, state::RECOIL);
        let shot = w.shots.iter().find(|s| s.active && s.kind == ShotKind::Bullet).expect("a plasma round");
        let (r, sr) = (a.rect(), shot.rect());
        assert!((sr.centre_x() - (r.centre_x() - SENTRY_MUZZLE.0)).abs() <= 2, "{sr:?} from {r:?}");
        assert_eq!(sr.centre_y(), r.bottom() - SENTRY_MUZZLE.1);
        let x = a.body.x();
        for _ in 0..SENTRY_RECOIL_FRAMES {
            w.step(&Input::default());
        }
        assert_eq!(w.actors[sentry].body.x(), x, "stands still while recoiling");
        assert_eq!(w.actors[sentry].state, state::IDLE);
    }

    #[test]
    fn beam_hits_each_enemy_once() {
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        w.actors[sentry].awake = true;
        w.actors[sentry].hp = 10;
        let r = w.actors[sentry].rect();
        shot::spawn(&mut w.shots, ShotKind::Beam, r.x - 30, r.centre_y(), 0, 0);
        let beam = w.shots.iter().position(|s| s.active).unwrap();
        w.shots[beam].vx_fx = FX;
        for _ in 0..40 {
            let mut events = Events::default();
            w.collide(&mut events);
            for s in w.shots.iter_mut().filter(|s| s.active) {
                s.x_fx += s.vx_fx;
            }
        }
        assert_eq!(w.actors[sentry].hp, 10 - ShotKind::Beam.damage());
    }

    #[test]
    fn stomping_bounces_and_damages() {
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        let r = w.actors[sentry].rect();
        w.actors[sentry].awake = true;
        w.player.body.x_fx = r.x * FX;
        w.player.body.y_fx = (r.y - PLAYER_H + 4) * FX;
        w.player.body.vy_fx = 2 * FX;
        let mut events = Events::default();
        w.collide(&mut events);
        assert_eq!(w.actors[sentry].hp, ActorKind::Sentry.max_hp() - 2);
        assert_eq!(w.player.body.vy_fx, STOMP_BOUNCE_FX);
        assert_eq!(w.player.hp, MAX_HP);
    }

    #[test]
    fn spikes_hurt_and_difficulty_scales_damage() {
        for (difficulty, expected) in [
            (Difficulty::Chill, MAX_HP - 1),
            (Difficulty::Normal, MAX_HP - 2),
            (Difficulty::Degen, MAX_HP - 4),
        ] {
            let mut w = World::with_level(&RANGE, 0, difficulty);
            w.player.body.x_fx = 51 * TILE * FX;
            w.frames = FENCE_CYCLE - FENCE_LIVE;
            let events = w.step(&Input::default());
            assert!(events.contains(Events::HIT), "{difficulty:?}");
            assert_eq!(w.player.hp, expected, "{difficulty:?}");
        }
    }

    #[test]
    fn live_fence_is_a_wall_up_to_the_sky() {
        let mut w = World::with_level(&RANGE, 0, Difficulty::Normal);
        w.frames = FENCE_CYCLE - FENCE_LIVE;
        // High above the emitters, well over any jump: still in the curtain.
        w.player.body.x_fx = (50 * TILE) * FX;
        w.player.body.y_fx = 2 * TILE * FX;
        let events = w.step(&Input::default());
        assert!(events.contains(Events::HIT));
        let r = w.player.body.rect();
        assert!(r.right() <= 50 * TILE, "thrown back out the left: {r:?}");
        // Still blinking from the jolt, it can't slip through either.
        assert!(w.player.invuln > 0);
        for _ in 0..30 {
            w.player.body.x_fx = (50 * TILE - PLAYER_W + 2) * FX;
            w.player.body.vx_fx = 2 * FX;
            w.step(&Input::default());
            assert!(w.player.body.rect().right() <= 50 * TILE);
        }
    }

    #[test]
    fn fences_coming_on_are_heard_only_in_view_and_a_shock_is_its_own_sound() {
        // In view: the emitters at tile 50 are on screen from the start of RANGE.
        let mut w = World::with_level(&RANGE, 0, Difficulty::Normal);
        w.player.body.x_fx = 40 * TILE * FX;
        w.snap_camera();
        w.frames = FENCE_CYCLE - FENCE_LIVE - 1;
        let on = w.step(&Input::default());
        assert!(on.contains(Events::FENCE_ON));
        assert!(!w.step(&Input::default()).contains(Events::FENCE_ON), "once, as they switch");
        // Out of view: silent.
        let mut far = World::with_level(&RANGE, 0, Difficulty::Normal);
        far.frames = FENCE_CYCLE - FENCE_LIVE - 1;
        assert!(!far.step(&Input::default()).contains(Events::FENCE_ON));
        // Walking into the live curtain: a shock, but not again while still blinking.
        w.player.body.x_fx = (50 * TILE - PLAYER_W) * FX;
        w.player.body.vx_fx = 2 * FX;
        let shocked = w.step(&Input::default());
        assert!(shocked.contains(Events::SHOCK) && shocked.contains(Events::HIT));
        w.player.body.x_fx = (50 * TILE - PLAYER_W + 2) * FX;
        assert!(!w.step(&Input::default()).contains(Events::SHOCK));
    }

    #[test]
    fn fence_curtain_stops_at_rock() {
        assert_eq!(RANGE.fence_top(50, 15), 0);
        assert_eq!(RANGE.fence_hit(50 * TILE, 3 * TILE, 8, 8), Some((50 * TILE, 52 * TILE)));
        assert_eq!(RANGE.fence_hit(48 * TILE, 3 * TILE, 8, 8), None);
        // Inside the rock under the emitters: no curtain.
        assert_eq!(RANGE.fence_hit(50 * TILE, 17 * TILE, 8, 8), None);
    }

    #[test]
    fn dead_fences_are_harmless() {
        let mut w = World::with_level(&RANGE, 0, Difficulty::Normal);
        w.player.body.x_fx = 51 * TILE * FX;
        w.frames = 0;
        let events = w.step(&Input::default());
        assert!(!events.contains(Events::HIT));
        assert_eq!(w.player.hp, MAX_HP);
    }

    #[test]
    fn pit_costs_health_and_respawns_at_checkpoint() {
        let mut w = world();
        for a in w.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
            a.alive = false;
            a.killed = true;
        }
        w.checkpoint = (18, 15);
        w.player.body.x_fx = 30 * TILE * FX;
        let mut events = Events::default();
        for _ in 0..120 {
            events.insert(w.step(&Input::default()));
        }
        assert!(events.contains(Events::RESPAWN));
        assert_eq!(w.player.hp, MAX_HP - PIT_DAMAGE);
        assert_eq!(w.player.body.rect().centre_x().div_euclid(TILE), 18);
    }

    #[test]
    fn knockout_respawns_with_full_health_and_resets_villains() {
        let mut w = world();
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        w.actors[sentry].awake = true;
        w.actors[sentry].body.x_fx += 40 * FX;
        w.player.hp = 1;
        let mut events = Events::default();
        w.hurt_player(2, 0, &mut events);
        assert!(events.contains(Events::DIE));
        assert!(w.player.is_dead());
        // The knockback pops the body up; it comes down before the count runs out.
        let respawned = (0..DEATH_FRAMES as usize + 30).any(|_| w.step(&Input::default()).contains(Events::RESPAWN));
        assert!(respawned);
        assert_eq!(w.player.hp, MAX_HP);
        assert!(!w.actors[sentry].awake);
        assert_eq!(w.actors[sentry].body.x(), w.actors[sentry].home.0);
    }

    #[test]
    fn a_wassie_knocked_out_in_the_air_falls_to_the_floor_first() {
        let mut w = world();
        let floor = w.player.body.y();
        w.player.body.y_fx -= 40 * FX;
        w.player.grounded = false;
        w.player.hp = 1;
        w.hurt_player(2, 0, &mut Events::default());
        assert!(w.player.is_dead());
        let mut landed_at = None;
        for i in 0..DEATH_FRAMES as usize {
            let events = w.step(&Input::default());
            assert!(!events.contains(Events::RESPAWN), "respawned in the air");
            if w.player.grounded {
                landed_at.get_or_insert(i);
            }
        }
        let landed_at = landed_at.expect("never came down");
        assert_eq!(w.player.body.y(), floor, "lying on the floor");
        assert!(landed_at > 10, "the fall took {landed_at} frames");
        // Down, the knockout runs its full count.
        let events = hold(&mut w, 0, landed_at + 2);
        assert!(events.contains(Events::RESPAWN));
    }

    #[test]
    fn god_mode_ignores_damage() {
        let mut w = world();
        w.god = true;
        let mut events = Events::default();
        w.hurt_player(5, 0, &mut events);
        assert_eq!(w.player.hp, MAX_HP);
    }

    #[test]
    fn difficulty_cycles() {
        for d in Difficulty::ALL {
            assert_eq!(d.next().previous(), d);
            assert_eq!(Difficulty::from_u8(d as u8), Some(d));
        }
        assert!(Difficulty::Degen.fire_interval(90) < Difficulty::Chill.fire_interval(90));
    }

    #[test]
    fn levels_without_a_boss_never_lock() {
        let mut w = world();
        assert!(!w.boss.present);
        assert_eq!(w.boss.state, BossState::Asleep);
        w.god = true;
        hold(&mut w, keys::RIGHT, 600);
        assert!(!w.arena);
    }

    #[test]
    fn hits_and_pickups_leave_effects() {
        let mut w = world();
        w.god = true;
        hold(&mut w, keys::RIGHT, 50);
        assert!(w.fx.active().any(|f| f.kind == FxKind::Glint) || w.diamonds > 0);
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        w.actors[sentry].awake = true;
        let r = w.actors[sentry].rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), 0, 0);
        let mut events = Events::default();
        w.collide(&mut events);
        assert!(w.fx.active().any(|f| f.kind == FxKind::Impact));
    }

    #[test]
    fn only_big_moments_shake_the_screen() {
        let mut w = world();
        tap(&mut w, keys::B);
        assert_eq!(w.shake, 0, "an ordinary bolt does not shake");
        assert!(w.kick > 0, "but it gives the screen a light jolt");
        hold(&mut w, 0, KICK_FRAMES as usize);
        assert_eq!(w.kick, 0, "which settles at once");
        hold(&mut w, 0, 20);
        hold(&mut w, keys::B, CHARGE_FRAMES as usize + 1);
        w.step(&Input::from_keys(0, keys::B));
        assert!(w.shake > 0, "a charged beam does");
    }

    /// The Trenches, with the wassie placed at tile `tx` on the floor and no villains.
    /// The Trenches with their bots gone and the wassie on the street storey's floor
    /// at column `tx`.
    fn trenches_at(tx: i32) -> World {
        trenches_on(tx, 39)
    }

    /// The Trenches with their bots gone and the wassie's feet in row `ty`.
    fn trenches_on(tx: i32, ty: i32) -> World {
        let mut w = World::new(1, Difficulty::Normal);
        for a in w.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
            a.alive = false;
            a.killed = true;
        }
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        w
    }

    #[test]
    fn guard_fires_a_burst_of_three_from_its_gun_then_holds_its_aim() {
        use crate::enemy::{GUARD_BURST_GAP, GUARD_MUZZLE, GUARD_RECOIL_FRAMES, state};
        let mut w = trenches_at(6);
        let guard = w.actors.iter().position(|a| a.kind == ActorKind::Guard).unwrap();
        let a = &mut w.actors[guard];
        a.alive = true;
        a.killed = false;
        a.awake = true;
        a.state = state::AIM;
        a.timer = 1;
        a.facing = 1;
        let r = a.rect();
        // Behind its back, so the burst flies clear, and close enough to keep it awake.
        w.player.body.x_fx = (r.x - 60) * FX;
        w.player.body.y_fx = (r.bottom() - PLAYER_H) * FX;
        w.snap_camera();
        w.god = true;
        let mut shots = 0;
        for _ in 0..(2 + 3 * GUARD_BURST_GAP as usize) {
            w.step(&Input::default());
            let fired = w.shots.iter().filter(|s| s.active && s.kind == ShotKind::Bullet).count();
            if fired > shots {
                let s = w.shots.iter().filter(|s| s.active && s.kind == ShotKind::Bullet).last().unwrap().rect();
                let r = w.actors[guard].rect();
                assert_eq!(s.centre_y(), r.bottom() - GUARD_MUZZLE.1);
                assert!((s.centre_x() - (r.centre_x() + GUARD_MUZZLE.0)).abs() <= 2, "{s:?} from {r:?}");
            }
            shots = shots.max(fired);
        }
        assert_eq!(shots, 3);
        assert_eq!(w.actors[guard].state, state::RECOIL);
        for _ in 0..GUARD_RECOIL_FRAMES {
            w.step(&Input::default());
        }
        assert_eq!(w.actors[guard].state, state::IDLE);
    }

    #[test]
    fn a_beaten_guard_leaves_a_ninja_wreck() {
        let mut w = trenches_at(6);
        let guard = w.actors.iter().position(|a| a.kind == ActorKind::Guard).unwrap();
        let a = &mut w.actors[guard];
        (a.alive, a.killed, a.awake, a.hp, a.facing) = (true, false, true, 1, 1);
        let r = a.rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), FX, 0);
        look_at(&mut w, guard);
        w.collide(&mut Events::default());
        let wreck = w.fx.active().find(|f| f.kind == FxKind::NinjaWreck).expect("a wreck");
        assert_eq!((wreck.x, wreck.y, wreck.flip), (r.centre_x(), r.bottom(), false));
    }

    #[test]
    fn coins_are_their_own_currency_and_bots_pay_bounties() {
        let mut w = trenches_at(6);
        hold(&mut w, keys::RIGHT, 40);
        assert!(w.coins >= 3, "picked up the street's first coins: {}", w.coins);
        assert_eq!(w.diamonds, 0, "coins never count as diamonds");
        let sentry = w.actors.iter().position(|a| a.kind == ActorKind::Sentry).unwrap();
        w.actors[sentry] = Actor::spawn(ActorKind::Sentry, 10, 39);
        w.actors[sentry].awake = true;
        let before = w.coins;
        let r = w.actors[sentry].rect();
        look_at(&mut w, sentry);
        for _ in 0..3 {
            shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), 0, 0);
            w.collide(&mut Events::default());
        }
        assert_eq!(w.coins, before + ActorKind::Sentry.bounty());
    }

    #[test]
    fn the_elevator_needs_the_breaker_in_the_sewers_then_rides_up_the_tower() {
        let level = levels::get(1);
        let (car_x, car_y) = level.find(b'L').unwrap();
        let mut w = trenches_on(car_x + 1, car_y);
        let lift = w.lift.unwrap();
        assert_eq!(lift.state, LiftState::Dark);
        assert!(w.lift_unpowered(), "the car says it has no power");
        assert!(w.up_prompt().is_none(), "and Up does nothing at it");
        assert!(!tap(&mut w, keys::UP).contains(Events::POWER));
        assert_eq!(w.lift.unwrap().state, LiftState::Dark);

        // Down in the sewers, Up at the breaker brings the power up.
        let (bx, by) = level.find(b'E').unwrap();
        w.player = Player::new(Body::standing_on_tile(bx, by, PLAYER_W, PLAYER_H));
        w.snap_camera();
        hold(&mut w, 0, 4);
        assert!(w.up_prompt().is_some());
        assert!(tap(&mut w, keys::UP).contains(Events::POWER));
        let events = hold(&mut w, 0, (LIFT_POWER_FRAMES + LIFT_DOOR_FRAMES + 4) as usize);
        assert!(!events.contains(Events::LIFT), "its doors aren't heard from the sewers");
        assert_eq!(w.lift.unwrap().state, LiftState::Open);

        // Back at the car, in and Up.
        w.player = Player::new(Body::standing_on_tile(car_x - 2, car_y, PLAYER_W, PLAYER_H));
        w.snap_camera();
        assert!(!w.lift_unpowered());
        let car = lift.car.0 + LIFT_W / 2;
        while w.player.body.rect().centre_x() < car - 2 {
            w.step(&Input::from_keys(keys::RIGHT, keys::RIGHT));
        }
        hold(&mut w, 0, 20);
        tap(&mut w, keys::UP);
        assert!(w.lift.unwrap().riding());
        hold(&mut w, keys::RIGHT, (LIFT_DOOR_FRAMES * 2 + LIFT_RIDE_FRAMES + 4) as usize);
        assert_eq!(w.lift.unwrap().state, LiftState::Done);
        let r = w.player.body.rect();
        assert!(r.bottom() <= lift.dest.1 && r.x >= lift.dest.0 - TILE, "stepped out at the top: {r:?}");
        assert!(w.camera_y < SCREEN_H, "the camera went up the tower with it: {}", w.camera_y);
    }

    /// A one-screen test floor: a terminal beside a car, and one off by itself.
    static LOBBY: Level = Level {
        rows: &[
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "............................................................",
            "..P.................E...L........................#...l......",
            "############################################################",
            "############################################################",
            "############################################################",
            "############################################################",
        ],
        ..Level::BASE
    };

    #[test]
    fn up_at_the_dark_elevator_calls_it_when_its_terminal_stands_by() {
        let mut w = World::with_level(&LOBBY, 0, Difficulty::Normal);
        let car = w.lift.unwrap().car;
        w.player = Player::new(Body::standing_on_tile(car.0 / TILE + 1, 15, PLAYER_W, PLAYER_H));
        hold(&mut w, 0, 10);
        assert!(!w.lift_unpowered());
        assert!(w.up_prompt().is_some(), "the dark car shows the Up bubble too");
        let events = tap(&mut w, keys::UP);
        assert!(events.contains(Events::POWER), "its call button powers it");
        assert_eq!(w.lift.unwrap().state, LiftState::Powering);

        let mut w = World::with_level(&LOBBY, 0, Difficulty::Normal);
        let terminal = LOBBY.find(b'E').unwrap();
        w.player = Player::new(Body::standing_on_tile(terminal.0, 15, PLAYER_W, PLAYER_H));
        w.player.body.x_fx += 12 * FX;
        hold(&mut w, 0, 10);
        assert!(w.up_prompt().is_some(), "a step to the side of the kiosk still reaches it");
        assert!(tap(&mut w, keys::UP).contains(Events::POWER));
    }

    #[test]
    fn plasma_cells_are_found_once_per_file() {
        let level = levels::get(1);
        let (tx, ty) = level.find(b'p').unwrap();
        let mut w = trenches_at(tx);
        w.player.body.y_fx = (ty * TILE - 10) * FX;
        let mut events = Events::default();
        w.collide(&mut events);
        assert!(events.contains(Events::PART));
        assert_eq!(w.parts, 1 << level.parts_base);
        assert_eq!(w.parts_here(), (3, 1));
        // A new visit with the cell owned doesn't show it again.
        let mut again = World::new(1, Difficulty::Normal);
        again.own_parts(w.parts);
        let first = again.actors.iter().find(|a| a.kind == ActorKind::Part).unwrap();
        assert!(!first.alive);
        assert_eq!(again.parts_here(), (3, 1));
    }

    #[test]
    fn heavy_hits_knock_the_wassie_much_further() {
        let mut light = trenches_at(20);
        let mut heavy = trenches_at(20);
        let x = light.player.body.rect().centre_x() + 10;
        light.knock_player(1, x, false, &mut Events::default());
        heavy.knock_player(1, x, true, &mut Events::default());
        assert!(heavy.player.body.vx_fx < light.player.body.vx_fx * 2, "away to the left, harder");
        assert!(heavy.player.hurt > light.player.hurt);
    }

    #[test]
    fn a_fall_after_the_ride_respawns_upstairs() {
        let level = levels::get(1);
        let (car_x, car_y) = level.find(b'L').unwrap();
        let mut w = trenches_on(car_x, car_y);
        let beacon = level.markers().find(|m| m.0 == b'C' && m.2 > car_y - 4).unwrap();
        w.checkpoint = (beacon.1, beacon.2);
        let mut lift = w.lift.unwrap();
        lift.state = LiftState::Open;
        w.lift = Some(lift);
        tap(&mut w, keys::UP);
        hold(&mut w, 0, (LIFT_DOOR_FRAMES * 2 + LIFT_RIDE_FRAMES + 4) as usize);
        assert_eq!(w.lift.unwrap().state, LiftState::Done);
        w.player.hp = 1;
        w.player.invuln = 0;
        w.hurt_player(2, 0, &mut Events::default());
        hold(&mut w, 0, DEATH_FRAMES as usize + 40);
        let r = w.player.body.rect();
        assert!(r.bottom() <= lift.dest.1, "back up the tower, not under the lift: {r:?}");
        assert_eq!(w.lift.unwrap().state, LiftState::Done);
    }

    #[test]
    fn a_resumed_trenches_run_finds_the_lift_as_it_left_it() {
        let level = levels::get(1);
        let mut w = World::new(1, Difficulty::Normal);
        // The breaker thrown, a beacon lit down on the casino floor.
        let breaker = w.actors.iter().position(|a| a.kind == ActorKind::Terminal).unwrap();
        w.actors[breaker].state = state::LIT;
        let floor = level.markers().find(|m| m.0 == b'C' && (24..44).contains(&m.2)).unwrap();
        let down = Progress { level: 1, checkpoint: Some((floor.1, floor.2)), taken: w.taken(), ..Progress::default() };
        let again = World::resume(&down, Difficulty::Normal);
        assert_eq!(again.lift.unwrap().state, LiftState::Open, "powered, it waits open");
        // And one lit up the tower: it was ridden.
        let top = level.markers().find(|m| m.0 == b'C' && m.2 < 20).unwrap();
        let up = Progress { checkpoint: Some((top.1, top.2)), ..down };
        let again = World::resume(&up, Difficulty::Normal);
        assert_eq!(again.lift.unwrap().state, LiftState::Done);
        assert!(again.camera_y < SCREEN_H);
        // Without the breaker, the lift is still dark.
        let dark = Progress { taken: ActorSet::EMPTY, ..down };
        assert_eq!(World::resume(&dark, Difficulty::Normal).lift.unwrap().state, LiftState::Dark);
    }

    /// Sol City with the wassie standing at `(tx, ty)` (its feet row), its villains asleep.
    fn sol_city_on(tx: i32, ty: i32) -> World {
        let mut w = World::new(2, Difficulty::Normal);
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        w
    }

    fn sol_city_first(w: &World, kind: ActorKind) -> usize {
        w.actors.iter().position(|a| a.kind == kind).unwrap()
    }

    /// The wassie takes the Cannonball, wherever it lies.
    fn sol_city_with_the_cannonball(w: &mut World) {
        let i = sol_city_first(w, ActorKind::GearCannonball);
        w.actors[i].alive = false;
        w.actors[i].killed = true;
        assert!(w.has_pound());
    }

    /// In the air with its middle at pixel column `x` and its feet at pixel row `feet`: Down
    /// and A, and on until the slam is over.
    fn sol_city_slam(w: &mut World, x: i32, feet: i32) {
        let body = Body { x_fx: (x - PLAYER_W / 2) * FX, y_fx: (feet - PLAYER_H) * FX, w: PLAYER_W, h: PLAYER_H, ..Body::default() };
        w.player = Player::new(body);
        w.player.grounded = false;
        w.snap_camera();
        let events = w.step(&Input::from_keys(keys::DOWN | keys::A, keys::DOWN));
        assert!(events.contains(Events::POUND), "the slam starts");
        for _ in 0..400 {
            if !w.player.pounding() {
                return;
            }
            w.step(&Input::default());
        }
        panic!("still slamming at {:?}", w.player.body.rect());
    }

    /// Sol City with the breaker thrown down in the tunnels, as the wassie would throw
    /// it, and the wassie then standing at `(tx, ty)`.
    fn sol_city_powered(tx: i32, ty: i32) -> World {
        let mut w = sol_city_on(267, 55);
        assert!(tap(&mut w, keys::UP).contains(Events::POWER));
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        w
    }

    /// The zoo fence nearest column `tx`.
    fn zoo_fence(w: &World, tx: i32) -> Rect {
        let f = (0..w.used)
            .filter(|&i| w.actors[i].kind == ActorKind::Fence)
            .min_by_key(|&i| (w.actors[i].rect().centre_x().div_euclid(TILE) - tx).abs())
            .unwrap();
        w.actors[f].rect()
    }

    /// The dinos of the zoo's east paddock, between its fences at 268 and 281.
    fn paddock_dinos(w: &World) -> impl Iterator<Item = usize> + '_ {
        (0..w.used).filter(|&i| {
            let a = &w.actors[i];
            a.kind == ActorKind::Dino && (269..281).contains(&a.home.0.div_euclid(TILE)) && a.home.1 + a.body.h == 36 * TILE
        })
    }

    #[test]
    fn a_loose_dino_roars_then_charges_and_the_power_sends_it_home() {
        // The west paddock's dinos, the wassie a few steps from the nearer.
        let mut w = sol_city_on(246, 35);
        w.god = true;
        let d = w.actors.iter().position(|a| a.kind == ActorKind::Dino && (244..258).contains(&a.home.0.div_euclid(TILE))).unwrap();
        let home = w.actors[d].home;
        let mut roared = false;
        let mut charged = false;
        for _ in 0..240 {
            w.step(&Input::default());
            roared |= w.actors[d].state == state::AIM;
            charged |= w.actors[d].state == state::LUNGE && w.actors[d].body.vx_fx.abs() > FX;
        }
        assert!(roared && charged, "the roar is the tell before the charge");
        assert!(w.actors[d].is_threat());
        // The breaker, thrown down in the tunnels.
        w.player = Player::new(Body::standing_on_tile(267, 55, PLAYER_W, PLAYER_H));
        w.snap_camera();
        assert!(tap(&mut w, keys::UP).contains(Events::POWER));
        let dino = &w.actors[d];
        assert!((dino.body.x() - home.0).abs() <= 2 && dino.body.y() == home.1, "back home");
        assert!(dino.is_threat() && dino.state != state::LUNGE, "still a dino, ambling again");
    }

    /// With the power back the paddock's dinos roam their pen, and charge at the wassie
    /// waiting by the gate beyond its fence, but none gets past the fence or so much as
    /// touches it.
    #[test]
    fn the_live_fences_pen_the_dinos_in_their_paddock() {
        let mut w = sol_city_powered(284, 35);
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Drone) {
            a.alive = false;
        }
        let fence = zoo_fence(&w, 281);
        let hp = w.player.hp;
        let mut span = [(i32::MAX, i32::MIN); 2];
        let mut charged = false;
        for _ in 0..900 {
            w.step(&Input::default());
            for (n, d) in paddock_dinos(&w).enumerate() {
                let r = w.actors[d].rect();
                assert!(r.right() <= fence.x, "a dino got past the fence: {r:?}");
                span[n] = (span[n].0.min(r.x), span[n].1.max(r.x));
                charged |= w.actors[d].state == state::LUNGE;
            }
        }
        assert_eq!(paddock_dinos(&w).count(), 2, "two dinos in the paddock");
        assert!(charged, "they still charge at the wassie");
        assert!(span.iter().all(|&(lo, hi)| hi - lo >= 16), "every dino roams its pen: {span:?}");
        assert_eq!(w.player.hp, hp, "and the wassie by the gate is never touched");
    }

    #[test]
    fn a_zoo_fence_is_dead_until_the_power_then_shocks_and_throws_back() {
        // Dead, it is walked through.
        let mut w = sol_city_on(284, 35);
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Dino) {
            a.alive = false;
        }
        let fence = zoo_fence(&w, 281);
        let hp = w.player.hp;
        hold(&mut w, keys::LEFT, 40);
        assert!(w.player.body.rect().right() < fence.x && w.player.hp == hp, "a dead fence is no wall");
        // Live, it shocks and throws the wassie back out the side it came from.
        let mut w = sol_city_powered(284, 35);
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Dino) {
            a.alive = false;
        }
        let events = hold(&mut w, keys::LEFT, 40);
        assert!(events.contains(Events::SHOCK), "the current bites");
        assert!(w.player.hp < hp);
        assert!(w.player.body.rect().x >= fence.right(), "and nothing gets through");
    }

    /// With the power back, the first walkway (row 28, over the west paddock's fences)
    /// is the way on: along it and off its end, touching no fence.
    #[test]
    fn the_first_walkway_over_the_west_paddock_is_safe() {
        let mut w = sol_city_powered(241, 27);
        let hp = w.player.hp;
        hold(&mut w, 0, 10);
        assert!(w.player.grounded && w.player.body.rect().bottom() == 28 * TILE, "on the walkway");
        let events = hold(&mut w, keys::RIGHT, 120);
        let r = w.player.body.rect();
        assert!(r.x > 259 * TILE && r.bottom() <= 36 * TILE, "past the paddock: {r:?}");
        assert!(!events.contains(Events::SHOCK) && w.player.hp == hp);
    }

    /// The second walkway runs over the east paddock: the wassie stands on it while the dinos
    /// below roam, then walks on to its end and drops by the gate, and comes to no harm.
    #[test]
    fn the_second_walkway_over_the_east_paddock_is_safe() {
        let mut w = sol_city_powered(270, 27);
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Drone) {
            a.alive = false;
        }
        let hp = w.player.hp;
        hold(&mut w, 0, 300);
        assert!(w.player.grounded && w.player.body.rect().bottom() == 28 * TILE, "on the walkway");
        hold(&mut w, keys::RIGHT, 240);
        assert!(w.player.body.rect().x > 283 * TILE, "on past the fence");
        assert_eq!(w.player.hp, hp);
    }

    #[test]
    fn the_zoos_exit_gate_stays_shut_until_the_breaker_is_thrown() {
        let mut w = sol_city_on(288, 35);
        w.god = true;
        let g = w.actors[sol_city_first(&w, ActorKind::Gate)].rect();
        assert!(g.x > 290 * TILE && g.x < 296 * TILE, "the first gate is the zoo's");
        hold(&mut w, keys::RIGHT, 90);
        assert!(w.player.body.rect().right() <= g.x, "a shut gate is a wall");
        let t = sol_city_first(&w, ActorKind::Terminal);
        w.actors[t].state = state::LIT;
        hold(&mut w, keys::RIGHT, 90);
        assert!(w.player.body.x() > g.right(), "open, it lets the wassie through");
        assert!(w.taken().contains(sol_city_first(&w, ActorKind::Gate)), "and a saved run keeps it open");
    }

    #[test]
    fn the_breaker_in_the_service_tunnels_brings_the_power_back() {
        let mut w = sol_city_on(267, 55);
        assert!(!w.powered());
        assert!(w.up_prompt().is_some(), "Up works the breaker");
        let events = tap(&mut w, keys::UP);
        assert!(events.contains(Events::POWER) && w.powered());
    }

    #[test]
    fn blockade_bots_shrug_off_shots_and_stomps() {
        let mut w = sol_city_on(341, 35);
        let b = sol_city_first(&w, ActorKind::Blockade);
        w.actors[b].awake = true;
        for _ in 0..20 {
            assert!(!w.actors[b].damage(3));
        }
        assert!(w.actors[b].alive && w.actors[b].is_threat(), "it can't be beaten, only gone around");
    }

    #[test]
    fn shots_break_a_sand_block_and_the_plug_grows_back_on_a_respawn() {
        use crate::level::{Terrain, Tile};
        // The sandcastle arcade's plug, a few steps from the start of the beach club.
        let mut w = sol_city_on(55, 35);
        w.god = true;
        let b = w.blocks.at_px(58 * TILE + 4, 35 * TILE + 4).expect("a block in the arcade's mouth");
        assert_eq!(w.map().tile(58, 35), Tile::Solid, "a block is rock while it stands");
        let mut events = Events::default();
        for _ in 0..12 {
            events.insert(tap(&mut w, keys::B));
            events.insert(hold(&mut w, 0, 12));
        }
        assert!(w.blocks.is_broken(b) && events.contains(Events::BREAK), "a few bolts bring it down");
        assert_eq!(w.map().tile(58, 35), Tile::Empty, "and it is air");
        hold(&mut w, keys::RIGHT, 30);
        assert!(w.player.body.rect().right() > 58 * TILE, "the wassie walks into the gap");
        // Sol City forgives: a saved run starts with the plug back where it rests.
        let progress = Progress { level: 2, checkpoint: Some(w.checkpoint), taken: w.taken(), ..Progress::default() };
        let again = World::resume(&progress, Difficulty::Normal);
        assert!(!again.blocks.is_broken(b), "the plug is back");
        assert_eq!(again.map().tile(58, 35), Tile::Solid);
    }

    #[test]
    fn a_crab_bot_raises_its_claws_then_snaps_and_never_walks_off_a_ledge() {
        use crate::enemy::{CRAB_SNAP_FRAMES, CRAB_TELL_FRAMES};
        // The crab between the cracked patch and the beach club, the wassie a few steps east.
        let mut w = sol_city_on(41, 35);
        w.god = true;
        let c = w.actors.iter().position(|a| a.kind == ActorKind::Crab && a.home.1 < 40 * TILE).unwrap();
        let mut told_at = None;
        let mut snapped_at = None;
        for frame in 0..240 {
            w.step(&Input::default());
            let a = &w.actors[c];
            if a.state == state::AIM && told_at.is_none() {
                told_at = Some(frame);
            }
            if a.state == state::LUNGE && snapped_at.is_none() {
                snapped_at = Some(frame);
                assert!(a.facing > 0, "it snaps at the wassie");
            }
        }
        let (told, snapped) = (told_at.expect("claws up"), snapped_at.expect("a snap"));
        assert!(snapped - told >= CRAB_TELL_FRAMES as i32 - 1, "the tell comes first");
        assert!(CRAB_SNAP_FRAMES > 0 && w.actors[c].is_threat());
        // It keeps at it, snapping toward the cracked patch's slot (33-35), but never drops in.
        let mut snaps = 0;
        for _ in 0..1200 {
            let was = w.actors[c].state;
            w.step(&Input::default());
            let a = &w.actors[c];
            snaps += (a.state == state::LUNGE && was != state::LUNGE) as u32;
            assert!(a.rect().bottom() <= 36 * TILE, "on the sand, never down the shaft");
        }
        assert!(snaps >= 3, "{snaps} snaps");
    }

    #[test]
    fn slamming_the_cracked_patch_drops_the_wassie_into_the_beach_tunnels() {
        use crate::level::{Terrain, Tile};
        let mut w = sol_city_on(30, 35);
        w.god = true;
        // Without the Cannonball the patch is a floor like any other: bolts clank off it.
        for _ in 0..8 {
            tap(&mut w, keys::B);
        }
        assert_eq!(w.map().tile(33, 36), Tile::Solid, "a cracked tile is rock while it stands");
        sol_city_with_the_cannonball(&mut w);
        // From the air over the tile (its middle: pixel column 272).
        sol_city_slam(&mut w, 272, 35 * TILE);
        // It lands on the lip under the tile's west half, and steps off it into the shaft.
        hold(&mut w, keys::RIGHT, 20);
        hold(&mut w, 0, 120);
        assert!(w.player.body.y() > 40 * TILE, "down in the tunnels: {:?}", w.player.body.rect());
        let broken = (0..w.blocks.len()).filter(|&b| w.blocks.is_broken(b)).count();
        assert_eq!(broken, 1, "just the tile");
        // And it is a hole for good: a saved run keeps it, though sand would grow back.
        let progress = Progress { level: 2, checkpoint: Some((29, 35)), taken: w.taken(), ..Progress::default() };
        let again = World::resume(&progress, Difficulty::Normal);
        assert_eq!(again.map().tile(33, 36), Tile::Empty, "the lasting tile stays broken");
    }

    #[test]
    fn the_beach_tunnels_climb_back_out_to_the_beach() {
        // At the foot of the service shaft, under the grate at 80-83.
        let mut w = sol_city_on(81, 53);
        w.god = true;
        for _ in 0..16 {
            // Straight up through the planks overhead, a plain jump at a time.
            press(&mut w, keys::A, 0, 14);
            hold(&mut w, 0, 30);
            if w.player.grounded && w.player.body.rect().bottom() <= 36 * TILE {
                break;
            }
        }
        assert!(w.player.grounded && w.player.body.rect().bottom() == 36 * TILE, "back on the beach: {:?}", w.player.body.rect());
        // And the grate is no way down: it holds from above.
        hold(&mut w, keys::DOWN, 30);
        press(&mut w, keys::DOWN | keys::A, keys::DOWN, 4);
        hold(&mut w, 0, 60);
        assert!(w.player.body.rect().bottom() <= 36 * TILE, "fell through the grate");
    }

    #[test]
    fn the_beach_tunnels_hold_diamonds_and_crab_bots() {
        let w = sol_city_on(5, 35);
        let under = |kind| w.actors[..w.used].iter().filter(|a| a.kind == kind && a.home.0 < 90 * TILE && a.home.1 >= 40 * TILE && a.home.1 < 60 * TILE).count();
        assert!(under(ActorKind::Diamond) >= 3, "{} diamonds", under(ActorKind::Diamond));
        assert!(under(ActorKind::Crab) >= 2);
    }

    /// The luggage tower in the hotel's lobby: four crates stacked at columns 106-107, the
    /// bottom one at the foot (rows 94-95) and the top one flush with the balcony (88-89).
    fn luggage_tower(w: &World) -> (usize, usize) {
        let bottom = w.blocks.at_px(106 * TILE + 4, 95 * TILE + 4).expect("the tower's bottom crate");
        let top = w.blocks.at_px(106 * TILE + 4, 89 * TILE + 4).expect("the crate on top");
        (bottom, top)
    }

    #[test]
    fn a_crate_with_nothing_under_it_falls_and_lands() {
        use crate::level::{Terrain, Tile};
        let mut w = sol_city_on(100, 95);
        let (bottom, top) = luggage_tower(&w);
        hold(&mut w, 0, 10);
        assert_eq!(w.blocks.rect(top).y, 88 * TILE, "held up by the three under it");
        let mut events = Events::default();
        w.hit_block(bottom, 99, &mut events);
        assert!(events.contains(Events::BREAK));
        hold(&mut w, 0, 8);
        assert!(w.blocks.falling(top), "it drops");
        hold(&mut w, 0, 40);
        assert!(!w.blocks.falling(top));
        assert_eq!(w.blocks.rect(top).bottom(), 92 * TILE, "the stack is one crate shorter");
        assert_eq!((w.map().tile(106, 95), w.map().tile(106, 89)), (Tile::Solid, Tile::Empty));
        assert_eq!(w.actors[w.blocks.slots()[top] as usize].body.y(), 90 * TILE, "drawn where it is");
        // Sol City forgives: once nobody is looking, the tower grows back whole.
        w.player = Player::new(Body::standing_on_tile(5, 35, PLAYER_W, PLAYER_H));
        w.snap_camera();
        hold(&mut w, 0, 120);
        assert_eq!(w.blocks.rect(top).bottom(), 90 * TILE, "home again");
        assert!(!w.blocks.is_broken(bottom));
    }

    #[test]
    fn every_sol_city_block_starts_at_rest() {
        let mut w = sol_city_on(100, 95);
        let before: alloc::vec::Vec<_> = (0..w.blocks.len()).map(|i| w.blocks.rect(i)).collect();
        hold(&mut w, 0, 5);
        for (i, r) in before.iter().enumerate() {
            assert_eq!(w.blocks.rect(i), *r, "block {i} at {r:?} has nothing under it");
        }
    }

    #[test]
    fn a_falling_crate_shatters_on_the_wassie() {
        let mut w = sol_city_on(100, 95);
        let (bottom, top) = luggage_tower(&w);
        let mut events = Events::default();
        w.hit_block(bottom, 99, &mut events);
        // The wassie steps in where the bottom crate stood.
        w.player = Player::new(Body::standing_on_tile(106, 95, PLAYER_W, PLAYER_H));
        let hp = w.player.hp;
        let events = hold(&mut w, 0, 30);
        assert!(events.contains(Events::HIT) && w.player.hp < hp, "and it hurts");
        assert!(w.blocks.is_broken(top) || events.contains(Events::BREAK), "a crate comes apart on impact");
    }

    #[test]
    fn falling_in_the_water_is_a_pit() {
        // Off the pier into the ocean.
        let mut w = sol_city_on(3, 36);
        w.player.body.y_fx += 12 * FX;
        let hp = w.player.hp;
        let events = w.step(&Input::default());
        assert!(events.contains(Events::SPLASH) && w.player.is_dead());
        assert_eq!(w.player.hp, hp - PIT_DAMAGE);
    }

    /// The crab lair: the map's tiles of its arena edge, the boss, the sand wall and
    /// Smolsnip (lair column c is map column c, lair row r is map row 60 + r).
    const LAIR_FLOOR: i32 = 75;
    const LAIR_WALL: i32 = 42;

    /// In the crab lair's arena, the fight on: the boss awake and its lines said.
    fn crab_fight() -> World {
        let mut w = sol_city_on(16, LAIR_FLOOR);
        w.god = true;
        let events = hold(&mut w, 0, 2);
        assert!(w.arena && events.contains(Events::BOSS_START), "the arena closes");
        assert_eq!(w.boss.kind, crate::level::BossKind::Crab);
        w
    }

    fn crab_beaten(w: &mut World) {
        w.boss.hp = 1;
        w.boss.state = BossState::Walk;
        let mut events = Events::default();
        w.boss.damage(1, &mut events);
        assert_eq!(w.boss.state, BossState::Dying);
        for _ in 0..crate::boss::CRAB_DYING_FRAMES + 2 {
            events.insert(w.step(&Input::default()));
        }
        assert_eq!(w.boss.state, BossState::Defeated);
        assert!(!events.contains(Events::LEVEL_CLEAR) && !w.cleared, "the level goes on");
    }

    #[test]
    fn the_big_crab_bot_rushes_sprays_and_crackles() {
        let mut w = crab_fight();
        let (mut stalled, mut sprayed, mut haloed) = (false, false, false);
        let mut halo_wider = false;
        for _ in 0..2400 {
            w.step(&Input::default());
            let b = &w.boss;
            stalled |= b.state == BossState::Stunned && b.dazed();
            sprayed |= w.shots.iter().any(|s| s.active && s.kind == ShotKind::Cucumber);
            if b.halo_live() {
                haloed = true;
                halo_wider = b.hurt_zone().w > b.rect().w;
            }
        }
        assert!(stalled, "the Rush ends against the wall, dazed");
        assert!(sprayed, "the Water Cannons lob jets");
        assert!(haloed && halo_wider, "the Electric Halo reaches past its shell");
        assert!(w.arena, "still locked in");
    }

    #[test]
    fn the_blaster_wears_the_crab_down() {
        let mut w = crab_fight();
        // Wait out its intro, then fire at it from the arena's west end.
        hold(&mut w, 0, 100);
        let hp = w.boss.hp;
        for _ in 0..30 {
            w.player.facing = if w.boss.rect().centre_x() > w.player.body.rect().centre_x() { 1 } else { -1 };
            let toward = if w.player.facing > 0 { keys::RIGHT } else { keys::LEFT };
            press(&mut w, toward | keys::B, toward, 1);
            hold(&mut w, 0, 10);
        }
        assert!(w.boss.hp < hp, "hp {} of {hp}", w.boss.hp);
    }

    #[test]
    fn beating_the_crab_opens_its_arena_and_frees_smolsnip() {
        let mut w = crab_fight();
        let wall = w.blocks.at_px(LAIR_WALL * TILE + 4, LAIR_FLOOR * TILE + 4).expect("the cell's sand wall");
        // Mid-fight, the wall shrugs off the blaster.
        w.player = Player::new(Body::standing_on_tile(LAIR_WALL - 3, LAIR_FLOOR, PLAYER_W, PLAYER_H));
        for _ in 0..12 {
            press(&mut w, keys::RIGHT | keys::B, keys::RIGHT, 1);
            hold(&mut w, 0, 12);
        }
        assert!(!w.blocks.is_broken(wall), "it holds while the crab stands");
        crab_beaten(&mut w);
        assert!(!w.arena, "beaten, its arena opens");
        assert!(w.taken().contains(BOSS_BEATEN), "and the save keeps it beaten");
        // Now the blaster breaks the wall.
        w.player = Player::new(Body::standing_on_tile(LAIR_WALL - 3, LAIR_FLOOR, PLAYER_W, PLAYER_H));
        for _ in 0..20 {
            press(&mut w, keys::B, 0, 1);
            hold(&mut w, 0, 12);
        }
        assert!(w.blocks.is_broken(wall), "the wall comes down");
        // Smolsnip speaks up, and pays once.
        let n = w.people().position(|a| a.kind == ActorKind::Prisoner).unwrap() as u8;
        hold(&mut w, keys::RIGHT, 40);
        assert_eq!(w.npc_due.take(), Some(n), "Smolsnip has something to say");
        let before = w.diamonds;
        let mut events = Events::default();
        assert!(w.heard_out(n, &mut events));
        assert_eq!(w.diamonds, before + PRISONER_REWARD);
        assert!(!w.heard_out(n, &mut events), "only once");
        assert_eq!(w.diamonds, before + PRISONER_REWARD);
    }

    #[test]
    fn smolsnip_says_nothing_while_the_crab_stands() {
        let mut w = crab_fight();
        let p = w.people().position(|a| a.kind == ActorKind::Prisoner).unwrap();
        // Even beside it (as if the wall were gone), mid-fight.
        let r = w.people().nth(p).unwrap().rect();
        w.player = Player::new(Body::standing_on_tile(r.centre_x() / TILE - 1, LAIR_FLOOR, PLAYER_W, PLAYER_H));
        hold(&mut w, 0, 5);
        assert_eq!(w.npc_due, None);
    }

    /// Smolsnip, the Bitcoin Puppet, CL207, the zookeeper and the rest are friends:
    /// standing in them costs nothing, whatever state they are in.
    #[test]
    fn people_never_hurt_to_touch() {
        let mut met = 0;
        for index in 0..crate::levels::ALL.len() as u8 {
            let people = World::new(index, Difficulty::Normal).people().count();
            for n in 0..people {
                let mut w = World::new(index, Difficulty::Normal);
                let i = (0..w.used).filter(|&i| w.actors[i].kind.is_person()).nth(n).unwrap();
                // Nothing else around to do harm.
                w.boss.present = false;
                for a in w.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
                    a.alive = false;
                }
                let r = w.actors[i].rect();
                w.player = Player::new(Body::standing_on_tile(r.centre_x().div_euclid(TILE), (r.bottom() - 1).div_euclid(TILE), PLAYER_W, PLAYER_H));
                w.snap_camera();
                assert!(w.player.body.rect().overlaps(&r), "level {index}: the wassie stands in {:?}", w.actors[i].kind);
                let hp = w.player.hp;
                hold(&mut w, 0, 30);
                assert_eq!(w.player.hp, hp, "level {index}: touching {:?} hurt", w.actors[i].kind);
                met += 1;
            }
        }
        assert!(met >= 5, "only {met} people met");
    }

    #[test]
    fn a_saved_run_keeps_the_crab_beaten_and_smolsnip_paid() {
        let mut w = crab_fight();
        crab_beaten(&mut w);
        let n = w.people().position(|a| a.kind == ActorKind::Prisoner).unwrap() as u8;
        let mut events = Events::default();
        w.heard_out(n, &mut events);
        let progress = Progress {
            level: 2,
            checkpoint: Some((5, LAIR_FLOOR)),
            diamonds: w.diamonds,
            taken: w.taken(),
            ..Progress::default()
        };
        let mut again = World::resume(&progress, Difficulty::Normal);
        assert_eq!(again.boss.state, BossState::Defeated);
        assert!(!again.heard_out(n, &mut events), "no second reward");
        again.god = true;
        again.player = Player::new(Body::standing_on_tile(16, LAIR_FLOOR, PLAYER_W, PLAYER_H));
        hold(&mut again, 0, 5);
        assert!(!again.arena, "the arena never closes again");
    }

    #[test]
    fn the_crab_lair_is_dropped_into_and_climbed_back_out_of() {
        // Down the cracked chain in the beach tunnels' floor (two tiles deep at 4-5): one slam
        // breaks both, and the wassie ends up on the lair's planks, before the arena.
        let mut w = sol_city_on(10, 53);
        w.god = true;
        sol_city_with_the_cannonball(&mut w);
        sol_city_slam(&mut w, 4 * TILE + 8, 53 * TILE + 8);
        // It lands on the lip under the chain's west half, and steps off it into the shaft.
        hold(&mut w, keys::RIGHT, 20);
        hold(&mut w, 0, 120);
        assert!(w.player.body.rect().bottom() >= 60 * TILE, "down in the lair: {:?}", w.player.body.rect());
        let broken = (0..w.blocks.len()).filter(|&b| w.blocks.is_broken(b)).count();
        assert_eq!(broken, 2, "both tiles");
        // Up the zigzag of planks (rows 72, 68, 64, 60, 56) and out through the grate in the
        // tunnels' floor (row 54), steering toward each landing.
        let mut w = sol_city_on(5, LAIR_FLOOR);
        w.god = true;
        hold(&mut w, 0, 5);
        let hops = [(3 * TILE, 7 * TILE, 72), (6 * TILE, 10 * TILE, 68), (9 * TILE, 13 * TILE, 64), (9 * TILE, 13 * TILE, 60), (9 * TILE, 13 * TILE, 56), (9 * TILE, 13 * TILE, 54)];
        for (x0, x1, row) in hops {
            let mut landed = false;
            for _ in 0..40 {
                let r = w.player.body.rect();
                if w.player.grounded && r.bottom() == row * TILE && r.x >= x0 && r.right() <= x1 {
                    landed = true;
                    break;
                }
                let target = (x0 + x1) / 2;
                let dir = if r.centre_x() < target - 3 { keys::RIGHT } else if r.centre_x() > target + 3 { keys::LEFT } else { 0 };
                // A plain jump at a time, steering toward the landing.
                if w.player.grounded {
                    press(&mut w, keys::A | dir, 0, 12);
                }
                hold(&mut w, dir, 20);
            }
            assert!(landed, "stuck under row {row}: at {:?}", w.player.body.rect());
        }
    }

    #[test]
    fn people_speak_up_once_then_again_on_up() {
        let mut w = sol_city_on(199, 35);
        hold(&mut w, keys::RIGHT, 20);
        assert_eq!(w.npc_due.take(), Some(1), "the zookeeper has something to say");
        hold(&mut w, 0, 10);
        assert_eq!(w.npc_due, None, "only once by walking up");
        assert!(w.talk_prompt().is_some());
        tap(&mut w, keys::UP);
        assert_eq!(w.npc_due, Some(1), "Up hears them out again");
        assert!(!w.keeps_portal(1), "the zookeeper doesn't mind the portal");
    }

    #[test]
    fn the_portal_waits_for_its_keeper_then_takes_the_wassie() {
        let mut w = sol_city_on(358, 95);
        w.god = true;
        assert!(w.keeps_portal(5) && !w.portal_open(), "the cosmonaut minds it");
        hold(&mut w, keys::LEFT, 30);
        assert_eq!(w.warp, 0, "shut until it has spoken");
        let mut w = sol_city_on(351, 95);
        w.god = true;
        hold(&mut w, 0, 2);
        assert_eq!(w.npc_due.take(), Some(5));
        w.start_walk_in();
        let mut events = Events::default();
        for _ in 0..200 {
            events.insert(w.step(&Input::default()));
        }
        assert!(events.contains(Events::WARP), "it walks itself in");
        assert!(events.contains(Events::LEVEL_CLEAR) && w.cleared);
    }

    #[test]
    fn a_ridden_lift_reopens_if_the_wassie_is_downstairs_again() {
        let level = levels::get(1);
        let (car_x, car_y) = level.find(b'L').unwrap();
        let mut w = trenches_on(car_x - 2, car_y);
        let mut lift = w.lift.unwrap();
        lift.state = LiftState::Done;
        w.lift = Some(lift);
        w.step(&Input::default());
        assert_eq!(w.lift.unwrap().state, LiftState::Open);
        let car = lift.car.0 + LIFT_W / 2;
        while w.player.body.rect().centre_x() < car - 2 {
            w.step(&Input::from_keys(keys::RIGHT, keys::RIGHT));
        }
        hold(&mut w, 0, 20);
        assert!(w.up_prompt().is_some(), "the prompt shows at the car");
        tap(&mut w, keys::UP);
        assert!(w.lift.unwrap().riding(), "and it can be ridden again");
    }


    // Ethereum City: the plasma shield, emeralds, Bad Cops and BORED KONG.

    fn eth_city_on(tx: i32, ty: i32) -> World {
        let mut w = World::new(3, Difficulty::Normal);
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        w
    }

    /// Ethereum City with the wassie where it starts (`P`), wherever the map puts that.
    fn eth_city_at_start() -> World {
        let (tx, ty) = levels::get(3).find(b'P').expect("a start");
        eth_city_on(tx, ty)
    }

    /// Touches only actor `i` of `w`, standing the wassie on it: everything else on the
    /// map is out of the way for that one collision.
    /// Puts the camera on actor `i`, as it is whenever the wassie or a shot reaches one.
    fn look_at(w: &mut World, i: usize) {
        let r = w.actors[i].rect();
        (w.camera_x, w.camera_y) = (r.centre_x() - SCREEN_W / 2, r.centre_y() - SCREEN_H / 2);
        w.refresh_near();
    }

    fn touch_only(w: &mut World, i: usize) -> Events {
        let alive: alloc::vec::Vec<bool> = w.actors.iter().map(|a| a.alive).collect();
        for (j, a) in w.actors.iter_mut().enumerate() {
            a.alive = j == i && alive[j];
        }
        let r = w.actors[i].rect();
        w.player.body.x_fx = (r.centre_x() - PLAYER_W / 2) * FX;
        w.player.body.y_fx = (r.bottom() - PLAYER_H) * FX;
        w.player.body.vy_fx = 0;
        let mut events = Events::default();
        // Moved by hand, wherever the camera is.
        look_at(w, i);
        w.collide(&mut events);
        for (j, a) in w.actors.iter_mut().enumerate() {
            if j != i {
                a.alive = alive[j];
            }
        }
        events
    }

    /// A wassie with CL207's shield, fully charged.
    fn shielded(w: &mut World) {
        w.parts |= GEAR_SHIELD;
        w.shield = SHIELD_MAX;
    }

    #[test]
    fn cl207_hands_over_the_plasma_shield_once() {
        let mut w = World::new(3, Difficulty::Normal);
        assert!(!w.has_shield() && w.shield == 0, "the wassie arrives without it");
        let n = w.people().position(|a| a.kind == ActorKind::Mentor).unwrap() as u8;
        // Walking up to CL207 starts the talk.
        let cl207 = w.people().nth(n as usize).unwrap().rect();
        w.god = true;
        for a in w.actors.iter_mut().filter(|a| a.kind.is_enemy()) {
            a.alive = false;
        }
        // Right where CL207 stands: there is floor there, wherever the map puts it.
        w.player = Player::new(Body::standing_on_tile(cl207.centre_x().div_euclid(TILE), (cl207.bottom() - 1).div_euclid(TILE), PLAYER_W, PLAYER_H));
        w.snap_camera();
        hold(&mut w, 0, 2);
        assert_eq!(w.npc_due, Some(n), "CL207 has words for the wassie");
        let mut events = Events::default();
        assert!(w.heard_out(n, &mut events), "the hand-over is saved");
        assert!(events.contains(Events::GEAR));
        assert!(w.has_shield() && w.shield == SHIELD_MAX);
        assert_eq!(cells(w.parts), 0, "the shield is gear, not a plasma cell");
        w.shield = 1;
        assert!(!w.heard_out(n, &mut Events::default()), "only once");
        assert_eq!(w.shield, 1, "hearing CL207 again doesn't recharge it");
    }

    #[test]
    fn a_file_with_the_shield_starts_the_level_charged() {
        let mut w = World::new(3, Difficulty::Normal);
        w.own_parts(GEAR_SHIELD);
        assert_eq!(w.shield, SHIELD_MAX);
        let n = w.people().position(|a| a.kind == ActorKind::Mentor).unwrap() as u8;
        assert!(!w.heard_out(n, &mut Events::default()), "CL207 has nothing more to hand over");
    }

    #[test]
    fn the_shield_soaks_up_a_hit_per_charge_then_the_wassie_gets_hurt() {
        let mut w = eth_city_at_start();
        shielded(&mut w);
        let hp = w.player.hp;
        for left in (0..SHIELD_MAX).rev() {
            let mut events = Events::default();
            assert!(w.knock_player(2, 0, true, &mut events));
            assert!(events.contains(Events::SHIELD) && !events.contains(Events::HIT));
            assert_eq!((w.player.hp, w.shield), (hp, left), "no harm done, a charge gone");
            assert!(w.player.invuln > 0 && w.player.hurt == 0, "no knockback either");
            assert!(!w.knock_player(2, 0, false, &mut Events::default()), "a moment's grace after");
            w.player.invuln = 0;
        }
        let mut events = Events::default();
        assert!(w.knock_player(2, 0, false, &mut events));
        assert!(events.contains(Events::HIT) && w.player.hp < hp, "dry: the hit goes through");
    }

    #[test]
    fn falling_in_a_pit_gets_past_the_shield() {
        let mut w = eth_city_at_start();
        shielded(&mut w);
        let hp = w.player.hp;
        w.player.body.y_fx = (w.level.px_height() + 8) * FX;
        w.step(&Input::default());
        assert!(w.player.hp < hp && w.shield == SHIELD_MAX);
    }

    #[test]
    fn emeralds_recharge_the_shield_and_diamonds_dont() {
        let mut w = World::new(3, Difficulty::Normal);
        shielded(&mut w);
        w.shield = 0;
        let e = w.actors.iter().position(|a| a.kind == ActorKind::Emerald).unwrap();
        let d = w.actors.iter().position(|a| a.kind == ActorKind::Diamond).unwrap();
        touch_only(&mut w, d);
        assert_eq!(w.shield, 0, "a diamond is no use to the shield");
        let events = touch_only(&mut w, e);
        assert!(events.contains(Events::PICKUP) && !w.actors[e].alive);
        assert_eq!(w.shield, 1);
        assert_eq!(w.level.worth.emerald, 1, "an emerald's worth comes from the studio");
        // Never past full.
        w.shield = SHIELD_MAX;
        let e2 = w.actors.iter().position(|a| a.kind == ActorKind::Emerald && a.alive).unwrap();
        touch_only(&mut w, e2);
        assert_eq!(w.shield, SHIELD_MAX);
    }

    #[test]
    fn an_emerald_without_the_shield_is_just_taken() {
        let mut w = World::new(3, Difficulty::Normal);
        let e = w.actors.iter().position(|a| a.kind == ActorKind::Emerald).unwrap();
        touch_only(&mut w, e);
        assert!(!w.actors[e].alive && w.shield == 0);
    }

    /// The first Bad Cop on the avenue, awake and walking its beat facing `facing`.
    fn cop_on_the_beat(w: &mut World, facing: i32) -> usize {
        let c = w.actors.iter().position(|a| a.kind == ActorKind::Cop).unwrap();
        let a = &mut w.actors[c];
        a.awake = true;
        a.facing = facing;
        a.state = state::IDLE;
        c
    }

    fn shoot_at(w: &mut World, c: usize, kind: ShotKind, from: i32) {
        let r = w.actors[c].rect();
        w.shots = [Shot::EMPTY; MAX_SHOTS];
        shot::spawn(&mut w.shots, kind, r.centre_x() + from * 6, r.centre_y(), -from * 4 * FX, 0);
        look_at(w, c);
    }

    #[test]
    fn a_bad_cops_riot_shield_stops_bolts_from_the_front_but_not_a_beam_or_from_behind() {
        let mut w = World::new(3, Difficulty::Normal);
        let c = cop_on_the_beat(&mut w, 1);
        let hp = w.actors[c].hp;
        // From in front (it faces right; the bolt comes from the right, heading left).
        shoot_at(&mut w, c, ShotKind::Bolt, 1);
        let mut events = Events::default();
        w.collide(&mut events);
        assert!(events.contains(Events::BLOCKED), "clang");
        assert_eq!(w.actors[c].hp, hp, "the shield takes it");
        assert!(!w.shots[0].active, "and the bolt is spent");
        // From behind.
        shoot_at(&mut w, c, ShotKind::Bolt, -1);
        w.collide(&mut Events::default());
        assert_eq!(w.actors[c].hp, hp - 1, "nothing covers its back");
        // A charged beam burns through the shield.
        shoot_at(&mut w, c, ShotKind::Beam, 1);
        w.collide(&mut Events::default());
        assert_eq!(w.actors[c].hp, hp - 1 - ShotKind::Beam.damage());
    }

    #[test]
    fn a_bad_cop_lowers_its_shield_to_lob_a_canister() {
        let mut w = World::new(3, Difficulty::Normal);
        w.god = true;
        // The first cop with free floor eight tiles to its right, on its own feet row.
        let level = w.level;
        let room = |tx: i32, ty: i32| level.is_floor(tx, ty + 1) && (0..4).all(|up| level.tile(tx, ty - up) == crate::level::Tile::Empty);
        let spot = |a: &Actor| {
            let r = a.rect();
            ((r.centre_x() + 64).div_euclid(TILE), (r.bottom() - 1).div_euclid(TILE))
        };
        let c = (0..w.used)
            .find(|&i| w.actors[i].kind == ActorKind::Cop && { let (tx, ty) = spot(&w.actors[i]); room(tx, ty) })
            .expect("a Bad Cop with floor 8 tiles to its right");
        let a = &mut w.actors[c];
        (a.awake, a.facing, a.state) = (true, -1, state::IDLE);
        // The wassie a few steps ahead of it, on its floor.
        let (tx, ty) = spot(&w.actors[c]);
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        let (mut told, mut thrown) = (None, None);
        for frame in 0..120 {
            w.step(&Input::default());
            let a = &w.actors[c];
            if a.state == state::AIM && told.is_none() {
                told = Some(frame);
                assert_eq!(a.facing, 1, "it turns to face the wassie");
                assert!(!a.shield_stops(-FX), "winding up, its shield is down");
            }
            if thrown.is_none() && w.shots.iter().any(|s| s.active && s.kind == ShotKind::Canister) {
                thrown = Some(frame);
                let s = w.shots.iter().find(|s| s.active && s.kind == ShotKind::Canister).unwrap();
                assert!(s.vy_fx < 0 && s.vx_fx > 0, "lobbed up and toward the wassie");
            }
        }
        let (told, thrown) = (told.expect("it winds up"), thrown.expect("it throws"));
        assert!(thrown - told >= crate::enemy::COP_TELL_FRAMES as i32 - 1, "the tell comes first");
    }

    /// On the tower's roof, the fight on.
    fn ape_fight() -> World {
        // A few steps into the arena, on the boss's floor.
        let level = levels::get(3);
        let ((ax, _), (_, by)) = (level.find(b'X').unwrap(), level.find(b'B').unwrap());
        let tx = (ax + 6..level.width()).find(|&tx| level.tile(tx, by) == crate::level::Tile::Empty && level.is_floor(tx, by + 1)).expect("arena floor");
        let mut w = eth_city_on(tx, by);
        w.god = true;
        let events = hold(&mut w, 0, 2);
        assert!(w.arena && events.contains(Events::BOSS_START), "the arena closes");
        assert_eq!(w.boss.kind, crate::level::BossKind::Ape);
        w
    }

    #[test]
    fn bored_kong_leaps_throws_and_rampages_into_the_wall() {
        let mut w = ape_fight();
        let mut seen = [false; 6];
        let (mut rubble, mut waves) = (false, false);
        for _ in 0..2400 {
            w.step(&Input::default());
            rubble |= w.shots.iter().any(|s| s.active && s.kind == ShotKind::Rubble);
            waves |= w.shots.iter().any(|s| s.active && s.kind == ShotKind::Shockwave);
            let i = match w.boss.state {
                BossState::Windup => 0,
                BossState::Leap => 1,
                BossState::Throw => 2,
                BossState::Charge => 3,
                BossState::Stunned => 4,
                BossState::Recover => 5,
                _ => continue,
            };
            seen[i] = true;
            if w.boss.state == BossState::Charge {
                assert!(w.boss.rect().h < crate::player::JUMP_APEX, "low enough to jump");
            }
        }
        assert_eq!(seen, [true; 6], "pound, leap, throw, rampage, dazed, landing");
        assert!(rubble && waves);
    }

    #[test]
    fn bored_kong_dazed_takes_double_and_beating_it_clears_the_level() {
        let mut w = ape_fight();
        w.boss.state = BossState::Stunned;
        w.boss.timer = 30;
        let hp = w.boss.hp;
        w.boss.damage(1, &mut Events::default());
        assert_eq!(w.boss.hp, hp - 2);
        w.boss.hp = 1;
        w.boss.damage(1, &mut Events::default());
        let mut events = Events::default();
        for _ in 0..crate::boss::APE_DYING_FRAMES + 2 {
            events.insert(w.step(&Input::default()));
        }
        assert!(events.contains(Events::LEVEL_CLEAR) && w.cleared);
    }

    #[test]
    fn bad_cops_never_follow_the_wassie_onto_the_roof() {
        let mut w = ape_fight();
        let edge = w.boss.arena.0;
        // A cop on the top floor, walking for the roof: one posted there, else the first
        // one, moved up there.
        let c = match w.actors.iter().position(|a| a.kind == ActorKind::Cop && a.home.0 < edge && edge - a.home.0 < 160) {
            Some(c) => c,
            None => {
                let c = w.actors.iter().position(|a| a.kind == ActorKind::Cop).expect("a Bad Cop");
                let feet = w.player.body.rect().bottom();
                let a = &mut w.actors[c];
                a.home = (edge - 40, feet - a.body.h);
                a.body.y_fx = a.home.1 * FX;
                c
            }
        };
        w.actors[c].awake = true;
        w.actors[c].facing = 1;
        w.actors[c].body.x_fx = (edge - 20) * FX;
        for _ in 0..240 {
            w.step(&Input::default());
            assert!(w.actors[c].rect().right() <= edge, "it stays off the roof");
        }
    }

    // Satoshi Canyon: one 360x120 map. The jail is on the gorge's far side (floor row 52,
    // columns 278-312), the mine's three levels have their floors at rows 76, 96 and
    // 116, and the vault is the bottom screen east of column 330.

    fn satoshi_on(tx: i32, ty: i32) -> World {
        let mut w = World::new(4, Difficulty::Normal);
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        w
    }

    /// The actor of `kind` whose spawn point is nearest tile column `tx`.
    fn satoshi_actor(w: &World, kind: ActorKind, tx: i32) -> usize {
        (0..w.placed_actors().len())
            .filter(|&i| w.actors[i].kind == kind)
            .min_by_key(|&i| (w.actors[i].rect().centre_x().div_euclid(TILE) - tx).abs())
            .unwrap()
    }

    #[test]
    fn the_puppet_waits_for_its_guards_then_tips_the_wassie_and_opens_the_way_to_its_key() {
        // In the jail's lobby, short of the bricks.
        let mut w = satoshi_on(295, 51);
        w.god = true;
        let h = satoshi_actor(&w, ActorKind::Hostage, 302);
        assert_eq!(w.guards(&w.actors[h]).count(), 2, "two Bad Cops guard the jail");
        assert_eq!(w.guarded_hostage(), Some(h));
        let brick = satoshi_actor(&w, ActorKind::Block(crate::block::BlockLook::Brick), 298);
        let hp = w.actors[brick].hp;
        // The cell holds while they stand: bolts only spark off the bricks.
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Cop) {
            a.awake = false;
        }
        w.player.facing = 1;
        for _ in 0..6 {
            press(&mut w, keys::B, 0, 12);
        }
        assert_eq!(w.actors[brick].hp, hp, "the bricks hold while the guards stand");
        // The guards go down; now the bricks break.
        for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Cop && (a.home.0.div_euclid(TILE) - 302).abs() < 24) {
            a.alive = false;
            a.killed = true;
        }
        assert_eq!(w.guarded_hostage(), None);
        for _ in 0..30 {
            press(&mut w, keys::B, 0, 12);
        }
        assert!(
            w.actors.iter().filter(|a| a.kind == ActorKind::Block(crate::block::BlockLook::Brick)).all(|a| !a.alive),
            "all three bricks shot apart"
        );
        // Up to the Puppet: it speaks up, is freed and tips the wassie.
        let coins = w.coins;
        let target = w.actors[h].rect().centre_x() - 20;
        for _ in 0..240 {
            if w.npc_due.is_some() || w.player.body.rect().centre_x() >= target {
                break;
            }
            w.step(&Input::from_keys(keys::RIGHT, keys::RIGHT));
        }
        for _ in 0..30 {
            if w.npc_due.is_some() {
                break;
            }
            w.step(&Input::default());
        }
        let n = w.npc_due.take().expect("the Puppet speaks up");
        assert_eq!(w.people().nth(n as usize).unwrap().kind, ActorKind::Hostage);
        assert!(w.freed() && w.coins == coins + HOSTAGE_TIP);
        assert_eq!(w.level.npcs[n as usize][0].speaker, crate::talk::Speaker::Puppet);
        assert!(w.heard_out(n, &mut Events::default()), "a freed hostage saves the run");
        // The gate behind it stands open, and the signer past it takes a shot.
        let gate = satoshi_actor(&w, ActorKind::Gate, 306);
        hold(&mut w, 0, 2);
        assert_eq!(w.actors[gate].state, state::LIT, "the gate opens");
        w.player = Player::new(Body::standing_on_tile(306, 51, PLAYER_W, PLAYER_H));
        w.player.facing = 1;
        press(&mut w, keys::B, 0, 30);
        assert_eq!(w.signed(), (1, 3), "the jail's key is signed");
        assert!(w.taken().contains(h) && w.taken().contains(gate), "and a saved run keeps them so");
    }

    #[test]
    fn the_cell_gate_holds_until_the_puppet_is_free() {
        let mut w = satoshi_on(301, 51);
        hold(&mut w, keys::RIGHT, 120);
        let gate = w.actors[satoshi_actor(&w, ActorKind::Gate, 306)].rect();
        assert!(w.player.body.rect().right() <= gate.x, "shut: the wassie can't get past");
    }

    #[test]
    fn a_shut_gate_stops_shots_so_its_key_cant_be_signed_through_the_bars() {
        let mut w = satoshi_on(303, 51);
        w.god = true;
        // Its guards still stand (outside the bricks), so the Puppet isn't free and the
        // gate stays shut.
        w.player.facing = 1;
        let mut events = Events::default();
        for _ in 0..4 {
            events.insert(press(&mut w, keys::B, 0, 20));
        }
        assert!(events.contains(Events::BLOCKED), "the bolts clank off the bars");
        assert_eq!(w.signed(), (0, 3));
    }

    #[test]
    fn satoshi_canyons_blocks_all_start_at_rest() {
        let mut w = World::new(4, Difficulty::Normal);
        let before = w.blocks;
        w.blocks.fall(w.level, |i| panic!("block {i} at {:?} has nothing under it", before.rect(i)));
    }

    #[test]
    fn the_vault_opens_only_once_all_three_keys_are_signed() {
        let mut w = World::new(4, Difficulty::Normal);
        let vault = satoshi_actor(&w, ActorKind::Vault, 316);
        let signers: Vec<usize> = (0..w.placed_actors().len()).filter(|&i| w.actors[i].kind == ActorKind::Signer).collect();
        assert_eq!(signers.len(), 3);
        for (n, &i) in signers.iter().enumerate() {
            hold(&mut w, 0, 2);
            assert_ne!(w.actors[vault].state, state::LIT, "shut with {n} signed");
            let r = w.actors[i].rect();
            w.player = Player::new(Body::standing_on_tile(r.centre_x().div_euclid(TILE) - 3, (r.bottom() - 1).div_euclid(TILE), PLAYER_W, PLAYER_H));
            w.player.facing = 1;
            w.snap_camera();
            press(&mut w, keys::B, 0, 30);
            assert_eq!(w.signed().0 as usize, n + 1, "signer {n} takes the shot");
        }
        hold(&mut w, 0, 2);
        assert_eq!(w.actors[vault].state, state::LIT, "all three signed: it opens");
    }

    #[test]
    fn a_stalactite_shakes_then_drops_on_the_wassie_and_is_back_after_a_respawn() {
        // On level 1, right under its first stalactite.
        let s0 = satoshi_actor(&World::new(4, Difficulty::Normal), ActorKind::Stalactite, 128);
        let mut w = World::new(4, Difficulty::Normal);
        let r = w.actors[s0].rect();
        w.player = Player::new(Body::standing_on_tile(r.centre_x().div_euclid(TILE), 75, PLAYER_W, PLAYER_H));
        w.snap_camera();
        assert!(r.y.rem_euclid(TILE) == 0 && w.level.tile(r.centre_x().div_euclid(TILE), r.y.div_euclid(TILE) - 1) == crate::Tile::Solid, "it hangs from the rock");
        let hp = w.player.hp;
        let (mut told, mut fell) = (None, None);
        for frame in 0..120 {
            w.step(&Input::default());
            let a = &w.actors[s0];
            if a.state == state::AIM && told.is_none() {
                told = Some(frame);
            }
            if a.state == state::LUNGE && fell.is_none() {
                fell = Some(frame);
            }
            if !a.alive {
                break;
            }
        }
        let (told, fell) = (told.expect("it shakes"), fell.expect("then drops"));
        assert!(fell - told >= crate::enemy::STALACTITE_TELL_FRAMES as i32 - 1, "the tell comes first");
        assert!(!w.actors[s0].alive && w.player.hp < hp, "it came down on the wassie and shattered");
        assert!(!w.actors[s0].killed);
        w.respawn(&mut Events::default());
        let a = &w.actors[s0];
        assert!(a.alive && a.state == state::IDLE && a.rect().y == r.y, "the trap is set again");
    }

    #[test]
    fn a_shot_knocks_a_stalactite_down_for_good() {
        let mut w = satoshi_on(124, 75);
        let s0 = satoshi_actor(&w, ActorKind::Stalactite, 128);
        w.actors[s0].awake = true;
        let r = w.actors[s0].rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), 0, -4 * FX);
        let mut events = Events::default();
        w.collide(&mut events);
        assert!(events.contains(Events::ENEMY_DOWN) && w.actors[s0].killed);
    }

    #[test]
    fn a_mine_cart_rattles_then_barrels_at_the_wassie_and_smashes_into_the_wall() {
        // A tunnel with a parked cart, the wassie east of it, and rock further east.
        static ROWS: [&str; 6] = [
            "########################################",
            "........................................",
            "........................................",
            "........................................",
            "........4...............P.........##....",
            "########################################",
        ];
        static LEVEL: Level = Level { rows: &ROWS, ..Level::BASE };
        let mut w = World::with_level(&LEVEL, 0, Difficulty::Normal);
        w.god = true;
        let c = satoshi_actor(&w, ActorKind::Cart, 8);
        let home = w.actors[c].body.x();
        let (mut told, mut rolled) = (None, None);
        for frame in 0..300 {
            w.step(&Input::default());
            let a = &w.actors[c];
            if a.state == state::AIM && told.is_none() {
                told = Some(frame);
                assert_eq!(a.facing, 1, "it turns toward the wassie");
            }
            if a.state == state::LUNGE && rolled.is_none() {
                rolled = Some(frame);
            }
            if !a.alive {
                break;
            }
        }
        let (told, rolled) = (told.expect("it rattles"), rolled.expect("then rolls"));
        assert!(rolled - told >= crate::enemy::CART_TELL_FRAMES as i32 - 1);
        let a = &w.actors[c];
        assert!(!a.alive && !a.killed && a.body.x() > home + 64, "smashed into the wall, east of where it stood");
        assert!(a.rect().h < crate::player::JUMP_APEX, "low enough to jump");
    }

    /// In THE INSCRIBER's vault, the fight on.
    fn inscriber_fight() -> World {
        let mut w = satoshi_on(336, 115);
        w.god = true;
        let events = hold(&mut w, 0, 2);
        assert!(w.arena && events.contains(Events::BOSS_START), "the arena closes");
        assert_eq!(w.boss.kind, crate::level::BossKind::Inscriber);
        w
    }

    #[test]
    fn the_inscriber_gazes_lasers_inscribes_and_slams_its_pickaxe() {
        let mut w = inscriber_fight();
        let mut seen = [false; 5];
        let (mut laser, mut sats, mut waves) = (false, false, false);
        let floor = w.boss.rect().bottom();
        for _ in 0..2400 {
            let before = w.boss.state;
            let events = w.step(&Input::default());
            for s in w.shots.iter().filter(|s| s.active) {
                match s.kind {
                    ShotKind::EyeLaser => {
                        laser = true;
                        let r = s.rect();
                        assert!(r.bottom() <= floor && floor - r.y < crate::player::JUMP_APEX / 2, "along the floor, low enough to jump");
                    }
                    ShotKind::Sat => sats = true,
                    ShotKind::Shockwave => waves = true,
                    _ => {}
                }
            }
            if events.contains(Events::ZAP) {
                assert_eq!(before, BossState::Laser, "the beam comes out of the Laser Eyes");
            }
            let i = match w.boss.state {
                BossState::Gaze => 0,
                BossState::Laser => 1,
                BossState::Inscribe => 2,
                BossState::Windup => 3,
                BossState::Stunned => 4,
                _ => continue,
            };
            seen[i] = true;
        }
        assert_eq!(seen, [true; 5], "gaze, laser, inscribe, heave, stuck");
        assert!(laser && sats && waves);
    }

    #[test]
    fn the_inscriber_stuck_takes_double_and_the_halving_halves_its_timers() {
        let mut w = inscriber_fight();
        w.boss.state = BossState::Stunned;
        w.boss.timer = 30;
        let hp = w.boss.hp;
        w.boss.damage(1, &mut Events::default());
        assert_eq!(w.boss.hp, hp - 2, "stuck in the rock, it takes double");
        // Past half health: the Halving.
        w.boss.state = BossState::Walk;
        w.boss.hp = crate::boss::INSCRIBER_HP / 2 + 1;
        let mut events = Events::default();
        w.boss.damage(1, &mut events);
        assert_eq!(w.boss.state, BossState::Overload);
        assert!(events.contains(Events::SLAM) && !w.boss.vulnerable(), "untouchable while it glitches");
        let mut zaps = 0;
        let mut gaze = None;
        for _ in 0..1600 {
            let events = w.step(&Input::default());
            if w.boss.state == BossState::Gaze && gaze.is_none() {
                gaze = Some(w.boss.timer);
            }
            if events.contains(Events::ZAP) {
                zaps += 1;
            }
        }
        assert!(gaze.unwrap() <= crate::boss::GAZE_FRAMES / 2, "its tell is halved");
        assert!(zaps >= 2 && zaps % 2 == 0, "the lasers come in pairs: {zaps}");
    }

    #[test]
    fn beating_the_inscriber_spills_its_hoard_and_clears_the_level() {
        let mut w = inscriber_fight();
        let (diamonds, coins) = (w.diamonds, w.coins);
        w.boss.state = BossState::Walk;
        w.boss.hp = 1;
        // The last bolt, into its chest.
        let r = w.boss.rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.centre_x(), r.centre_y(), FX, 0);
        let mut events = w.step(&Input::default());
        assert!(events.contains(Events::BOSS_DOWN));
        for _ in 0..crate::boss::INSCRIBER_DYING_FRAMES + 2 {
            events.insert(w.step(&Input::default()));
        }
        assert!(events.contains(Events::LEVEL_CLEAR) && w.cleared);
        assert_eq!((w.diamonds, w.coins), (diamonds + HOARD_DIAMONDS, coins + HOARD_COINS));
    }

    // Ethereum City's rules on little test maps: laser grids, gas pumps, GPU rigs and
    // plasma crates.

    /// A hall eight rows tall under a rock ceiling (rows 0-8), a laser grid at column 12
    /// and a gas pump at column 30, on the floor of row 16.
    static GRID_HALL: Level = Level {
        rows: &[
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "........................................",
            "...P........7.................8.........",
            "########################################",
            "########################################",
            "########################################",
            "########################################",
        ],
        ..Level::BASE
    };

    fn grid_hall() -> (World, usize) {
        let mut w = World::with_level(&GRID_HALL, 0, Difficulty::Normal);
        let g = w.actors.iter().position(|a| a.kind == ActorKind::Grid).unwrap();
        w.player = Player::new(Body::standing_on_tile(9, 15, PLAYER_W, PLAYER_H));
        w.snap_camera();
        (w, g)
    }

    #[test]
    fn a_laser_grid_runs_from_its_feet_to_the_rock_above_at_most_twenty_tiles() {
        let (w, g) = grid_hall();
        assert_eq!(w.actors[g].rect(), Rect::new(12 * TILE, 9 * TILE, 8, 7 * TILE), "up to the ceiling");
        static SKY: Level = Level {
            rows: &[
                "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....",
                "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", ".7..", "####",
            ],
            ..Level::BASE
        };
        assert_eq!(enemy::grid_height(&SKY, 1, 24), enemy::GRID_MAX_TILES * TILE, "capped under open sky");
        let mut w = World::with_level(&SKY, 0, Difficulty::Normal);
        let g = w.actors.iter().position(|a| a.kind == ActorKind::Grid).unwrap();
        let tall = w.actors[g].rect();
        assert_eq!(tall.bottom(), 25 * TILE);
        w.actors[g].reset();
        assert_eq!(w.actors[g].rect(), tall, "a respawn keeps its height");
    }

    #[test]
    fn the_shield_phases_through_a_laser_grid_for_two_charges_once_per_crossing() {
        let (mut w, g) = grid_hall();
        shielded(&mut w);
        let grid = w.actors[g].rect();
        let events = hold(&mut w, keys::RIGHT, 40);
        assert!(events.contains(Events::GRID) && events.contains(Events::SHIELD));
        assert!(!events.contains(Events::HIT) && !events.contains(Events::SHOCK));
        assert!(w.player.body.rect().x >= grid.right(), "through: {:?}", w.player.body.rect());
        assert_eq!(w.shield, SHIELD_MAX - GRID_COST, "paid once, however long it took to cross");
        assert_eq!(w.grid_pass, None, "and out the other side");
        // Back the other way is another crossing.
        hold(&mut w, keys::LEFT, 40);
        assert!(w.player.body.rect().right() <= grid.x);
        assert_eq!(w.shield, SHIELD_MAX - 2 * GRID_COST);
        // Shots go through it.
        w.shots = [Shot::EMPTY; MAX_SHOTS];
        let r = w.player.body.rect();
        shot::spawn(&mut w.shots, ShotKind::Bolt, r.right(), r.centre_y(), 4 * FX, 0);
        hold(&mut w, 0, 8);
        assert!(w.shots[0].active && w.shots[0].rect().x > grid.right(), "a bolt flies through");
    }

    #[test]
    fn a_dry_grid_throws_the_wassie_back_with_a_shock() {
        // No shield at all: thrown back, and it hurts.
        let (mut w, g) = grid_hall();
        let grid = w.actors[g].rect();
        let hp = w.player.hp;
        let events = hold(&mut w, keys::RIGHT, 30);
        assert!(events.contains(Events::SHOCK) && events.contains(Events::HIT) && !events.contains(Events::GRID));
        assert_eq!(w.player.hp, hp - SPIKE_DAMAGE, "one jolt: it blinks after");
        hold(&mut w, keys::RIGHT, 60);
        assert!(w.player.body.rect().right() <= grid.x, "it never gets through");
        // A charge short: thrown back, the shield soaking up the jolt.
        let (mut w, _) = grid_hall();
        shielded(&mut w);
        w.shield = GRID_COST - 1;
        let hp = w.player.hp;
        let events = hold(&mut w, keys::RIGHT, 30);
        assert!(events.contains(Events::SHOCK) && !events.contains(Events::GRID));
        assert_eq!((w.player.hp, w.shield), (hp, 0));
        assert!(w.player.body.rect().right() <= grid.x);
    }

    #[test]
    fn god_mode_still_pays_for_a_grid() {
        let (mut w, g) = grid_hall();
        w.god = true;
        shielded(&mut w);
        hold(&mut w, keys::RIGHT, 40);
        assert!(w.player.body.rect().x >= w.actors[g].rect().right());
        assert_eq!(w.shield, SHIELD_MAX - GRID_COST, "the route bot spends charges too");
        // Dry, god mode is only thrown back.
        let (mut w, g) = grid_hall();
        w.god = true;
        shielded(&mut w);
        w.shield = 1;
        hold(&mut w, keys::RIGHT, 60);
        assert!(w.player.body.rect().right() <= w.actors[g].rect().x);
        assert_eq!((w.shield, w.player.hp), (1, MAX_HP));
    }

    #[test]
    fn a_gas_pump_tops_up_the_shield_and_only_the_shield() {
        let mut w = World::with_level(&GRID_HALL, 0, Difficulty::Normal);
        let p = w.actors.iter().position(|a| a.kind == ActorKind::Pump).unwrap();
        assert_eq!((w.actors[p].rect().w, w.actors[p].rect().h), (16, 32));
        let events = touch_only(&mut w, p);
        assert!(!events.contains(Events::PUMP) && w.shield == 0, "nothing to fill without the shield");
        shielded(&mut w);
        w.shield = 1;
        let events = touch_only(&mut w, p);
        assert!(events.contains(Events::PUMP));
        assert_eq!(w.shield, SHIELD_MAX);
        assert!(w.actors[p].alive && w.actors[p].timer > 0, "it is still there, pumping");
        assert!(!touch_only(&mut w, p).contains(Events::PUMP), "full: nothing to do");
        w.shield = 0;
        assert!(touch_only(&mut w, p).contains(Events::PUMP), "again and again");
        assert_eq!(w.shield, SHIELD_MAX);
        let taken = w.taken();
        assert!(!taken.contains(p), "nothing to save");
    }

    /// GPU rigs and plasma crates on a floor (row 16): a rig at column 10, a plasma
    /// crate at 20, a plasma crate on a rig at 30, and plasma crates side by side up on
    /// a girder (row 10) at 42 and 44.
    static CRATES: Level = Level {
        rows: &[
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "................................................",
            "..........................................0.0...",
            "..........................................====..",
            "................................................",
            "................................................",
            "..............................0.................",
            "................................................",
            "...P......9.........0.........9.................",
            "################################################",
            "################################################",
            "################################################",
            "################################################",
        ],
        ..Level::BASE
    };

    fn crates_at(tx: i32, ty: i32) -> World {
        let mut w = World::with_level(&CRATES, 0, Difficulty::Normal);
        w.player = Player::new(Body::standing_on_tile(tx, ty, PLAYER_W, PLAYER_H));
        w.snap_camera();
        hold(&mut w, 0, 2);
        w
    }

    fn block_at(w: &World, tx: i32, ty: i32) -> usize {
        w.blocks.at_px(tx * TILE + 4, ty * TILE + 4).expect("a block there")
    }

    fn bolts(w: &mut World, n: usize) -> Events {
        let mut events = Events::default();
        for _ in 0..n {
            events.insert(press(w, keys::B, 0, 1));
            events.insert(hold(w, 0, 14));
        }
        events
    }

    #[test]
    fn a_gpu_rig_takes_three_bolts_and_whats_on_it_comes_down() {
        let mut w = crates_at(26, 15);
        w.player.facing = 1;
        let rig = block_at(&w, 30, 15);
        let crate_on_top = block_at(&w, 30, 13);
        assert_eq!(w.actors[w.blocks.slots()[rig] as usize].kind, ActorKind::Block(crate::block::BlockLook::Rig));
        bolts(&mut w, 2);
        let hp = |w: &World| w.actors[w.blocks.slots()[rig] as usize].hp;
        assert_eq!(hp(&w), 1);
        assert!(!w.blocks.is_broken(rig), "two bolts only crack it");
        let events = bolts(&mut w, 1);
        assert!(w.blocks.is_broken(rig) && events.contains(Events::BREAK), "the third brings it down");
        hold(&mut w, 0, 40);
        assert!(!w.blocks.is_broken(crate_on_top), "a plasma crate falls like any block, and lands whole");
        assert_eq!(w.blocks.rect(crate_on_top).bottom(), 16 * TILE, "on the floor");
    }

    #[test]
    fn bolts_and_beams_clank_off_a_plasma_crate() {
        let mut w = crates_at(16, 15);
        shielded(&mut w);
        w.player.facing = 1;
        let b = block_at(&w, 20, 15);
        let slot = w.blocks.slots()[b] as usize;
        let mut events = bolts(&mut w, 6);
        // And a charged beam.
        events.insert(hold(&mut w, keys::B, CHARGE_FRAMES as usize + 2));
        events.insert(hold(&mut w, 0, 20));
        assert!(events.contains(Events::BEAM) && events.contains(Events::BLOCKED), "clang");
        assert!(!events.contains(Events::BREAK) && !w.blocks.is_broken(b));
        assert_eq!(w.actors[slot].hp, w.actors[slot].kind.max_hp(), "not a scratch");
        assert_eq!(w.shield, SHIELD_MAX, "shots cost the shield nothing");
    }

    #[test]
    fn the_shield_bubble_shatters_a_plasma_crate_pushed_into_from_the_side() {
        // Without a charge it is a wall.
        let mut w = crates_at(16, 15);
        let b = block_at(&w, 20, 15);
        hold(&mut w, keys::RIGHT, 40);
        assert!(!w.blocks.is_broken(b) && w.player.body.rect().right() <= 20 * TILE);
        shielded(&mut w);
        w.shield = 0;
        hold(&mut w, keys::RIGHT, 20);
        assert!(!w.blocks.is_broken(b), "a dry shield does nothing");
        // Standing beside it without pushing doesn't break it either.
        w.shield = SHIELD_MAX;
        hold(&mut w, 0, 20);
        assert!(!w.blocks.is_broken(b));
        let events = hold(&mut w, keys::RIGHT, 2);
        assert!(w.blocks.is_broken(b) && events.contains(Events::BREAK) && events.contains(Events::SHIELD));
        assert_eq!(w.shield, SHIELD_MAX - 1, "a charge");
        let slot = w.blocks.slots()[b] as usize;
        assert!(w.taken().contains(slot), "saved broken with the run");
        hold(&mut w, keys::RIGHT, 30);
        assert!(w.player.body.rect().x > 20 * TILE, "the way is open");
        // God mode pays as well.
        let mut w = crates_at(16, 15);
        w.god = true;
        shielded(&mut w);
        let b = block_at(&w, 20, 15);
        hold(&mut w, keys::RIGHT, 40);
        assert!(w.blocks.is_broken(b));
        assert_eq!(w.shield, SHIELD_MAX - 1);
    }

    #[test]
    fn standing_on_a_plasma_crate_never_breaks_it() {
        let mut w = crates_at(20, 13);
        shielded(&mut w);
        let b = block_at(&w, 20, 15);
        assert!(w.player.grounded && w.player.body.rect().bottom() == 14 * TILE, "on top");
        hold(&mut w, 0, 30);
        // Jump and land on it again.
        press(&mut w, keys::A, 0, 20);
        hold(&mut w, 0, 40);
        assert!(w.player.grounded && w.player.body.rect().bottom() == 14 * TILE, "back on top");
        assert!(!w.blocks.is_broken(b));
        assert_eq!(w.shield, SHIELD_MAX);
    }

    #[test]
    fn a_head_bump_shatters_a_plasma_crate_overhead_one_a_frame() {
        // Under the seam of two crates up on the girder: both over its head.
        let mut w = crates_at(44, 15);
        w.player.body.x_fx = (44 * TILE - PLAYER_W / 2) * FX;
        shielded(&mut w);
        let (left, right) = (block_at(&w, 42, 9), block_at(&w, 44, 9));
        let r = w.player.body.rect();
        assert!(r.x < w.blocks.rect(left).right() && r.right() > w.blocks.rect(right).x, "under both");
        let mut broken = 0;
        let mut events = w.step(&Input::from_keys(keys::A, 0));
        for _ in 0..40 {
            events.insert(w.step(&Input::from_keys(keys::A, keys::A)));
            let now = [left, right].iter().filter(|&&b| w.blocks.is_broken(b)).count();
            assert!(now - broken <= 1, "one a frame");
            broken = now;
        }
        assert!(broken >= 1 && events.contains(Events::BREAK) && events.contains(Events::SHIELD));
        assert_eq!(w.shield as usize, SHIELD_MAX as usize - broken, "a charge each");
    }

    /// The route bot on a corridor with a rig, a plasma crate and a grid in its way: it
    /// shoots the rig, walks the crate and the grid down with the shield.
    #[test]
    fn the_route_bot_gets_through_rigs_crates_and_grids_with_the_shield() {
        static WAY: Level = Level {
            rows: &[
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
                "..................................................",
                "..................................................",
                "..................................................",
                "..................................................",
                "..................................................",
                "..................................................",
                "...P........9.......0.......7.........C...........",
                "##################################################",
                "##################################################",
                "##################################################",
                "##################################################",
            ],
            route: &[(44, 15)],
            explore: true,
            ..Level::BASE
        };
        let mut w = World::with_level(&WAY, 0, Difficulty::Normal);
        w.god = true;
        shielded(&mut w);
        let mut bot = crate::bot::Bot::default();
        let mut previous = 0;
        for _ in 0..3000 {
            let keys = bot.keys(&w, previous);
            w.step(&Input::from_keys(keys, previous));
            previous = keys;
            if bot.step() == 1 {
                break;
            }
        }
        assert_eq!(bot.step(), 1, "stuck at x={}", w.player.body.x());
        assert!((0..w.blocks.len()).all(|b| w.blocks.is_broken(b)), "the rig shot, the crate shattered");
        assert_eq!(w.shield, SHIELD_MAX - 1 - GRID_COST);
    }
}
