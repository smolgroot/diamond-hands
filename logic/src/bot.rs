//! A simple route bot for tests. It runs right, fires constantly, and jumps at walls,
//! pits and bots, and waits at electric fences for the current to go off. At an elevator it switches the terminal on, waits for
//! the doors and rides up. In the boss arena it holds a spot near the left wall, faces
//! the boss and jumps charges, lunges and low shots. Playing in god mode, reaching
//! the end of a level shows the route has no wall or gap the wassie cannot clear.
//!
//! An explorable level lists waypoints ([`crate::level::Level::route`]): [`Bot`] walks
//! to each in turn, dropping down to those below and jumping (riding the jetpack once
//! it has it) up to those above, then runs right as usual. Wherever Up would do
//! something on the way (a dark terminal, an open elevator) it presses it. Near a
//! hostage, it fights the Bad Cops guarding it before going on.
//!
//! A waypoint may have actions ([`crate::level::Level::acts`], [`Act`]): once there, the
//! bot does them in order before going on, to shoot a lever or a signer, to ride a wagon,
//! to wait, to go through a doorway, to slam down with the Cannonball or to charge the
//! blaster at a block. It goes through a doorway only when told to. In a level with machinery ([`crate::level::Level::rigs`]) a stray bolt
//! would flip a lever, so outside those actions the bot only fires with something to
//! shoot ahead and no lever in the line.

use crate::{
    FX, TILE, World,
    boss::BossState,
    world::{CHARGE_FRAMES, DOOR_REACH, LIFT_W, LiftState},
    enemy::{ActorKind, state},
    game::keys,
    level::{Terrain, Tile},
    physics::Rect,
    shot::ShotKind,
};

/// How near a beacon a waypoint must be, in tiles across plus down, to pick the route
/// up from it after a knockout.
const REROUTE_TILES: i32 = 20;
/// How far ahead, in pixels, the bot looks for something to shoot in a level with
/// machinery, and how far a bolt could reach a lever: all of its flight, from a barrel
/// held out ahead.
const SIGHT: i32 = 160;
const BOLT_REACH: i32 = 208;
/// How far under the top of the hitbox a bolt fired level leaves.
const BARREL: i32 = 14;
/// How near its column, in pixels, a [`Act::Ride`] is over.
const RIDE_REACH: i32 = 20;
/// How near the middle of the destination's column, in pixels, an [`Act::Enter`] is over:
/// a doorway may stand half a tile off its marker's middle.
const ENTER_REACH: i32 = 12;
/// How near across, in pixels, an [`Act::Pound`] gets before it slams.
const POUND_REACH: i32 = 3;

/// Something the bot does at a waypoint, beyond going there: see
/// [`crate::level::Level::acts`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Act {
    /// Stands still facing `face` (-1 left, 1 right) with the feet planted (L), aiming
    /// `up` (-1 down, 0 level, 1 up), with `diagonal` also holding the facing direction
    /// for a diagonal aim, and taps B until the lever or signer whose marker is at tile
    /// `(col, row)` is `on` (lit) or off, as asked.
    Shoot { face: i8, up: i8, diagonal: bool, col: i32, row: i32, on: bool },
    /// Aims and fires as [`Act::Shoot`] does, until no block covers tile `(col, row)`.
    Break { face: i8, up: i8, diagonal: bool, col: i32, row: i32 },
    /// Stands still until the wassie is on its feet in row `row` (its feet at pixel
    /// `(row + 1) * 8`), within 20 pixels of the middle of column `col`, and any wagon
    /// under it has stopped.
    Ride { col: i32, row: i32 },
    /// Does nothing for this many frames.
    Wait(u16),
    /// Goes through the doorway it stands at (put the waypoint on it): a tap of Up, and
    /// waits until it is on its feet in tile `(col, row)`, where the partner doorway's
    /// marker is.
    Enter { col: i32, row: i32 },
    /// With the Cannonball: walks under or over the middle of column `col`, jumps, and
    /// slams (Down and A) from the top of the jump, again and again until no block and no
    /// villain covers tile `(col, row)` and it has landed.
    Pound { col: i32, row: i32 },
    /// Aims as [`Act::Shoot`] does and fires charged beams (the Bass Cannon's, with it),
    /// until no block covers tile `(col, row)`.
    Charge { face: i8, up: i8, diagonal: bool, col: i32, row: i32 },
}

/// The route bot, with its place along the level's waypoints.
#[derive(Clone, Copy, Debug, Default)]
pub struct Bot {
    level: u8,
    step: usize,
    /// Of the actions at waypoint `step`, how many are done: `None` until it has been
    /// reached.
    act: Option<u8>,
    /// Frames an [`Act::Wait`] has waited.
    wait: u16,
    /// The respawn point last seen, and the waypoint the bot was after when it changed:
    /// where a level with actions picks the route up after a knockout.
    beacon: (i32, i32),
    resume: usize,
    /// Knocked out last frame: back at a beacon, it finds its place on the route again.
    down: bool,
}

