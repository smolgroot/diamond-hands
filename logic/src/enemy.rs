//! Everything placed on the map besides terrain: villains, pickups and checkpoints.
//! Villains are small state machines that only run while near the camera.

use crate::{
    FX, TILE,
    block::{BlockLook, Map},
    level::{Level, Terrain},
    physics::{Body, Rect},
    player::GRAVITY_FX,
    rig,
    shot::{self, MAX_SHOTS, Shot, ShotKind},
    world::Difficulty,
};

/// At most 256, for the [`ActorSet`] masks a piercing beam keeps of the actors it has
/// hit and a save keeps of those taken. Every `World` holds this many, on the heap.
pub const MAX_ACTORS: usize = 240;
const _: () = assert!(MAX_ACTORS <= ActorSet::CAPACITY);

/// One bit per actor slot: what a run has taken, or the actors a piercing beam has hit.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ActorSet(pub [u128; 2]);

impl ActorSet {
    pub const EMPTY: ActorSet = ActorSet([0; 2]);
    pub const CAPACITY: usize = 256;

    pub const fn contains(&self, i: usize) -> bool {
        self.0[i / 128] & (1 << (i % 128)) != 0
    }

    pub fn insert(&mut self, i: usize) {
        self.0[i / 128] |= 1 << (i % 128);
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum ActorKind {
    Diamond,
    Heal,
    Checkpoint,
    /// Walks ledges, turns at the edge, fires when the wassie is in line.
    Sentry,
    /// Spider-bot: crouches, revs up, then lunges.
    Crawler,
    /// Hovers overhead and drops EMP bombs.
    Drone,
    /// Rolls in from the right, bouncing.
    Mine,
    /// Gold coin, the casino's currency.
    Coin,
    /// A plasma cell for CL207's shield.
    Part,
    /// The jetpack, lying where an explorable level hides it.
    Jetpack,
    /// The elevator's access terminal: off until the wassie presses Up at it.
    Terminal,
    /// Casino croupier bot: deals a fan of three cards.
    Dealer,
    /// Armoured security bot on the upper floors: closes in and fires bursts.
    Guard,
    /// A clay dinosaur loose in the MagicEden zoo: ambles about, roars, then charges.
    /// Once the power is back it is home again, still roaming, but penned in by the
    /// live [`ActorKind::Fence`]s.
    Dino,
    /// Someone to talk to; what they say is the level's [`Level::npcs`] entry, by
    /// their order among the people on the map.
    Npc,
    /// The Wormhole portal: stepping in ends the level.
    Portal,
    /// A gate that stays shut until the power is back.
    Gate,
    /// A blockade bot at the Wormhole terminal's door: armoured, only a Cannonball slam
    /// breaks it. While one stands in a doorway, that door is jammed.
    Blockade,
    /// Someone locked up by a boss: speaks only once its jailer is beaten, then hands
    /// over a reward (Smolsnip, in the Big Crab Bot's lair).
    Prisoner,
    /// A crab bot on the beach and in the tunnels under it: scuttles sideways, raises its
    /// claws, then snaps forward.
    Crab,
    /// A block of sand, a crate or a clod of soil that the wassie can shoot apart: solid
    /// terrain until it breaks (see [`crate::block`]).
    Block(BlockLook),
    /// A Bad Cop bot on Ethereum City's beat: walks behind a riot shield that stops bolts
    /// from the front, and lobs canisters at the wassie. Throwing, it lowers the shield.
    Cop,
    /// A green emerald: puts a charge back in the plasma shield.
    Emerald,
    /// CL207, in the Wormhole building's Ethereum City office: someone to talk to, who
    /// hands over the plasma shield once.
    Mentor,
    /// A stalactite in the Satoshi mines: it hangs from the rock until the wassie walks
    /// under, shakes (the tell), then drops and shatters. A shot knocks it down for good.
    Stalactite,
    /// A runaway mine cart full of gold: parked until the wassie comes along its rails,
    /// it rattles (the tell), then barrels at it until it smashes into a wall.
    Cart,
    /// Someone held by Bad Cop bots (the Bitcoin Puppet, in Satoshi Canyon's jail): it
    /// speaks up once the cops guarding it are beaten. Freed, it opens the gates and
    /// tips the wassie some gold coins.
    Hostage,
    /// An electric fence post in the MagicEden zoo: dead while the power is cut, then a
    /// crackling curtain up the post that no dino gets past and that shocks the
    /// wassie. The pens it closes are off the way through, under walkways.
    Fence,
    /// BORED KONG's plasma laser grid in Ethereum City: an emitter on the floor whose
    /// curtain runs up to the rock above ([`grid_height`]), a wall that throws the
    /// wassie back with a shock. The plasma shield phases through it for
    /// [`GRID_COST`](crate::world::GRID_COST) charges a crossing. Always live; shots
    /// and villains pass through it.
    Grid,
    /// A gas pump in Ethereum City: touching it with the plasma shield on tops the
    /// shield back up to full, as often as the wassie likes. Its `timer` runs down
    /// from [`PUMP_FILL_FRAMES`] after it filled the shield.
    Pump,
    /// A lever in Satoshi Canyon: a shot flips every lever of its [`Actor::channel`].
    /// Lit while the channel is on (see [`crate::rig`] for it and the four below).
    Lever,
    /// A rideable mine cart, lift or tram bucket: its body is its deck, moved by
    /// `World` along its line ([`crate::rig::Wagons`]).
    Wagon,
    /// A key console: the first shot signs it, for good. Lit once signed.
    Signer,
    /// The Inscriber's vault door: lit (open) once every signer in the level has signed.
    Vault,
    /// An iron gate: lit (open) exactly while its channel is on.
    IronGate,
    /// A doorway of Sol City, one of a pair: Up in front of it takes the wassie through
    /// to the other. Its [`Actor::channel`] is the pair's link, 1 to 15 (0 unwired), and
    /// its look is the level's [`Level::door_at`]. Not a wall: see
    /// [`ActorKind::is_door`] for those.
    Door,
    /// The Cannonball: gear that lets the wassie slam straight down (Down and A in the
    /// air), breaking floors. Owned while this pickup is taken.
    GearCannonball,
    /// The Bass Cannon: gear that turns the charged beam into one that shatters chrome.
    /// Owned while this pickup is taken.
    GearBass,
}

impl ActorKind {
    pub fn from_marker(c: u8) -> Option<ActorKind> {
        Some(match c {
            b'o' => ActorKind::Diamond,
            b'+' => ActorKind::Heal,
            b'C' => ActorKind::Checkpoint,
            b'b' => ActorKind::Sentry,
            b's' => ActorKind::Crawler,
            b'v' => ActorKind::Drone,
            b't' => ActorKind::Mine,
            b'$' => ActorKind::Coin,
            b'p' => ActorKind::Part,
            b'J' => ActorKind::Jetpack,
            b'E' => ActorKind::Terminal,
            b'd' => ActorKind::Dealer,
            b'g' => ActorKind::Guard,
            b'x' => ActorKind::Dino,
            b'e' | b'c' => ActorKind::Npc,
            b'w' => ActorKind::Portal,
            b'h' => ActorKind::Gate,
            b'm' => ActorKind::Blockade,
            b'a' => ActorKind::Crab,
            b'f' => ActorKind::Prisoner,
            b'n' | b'u' | b'y' | b'1' | b'2' | b'9' | b'0' => ActorKind::Block(BlockLook::from_marker(c)?),
            b'z' => ActorKind::Cop,
            b'i' => ActorKind::Emerald,
            b'I' => ActorKind::Mentor,
            b'3' => ActorKind::Stalactite,
            b'4' => ActorKind::Cart,
            b'5' => ActorKind::Hostage,
            b'6' => ActorKind::Fence,
            b'7' => ActorKind::Grid,
            b'8' => ActorKind::Pump,
            b'!' => ActorKind::Lever,
            b'_' => ActorKind::Wagon,
            b'?' => ActorKind::Signer,
            b']' => ActorKind::Vault,
            b'[' => ActorKind::IronGate,
            b'(' | b')' => ActorKind::Block(BlockLook::from_marker(c)?),
            b'@' => ActorKind::Door,
            b'<' => ActorKind::GearCannonball,
            b'>' => ActorKind::GearBass,
            _ => return None,
        })
    }

    /// Width and height in pixels. A laser grid's height is the least it can be: its
    /// curtain's real height comes from the map, where it is placed ([`grid_height`]).
    pub fn size(self) -> (i32, i32) {
        match self {
            ActorKind::Diamond => (8, 8),
            ActorKind::Heal => (10, 10),
            ActorKind::Checkpoint => (8, 24),
            ActorKind::Sentry => (16, 26),
            ActorKind::Crawler => (16, 14),
            ActorKind::Drone => (16, 10),
            ActorKind::Mine => (12, 12),
            ActorKind::Coin => (8, 8),
            ActorKind::Part => (10, 12),
            ActorKind::Jetpack => (12, 16),
            ActorKind::Terminal => (12, 20),
            ActorKind::Dealer => (14, 22),
            ActorKind::Guard => (16, 26),
            ActorKind::Dino => (20, 24),
            ActorKind::Npc => (14, 28),
            ActorKind::Portal => (16, 52),
            ActorKind::Gate => (16, 32),
            ActorKind::Blockade => (16, 26),
            ActorKind::Crab => (22, 16),
            ActorKind::Prisoner => (20, 46),
            ActorKind::Block(_) => (16, 16),
            ActorKind::Cop => (16, 26),
            ActorKind::Emerald => (10, 10),
            ActorKind::Mentor => (14, 28),
            ActorKind::Stalactite => (10, 20),
            ActorKind::Cart => (24, 14),
            ActorKind::Hostage => (18, 28),
            ActorKind::Fence => (8, FENCE_H),
            ActorKind::Grid => (8, TILE),
            ActorKind::Pump => (16, 32),
            ActorKind::Lever => (12, 16),
            ActorKind::Wagon => (rig::DECK_W, rig::DECK_H),
            ActorKind::Signer => (14, 28),
            ActorKind::Vault => (16, 64),
            ActorKind::IronGate => (16, 32),
            ActorKind::Door => (16, 32),
            ActorKind::GearCannonball | ActorKind::GearBass => (16, 16),
        }
    }

    /// What a beaten bot leaves behind when it doesn't just blow apart.
    pub fn wreck(self) -> Option<crate::fx::FxKind> {
        match self {
            ActorKind::Sentry => Some(crate::fx::FxKind::Wreck),
            ActorKind::Guard => Some(crate::fx::FxKind::NinjaWreck),
            ActorKind::Crab => Some(crate::fx::FxKind::CrabWreck),
            ActorKind::Cop => Some(crate::fx::FxKind::CopWreck),
            _ => None,
        }
    }

    pub fn is_enemy(self) -> bool {
        matches!(
            self,
            ActorKind::Sentry
                | ActorKind::Crawler
                | ActorKind::Drone
                | ActorKind::Mine
                | ActorKind::Dealer
                | ActorKind::Guard
                | ActorKind::Dino
                | ActorKind::Blockade
                | ActorKind::Crab
                | ActorKind::Cop
                | ActorKind::Stalactite
                | ActorKind::Cart
        )
    }

    /// Gold coins a bot pays out when beaten in a casino level.
    pub fn bounty(self) -> u32 {
        match self {
            ActorKind::Guard => 3,
            ActorKind::Sentry | ActorKind::Dealer | ActorKind::Cop => 2,
            ActorKind::Crawler | ActorKind::Drone | ActorKind::Mine | ActorKind::Crab => 1,
            _ => 0,
        }
    }

    pub fn max_hp(self) -> i32 {
        match self {
            ActorKind::Guard => 6,
            ActorKind::Dino | ActorKind::Cop => 4,
            ActorKind::Block(look) => look.hp(),
            ActorKind::Sentry | ActorKind::Dealer | ActorKind::Crab | ActorKind::Cart => 3,
            ActorKind::Crawler | ActorKind::Drone => 2,
            _ => 1,
        }
    }

    pub fn contact_damage(self) -> i32 {
        match self {
            ActorKind::Sentry
            | ActorKind::Crawler
            | ActorKind::Guard
            | ActorKind::Dino
            | ActorKind::Blockade
            | ActorKind::Crab
            | ActorKind::Cop
            | ActorKind::Stalactite
            | ActorKind::Cart => 2,
            _ => 1,
        }
    }

    /// Checkpoints stay lit, terminals on, gates open, levers thrown and signers signed
    /// through a respawn, and a saved run brings them back that way.
    pub fn keeps_state(self) -> bool {
        matches!(
            self,
            ActorKind::Checkpoint
                | ActorKind::Terminal
                | ActorKind::Gate
                | ActorKind::Prisoner
                | ActorKind::Mentor
                | ActorKind::Hostage
                | ActorKind::Lever
                | ActorKind::Signer
        )
    }

    /// Part of the machinery ([`crate::rig`]): `World` runs it every frame, wherever the
    /// camera is, rather than [`Actor::update`] near it.
    pub fn is_rigged(self) -> bool {
        matches!(self, ActorKind::Lever | ActorKind::Wagon | ActorKind::Signer | ActorKind::Vault | ActorKind::IronGate)
    }

    /// A wall to the wassie until it is lit (open): see `World`'s gate rule. A
    /// [`ActorKind::Door`] doorway is not one.
    pub fn is_door(self) -> bool {
        matches!(self, ActorKind::Gate | ActorKind::Vault | ActorKind::IronGate)
    }

    /// Someone to talk to: their lines are the level's [`Level::npcs`], in map order.
    pub fn is_person(self) -> bool {
        matches!(self, ActorKind::Npc | ActorKind::Prisoner | ActorKind::Mentor | ActorKind::Hostage)
    }

    /// Picked up by touching it.
    pub fn is_pickup(self) -> bool {
        matches!(
            self,
            ActorKind::Diamond
                | ActorKind::Heal
                | ActorKind::Coin
                | ActorKind::Part
                | ActorKind::Jetpack
                | ActorKind::Emerald
                | ActorKind::GearCannonball
                | ActorKind::GearBass
        )
    }

    /// Floats instead of falling.
    fn flies(self) -> bool {
        matches!(
            self,
            ActorKind::Stalactite
                | ActorKind::Drone
                | ActorKind::Diamond
                | ActorKind::Heal
                | ActorKind::Checkpoint
                | ActorKind::Coin
                | ActorKind::Part
                | ActorKind::Jetpack
                | ActorKind::Emerald
        )
    }
}

/// Where a sentry's cannon fires from: ahead of its centre, and up from its feet.
pub const SENTRY_MUZZLE: (i32, i32) = (17, 16);
/// Where a guard's gun fires from: ahead of its centre, and up from its feet.
pub const GUARD_MUZZLE: (i32, i32) = (18, 16);
/// Frames between the shots of a guard's burst.
pub const GUARD_BURST_GAP: u16 = 8;
/// Frames a guard holds its aim after the last shot of a burst.
pub const GUARD_RECOIL_FRAMES: u16 = 10;
/// Frames a sentry stands rocking back after a shot.
pub const SENTRY_RECOIL_FRAMES: u16 = 14;

/// Crawler and sentry behaviour states.
pub mod state {
    pub const IDLE: u8 = 0;
    pub const AIM: u8 = 1;
    pub const LUNGE: u8 = 2;
    pub const RETURN: u8 = 3;
    /// A sentry rocking back from its shot, cannon still up.
    pub const RECOIL: u8 = 4;
    /// Checkpoint flag that has been touched, a terminal switched on, or a gate open.
    pub const LIT: u8 = 1;
}

/// How tall a zoo fence's curtain stands over its post's feet: as tall as a dino, and
/// low enough to pass under a walkway four tiles up.
pub const FENCE_H: i32 = 24;

/// The tallest a laser grid's curtain stands over its emitter's feet, in tiles, where
/// no rock above stops it sooner.
pub const GRID_MAX_TILES: i32 = 20;
/// Frames a gas pump shows it is filling the shield, after it did.
pub const PUMP_FILL_FRAMES: u16 = 40;

/// How tall the curtain of a laser grid whose marker is at tile `(tx, ty)` stands, in
/// pixels: from its feet (the bottom of that tile) up through air and girders to the
/// first rock above, at most [`GRID_MAX_TILES`] tiles.
pub fn grid_height(level: &Level, tx: i32, ty: i32) -> i32 {
    let mut tiles = 0;
    while tiles < GRID_MAX_TILES && ty - tiles >= 0 && level.tile(tx, ty - tiles) != crate::level::Tile::Solid {
        tiles += 1;
    }
    tiles.max(1) * TILE
}

/// How long a dino roars before it charges, and how long the charge lasts.
pub const DINO_ROAR_FRAMES: u16 = 30;
pub const DINO_CHARGE_FRAMES: u16 = 36;
/// Where a blockade bot fires from, and how often.
pub const BLOCKADE_MUZZLE: (i32, i32) = (17, 16);
const BLOCKADE_EVERY: u16 = 90;
/// A crab bot: how long it holds its claws up before it snaps (the tell), how long the
/// snap lasts, and how long it backs off after.
pub const CRAB_TELL_FRAMES: u16 = 22;
pub const CRAB_SNAP_FRAMES: u16 = 16;
pub const CRAB_BACK_FRAMES: u16 = 24;
/// How near (across) and how level (up and down) the wassie must be to set it off.
const CRAB_REACH: (i32, i32) = (64, 18);
/// A Bad Cop: how long it winds up a throw (the tell: the shield comes down), how long
/// it stays open after letting go, and how far it sees across and up or down.
pub const COP_TELL_FRAMES: u16 = 26;
pub const COP_THROW_FRAMES: u16 = 18;
const COP_SIGHT: (i32, i32) = (120, 48);
/// Frames a canister is in the air before it comes down where the wassie stood.
const CANISTER_FRAMES: i32 = 40;
/// Where a cop's hand lets go of a canister: ahead of its centre, and up from its feet.
pub const COP_HAND: (i32, i32) = (6, 26);
/// A stalactite: how far either side of it, and how far below, the wassie sets it off;
/// how long it shakes before it drops (the tell).
const STALACTITE_REACH: (i32, i32) = (20, 112);
pub const STALACTITE_TELL_FRAMES: u16 = 26;
/// A mine cart: how far along its rails (and how far off them, up or down) it sees the
/// wassie coming, how long it rattles before it goes (the tell), and how fast it rolls.
const CART_SIGHT: (i32, i32) = (128, 24);
pub const CART_TELL_FRAMES: u16 = 30;
const CART_FX: i32 = 11 * FX / 4;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Actor {
    pub kind: ActorKind,
    pub body: Body,
    /// Spawn position (top-left, pixels), where a respawn puts it back.
    pub home: (i32, i32),
    pub hp: i32,
    pub alive: bool,
    /// Shot down or collected: stays gone after a respawn. Actors that merely left
    /// (a mine rolling off screen) come back.
    pub killed: bool,
    pub awake: bool,
    pub facing: i32,
    pub state: u8,
    pub timer: u16,
    /// Frames left flashing white after a hit.
    pub flash: u8,
    /// Shots left in a burst.
    pub count: u8,
    /// The channel of a lever, wagon or iron gate ([`crate::rig`]), or a doorway's
    /// link; 0 for the rest.
    pub channel: u8,
}

impl Actor {
    pub const EMPTY: Actor = Actor {
        kind: ActorKind::Diamond,
        body: Body {
            x_fx: 0,
            y_fx: 0,
            vx_fx: 0,
            vy_fx: 0,
            w: 0,
            h: 0,
        },
        home: (0, 0),
        hp: 0,
        alive: false,
        killed: false,
        awake: false,
        facing: -1,
        state: 0,
        timer: 0,
        flash: 0,
        count: 0,
        channel: 0,
    };

    /// Places `kind` for a marker at tile `(tx, ty)` of `level`: as [`Actor::spawn`],
    /// with a laser grid's curtain as tall as the map lets it stand there, and a doorway
    /// where and as its wiring ([`Level::doors`]) has it.
    pub fn spawn_in(level: &Level, kind: ActorKind, tx: i32, ty: i32) -> Actor {
        let mut a = Actor::spawn(kind, tx, ty);
        if kind == ActorKind::Grid {
            let h = grid_height(level, tx, ty);
            a.body.y_fx = ((ty + 1) * TILE - h) * FX;
            a.body.h = h;
            a.home = (a.body.x(), a.body.y());
        }
        if kind == ActorKind::Door
            && let Some(door) = level.door_at(tx, ty)
        {
            a.channel = door.link;
            a.body.x_fx = (door.x - a.body.w / 2) * FX;
            a.home = (a.body.x(), a.body.y());
        }
        a
    }

    /// Places `kind` for a marker at tile `(tx, ty)`: walkers stand on the tile's
    /// bottom edge, fliers and pickups are centred in it. A wagon's marker is the second
    /// tile of its deck.
    pub fn spawn(kind: ActorKind, tx: i32, ty: i32) -> Actor {
        let (w, h) = kind.size();
        let body = if let ActorKind::Block(_) = kind {
            // The marker is the block's bottom-left tile.
            Body {
                x_fx: tx * TILE * FX,
                y_fx: ((ty + 1) * TILE - h) * FX,
                w,
                h,
                ..Body::default()
            }
        } else if kind == ActorKind::Wagon {
            Body {
                x_fx: (tx - 1) * TILE * FX,
                y_fx: ty * TILE * FX,
                w,
                h,
                ..Body::default()
            }
        } else if kind == ActorKind::Stalactite {
            Body {
                x_fx: (tx * TILE + TILE / 2 - w / 2) * FX,
                y_fx: ty * TILE * FX,
                w,
                h,
                ..Body::default()
            }
        } else if kind.flies() && kind != ActorKind::Checkpoint {
            let x = tx * TILE + TILE / 2 - w / 2;
            let y = ty * TILE + TILE / 2 - h / 2;
            Body {
                x_fx: x * FX,
                y_fx: y * FX,
                w,
                h,
                ..Body::default()
            }
        } else {
            Body::standing_on_tile(tx, ty, w, h)
        };
        Actor {
            kind,
            body,
            home: (body.x(), body.y()),
            hp: kind.max_hp(),
            alive: true,
            ..Actor::EMPTY
        }
    }

    pub fn rect(&self) -> Rect {
        self.body.rect()
    }

    /// Back to the spawn point, asleep, at full health, unless it was killed or
    /// collected. Used when the player respawns. Checkpoints keep their lit state.
    pub fn reset(&mut self) {
        if self.killed {
            return;
        }
        let (x, y) = self.home;
        // A laser grid keeps the height the map gave it.
        let (w, h) = if self.kind == ActorKind::Grid { (self.body.w, self.body.h) } else { self.kind.size() };
        self.body = Body {
            x_fx: x * FX,
            y_fx: y * FX,
            w,
            h,
            ..Body::default()
        };
        self.hp = self.kind.max_hp();
        self.alive = true;
        self.awake = false;
        self.facing = -1;
        self.timer = 0;
        self.flash = 0;
        self.count = 0;
        if !self.kind.keeps_state() {
            self.state = state::IDLE;
        }
    }

    /// Destroyed outright, armour and all: what a Cannonball slam does to a villain it
    /// lands on, the blockade bots too.
    pub fn destroy(&mut self) {
        self.hp = 0;
        self.flash = 6;
        self.alive = false;
        self.killed = true;
    }

    /// Takes damage; returns true when this hit finished it. A blockade bot's armour
    /// takes the hit and only flashes.
    pub fn damage(&mut self, amount: i32) -> bool {
        if self.kind == ActorKind::Blockade {
            self.flash = 6;
            return false;
        }
        self.hp -= amount;
        self.flash = 6;
        if self.hp <= 0 {
            self.alive = false;
            self.killed = true;
            true
        } else {
            false
        }
    }

    /// Whether the wassie can hurt or be hurt by this actor right now.
    pub fn is_threat(&self) -> bool {
        self.alive && self.awake && self.kind.is_enemy()
    }
}

/// What an enemy can see and touch during its update.
pub struct Ctx<'a> {
    pub level: &'a Level,
    /// The level with the blocks the wassie has broken: what villains walk on.
    pub map: Map<'a>,
    pub player: Rect,
    pub shots: &'a mut [Shot; MAX_SHOTS],
    pub difficulty: Difficulty,
    pub camera_x: i32,
    /// A terminal has brought the power back: fences hold, gates open.
    pub power: bool,
    /// The zoo's fences, while they are live: walls to a dino.
    pub fences: &'a [Rect],
    /// A hostage has been freed: gates open.
    pub freed: bool,
}

impl Actor {
    pub fn update(&mut self, ctx: &mut Ctx) {
        if self.kind.is_rigged() {
            return;
        }
        self.flash = self.flash.saturating_sub(1);
        self.timer = self.timer.saturating_sub(1);
        match self.kind {
            ActorKind::Sentry => self.sentry(ctx),
            ActorKind::Crawler => self.crawler(ctx),
            ActorKind::Drone => self.drone(ctx),
            ActorKind::Mine => self.mine(ctx),
            ActorKind::Dealer => self.dealer(ctx),
            ActorKind::Guard => self.guard(ctx),
            ActorKind::Dino => self.dino(ctx),
            ActorKind::Blockade => self.blockade(ctx),
            ActorKind::Crab => self.crab(ctx),
            ActorKind::Cop => self.cop(ctx),
            ActorKind::Stalactite => self.stalactite(ctx),
            ActorKind::Cart => self.cart(ctx),
            ActorKind::Gate => {
                if ctx.power || ctx.freed {
                    self.state = state::LIT;
                }
            }
            ActorKind::Npc | ActorKind::Prisoner | ActorKind::Portal | ActorKind::Mentor | ActorKind::Hostage => self.face_player(&ctx.player),
            ActorKind::Diamond
            | ActorKind::Heal
            | ActorKind::Checkpoint
            | ActorKind::Coin
            | ActorKind::Part
            | ActorKind::Jetpack
            | ActorKind::Terminal
            | ActorKind::Emerald
            | ActorKind::Fence
            | ActorKind::Grid
            | ActorKind::Pump
            | ActorKind::Block(_)
            | ActorKind::Lever
            | ActorKind::Wagon
            | ActorKind::Signer
            | ActorKind::Vault
            | ActorKind::IronGate
            | ActorKind::Door
            | ActorKind::GearCannonball
            | ActorKind::GearBass => {}
        }
    }

