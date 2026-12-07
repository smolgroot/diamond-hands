//! Satoshi Canyon's machinery: levers shot with the blaster, the rideable wagons they
//! drive, the signers (key consoles), the vault door they open together, and iron gates.
//! Sol City's marina borrows the levers and wagons for a boat.
//!
//! A lever, a wagon or an iron gate is on a channel, 1 to 15, set in the studio and
//! brought to the game in [`Level::rigs`](crate::level::Level::rigs). Shooting any lever
//! of a channel flips them all. While a channel is on its wagons head for their far end
//! and its iron gates stand open; off, the wagons come home and the gates shut. A wagon
//! on channel 0 needs no lever: it shuttles to and fro on its own.
//!
//! A wagon's deck is a one-way platform ([`Terrain::platform`](crate::level::Terrain)):
//! landed on from above, jumped up through from below, never a wall. `World` moves the
//! wagons every frame, wherever the camera is, and carries the wassie standing on one.
//!
//! Levers, signers, the vault door and iron gates are actors that `World` ticks every
//! frame, near the camera or not. What each keeps in its actor:
//!
//! | kind | `state == LIT` | `timer` |
//! | ---- | -------------- | ------- |
//! | lever | its channel is on | frames of cooldown left, from [`LEVER_COOLDOWN`] |
//! | signer | signed, for good | frames since it was signed |
//! | vault door | open | frames since it opened ([`u16::MAX`] if it never moved in play) |
//! | iron gate | open | frames since it last opened or shut (likewise) |

use alloc::vec::Vec;

use crate::{
    FX, TILE,
    block::Map,
    enemy::{Actor, ActorKind, state},
    fx::{FxKind, FxPool},
    level::Terrain,
    physics::Rect,
    shot::Shot,
    world::Events,
};

/// Most rideable wagons in one level.
pub const MAX_WAGONS: usize = 12;
/// Frames a channel's levers hold still after a shot flips them; hits meanwhile are
/// soaked up.
pub const LEVER_COOLDOWN: u16 = 30;
/// Frames a shuttling wagon (channel 0) waits at either end of its line.
pub const SHUTTLE_WAIT: u16 = 90;
/// A wagon's speeding up and braking, in 1/256 pixels a frame, each frame.
pub const WAGON_ACCEL_FX: i32 = 16;
/// A wagon's top speed along its line, in 1/256 pixels a frame.
pub const WAGON_MAX_FX: i32 = 3 * FX / 2;
/// A wagon's deck, in pixels: four tiles wide, its top where the wassie's feet rest.
pub const DECK_W: i32 = 4 * TILE;
pub const DECK_H: i32 = TILE;

/// What a wagon is drawn as.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WagonLook {
    /// A mine cart on rails.
    Cart,
    /// A lift platform on its chains.
    Lift,
    /// An aerial tramway's bucket on its cable.
    Bucket,
    /// A boat on the water, in Sol City's marina.
    Boat,
}

/// How a lever, wagon or iron gate on the map is wired, as set on its entity in the
/// studio.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rig {
    /// The cell of its marker.
    pub col: i32,
    pub row: i32,
    /// 1 to 15; 0 on a wagon that shuttles on its own.
    pub channel: u8,
    /// A wagon's far end, in tiles from its home. Zero for a lever or a gate.
    pub dx: i32,
    pub dy: i32,
    /// What a wagon is drawn as.
    pub look: WagonLook,
}

impl Rig {
    /// A wagon's rail point at home, in pixels: the bottom of its deck, in the middle.
    pub const fn home(&self) -> (i32, i32) {
        ((self.col + 1) * TILE, (self.row + 1) * TILE)
    }

    /// A wagon's rail point at the far end of its line.
    pub const fn destination(&self) -> (i32, i32) {
        let (x, y) = self.home();
        (x + self.dx * TILE, y + self.dy * TILE)
    }
}

/// The deck of a wagon at rail point `(x, y)`.
pub const fn deck(x: i32, y: i32) -> Rect {
    Rect::new(x - DECK_W / 2, y - DECK_H, DECK_W, DECK_H)
}