impl Bot {
    /// Buttons to hold this frame, as [`keys_for`], following the level's route first.
    pub fn keys(&mut self, world: &World, previous: u16) -> u16 {
        if world.level_index != self.level {
            *self = Bot { level: world.level_index, ..Bot::default() };
        }
        let level = world.level;
        let route = level.route;
        let dead = world.player.is_dead();
        if !dead && world.checkpoint != self.beacon {
            self.beacon = world.checkpoint;
            self.resume = self.step;
        }
        if self.down && !dead {
            if level.acts.is_empty() {
                // Pick up from the waypoint nearest the beacon, if one is near: a beacon
                // past the route's end (up the elevator, say) is far from them all.
                let r = world.player.body.rect();
                let (x, y) = (r.centre_x().div_euclid(TILE), r.bottom().div_euclid(TILE) - 1);
                let distance = |w: &(i32, i32)| (w.0 - x).abs() + (w.1 - y).abs();
                if let Some((i, _)) = route.iter().enumerate().filter(|(_, w)| distance(w) <= REROUTE_TILES).min_by_key(|(_, w)| distance(w)) {
                    self.step = i;
                }
            } else {
                // Nearest could skip an action: back to where it was at the beacon.
                self.step = rewind(world, self.resume.min(self.step));
            }
            self.act = None;
            self.wait = 0;
        }
        self.down = dead;
        if let Some(keys) = self.follow(world, previous) {
            return keys;
        }
        let target = route.get(self.step).copied();
        let keys = travel(world, previous, target);
        if keys & keys::B != 0 && !level.rigs.is_empty() && !safe_shot(world, keys, target) {
            keys & !keys::B
        } else {
            keys
        }
    }

    /// Moves along the route: past each waypoint reached, once its actions are done.
    /// Returns the keys for an action still under way.
    fn follow(&mut self, world: &World, previous: u16) -> Option<u16> {
        let level = world.level;
        while let Some(&target) = level.route.get(self.step) {
            if self.act.is_none() && !reached(world, target) {
                break;
            }
            let done = *self.act.get_or_insert(0);
            let Some(&(_, act)) = level.acts.iter().filter(|a| a.0 as usize == self.step).nth(done as usize) else {
                self.step += 1;
                self.act = None;
                continue;
            };
            if world.arena || world.player.is_dead() {
                break;
            }
            if let Some(keys) = self.perform(act, world, previous) {
                return Some(keys);
            }
            self.act = Some(done + 1);
            self.wait = 0;
        }
        None
    }

    /// The keys that carry on with `act`, or `None` once it is done.
    fn perform(&mut self, act: Act, world: &World, previous: u16) -> Option<u16> {
        match act {
            Act::Shoot { face, up, diagonal, col, row, on } => {
                // One that names no lever or signer is never done: the bot stays put.
                let done = world.switch_at(col, row).is_some_and(|a| (a.state == state::LIT) == on);
                (!done).then(|| shoot_keys(world, previous, face as i32, up, diagonal))
            }
            Act::Break { face, up, diagonal, col, row } => {
                block_at(world, col, row).then(|| shoot_keys(world, previous, face as i32, up, diagonal))
            }
            Act::Ride { col, row } => (!arrived(world, col, row)).then_some(0),
            Act::Wait(frames) => (self.wait < frames).then(|| {
                self.wait += 1;
                0
            }),
            Act::Enter { col, row } => (!came_out(world, col, row)).then(|| enter_keys(world, previous)),
            Act::Pound { col, row } => {
                let p = &world.player;
                let done = !covered(world, col, row) && p.grounded && !p.pounding();
                (!done).then(|| pound_keys(world, previous, col))
            }
            Act::Charge { face, up, diagonal, col, row } => {
                block_at(world, col, row).then(|| charge_keys(world, face as i32, up, diagonal))
            }
        }
    }

    /// How many waypoints it has reached, and done the actions of.
    pub fn step(&self) -> usize {
        self.step
    }
}

/// Whether a block still stands over tile `(col, row)`.
fn block_at(world: &World, col: i32, row: i32) -> bool {
    world.blocks.at_px(col * TILE + TILE / 2, row * TILE + TILE / 2).is_some()
}

/// Whether a block or a villain still covers tile `(col, row)`.
fn covered(world: &World, col: i32, row: i32) -> bool {
    let tile = Rect::new(col * TILE, row * TILE, TILE, TILE);
    block_at(world, col, row) || world.placed_actors().iter().any(|a| a.alive && a.kind.is_enemy() && a.rect().overlaps(&tile))
}

/// Whether [`Act::Enter`] to `(col, row)` is over.
fn came_out(world: &World, col: i32, row: i32) -> bool {
    let p = &world.player;
    let r = p.body.rect();
    world.door_passage().is_none()
        && p.grounded
        && (r.bottom() - (row + 1) * TILE).abs() <= TILE
        && (r.centre_x() - (col * TILE + TILE / 2)).abs() <= ENTER_REACH
}

/// The keys of [`Act::Enter`]: a tap of Up in front of the doorway, walking over to the
/// nearest one first if it stands a little off it.
fn enter_keys(world: &World, previous: u16) -> u16 {
    if world.door_passage().is_some() {
        return 0;
    }
    if world.door_prompt().is_some() {
        return if previous & keys::UP == 0 { keys::UP } else { 0 };
    }
    let r = world.player.body.rect();
    let near = world
        .near_actors()
        .filter(|(_, a)| a.kind == ActorKind::Door && (a.rect().bottom() - r.bottom()).abs() <= TILE)
        .map(|(_, a)| a.rect().centre_x() - r.centre_x())
        .min_by_key(|dx| dx.abs());
    match near {
        Some(dx) if dx > DOOR_REACH / 2 => keys::RIGHT,
        Some(dx) if dx < -DOOR_REACH / 2 => keys::LEFT,
        _ => 0,
    }
}