    /// Whether a Bad Cop's riot shield is up and facing a shot heading `vx_fx`: it is
    /// raised except while the cop throws, and only covers its front.
    pub fn shield_stops(&self, vx_fx: i32) -> bool {
        self.kind == ActorKind::Cop && !matches!(self.state, state::AIM | state::RECOIL) && vx_fx * self.facing < 0
    }

    fn fall(&mut self, level: &impl Terrain) -> crate::physics::Contacts {
        self.body.vy_fx = (self.body.vy_fx + GRAVITY_FX).min(4 * FX);
        self.body.step(level)
    }

    /// Whether the player is roughly level with this actor and within `range` pixels.
    fn in_line(&self, player: &Rect, range: i32, slack: i32) -> bool {
        let r = self.rect();
        (player.centre_x() - r.centre_x()).abs() <= range
            && (player.centre_y() - r.centre_y()).abs() <= slack
    }

    fn face_player(&mut self, player: &Rect) {
        self.facing = if player.centre_x() < self.rect().centre_x() { -1 } else { 1 };
    }

    fn sentry(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                self.fall(&ctx.map);
                if self.timer == 0 {
                    let r = self.rect();
                    shot::spawn(
                        ctx.shots,
                        ShotKind::Bullet,
                        r.centre_x() + self.facing * SENTRY_MUZZLE.0,
                        r.bottom() - SENTRY_MUZZLE.1,
                        self.facing * 3 * FX / 2,
                        0,
                    );
                    self.state = state::RECOIL;
                    self.timer = SENTRY_RECOIL_FRAMES;
                }
            }
            state::RECOIL => {
                self.body.vx_fx = 0;
                self.fall(&ctx.map);
                if self.timer == 0 {
                    self.state = state::IDLE;
                    self.timer = ctx.difficulty.fire_interval(110) - SENTRY_RECOIL_FRAMES;
                }
            }
            _ => {
                self.body.vx_fx = self.facing * FX / 2;
                let contacts = self.fall(&ctx.map);
                let r = self.rect();
                let front = if self.facing > 0 { r.right() } else { r.x - 1 };
                let ledge = contacts.ground && !ctx.map.ground_ahead(front, r.bottom());
                if contacts.wall() || ledge {
                    self.facing = -self.facing;
                }
                if self.timer == 0 && self.in_line(&ctx.player, 120, 20) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = 20;
                }
            }
        }
    }

    fn crawler(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::IDLE => {
                self.body.vx_fx = 0;
                if self.timer == 0 && self.in_line(&ctx.player, 56, 24) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = 24;
                }
            }
            state::AIM if self.timer == 0 => {
                self.state = state::LUNGE;
                self.timer = 18;
            }
            state::AIM => {}
            state::LUNGE => {
                self.body.vx_fx = self.facing * 5 * FX / 2;
                if self.timer == 0 {
                    self.state = state::RETURN;
                }
            }
            _ => {
                let dx = self.home.0 - self.body.x();
                self.body.vx_fx = dx.signum() * FX / 2;
                if dx == 0 {
                    self.state = state::IDLE;
                    self.timer = 60;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        if contacts.wall() && self.state == state::LUNGE {
            self.state = state::RETURN;
        }
    }

    fn drone(&mut self, ctx: &mut Ctx) {
        let r = self.rect();
        let dx = ctx.player.centre_x() - r.centre_x();
        self.facing = if dx < 0 { -1 } else { 1 };
        self.body.vx_fx = (dx * 8).clamp(-3 * FX / 4, 3 * FX / 4);
        // A slow triangle-wave bob around the spawn height.
        self.state = self.state.wrapping_add(1);
        let phase = (self.state as i32 % 64 - 32).abs() - 16;
        self.body.x_fx += self.body.vx_fx;
        self.body.y_fx = (self.home.1 + phase / 2) * FX;
        if self.timer == 0 && dx.abs() < 24 {
            shot::spawn(ctx.shots, ShotKind::Bomb, r.centre_x(), r.bottom() + 4, 0, FX);
            self.timer = ctx.difficulty.fire_interval(150);
        }
    }

    fn mine(&mut self, ctx: &mut Ctx) {
        self.body.vx_fx = -FX;
        let contacts = self.fall(&ctx.map);
        if contacts.ground {
            self.body.vy_fx = -2 * FX;
        }
        if contacts.wall() || self.body.x() < ctx.camera_x - 32 {
            self.alive = false;
        }
    }

    /// Paces a short beat by the tables; when the wassie is level and in range, winds
    /// up, then deals three cards in a fan.
    fn dealer(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                self.fall(&ctx.map);
                if self.timer == 0 {
                    let r = self.rect();
                    let x = r.centre_x() + self.facing * 8;
                    for vy in [-FX / 2, 0, FX / 2] {
                        shot::spawn(ctx.shots, ShotKind::Card, x, r.y + 10, self.facing * 2 * FX, vy);
                    }
                    self.state = state::IDLE;
                    self.timer = ctx.difficulty.fire_interval(130);
                }
            }
            _ => {
                let off = self.body.x() - self.home.0;
                if (off >= 20 && self.facing > 0) || (off <= -20 && self.facing < 0) {
                    self.facing = -self.facing;
                }
                self.body.vx_fx = self.facing * FX / 3;
                let contacts = self.fall(&ctx.map);
                let r = self.rect();
                let front = if self.facing > 0 { r.right() } else { r.x - 1 };
                let ledge = contacts.ground && !ctx.map.ground_ahead(front, r.bottom());
                if contacts.wall() || ledge {
                    self.facing = -self.facing;
                }
                if self.timer == 0 && self.in_line(&ctx.player, 128, 40) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = 28;
                }
            }
        }
    }

    /// Ambles back and forth; when the wassie is level and near, stops to roar (the
    /// tell), then charges until a wall, a ledge, a live fence or the time is up. With
    /// the power back, the fences pen it in where it lives (see [`Actor::go_home`]).
    fn dino(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::LUNGE;
                    self.timer = DINO_CHARGE_FRAMES;
                }
            }
            state::LUNGE => {
                self.body.vx_fx = self.facing * 9 * FX / 4;
                if self.timer == 0 {
                    self.state = state::IDLE;
                    self.timer = 70;
                }
            }
            _ => {
                self.body.vx_fx = self.facing * FX / 2;
                if self.timer == 0 && self.in_line(&ctx.player, 80, 20) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = DINO_ROAR_FRAMES;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        let r = self.rect();
        let front = if self.facing > 0 { r.right() } else { r.x - 1 };
        let ledge = contacts.ground && !ctx.map.ground_ahead(front, r.bottom());
        // A live fence it walked into: the step it took into the curtain is undone.
        let fenced = ctx.fences.iter().any(|f| f.overlaps(&r) && (f.centre_x() - r.centre_x()) * self.facing > 0);
        if contacts.wall() || ledge || fenced {
            if ledge || fenced {
                self.body.x_fx -= self.body.vx_fx;
            }
            self.facing = -self.facing;
            if self.state == state::LUNGE {
                self.state = state::IDLE;
                self.timer = 70;
            }
        }
    }

    /// Back where it was placed, ambling: what a loose dino comes to when the power is
    /// back and the fences of its pen come on.
    pub fn go_home(&mut self) {
        let (x, y) = self.home;
        self.body.x_fx = x * FX;
        self.body.y_fx = y * FX;
        self.body.vx_fx = 0;
        self.body.vy_fx = 0;
        self.state = state::IDLE;
        self.timer = 60;
    }

    /// Scuttles sideways along its stretch of sand, turning at walls and ledges. When
    /// the wassie is level and near, it stops and raises its claws (the tell), snaps
    /// forward, then backs off before it can snap again. It never walks off a ledge.
    fn crab(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::LUNGE;
                    self.timer = CRAB_SNAP_FRAMES;
                }
            }
            state::LUNGE => {
                self.body.vx_fx = self.facing * 2 * FX;
                if self.timer == 0 {
                    self.state = state::RETURN;
                    self.timer = CRAB_BACK_FRAMES;
                }
            }
            state::RETURN => {
                self.body.vx_fx = -self.facing * FX / 2;
                if self.timer == 0 {
                    self.state = state::IDLE;
                    self.timer = 50;
                }
            }
            _ => {
                self.body.vx_fx = self.facing * 3 * FX / 5;
                if self.timer == 0 && self.in_line(&ctx.player, CRAB_REACH.0, CRAB_REACH.1) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = CRAB_TELL_FRAMES;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        let r = self.rect();
        // The edge it is heading for: forward, or behind it while it backs off.
        let heading = if self.body.vx_fx < 0 { -1 } else { 1 };
        let front = if heading > 0 { r.right() } else { r.x - 1 };
        let ledge = contacts.ground && self.body.vx_fx != 0 && !ctx.map.ground_ahead(front, r.bottom());
        if ledge {
            self.body.x_fx -= self.body.vx_fx;
        }
        if contacts.wall() || ledge {
            match self.state {
                state::IDLE => self.facing = -self.facing,
                state::LUNGE => {
                    self.state = state::RETURN;
                    self.timer = CRAB_BACK_FRAMES;
                }
                _ => {}
            }
        }
    }

    /// Walks its beat behind the riot shield, turning at walls and ledges. When the
    /// wassie is in sight, it stops, faces it and winds up (the tell: the shield comes
    /// down), lobs a canister to come down where the wassie stands, and stays open a
    /// moment before the shield goes back up.
    fn cop(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    let r = self.rect();
                    let (x, y) = (r.centre_x() + self.facing * COP_HAND.0, r.bottom() - COP_HAND.1);
                    let (tx, ty) = (ctx.player.centre_x(), ctx.player.centre_y());
                    let n = CANISTER_FRAMES;
                    let vx = ((tx - x) * FX / n).clamp(-5 * FX / 2, 5 * FX / 2);
                    let vy = (ty - y) * FX / n - shot::GRAVITY_FX_SHOT * n / 2;
                    shot::spawn(ctx.shots, ShotKind::Canister, x, y, vx, vy);
                    self.state = state::RECOIL;
                    self.timer = COP_THROW_FRAMES;
                }
            }
            state::RECOIL => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::IDLE;
                    self.timer = ctx.difficulty.fire_interval(120);
                }
            }
            _ => {
                self.body.vx_fx = self.facing * FX / 2;
                if self.timer == 0 && self.in_line(&ctx.player, COP_SIGHT.0, COP_SIGHT.1) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = COP_TELL_FRAMES;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        let r = self.rect();
        let front = if self.facing > 0 { r.right() } else { r.x - 1 };
        let ledge = contacts.ground && self.body.vx_fx != 0 && !ctx.map.ground_ahead(front, r.bottom());
        if ledge {
            self.body.x_fx -= self.body.vx_fx;
        }
        if (contacts.wall() || ledge) && self.state == state::IDLE {
            self.facing = -self.facing;
        }
    }

    /// Hangs still until the wassie passes under it, then shakes (the tell) and drops.
    /// Landing, it shatters: it is gone, but comes back with a respawn (`killed` stays
    /// false), so the trap is set again. The world spawns the dust.
    fn stalactite(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                if self.timer == 0 {
                    self.state = state::LUNGE;
                }
            }
            state::LUNGE => {
                let contacts = self.fall(&ctx.map);
                if contacts.ground || self.body.y() > ctx.level.px_height() {
                    self.alive = false;
                    self.state = state::RETURN;
                }
            }
            _ => {
                let (r, p) = (self.rect(), &ctx.player);
                let under = (p.centre_x() - r.centre_x()).abs() <= STALACTITE_REACH.0 && p.y >= r.bottom() && p.y - r.bottom() <= STALACTITE_REACH.1;
                if under {
                    self.state = state::AIM;
                    self.timer = STALACTITE_TELL_FRAMES;
                }
            }
        }
    }

    /// Parked on its rails until the wassie comes along them; then it rattles (the
    /// tell) and rolls at it, faster and faster, until it smashes into a wall. Smashed,
    /// it is gone until a respawn. The world spawns the wreck.
    fn cart(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::LUNGE;
                }
            }
            state::LUNGE => {
                self.body.vx_fx = (self.body.vx_fx + self.facing * FX / 8).clamp(-CART_FX, CART_FX);
            }
            _ => {
                self.body.vx_fx = 0;
                if self.in_line(&ctx.player, CART_SIGHT.0, CART_SIGHT.1) {
                    self.face_player(&ctx.player);
                    self.state = state::AIM;
                    self.timer = CART_TELL_FRAMES;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        if self.state == state::LUNGE && contacts.wall() {
            self.alive = false;
            self.state = state::RETURN;
        }
    }

    /// Holds its post at the door, facing the wassie, and fires a round now and then.
    fn blockade(&mut self, ctx: &mut Ctx) {
        self.body.vx_fx = 0;
        self.fall(&ctx.map);
        self.face_player(&ctx.player);
        if self.timer == 0 && self.in_line(&ctx.player, 120, 24) {
            let r = self.rect();
            shot::spawn(
                ctx.shots,
                ShotKind::Bullet,
                r.centre_x() + self.facing * BLOCKADE_MUZZLE.0,
                r.bottom() - BLOCKADE_MUZZLE.1,
                self.facing * 3 * FX / 2,
                0,
            );
            self.timer = ctx.difficulty.fire_interval(BLOCKADE_EVERY);
        }
    }

    /// Walks up to the wassie and stops at arm's length, then fires a three-round
    /// burst after a tell.
    fn guard(&mut self, ctx: &mut Ctx) {
        match self.state {
            state::AIM => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::LUNGE;
                    self.count = 3;
                }
            }
            state::LUNGE => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    let r = self.rect();
                    shot::spawn(
                        ctx.shots,
                        ShotKind::Bullet,
                        r.centre_x() + self.facing * GUARD_MUZZLE.0,
                        r.bottom() - GUARD_MUZZLE.1,
                        self.facing * 2 * FX,
                        0,
                    );
                    self.count = self.count.saturating_sub(1);
                    self.timer = GUARD_BURST_GAP;
                    if self.count == 0 {
                        self.state = state::RECOIL;
                        self.timer = GUARD_RECOIL_FRAMES;
                    }
                }
            }
            state::RECOIL => {
                self.body.vx_fx = 0;
                if self.timer == 0 {
                    self.state = state::IDLE;
                    self.timer = ctx.difficulty.fire_interval(100) - GUARD_RECOIL_FRAMES;
                }
            }
            _ => {
                let dx = ctx.player.centre_x() - self.rect().centre_x();
                let near = self.in_line(&ctx.player, 150, 30);
                if near {
                    self.face_player(&ctx.player);
                }
                self.body.vx_fx = if near && dx.abs() > 56 { self.facing * 3 * FX / 5 } else { 0 };
                if self.timer == 0 && self.in_line(&ctx.player, 120, 24) {
                    self.state = state::AIM;
                    self.timer = 24;
                }
            }
        }
        let contacts = self.fall(&ctx.map);
        let r = self.rect();
        let front = if self.facing > 0 { r.right() } else { r.x - 1 };
        let ledge = contacts.ground && !ctx.map.ground_ahead(front, r.bottom());
        if ledge {
            // Never walk off the floor it guards.
            self.body.x_fx -= self.facing * FX;
        }
    }
}