/// The surface of the deck now at `now`, whose top was at `before` a frame ago, if feet
/// over pixel columns `x0..x1` going from row `from_bottom` to `to_bottom` come to rest
/// on it: they were over it, then or now, and are at or below it now. A deck rising
/// faster than the feet scoops them up.
pub fn catches(now: Rect, before: i32, x0: i32, x1: i32, from_bottom: i32, to_bottom: i32) -> Option<i32> {
    (x0 < now.right() && now.x < x1 && from_bottom <= now.y.max(before) && to_bottom >= now.y).then_some(now.y)
}

/// One wagon on its line, between home and its far end.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Wagon {
    pub look: WagonLook,
    pub channel: u8,
    /// Its actor slot.
    pub slot: u8,
    /// Its rail point at home, in pixels, and from there to the far end.
    home: (i32, i32),
    span: (i32, i32),
    /// The line's length, the distance travelled from home, and the speed along it
    /// (positive away from home), all in 1/256 pixels.
    length: i32,
    along: i32,
    speed: i32,
    /// A shuttle's wait at an end, and whether it heads out next.
    wait: u16,
    outbound: bool,
    /// Its rail point now and a frame ago, in pixels.
    at: (i32, i32),
    was: (i32, i32),
}

impl Wagon {
    /// A wagon wired as `rig`, waiting at home, its actor in `slot`.
    pub fn new(rig: &Rig, slot: usize) -> Wagon {
        let home = rig.home();
        let span = (rig.dx * TILE, rig.dy * TILE);
        let square = (span.0 as i64 * span.0 as i64 + span.1 as i64 * span.1 as i64) as u64;
        Wagon {
            look: rig.look,
            channel: rig.channel,
            slot: slot as u8,
            home,
            span,
            length: (square * (FX * FX) as u64).isqrt() as i32,
            along: 0,
            speed: 0,
            wait: SHUTTLE_WAIT,
            outbound: true,
            at: home,
            was: home,
        }
    }

    /// Its deck where it is now.
    pub fn deck(&self) -> Rect {
        deck(self.at.0, self.at.1)
    }

    /// How far it moved this frame, in pixels.
    pub fn moved(&self) -> (i32, i32) {
        (self.at.0 - self.was.0, self.at.1 - self.was.1)
    }

    /// How fast it moves across, in 1/256 pixels a frame: what a wassie jumping off it
    /// keeps.
    pub fn velocity_x(&self) -> i32 {
        if self.length == 0 { 0 } else { self.speed * (self.span.0 * FX) / self.length }
    }

    /// Whether it is under way.
    pub fn moving(&self) -> bool {
        self.speed != 0 || self.at != self.was
    }

    /// Whether it has stopped where its channel, on or off, wants it. A shuttle has
    /// whenever it waits at an end.
    pub fn settled(&self, on: bool) -> bool {
        !self.moving() && (self.channel == 0 || self.along == self.target(on))
    }

    /// The distance from home it heads for.
    fn target(&self, on: bool) -> i32 {
        let out = if self.channel == 0 { self.outbound } else { on };
        if out { self.length } else { 0 }
    }

    /// The rail point `along` the line from home.
    fn point(&self, along: i32) -> (i32, i32) {
        // In sixteenths of a pixel, which keeps the products in 32 bits on the longest
        // line, and still lands exactly on both ends.
        let (n, d) = (along >> 4, (self.length >> 4).max(1));
        (self.home.0 + self.span.0 * n / d, self.home.1 + self.span.1 * n / d)
    }

    /// One frame under way: speeding up to [`WAGON_MAX_FX`], and braking to stop dead
    /// on the end it heads for, never past it. Turned back on the way, it brakes first.
    pub fn step(&mut self, on: bool) {
        self.was = self.at;
        if self.channel == 0 && self.wait > 0 {
            self.wait -= 1;
            return;
        }
        let target = self.target(on);
        let toward = (target - self.along).signum();
        if toward == 0 {
            // A line of no length, or already there.
            self.speed = 0;
            return;
        }
        let remaining = (target - self.along).abs();
        let heading = self.speed * toward;
        if heading < 0 {
            // Still rolling the other way.
            let heading = (heading + WAGON_ACCEL_FX).min(0);
            self.along = (self.along + heading * toward).clamp(0, self.length);
            self.speed = heading * toward;
        } else {
            let mut next = (heading + WAGON_ACCEL_FX).min(WAGON_MAX_FX);
            // Stopping from `next`, braking every frame after this one, takes
            // next * (next + accel) / (2 * accel).
            while next > WAGON_ACCEL_FX && next * (next + WAGON_ACCEL_FX) > 2 * WAGON_ACCEL_FX * remaining {
                next -= WAGON_ACCEL_FX;
            }
            self.along += next.min(remaining) * toward;
            self.speed = next * toward;
            if self.along == target {
                self.speed = 0;
                if self.channel == 0 {
                    self.wait = SHUTTLE_WAIT;
                    self.outbound = !self.outbound;
                }
            }
        }
        self.at = self.point(self.along);
    }