/// The keys of [`Act::Pound`] over column `col`: walk to its middle (hopping up what is
/// in the way) and stop, jump all the way, and at the top let go of A and press it again
/// with Down.
fn pound_keys(world: &World, previous: u16, col: i32) -> u16 {
    let p = &world.player;
    if p.pounding() || p.hurt > 0 {
        return 0;
    }
    let dx = col * TILE + TILE / 2 - p.body.rect().centre_x();
    let side = if dx > POUND_REACH { keys::RIGHT } else if dx < -POUND_REACH { keys::LEFT } else { 0 };
    if p.grounded {
        let r = p.body.rect();
        let front = if dx > 0 { r.right() + 3 } else { r.x - 3 };
        let map = world.map();
        let wall = side != 0
            && (r.y.div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE)).any(|ty| map.tile(front.div_euclid(TILE), ty) == Tile::Solid);
        // Jump once stood still over it, or at the foot of what is in the way.
        let go = wall || (side == 0 && p.body.vx_fx == 0);
        return side | if go && previous & keys::A == 0 { keys::A } else { 0 };
    }
    if p.body.vy_fx < -FX {
        // Rising: all the way up.
        return side | (previous & keys::A);
    }
    if side != 0 {
        return side;
    }
    if previous & keys::A != 0 { keys::DOWN } else { keys::DOWN | keys::A }
}

/// The keys of [`Act::Charge`]: turn to face, plant the feet, aim, and hold B until the
/// beam is charged, then let go.
fn charge_keys(world: &World, face: i32, up: i8, diagonal: bool) -> u16 {
    let p = &world.player;
    if !p.grounded || p.hurt > 0 {
        return 0;
    }
    let mut out = aim_keys(p.facing, face, up, diagonal);
    if p.facing == face.signum() && (p.charge < CHARGE_FRAMES || p.fire_cooldown > 0) {
        out |= keys::B;
    }
    out
}

/// The keys that turn a wassie facing `facing` to face `face` and plant its feet aiming
/// `up`, `diagonal` or not.
fn aim_keys(facing: i32, face: i32, up: i8, diagonal: bool) -> u16 {
    let side = if face < 0 { keys::LEFT } else { keys::RIGHT };
    if facing != face.signum() {
        // Planted, the d-pad turns the wassie without walking it.
        return keys::L | side;
    }
    let aim = match up.signum() {
        1 => keys::UP,
        -1 => keys::DOWN,
        _ => 0,
    };
    let mut out = keys::L | aim;
    if diagonal && aim != 0 {
        out |= side;
    }
    out
}

/// The waypoint to go back to after a knockout: `upto`, or before it, the first whose
/// shooting no longer stands, so that no lever the way on needs is skipped.
fn rewind(world: &World, mut upto: usize) -> usize {
    let acts = world.level.acts;
    // The lever (by its channel) or signer an action works, and how it should be left.
    let worked = |act: Act| match act {
        Act::Shoot { col, row, on, .. } => world.switch_at(col, row).map(|a| (a.kind, a.channel, a.home, a.state == state::LIT, on)),
        _ => None,
    };
    loop {
        let stale = acts.iter().enumerate().filter(|(_, a)| (a.0 as usize) < upto).find_map(|(i, &(step, act))| {
            let (kind, channel, home, lit, on) = worked(act)?;
            // Only the last word on a lever's channel (or a signer) counts.
            let overruled = acts.iter().enumerate().any(|(j, &(later, other))| {
                (later as usize) < upto
                    && (later, j) > (step, i)
                    && worked(other).is_some_and(|(k, c, h, _, _)| {
                        k == kind && if kind == ActorKind::Lever { c == channel } else { h == home }
                    })
            });
            (!overruled && lit != on).then_some(step as usize)
        });
        // A block broken on the way is back: the level puts blocks back on a respawn.
        let regrown = acts.iter().find_map(|&(step, act)| match act {
            Act::Break { col, row, .. } | Act::Pound { col, row } | Act::Charge { col, row, .. }
                if (step as usize) < upto && block_at(world, col, row) =>
            {
                Some(step as usize)
            }
            _ => None,
        });
        match [stale, regrown].into_iter().flatten().min() {
            Some(step) => upto = step,
            None => return upto,
        }
    }
}

/// The keys of [`Act::Shoot`]: turn to face, plant the feet, aim and tap B.
fn shoot_keys(world: &World, previous: u16, face: i32, up: i8, diagonal: bool) -> u16 {
    let p = &world.player;
    if !p.grounded || p.hurt > 0 {
        return 0;
    }
    let mut out = aim_keys(p.facing, face, up, diagonal);
    if p.facing == face.signum() && previous & keys::B == 0 {
        out |= keys::B;
    }
    out
}

/// Whether [`Act::Ride`] to `(col, row)` is over.
fn arrived(world: &World, col: i32, row: i32) -> bool {
    let p = &world.player;
    let r = p.body.rect();
    p.grounded
        && r.bottom() == (row + 1) * TILE
        && (r.centre_x() - (col * TILE + TILE / 2)).abs() <= RIDE_REACH
        && world.riding().is_none_or(|i| world.wagon_settled(i))
}

/// Whether a bolt fired now, with `keys` held, in a level with machinery does what it is
/// meant to: there is a villain awake or a block that breaks ahead (in the boss arena,
/// the boss), and no lever it could flip. On its way up to waypoint `target`, it leaves
/// the blocks be: they may be the step it is climbing.
fn safe_shot(world: &World, keys: u16, target: Option<(i32, i32)>) -> bool {
    if keys & (keys::UP | keys::DOWN) != 0 {
        return false;
    }
    let p = &world.player;
    let face = if keys & keys::LEFT != 0 {
        -1
    } else if keys & keys::RIGHT != 0 {
        1
    } else {
        p.facing
    };
    let r = p.body.rect();
    let (x, y) = (r.centre_x(), r.y + BARREL);
    // The stretch of the line `reach` pixels long, `half` pixels above and below it.
    let lane = |reach: i32, half: i32| Rect::new(if face < 0 { x - reach } else { x }, y - half, reach, 2 * half);
    // How far a bolt gets before `solid`.
    let clear = |reach: i32, solid: &dyn Fn(i32) -> bool| (4..=reach).step_by(4).find(|&d| solid(x + face * d));
    // A lever anywhere before the rock, with room to spare: blocks in the way break,
    // and the wassie may rise or fall as it shoots.
    let rock = clear(BOLT_REACH, &|at| world.level.solid_px(at, y)).unwrap_or(BOLT_REACH);
    let lever = lane(rock, 12);
    if world.placed_actors().iter().any(|a| a.kind == ActorKind::Lever && a.rect().overlaps(&lever)) {
        return false;
    }
    if world.arena {
        return true;
    }
    let map = world.map();
    let hit = clear(SIGHT, &|at| map.solid_px(at, y));
    let climbing = target.is_some_and(|t| waypoint(t).1 < r.bottom() - TILE);
    let breakable = !climbing && hit.and_then(|d| world.blocks.at_px(x + face * d, y)).is_some_and(|b| {
        let kind = world.actors[world.blocks.slots()[b] as usize].kind;
        !matches!(kind, ActorKind::Block(look) if look.shot_proof())
    });
    let ahead = lane(hit.unwrap_or(SIGHT), 3);
    breakable || world.placed_actors().iter().any(|a| a.is_threat() && a.rect().overlaps(&ahead))
}

/// The keys for getting about: fighting a hostage's guards, pressing Up where it does
/// something, heading for waypoint `target`, or else running on.
fn travel(world: &World, previous: u16, target: Option<(i32, i32)>) -> u16 {
    let p = &world.player;
    let dead = p.is_dead();
    if !world.arena && !dead
        && let Some(keys) = guard_keys(world, previous)
    {
        return keys;
    }
    if !world.arena && !dead && p.grounded && p.hurt == 0 && world.up_prompt().is_some() {
        // Where Up does something on the way (a breaker), it presses it.
        return if previous & keys::UP == 0 { keys::UP } else { 0 };
    }
    match target {
        Some(target) if !world.arena && !dead => toward(world, previous, target),
        _ => keys_for(world, previous),
    }
}

/// Near a hostage whose guards still stand: closes on the nearest guard, stops a
/// little short facing it and fires (its shield comes down when it throws), and jumps
/// on it when it comes close.
fn guard_keys(world: &World, previous: u16) -> Option<u16> {
    let h = &world.actors[world.guarded_hostage()?];
    let p = &world.player;
    let r = p.body.rect();
    let hr = h.rect();
    if (hr.centre_x() - r.centre_x()).abs() > crate::world::GUARD_REACH.0 + 48 || (hr.bottom() - r.bottom()).abs() > 2 * TILE {
        return None;
    }
    let guard = world.guards(h).min_by_key(|g| (g.rect().centre_x() - r.centre_x()).abs())?;
    let g = guard.rect();
    let dx = g.centre_x() - r.centre_x();
    let mut out = if previous & keys::B == 0 { keys::B } else { 0 };
    let toward = if dx < 0 { keys::LEFT } else { keys::RIGHT };
    if !p.grounded {
        return Some(out | toward | if p.body.vy_fx < 0 { previous & keys::A } else { 0 });
    }
    // Turn to face it, closing in while it is far.
    if dx.abs() > 40 || (dx < 0) != (p.facing < 0) {
        out |= toward;
    }
    if dx.abs() < 28 && previous & keys::A == 0 {
        out |= keys::A;
    }
    Some(out)
}

/// Centre x and feet of waypoint `(tx, row)`, in pixels.
fn waypoint((tx, row): (i32, i32)) -> (i32, i32) {
    (tx * TILE + TILE / 2, (row + 1) * TILE)
}

fn reached(world: &World, target: (i32, i32)) -> bool {
    let p = &world.player;
    let r = p.body.rect();
    let (x, feet) = waypoint(target);
    p.grounded && (r.centre_x() - x).abs() <= 6 && (r.bottom() - feet).abs() <= 4
}