    /// Straight to where its channel wants it, standing still. A shuttle goes home.
    pub fn snap(&mut self, on: bool) {
        self.outbound = true;
        self.wait = SHUTTLE_WAIT;
        self.speed = 0;
        self.along = if self.channel != 0 && on { self.length } else { 0 };
        self.at = self.point(self.along);
        self.was = self.at;
    }
}

/// Whether channel `channel` is among those on in `channels`.
fn is_on(channels: u16, channel: u8) -> bool {
    channel < 16 && channels & (1 << channel) != 0
}

/// A level's wagons.
#[derive(Clone, Debug, Default)]
pub struct Wagons(Vec<Wagon>);

impl Wagons {
    pub const EMPTY: Wagons = Wagons(Vec::new());

    /// Adds the wagon wired as `rig`, its actor in `slot`. Returns false when the level
    /// has [`MAX_WAGONS`] already.
    pub fn add(&mut self, rig: &Rig, slot: usize) -> bool {
        if self.0.len() == MAX_WAGONS {
            return false;
        }
        self.0.push(Wagon::new(rig, slot));
        true
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn iter(&self) -> core::slice::Iter<'_, Wagon> {
        self.0.iter()
    }

    /// Wagon `i`, in map order.
    pub fn get(&self, i: usize) -> Option<&Wagon> {
        self.0.get(i)
    }

    /// The wagon whose actor is in `slot`.
    pub fn in_slot(&self, slot: usize) -> Option<&Wagon> {
        self.0.iter().find(|w| w.slot as usize == slot)
    }

    /// One frame for every wagon, with `channels` on (bit `n` for channel `n`).
    pub fn step(&mut self, channels: u16) {
        for w in &mut self.0 {
            w.step(is_on(channels, w.channel));
        }
    }

    /// Every wagon straight to where `channels` want it.
    pub fn snap(&mut self, channels: u16) {
        for w in &mut self.0 {
            w.snap(is_on(channels, w.channel));
        }
    }

    /// The highest deck that catches feet going from `from_bottom` to `to_bottom`: see
    /// [`catches`].
    pub fn platform(&self, x0: i32, x1: i32, from_bottom: i32, to_bottom: i32) -> Option<i32> {
        self.0
            .iter()
            .filter_map(|w| catches(w.deck(), w.was.1 - DECK_H, x0, x1, from_bottom, to_bottom))
            .min()
    }
}

/// The channels switched on by the levers among `rigged`, bit `n` for channel `n`.
pub(crate) fn channels(actors: &[Actor], rigged: &[u8]) -> u16 {
    rigged
        .iter()
        .map(|&slot| &actors[slot as usize])
        .filter(|a| a.kind == ActorKind::Lever && a.state == state::LIT && (1..16).contains(&a.channel))
        .fold(0, |on, a| on | 1 << a.channel)
}

/// The signers among `rigged`: how many are signed, and how many there are.
pub(crate) fn signed(actors: &[Actor], rigged: &[u8]) -> (u32, u32) {
    rigged
        .iter()
        .map(|&slot| &actors[slot as usize])
        .filter(|a| a.kind == ActorKind::Signer)
        .fold((0, 0), |(lit, total), a| (lit + (a.state == state::LIT) as u32, total + 1))
}

/// One frame of the machinery's clocks: cooldowns run down, and the rest count up.
pub(crate) fn tick(actors: &mut [Actor], rigged: &[u8]) {
    for &slot in rigged {
        let a = &mut actors[slot as usize];
        a.flash = a.flash.saturating_sub(1);
        match a.kind {
            ActorKind::Lever => a.timer = a.timer.saturating_sub(1),
            ActorKind::IronGate => a.timer = a.timer.saturating_add(1),
            _ if a.state == state::LIT => a.timer = a.timer.saturating_add(1),
            _ => {}
        }
    }
}