/// Heads for a waypoint: walks over to it, dropping off ledges for one below, and
/// jumps and hovers for one above.
fn toward(world: &World, previous: u16, target: (i32, i32)) -> u16 {
    let p = &world.player;
    let level = world.level;
    let r = p.body.rect();
    let (x, feet) = waypoint(target);
    let dx = x - r.centre_x();
    let dir = if dx.abs() <= 3 { 0 } else { dx.signum() };
    // Well above, and close enough to go straight up for it. Once on the way up, keep
    // climbing until the feet clear it.
    let near = dx.abs() < 64;
    // A wagon's deck is a tile above the floor beside it: in a level with machinery,
    // that is already a hop up.
    let step_up = if level.rigs.is_empty() { 12 } else { 4 };
    let above = near && feet < r.bottom() - step_up;
    // Not while settling onto it from above, so no jump is buffered for the landing.
    let climbing = near && r.bottom() >= feet - 2 && (p.body.vy_fx <= 0 || r.bottom() > feet + 8);
    let below = feet > r.bottom() + 4;
    let mut out = if previous & keys::B == 0 { keys::B } else { 0 };
    let side = |d: i32| match d {
        1 => keys::RIGHT,
        -1 => keys::LEFT,
        _ => 0,
    };
    // An electric fence ahead: stop short unless it stays dead long enough to cross.
    let probe_x = if dir < 0 { r.x - 20 } else { r.right() };
    let fence_ahead = dir != 0 && level.fence_hit(probe_x, r.y, 20, r.h).is_some();
    if fence_ahead && p.grounded && crate::world::fence_open_for(world.frames) < 40 {
        return out;
    }

    if !p.grounded {
        if climbing {
            // Keep climbing; only drift sideways where no rock overhangs the way.
            let ahead = (if dir < 0 { r.x - 3 } else { r.right() + 2 }).div_euclid(TILE);
            let rows = (feet.div_euclid(TILE) - 1)..=(r.bottom() - 1).div_euclid(TILE);
            let blocked = rows.into_iter().any(|ty| level.tile(ahead, ty) == Tile::Solid);
            return out | keys::A | if blocked { 0 } else { side(dir) };
        }
        out |= side(dir);
        // Full-height jumps on the way, but a short hop when about to drop down to
        // the waypoint.
        let dropping = below && dx.abs() < 20;
        return out | if p.body.vy_fx < 0 && !dropping && !p.hovering { previous & keys::A } else { 0 };
    }
    out |= side(dir);
    if previous & keys::A != 0 {
        return out;
    }
    if above {
        return out | keys::A;
    }
    if dir == 0 || dx.abs() <= 16 {
        return out;
    }
    let front = if dir > 0 { r.right() } else { r.x };
    let feet_row = r.bottom().div_euclid(TILE);
    let wall = (r.y.div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE))
        .any(|ty| level.tile((front + dir * 3).div_euclid(TILE), ty) == Tile::Solid);
    let ahead = (front + dir * 4).div_euclid(TILE);
    // A wagon waiting there bridges the gap.
    let deck = world.wagons.platform(ahead * TILE, (ahead + 1) * TILE, r.bottom() - 4, r.bottom() + 16);
    let gap = !(below && dx.abs() < 48) && deck.is_none() && pit(level, ahead, feet_row);
    let villain = world.actors.iter().any(|a| {
        let ar = a.rect();
        let gap = if dir > 0 { ar.x - front } else { front - ar.right() };
        a.is_threat() && a.kind != ActorKind::Drone && (0..24).contains(&gap) && ar.y < r.bottom() && r.y < ar.bottom()
    });
    if wall || gap || villain {
        out |= keys::A;
    }
    out
}

/// Whether column `tx` is a pit for feet in row `feet_row`: no floor within a few rows,
/// or water under the feet.
fn pit(level: &crate::level::Level, tx: i32, feet_row: i32) -> bool {
    let floor = (feet_row..feet_row + 6).find(|&ty| level.is_floor(tx, ty) || level.tile(tx, ty) == Tile::Water);
    floor.is_none_or(|ty| level.tile(tx, ty) == Tile::Water)
}

/// Buttons to hold this frame. `previous` is last frame's keys: jumping and firing
/// need fresh presses, so the bot releases for a frame when still holding from before.
pub fn keys_for(world: &World, previous: u16) -> u16 {
    let p = &world.player;
    if p.is_dead() {
        return 0;
    }
    let mut out = 0;
    if previous & keys::B == 0 {
        out |= keys::B;
    }
    if world.arena {
        return out | arena_keys(world, previous);
    }
    if let Some(keys) = lift_keys(world, previous) {
        return keys;
    }
    // An electric fence ahead: stop short unless it stays dead long enough to cross.
    let r = p.body.rect();
    let fence_ahead = world.level.fence_hit(r.right(), r.y, 20, r.h).is_some();
    if fence_ahead && p.grounded && crate::world::fence_open_for(world.frames) < 40 {
        return out;
    }
    out |= keys::RIGHT;
    if !p.grounded {
        // Hold for full-height jumps, but let go at the top: holding on would hover.
        return out | if p.body.vy_fx < 0 { previous & keys::A } else { 0 };
    }

    let level = world.level;
    let r = p.body.rect();
    let front = r.right();
    let feet_row = r.bottom().div_euclid(TILE);
    let body_rows = r.y.div_euclid(TILE)..=(r.bottom() - 1).div_euclid(TILE);
    let wall = body_rows
        .into_iter()
        .any(|ty| level.tile((front + 3).div_euclid(TILE), ty) == Tile::Solid);
    // A pit, as opposed to a step down: no floor ahead within a few rows. Steps down
    // are walked off; leaping off a high ledge can overshoot into the next pit.
    let ahead = (front + 4).div_euclid(TILE);
    let gap = pit(level, ahead, feet_row);
    let villain = world.actors.iter().any(|a| {
        let ar = a.rect();
        a.is_threat()
            && a.kind != ActorKind::Drone
            && (0..24).contains(&(ar.x - front))
            && ar.y < r.bottom()
            && r.y < ar.bottom()
    });
    if (wall || gap || villain) && previous & keys::A == 0 {
        out |= keys::A;
    }
    out
}

/// At the elevator: Up at the dark terminal, then into the car once it opens.
fn lift_keys(world: &World, previous: u16) -> Option<u16> {
    let lift = world.lift?;
    let p = &world.player;
    let r = p.body.rect();
    let (car_x, feet) = lift.car;
    if lift.state == LiftState::Done || r.x > car_x + LIFT_W || (feet - r.bottom()).abs() > 8 || !p.grounded {
        return None;
    }
    let tap_up = if previous & keys::UP == 0 { keys::UP } else { 0 };
    let terminal = world.actors.iter().find(|a| a.kind == ActorKind::Terminal && a.alive)?;
    let t = terminal.rect();
    if terminal.state != crate::enemy::state::LIT {
        if r.right() < t.x + 2 {
            return None;
        }
        if r.overlaps(&t) {
            return Some(tap_up);
        }
        return Some(keys::LEFT);
    }
    if r.right() < car_x - 16 {
        return None;
    }
    let centre = car_x + LIFT_W / 2;
    let dx = centre - r.centre_x();
    Some(match lift.state {
        _ if dx.abs() > 3 => if dx > 0 { keys::RIGHT } else { keys::LEFT },
        LiftState::Open => tap_up,
        _ => 0,
    })
}

fn arena_keys(world: &World, previous: u16) -> u16 {
    let p = &world.player;
    let r = p.body.rect();
    let boss = world.boss.rect();
    // Face the mech (she ends up behind after a charge), otherwise hold a spot left
    // of the arena's first plank: bolts fired from up there fly over her head.
    let mut out = 0;
    let boss_left = boss.centre_x() < r.centre_x();
    let on_plank = p.grounded && r.bottom() < boss.bottom() - 4;
    if on_plank || (boss_left && p.facing > 0) {
        out |= keys::LEFT;
    } else if !boss_left && (p.facing < 0 || r.x < world.boss.arena.0 + 16) {
        out |= keys::RIGHT;
    }
    if !p.grounded {
        return out | if p.body.vy_fx < 0 { previous & keys::A } else { 0 };
    }
    let charging = matches!(world.boss.state, BossState::Charge | BossState::Leap | BossState::Swing)
        && (boss.centre_x() - r.centre_x()).abs() < 72;
    let low_shot = world.shots.iter().any(|s| {
        let sr = s.rect();
        s.active
            && !s.kind.from_player()
            && matches!(s.kind, ShotKind::Bullet | ShotKind::Shockwave | ShotKind::MegaCucumber | ShotKind::EyeLaser)
            && sr.y > r.y + 12
            && (sr.centre_x() - r.centre_x()).abs() < 48
    });
    if (charging || low_shot) && previous & keys::A == 0 {
        out |= keys::A;
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        Difficulty, Events, Input,
        level::{Door, DoorLook, Level},
        physics::Body,
        player::{PLAYER_H, PLAYER_W, Player},
        rig::{Rig, WagonLook},
    };

    const fn lever(col: i32, row: i32, channel: u8) -> Rig {
        Rig { col, row, channel, dx: 0, dy: 0, look: WagonLook::Cart }
    }

    /// Runs the bot until it has been past `steps` waypoints, within `frames`. Returns
    /// everything that happened and the frames it took.
    fn drive(bot: &mut Bot, w: &mut World, previous: &mut u16, steps: usize, frames: usize) -> (Events, usize) {
        let mut events = Events::default();
        for frame in 0..frames {
            let keys = bot.keys(w, *previous);
            events.insert(w.step(&Input::from_keys(keys, *previous)));
            *previous = keys;
            if bot.step() >= steps {
                return (events, frame);
            }
        }
        panic!("stuck after waypoint {} at {:?}", bot.step(), w.player.body.rect());
    }

    fn lit(w: &World, col: i32, row: i32) -> bool {
        w.switch_at(col, row).expect("a lever or signer there").state == state::LIT
    }

    /// A pit between two stretches of ground, a cart flush with the near one, and a
    /// lever the wassie walks past on its way to board.
    static PIT: Level = Level {
        rows: &[
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "........................................................",
            "..P..!..................................................",
            "##########._............................################",
            "##########..............................################",
            "##########..............................################",
            "##########..............................################",
        ],
        rigs: &[lever(5, 19, 1), Rig { col: 11, row: 20, channel: 1, dx: 26, dy: 0, look: WagonLook::Cart }],
        route: &[(12, 19), (50, 19)],
        acts: &[
            (0, Act::Shoot { face: -1, up: 0, diagonal: false, col: 5, row: 19, on: true }),
            (0, Act::Ride { col: 38, row: 19 }),
        ],
        explore: true,
        ..Level::BASE
    };

    #[test]
    fn the_bot_boards_a_cart_shoots_its_lever_and_rides_over_the_pit() {
        let mut w = World::with_level(&PIT, 0, Difficulty::Normal);
        let (mut bot, mut previous) = (Bot::default(), 0);
        // On the way to the cart it never flips the lever it walks past.
        for _ in 0..600 {
            let keys = bot.keys(&w, previous);
            w.step(&Input::from_keys(keys, previous));
            previous = keys;
            if bot.act.is_some() {
                break;
            }
            assert!(!lit(&w, 5, 19) && w.player_shots() == 0);
        }
        assert_eq!((bot.step(), w.riding()), (0, Some(0)), "aboard, about to act");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 1, 600);
        assert!(events.contains(Events::SWITCH) && !events.contains(Events::HIT) && !events.contains(Events::DIE));
        let r = w.player.body.rect();
        assert!(w.wagon_settled(0) && w.riding() == Some(0) && r.centre_x() > 36 * TILE, "ridden across: {r:?}");
        assert!(lit(&w, 5, 19), "left on");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 2, 600);
        assert!(!events.contains(Events::HIT) && !events.contains(Events::SWITCH));
        assert!(w.player.body.rect().x > 40 * TILE && w.player.hp == crate::player::MAX_HP);
    }

    /// Levers straight above, up and ahead, and down and ahead of a ledge.
    static GALLERY: Level = Level {
        rows: &[
            "................................",
            "................................",
            "................................",
            "................................",
            "................................",
            "................................",
            "................................",
            "................................",
            "................................",
            "..........!.....................",
            "................................",
            "................................",
            "..............!.................",
            "................................",
            "................................",
            "..P.......?.....................",
            "###########.....................",
            "###########.....................",
            "###########.....................",
            "###########.....................",
            "###########.....................",
            "###########.....................",
            "###########.......!.............",
            "###########.....................",
        ],
        rigs: &[lever(10, 9, 1), lever(14, 12, 2), lever(18, 22, 3)],
        route: &[(10, 15), (10, 15), (10, 15)],
        acts: &[
            (0, Act::Shoot { face: 1, up: 1, diagonal: false, col: 10, row: 9, on: true }),
            (0, Act::Wait(40)),
            (0, Act::Shoot { face: 1, up: 1, diagonal: false, col: 10, row: 9, on: false }),
            (1, Act::Shoot { face: 1, up: 1, diagonal: true, col: 14, row: 12, on: true }),
            (2, Act::Shoot { face: 1, up: -1, diagonal: true, col: 18, row: 22, on: true }),
        ],
        explore: true,
        ..Level::BASE
    };

    #[test]
    fn the_bot_aims_up_level_and_down_waits_and_turns() {
        let mut w = World::with_level(&GALLERY, 0, Difficulty::Normal);
        let (mut bot, mut previous) = (Bot::default(), 0);
        // It stands in front of a signer, which takes its first tap; the next go up.
        let (mut on_at, mut off_at) = (None, None);
        for frame in 0..600 {
            let keys = bot.keys(&w, previous);
            w.step(&Input::from_keys(keys, previous));
            previous = keys;
            if lit(&w, 10, 9) {
                on_at.get_or_insert(frame);
            } else if on_at.is_some() {
                off_at.get_or_insert(frame);
            }
            if bot.step() == 1 {
                break;
            }
        }
        let (on_at, off_at) = (on_at.expect("shot on"), off_at.expect("and off"));
        assert!(lit(&w, 10, 15), "the console it stood at is signed");
        assert!(off_at - on_at > 40, "after the wait: {on_at} then {off_at}");
        // Facing the other way, it turns before it aims.
        w.player.facing = -1;
        drive(&mut bot, &mut w, &mut previous, 2, 300);
        assert!(lit(&w, 14, 12), "up and ahead");
        // Down at the edge of the ledge.
        w.player = Player::new(Body::standing_on_tile(10, 15, PLAYER_W, PLAYER_H));
        drive(&mut bot, &mut w, &mut previous, 3, 300);
        assert!(lit(&w, 18, 22), "down and ahead");
        assert!(!lit(&w, 10, 9));
    }

    /// A hall with a lever at barrel height, a sentry beyond it and a brick beyond that;
    /// a second lever hangs high up.
    fn hall(low_lever: bool, sentry: bool, brick: bool) -> World {
        let mut rows = [[b'.'; 60]; 20];
        rows[16..].fill([b'#'; 60]);
        rows[15][3] = b'P';
        rows[2][2] = b'!';
        if low_lever {
            rows[15][14] = b'!';
        }
        if sentry {
            rows[15][26] = b'b';
        }
        if brick {
            rows[15][34] = b'1';
        }
        let rows: alloc::vec::Vec<&'static str> =
            rows.iter().map(|r| &*alloc::string::String::from_utf8(r.to_vec()).unwrap().leak()).collect();
        let level = alloc::boxed::Box::leak(alloc::boxed::Box::new(Level {
            rows: rows.leak(),
            // Both levers are wired, whether or not the low one is on the map.
            rigs: alloc::vec![lever(2, 2, 1), lever(14, 15, 2)].leak(),
            route: &[(50, 15)],
            explore: true,
            ..Level::BASE
        }));
        let mut w = World::with_level(level, 0, Difficulty::Normal);
        w.god = true;
        w
    }

    #[test]
    fn among_levers_the_bot_fires_only_at_what_it_means_to_hit() {
        // Nothing to shoot: not a bolt.
        let mut w = hall(false, false, false);
        let (events, _) = drive(&mut Bot::default(), &mut w, &mut 0, 1, 900);
        assert!(!events.contains(Events::SHOOT));
        // A villain, and a brick in the way: it shoots them.
        let mut w = hall(false, true, true);
        let (events, _) = drive(&mut Bot::default(), &mut w, &mut 0, 1, 900);
        assert!(events.contains(Events::SHOOT) && events.contains(Events::ENEMY_DOWN) && events.contains(Events::BREAK));
        // With a lever in the line to them, it holds its fire until past it.
        let mut w = hall(true, true, true);
        let (mut bot, mut previous) = (Bot::default(), 0);
        let mut fired = false;
        for _ in 0..900 {
            let keys = bot.keys(&w, previous);
            let events = w.step(&Input::from_keys(keys, previous));
            previous = keys;
            assert!(!events.contains(Events::SWITCH), "it flipped a lever from {:?}", w.player.body.rect());
            if events.contains(Events::SHOOT) {
                assert!(w.player.body.rect().x > 14 * TILE, "fired with the lever ahead");
                fired = true;
            }
            if bot.step() == 1 {
                break;
            }
        }
        assert!(fired && bot.step() == 1);
    }

    /// Two floors: the gear on the upper, a doorway down, then a wall of chrome, a
    /// cracked tile and a blockade bot along the lower.
    fn gear_run(acts: &'static [(u8, Act)], route: &'static [(i32, i32)]) -> World {
        let mut rows = [[b'.'; 70]; 44];
        rows[20..24].fill([b'#'; 70]);
        rows[40..].fill([b'#'; 70]);
        for (col, row, c) in [(3, 19, b'P'), (6, 19, b'<'), (8, 19, b'>'), (14, 19, b'@'), (14, 39, b'@')] {
            rows[row][col] = c;
        }
        for (col, row, c) in [(24, 39, b')'), (24, 37, b')'), (24, 35, b')'), (34, 39, b'('), (46, 39, b'm')] {
            rows[row][col] = c;
        }
        let rows: alloc::vec::Vec<&'static str> =
            rows.iter().map(|r| &*alloc::string::String::from_utf8(r.to_vec()).unwrap().leak()).collect();
        let door = |row| Door { col: 14, row, x: 14 * TILE + 4, link: 1, look: DoorLook::Metal };
        let level = alloc::boxed::Box::leak(alloc::boxed::Box::new(Level {
            rows: rows.leak(),
            doors: alloc::vec![door(19), door(39)].leak(),
            route,
            acts,
            explore: true,
            rest: true,
            ..Level::BASE
        }));
        let mut w = World::with_level(level, 0, Difficulty::Normal);
        w.god = true;
        w
    }

    #[test]
    fn the_bot_goes_through_a_doorway_booms_chrome_and_slams_floors_and_bots() {
        static ACTS: [(u8, Act); 4] = [
            (0, Act::Enter { col: 14, row: 39 }),
            (1, Act::Charge { face: 1, up: 0, diagonal: false, col: 24, row: 39 }),
            (2, Act::Pound { col: 34, row: 39 }),
            (3, Act::Pound { col: 46, row: 39 }),
        ];
        static ROUTE: [(i32, i32); 5] = [(14, 19), (19, 39), (28, 39), (41, 39), (60, 39)];
        let mut w = gear_run(&ACTS, &ROUTE);
        let (mut bot, mut previous) = (Bot::default(), 0);
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 1, 600);
        assert!(w.has_pound() && w.has_bass(), "picked up on the way");
        assert!(events.contains(Events::DOOR) && w.player.body.rect().bottom() == 40 * TILE, "through the door");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 2, 600);
        assert!(events.contains(Events::BASS) && events.contains(Events::BOOM));
        assert!((0..3).all(|b| w.blocks.at_px(24 * TILE + 4, (39 - 2 * b) * TILE + 4).is_none()), "the whole wall");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 3, 900);
        assert!(events.contains(Events::POUND_LAND) && !block_at(&w, 34, 39), "the cracked tile");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 4, 900);
        assert!(events.contains(Events::ENEMY_DOWN) && w.kills == 1, "the blockade bot");
        let (events, _) = drive(&mut bot, &mut w, &mut previous, 5, 900);
        assert!(!events.contains(Events::DOOR));
    }

    #[test]
    fn the_bot_walks_past_a_doorway_it_is_not_told_to_take() {
        static ROUTE: [(i32, i32); 3] = [(14, 19), (30, 19), (10, 19)];
        let mut w = gear_run(&[], &ROUTE);
        let (events, _) = drive(&mut Bot::default(), &mut w, &mut 0, 3, 900);
        assert!(!events.contains(Events::DOOR) && !events.contains(Events::POUND));
    }

    #[test]
    fn a_knockout_takes_the_bot_back_without_skipping_a_lever() {
        static ROWS: [&str; 6] = ["............", "..!...!...!.", "............", "...P........", "############", "############"];
        static LEVEL: Level = Level {
            rows: &ROWS,
            rigs: &[lever(2, 1, 1), lever(6, 1, 2), lever(10, 1, 1)],
            route: &[(3, 3), (4, 3), (5, 3), (6, 3), (7, 3)],
            acts: &[
                (0, Act::Shoot { face: 1, up: 1, diagonal: false, col: 2, row: 1, on: true }),
                (1, Act::Shoot { face: 1, up: 1, diagonal: false, col: 6, row: 1, on: true }),
                (2, Act::Wait(5)),
                // The first channel again, from its other lever.
                (3, Act::Shoot { face: 1, up: 1, diagonal: false, col: 10, row: 1, on: false }),
            ],
            explore: true,
            ..Level::BASE
        };
        let mut w = World::with_level(&LEVEL, 0, Difficulty::Normal);
        let set = |w: &mut World, channel: u8, on: bool| {
            for a in w.actors.iter_mut().filter(|a| a.kind == ActorKind::Lever && a.channel == channel) {
                a.state = if on { state::LIT } else { state::IDLE };
            }
        };
        assert_eq!(rewind(&w, 3), 0, "neither thrown");
        set(&mut w, 1, true);
        assert_eq!(rewind(&w, 3), 1, "the second not yet");
        set(&mut w, 2, true);
        assert_eq!((rewind(&w, 3), rewind(&w, 5)), (3, 3), "the fourth turns the first channel off again");
        set(&mut w, 1, false);
        assert_eq!((rewind(&w, 5), rewind(&w, 3)), (5, 0), "as it should be after that, not before");

        // Knocked out far along the route, it goes back to where it was at its beacon.
        set(&mut w, 1, true);
        set(&mut w, 2, false);
        let mut bot = Bot::default();
        bot.keys(&w, 0);
        bot.step = 2;
        w.checkpoint = (4, 3);
        bot.keys(&w, 0);
        bot.step = 3;
        bot.act = Some(0);
        w.player.state = crate::PlayerState::Dead;
        bot.keys(&w, 0);
        assert_eq!(bot.step(), 3, "nothing happens while it is down");
        w.player = Player::new(Body::standing_on_tile(9, 3, PLAYER_W, PLAYER_H));
        bot.keys(&w, 0);
        assert_eq!((bot.step(), bot.act), (1, None), "the second lever is off, so from there");
        set(&mut w, 2, true);
        w.player.state = crate::PlayerState::Dead;
        bot.step = 3;
        bot.keys(&w, 0);
        w.player = Player::new(Body::standing_on_tile(9, 3, PLAYER_W, PLAYER_H));
        bot.keys(&w, 0);
        assert_eq!(bot.step(), 2, "else where it was at the beacon");
    }
}