/// Whether pixel `(x, y)`, on the way from a wassie with hitbox `body` to its muzzle
/// along `aim`, is on a lever on that side of it, or on a signer still unsigned: a shot
/// fired from right up against one starts there rather than past it. So walking up to a
/// console and firing signs it.
pub(crate) fn target_at(actors: &[Actor], rigged: &[u8], (x, y): (i32, i32), body: &Rect, aim: (i32, i32)) -> bool {
    rigged.iter().map(|&slot| &actors[slot as usize]).any(|a| {
        let r = a.rect();
        // How far its middle is from the wassie's, along the aim.
        let ahead = (r.centre_x() - body.centre_x()) * aim.0 + (r.centre_y() - body.centre_y()) * aim.1;
        (r.x..r.right()).contains(&x)
            && (r.y..r.bottom()).contains(&y)
            && match a.kind {
                ActorKind::Lever => ahead >= 0,
                ActorKind::Signer => a.state != state::LIT,
                _ => false,
            }
    })
}

/// Whether no rock lies between where `shot` was a frame ago and the part of `target` it
/// overlaps now: a long beam's tip doesn't work a lever through a wall.
fn reaches(map: &Map, shot: &Shot, target: &Rect) -> bool {
    let r = shot.rect();
    let from = (((shot.x_fx - shot.vx_fx) >> 8) + r.w / 2, ((shot.y_fx - shot.vy_fx) >> 8) + r.h / 2);
    let to = (
        (r.x.max(target.x) + r.right().min(target.right())) / 2,
        (r.y.max(target.y) + r.bottom().min(target.bottom())) / 2,
    );
    let steps = ((to.0 - from.0).abs().max((to.1 - from.1).abs()) / 4).max(1);
    (0..=steps).all(|k| !map.solid_px(from.0 + (to.0 - from.0) * k / steps, from.1 + (to.1 - from.1) * k / steps))
}

/// What one of the wassie's shots does to the levers and signers it overlaps. A lever
/// flips every lever of its channel, unless they are still cooling from the last flip. A
/// signer signs, the first time. Returns whether the shot is spent: a signer takes any
/// shot, a lever any but a beam, which burns on through.
pub(crate) fn strike(actors: &mut [Actor], rigged: &[u8], shot: &Shot, map: &Map, fx: &mut FxPool, events: &mut Events) -> bool {
    let sr = shot.rect();
    for &slot in rigged {
        let a = actors[slot as usize];
        let r = a.rect();
        if !matches!(a.kind, ActorKind::Lever | ActorKind::Signer) || !a.alive || !sr.overlaps(&r) || !reaches(map, shot, &r) {
            continue;
        }
        if a.kind == ActorKind::Signer {
            if a.state != state::LIT {
                let signer = &mut actors[slot as usize];
                signer.state = state::LIT;
                signer.timer = 0;
                signer.flash = 12;
                fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
                for (dx, dy) in [(-10, -10), (10, -14), (0, -22), (-8, 6), (9, 2)] {
                    fx.spawn(FxKind::Glint, r.centre_x() + dx, r.centre_y() + dy);
                }
                events.insert(Events::SIGN);
            }
            return true;
        }
        if a.timer == 0 {
            let flipped = if a.state == state::LIT { state::IDLE } else { state::LIT };
            for &other in rigged {
                let lever = &mut actors[other as usize];
                if lever.kind == ActorKind::Lever && lever.channel == a.channel {
                    lever.state = flipped;
                    lever.timer = LEVER_COOLDOWN;
                    lever.flash = 6;
                }
            }
            fx.spawn(FxKind::Sparks, r.centre_x(), r.centre_y());
            events.insert(Events::SWITCH);
        }
        if !shot.kind.pierces() {
            return true;
        }
    }
    false
}

/// Puts the doors as the levers and signers have them: an iron gate open while its
/// channel is on, the vault open once every signer (and there is one) has signed.
/// Returns whether an iron gate shut just now.
pub(crate) fn sync_doors(actors: &mut [Actor], rigged: &[u8], events: &mut Events) -> bool {
    let on = channels(actors, rigged);
    let (lit, total) = signed(actors, rigged);
    let mut shut = false;
    for &slot in rigged {
        let a = &mut actors[slot as usize];
        match a.kind {
            ActorKind::IronGate => {
                let wanted = if is_on(on, a.channel) { state::LIT } else { state::IDLE };
                if a.state != wanted {
                    a.state = wanted;
                    a.timer = 0;
                    shut |= wanted == state::IDLE;
                }
            }
            ActorKind::Vault if a.state != state::LIT && total > 0 && lit == total => {
                a.state = state::LIT;
                a.timer = 0;
                events.insert(Events::VAULT);
            }
            _ => {}
        }
    }
    shut
}

/// The doors as they stand, with nothing seen to move: as a level starts, and after a
/// respawn or a resumed run.
pub(crate) fn settle(actors: &mut [Actor], rigged: &[u8]) {
    sync_doors(actors, rigged, &mut Events::default());
    for &slot in rigged {
        let a = &mut actors[slot as usize];
        if matches!(a.kind, ActorKind::IronGate) || (a.kind != ActorKind::Lever && a.state == state::LIT) {
            a.timer = u16::MAX;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn wagon(channel: u8, dx: i32, dy: i32) -> Wagon {
        Wagon::new(&Rig { col: 10, row: 20, channel, dx, dy, look: WagonLook::Cart }, 0)
    }

    /// Runs `w`, whose line goes from `from` to `to`, with its channel `on` until it
    /// settles at the end that asks for; checks every frame stays within the line, never
    /// lurches and steps well under a tile. Returns the frames it took.
    fn run(w: &mut Wagon, on: bool, from: (i32, i32), to: (i32, i32)) -> u32 {
        let (mut frames, mut last_speed) = (0, w.speed.abs());
        while !(w.settled(on) && w.at == if on { to } else { from }) {
            w.step(on);
            frames += 1;
            let (dx, dy) = w.moved();
            assert!(dx.abs() <= 2 && dy.abs() <= 2, "a jump of {dx},{dy}");
            assert!((from.0.min(to.0)..=from.0.max(to.0)).contains(&w.at.0), "past an end: {:?}", w.at);
            assert!((from.1.min(to.1)..=from.1.max(to.1)).contains(&w.at.1), "past an end: {:?}", w.at);
            assert!(w.speed.abs() <= WAGON_MAX_FX);
            assert!(w.speed == 0 || (w.speed.abs() - last_speed).abs() <= WAGON_ACCEL_FX, "a lurch: {last_speed} to {}", w.speed);
            last_speed = w.speed.abs();
            assert!(frames < 10_000, "never arrived: at {:?} on {from:?} to {to:?}", w.at);
        }
        frames
    }

    #[test]
    fn a_wagon_runs_straight_to_its_far_end_and_home_again_on_every_heading() {
        for (dx, dy) in [(30, 0), (-30, 0), (0, 14), (0, -14), (20, 10), (-20, -10), (7, -23), (1, 0), (0, 1), (300, 150), (-300, -150)] {
            let mut w = wagon(1, dx, dy);
            let (home, far) = (w.home, (w.home.0 + dx * TILE, w.home.1 + dy * TILE));
            w.step(false);
            assert_eq!((w.at, w.moving()), (home, false), "off, it waits at home");
            let out = run(&mut w, true, home, far);
            assert_eq!(w.at, far, "({dx},{dy})");
            let line = (((dx * dx + dy * dy) * 64) as u32).isqrt();
            // 1.5 px a frame, and the better part of 24 frames each for speeding up and
            // braking.
            assert!(out >= line * 2 / 3 && out <= line * 2 / 3 + 40, "({dx},{dy}): {out} frames for {line} px");
            w.step(true);
            assert!(w.settled(true) && !w.moving(), "and stays");
            run(&mut w, false, home, far);
            assert_eq!(w.at, home);
        }
    }

    #[test]
    fn a_wagon_eases_in_and_out() {
        let mut w = wagon(1, 40, 0);
        let mut speeds = Vec::new();
        for _ in 0..300 {
            w.step(true);
            speeds.push(w.speed);
        }
        assert_eq!(speeds[0], WAGON_ACCEL_FX);
        assert_eq!(speeds.iter().max(), Some(&WAGON_MAX_FX));
        let arrived = speeds.iter().position(|&s| s == 0).unwrap();
        assert!(speeds[arrived - 1] <= 2 * WAGON_ACCEL_FX, "it creeps in: {}", speeds[arrived - 1]);
    }

    #[test]
    fn a_wagon_turned_back_on_the_way_brakes_first_and_never_leaves_its_line() {
        // Turned at every frame of the run, near either end and between.
        for turn in 1..260 {
            let mut w = wagon(1, 40, -8);
            let (home, far) = (w.home, (w.home.0 + 320, w.home.1 - 64));
            for _ in 0..turn {
                w.step(true);
            }
            run(&mut w, false, home, far);
            assert_eq!(w.at, home, "turned after {turn} frames");
        }
        // And flicked to and fro.
        let mut w = wagon(1, 6, 6);
        let (home, far) = (w.home, (w.home.0 + 48, w.home.1 + 48));
        for frame in 0..4000 {
            let before = w.speed;
            w.step(frame / 7 % 3 != 0);
            assert!((home.0..=far.0).contains(&w.at.0) && (home.1..=far.1).contains(&w.at.1));
            assert!(w.speed == 0 || (w.speed - before).abs() <= WAGON_ACCEL_FX);
        }
    }

    #[test]
    fn a_shuttle_waits_at_each_end_and_never_stops_for_good() {
        let mut w = wagon(0, 12, 0);
        let (home, far) = (w.home.0, w.home.0 + 96);
        for frame in 0..SHUTTLE_WAIT {
            w.step(false);
            assert_eq!((w.at.0, w.moving()), (home, false), "frame {frame}");
        }
        let mut stops = Vec::new();
        let mut waited = 0;
        for _ in 0..1200 {
            // Whatever the levers say.
            w.step(true);
            if w.moving() {
                if waited > 0 {
                    // The wait, and perhaps the frame it crept to a stop in.
                    assert!((SHUTTLE_WAIT..=SHUTTLE_WAIT + 1).contains(&waited), "it waited {waited} frames");
                    waited = 0;
                }
            } else {
                if stops.last() != Some(&w.at.0) {
                    stops.push(w.at.0);
                }
                waited += 1;
            }
        }
        assert!(stops.len() >= 4, "{stops:?}");
        assert!(stops.chunks(2).all(|c| c[0] == far && c.get(1).is_none_or(|&x| x == home)), "{stops:?}");
    }

    #[test]
    fn snapping_puts_a_wagon_where_its_channel_wants_it() {
        let mut w = wagon(2, 10, -5);
        w.snap(true);
        assert_eq!((w.at, w.moving()), ((w.home.0 + 80, w.home.1 - 40), false));
        assert!(w.settled(true) && !w.settled(false));
        w.snap(false);
        assert_eq!(w.at, w.home);
        let mut shuttle = wagon(0, 10, 0);
        for _ in 0..150 {
            shuttle.step(false);
        }
        shuttle.snap(true);
        assert_eq!(shuttle.at, shuttle.home, "a shuttle goes home");
    }

    #[test]
    fn a_deck_catches_feet_from_above_and_scoops_them_up_rising() {
        let now = deck(100, 80);
        assert_eq!(now, Rect::new(84, 72, 32, 8));
        let hit = |before, from, to| catches(now, before, 90, 100, from, to);
        assert_eq!(hit(72, 70, 73), Some(72), "falling onto it");
        assert_eq!(hit(72, 72, 72), Some(72), "standing on it");
        assert_eq!(hit(72, 73, 76), None, "below it, falling");
        assert_eq!(hit(72, 76, 70), None, "jumping up through it");
        assert_eq!(hit(72, 72, 68), None, "jumping off it");
        assert_eq!(hit(74, 73, 72), Some(72), "rising past feet slower than itself");
        assert_eq!(hit(70, 71, 73), Some(72), "sinking, and met by falling feet");
        assert_eq!(catches(now, 72, 60, 84, 72, 72), None, "off its left edge");
        assert_eq!(catches(now, 72, 116, 126, 72, 72), None, "off its right edge");
    }
}
