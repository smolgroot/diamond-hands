# Diamond Hands


![Diamond Hands](./cover.png)

A side-scrolling action platformer for the Game Boy Advance, written in Rust with [agb](https://agbrs.dev).
In a dystopian future the bears have built machines. A wassie in a red poncho, hauling an
oversized laser cannon, blasts its way left to right through their cyber bots. Each level ends
with a boss.

1. **The Badlands** (playable): mossy cliffs below a ruined city, from a violet dusk to a burning
   night. Sentry walkers, Crawler spider-bots, Drones and rolling Mines, then **BERA 3000**, a
   bear-shaped war mech.
2. **Solana Trenches** (playable): not a battlefield but Crypto Twitter's memecoin casino,
   where a coin launches every minute and most of them rug. CL207 calls as it starts: he is
   building a **Plasma Shield** and needs the three plasma cells hidden in the level. A neon
   Vegas strip under a giant gold coin leads into the casino floor (felt tables to hop, slot
   banks, roulette, trading screens, croupier bots dealing cards, rolling chips, a false wall
   hiding a secret tunnel), then an elevator up to the red-lit exchange suites (server racks,
   the vault, armoured guard bots). The boss is **SAM**, a cyborg exchange founder with a
   cucumber. The casino pays in **gold coins**, which the penguin cashier changes into
   diamonds after the fight.
3. **Sol City** (playable in the studio ROM, `project/`): the morning after the casino, a sunny
   Miami of the Solana ecosystem, built as a metroidvania round a hub. The beach (crab
   bots, sand blocks to shoot apart, a lifeguard) opens onto **Ocean Drive**, an art-deco
   boulevard with a hotel, a café, an arcade and a pool-party club. Press **Up** at a
   doorway to step into a building or round behind it (the screen fades): the hotel's
   block-puzzle climb ends at its rooftop pool and the **Cannonball**; the club's speaker
   puzzle ends at the DJ wassie and the **Bass Cannon**. Cracked floors under the beach,
   the street and the zoo lead down to the bright aquarium tunnels (the storm drain, the
   service tunnels and the beach tunnels, with the **crab lair**, the **Big Crab Bot** and
   Smolsnip as an optional detour). **MagicEden** is a Jurassic-style dinosaur zoo hit by a
   power cut: a towering timber park gate, tiki torches and braziers, "DANGER 10000 VOLTS"
   signs, and clay dinos loose in the paddocks. The breaker is down in the service
   tunnels; thrown, the electric fences come back on, every dino is back in its pen
   (still roaming and charging, held there by the crackling fences), the walkways over
   the pens are the safe way, and the zoo's great exit gate and the Wormhole's lift gate
   open. At the marina, bots jam the **Wormhole Bridge**'s door and can't be shot: smash
   them with a Cannonball, or climb the containers and crane onto the roof and drop in
   through the skylight. Inside, a chrome vault (Bass Cannon) guards the way to a wassie
   in a cosmonaut suit, who sends you into the portal. Gears can be found in either
   order. The first level made in GBA-Studio (`project/`).
4. **Ethereum City** (playable in the studio ROM, unlocked by clearing Sol City): "GOOD
   MORNING, MAINNET". Through the Wormhole into New York on a sunny morning. The wassie
   comes out in the Wormhole building's office, where **CL207** hands over the **Plasma
   Shield** and the bad news: **BORED KONG** cut the power to his tower, and its doors
   stay shut until someone flips the breaker down in the sewer. The city is open to
   explore: Mainnet Avenue's shops (stand on the awnings), fire escapes up to the
   rooftops' water towers and billboards, a penthouse stash behind a laser grid (or down
   its skylight), the **Hot Dog Wassie**, Merge Plaza's park and the **Doorman** at the
   tower's shut door; the subway (the **Degen Wassie** waits for the train to the moon on
   MAINNET ST's bench, a parked train, live third rails, a grid over ROLLUP SQ's diamond
   alcove); and under it the sewer, **THE DARK FOREST**: the **Old Miner**'s hub, a rig
   yard of old GPU rigs (shoot them apart; some hide emeralds, one stack is a ladder),
   the manhole's neck plugged by plasma crates, a far-west cave, and the gauntlet east to
   the pump station's breaker. Kong's **laser grids** let the shield through for two
   charges; pink **plasma crates** shrug off bolts but shatter at the shield's touch
   (stand on top of one and it holds); **gas pumps** fill the shield back up. With the
   power on, the shaft back up to the subway and the tower's basement open: up the tower
   past **Bad Cop** bots, a last grid and a rig stack, and out onto the roof, where BORED
   KONG, a giant ape with a bored stare, sits on top of the town.
5. **Satoshi Canyon** (playable in the studio ROM, unlocked by clearing Ethereum City):
   "GM FROM THE FAR WEST", a bright, funky metroidvania. **Satoshi Gulch**, the town hub
   (CL207, the Sheriff, the saloon, the mine's headframe, the bank and a water tower),
   sits between three areas that can be done in any order, each ending at a **signer's key
   console**. The vault under the town is a **3 of 3 multisig**: its door opens only when
   all three are signed.
   - **Eagle Mesa** (west, up): a chasm crossed by mine cart; a prop to shoot, whose ore
     drops into a step; a pink-crate arch and a laser grid on a rock shelf; a gondola to
     the eagle's summit.
   - **The jail** (east): across the gorge by cart, or over the rooftops by the saloon's
     lift and two aerial tramways down the jail's skylight (or under the gorge through the
     mine). Beat the Bad Cops, shoot out the bricks, and the **Bitcoin Puppet** opens the
     gate to its key.
   - **The Deep** (down): three levels of mine, with lava crossed by cart, lifts, a lever
     behind a laser grid (shoot through it), pink crates, and a lever walled up behind ore.

   Then **THE INSCRIBER**, a laser-eyed Bitcoin cyborg miner, guards its hoard behind the
   vault door. The towns, mesas and mines are full of life: vultures, tumbleweeds,
   roadrunners, prairie dogs, horses, chickens, townsfolk, a windmill, balloons, glowflies
   and moles.

| Button      | Action                                                          |
| ----------- | --------------------------------------------------------------- |
| D-pad       | Move and aim: Up, Up+forward, Down, Down+forward |
| A           | Jump (hold for higher); keep holding to hover on the jetpack    |
| B           | Fire; hold and release for a charged beam                       |
| L or R      | Hold to plant your feet, so the d-pad only aims                 |
| Start       | Leaves the splash; opens and closes the pause menu; skips dialogue |

- **Splash:** the game boots to the cover art. After 1.5 s "PRESS START TO PLAY" blinks in,
  and Start (or A) opens the save files.
- **Save files:** there are three. An empty file goes straight to the title. A file with a run in
  it asks CONTINUE or NEW GAME. A new game leaves the old run in place until the new one saves,
  so a wrong pick loses nothing. Lighting a beacon saves the run, and so does clearing a level.
  CONTINUE (on the title, B goes back to the files) starts at the last beacon with full health;
  the diamonds and bots behind it stay collected or beaten. Between levels, CONTINUE opens the
  world map on the next level instead. Each file also keeps which levels it has cleared. Saves
  from before that was added are read and carried over: a run that had reached level N has
  the levels before it cleared.
- **Combat:** you can stomp bots by landing on them. A "!" over a bot means it is about to
  attack. The blaster fires in eight directions; diagonal shots fly at the same speed.
- **Jetpack:** after a jump's rise, keeping A held lights a jetpack that climbs slowly for
  48 frames. This reaches about 62 px, against 38 px for a plain jump, so the diamonds on
  the floating rocks are reachable. Letting go saves the rest of the fuel, landing or
  stomping a bot refuels it, and a quick tap in the air never hovers (it stays a buffered
  jump).
- **Arrival:** starting the Badlands fresh plays its arrival on CryptoTerra. A cargo ship drops the
  wassie off, rekt and owning nothing but its scarf. CL207, a white cat in a yellow cat-eared hazmat suit,
  explains the rules, then hands over the blaster and the jetpack. A reads the lines and Start
  skips the scene. Continuing a saved run never replays it.
- **Boss dialogue:** when the arena closes and the camera settles, the boss and the wassie
  trade a few lines. A finishes a line and then turns the page; Start skips the rest. It
  plays once per visit, so retries go straight to the fight.
- **Level clear:** the screen fades down, a ring of diamonds bursts off the wassie, the tally
  counts up row by row, and the place the clear unlocked is announced. A (after a second)
  or a 7-second wait opens the world map.
- **World map:** the hub between levels, and MAP on the title opens it too. It is an
  archipelago of four islands joined by bridges. Levels unlock in
  order: the Badlands is open on a new file, and clearing a level opens the next. Each place
  shows how far the file has got there: a diamond with a teal tick (cleared), a glinting
  diamond (open, with a "!" when newly unlocked), a padlock (locked: the line under it says
  which level to clear), or a steel "?" beacon (coming soon: in the code-drawn ROM, the
  levels made in the studio: Sol City, Ethereum City and Satoshi Canyon). After a clear
  the wassie walks the road to the newly unlocked place. Left and Right move, A plays an
  open or cleared place, B goes back to the title. A cleared level can be replayed; replays
  bank no score and can't set a best. Every run saves to the file, at beacons and on clears.
- **Pause menu:** Start in a level opens it and the level waits; Start (or B) closes it and
  play carries on exactly where it stopped. Left/Right (or L/R) switch tabs:
  - CONTROLS lists every button with what it does in play and in menus. The rows come from
    the game's own input mapping (`logic/src/controls.rs`), so they can't drift from it.
  - BAG shows the wassie's gear: the blaster, the jetpack and the red scarf (in Sol City
    also the Cannonball, **Down + A in midair**, which breaks cracked blocks and flattens
    the blockade bots, and the Bass Cannon, **a held, fully charged B**, which shatters
    chrome blocks; both are found in the level and re-earned on a replay), each with an
    icon, its slot and an "E" when equipped. Up/Down pick an item and the box below
    describes it; A opens a card with a big icon, more detail and, for the jetpack, a live
    fuel gauge. B closes the card.
  - WALLET shows the diamond balance (banked plus this level's), the banked count, the
    level's diamonds found out of its total, gold coins (this level's and the purse), and
    the score.

  Buttons still held when the menu closes are ignored until let go, so the B that closes it
  doesn't fire and a charge held into the menu is dropped.
- **Two currencies:** diamonds are banked into the file's wallet when a level is cleared;
  the HUD shows the level's count. The Trenches pay **gold coins** instead: pickups, a
  bounty for each bot (1-3 coins) and SAM's stash (10). After SAM, the penguin cashier
  offers **1 coin = 8 diamonds**: the counter shows the coins, the rate and the diamonds
  they buy. EXCHANGE pays the wallet; KEEP MY COINS puts them in the file's purse, offered
  again at the next visit. The deal is struck once and saved with the level's clear.
  Replays bank no diamonds or coins, as they bank no score, but the purse can still be
  changed.
- **Plasma cells:** three in the Trenches, each found once per file (the bag shows how
  many); they stay found on replays.
- **Elevator:** the casino floor ends at a sealed wall. Press Up at the terminal to power
  the elevator, wait for its doors, step in and press Up again. A "^" bubble shows where Up
  does something.
- **SAM:** opens with his **Cucumber Hit** (crackling aura, then a lunge and a giant
  cucumber along the floor that knocks you flying: jump it; afterwards he's winded and takes
  double damage), lobs arcing cucumbers, and calls a **Market Crash** (the screens go red,
  candles rain, magenta energy flies). At half health his implants overload: faster, three
  cucumbers a volley, and the Cucumber Hit ends in shockwaves.
- **The Big Crab Bot:** Sol City's optional boss, under the beach tunnels. It scuttles
  after you and works through the **Rush** (it crouches, then charges along the floor:
  jump it or stand on a plank; it stalls against the wall and takes double damage), the
  **Water Cannons** (two jets lobbed at you and just past you) and the **Electric Halo**
  (a ring that hurts anyone close: back off). At half health it speeds up, sprays three
  volleys and its halo throws sparks along the floor. It doesn't end the level: beaten,
  its arena opens. Shoot apart the sand wall at the east end and Smolsnip hands over
  **50 diamonds**; the wall holds while the fight is on. A beacon waits at the foot of
  the shaft, and the save keeps the crab beaten and the reward paid.
- **Plasma Shield (Ethereum City):** CL207 hands it over in the Wormhole office. A green
  bubble around the wassie that soaks up hits: each costs one of its 6 charges instead
  of health, with no knockback. Under the life bar, three shield icons show them, two
  charges to a shield, so they empty and fill by halves; the last half blinks, and the
  bubble flickers on its last charge. **Green emeralds** (the diamond, cut in green)
  charge it back up, one each (half a shield); diamonds don't.
  Falling in a pit or onto the live rail gets past it. A file keeps the shield, fully
  charged at the start of each level.
- **Bad Cop bots:** their riot shield stops bolts from the front (a clank and sparks).
  Hit them from behind, stomp them, burn through with a charged beam, or catch them when
  they lower the shield to lob a canister at you (the "!" tell).
- **Bitcoin Puppet (Satoshi Canyon):** two Bad Cops guard the jail; while either
  stands, the adobe bricks in front of the cell won't break (bolts clank off). Beat
  them and shoot the bricks apart, and the Puppet speaks up: it tips you 10 gold coins
  and opens the gate to its signer's room. Kept with the run, so a continued file finds
  the gate open.
- **Levers and wagons (Satoshi Canyon):** shoot a lever and every lever wired to the same
  wagon flips; the mine cart, lift or tram gondola rides to its other stop, or back.
  Stand on it to ride, and jump off or onto it freely: a hop on a moving cart comes down
  on it again. Levers sit at both ends of a line (the express lift's is only down in the
  Deep, so it opens a shortcut up once you've been there).
- **Signers and the vault (Satoshi Canyon):** shoot a key console to sign it (the HUD's
  three keys light up and the run is saved). With all three signed, the vault door swings
  open. Shut gates stop bolts, so no key is signed through the bars.
- **Forgiving puzzles (Satoshi Canyon):** broken or fallen blocks go back to their places
  once they're well off screen (and after a knockout), so no puzzle can be spoiled for
  good. A respawn refills the plasma shield, and touching any beacon, lit or not, makes
  it your respawn point.
- **Stalactites (Satoshi Canyon):** a stalactite shakes when you walk under it, then
  drops and shatters (a shot knocks it down for good). It comes back after a respawn.
- **Gold coins outside the casino:** Satoshi Canyon's coins (and its HUD counter) go in
  the file's purse when the level is cleared, for the penguin to change on a visit to
  the Trenches.
- **THE INSCRIBER:** Satoshi Canyon's boss, in the vault at the bottom of the mines. It
  strides after you and works through the **Laser Eyes** (its eyes glow, then a green beam
  rakes along the floor: jump it), **Inscribe** (it raises a glowing tablet and inscribed
  sats fall from the ceiling around you) and the **Pickaxe Slam** (shockwaves both ways;
  then its pickaxe is stuck in the rock and it takes double damage). At half health
  comes **the Halving**: it glitches, untouchable, and from then on its timers are
  halved, its lasers come in pairs and more sats fall. Beaten, it spills its hoard (21
  diamonds and 21 gold coins) and the level is clear.
- **BORED KONG:** Ethereum City's boss, on the skyscraper's roof. It lumbers after you and
  works through the **Leap** (it pounds its chest, then jumps at you: the landing sends
  shockwaves both ways, so jump them), the **Throw** (chunks of the spire lobbed at you)
  and the **Rampage** (it drops onto its knuckles, then charges low into the wall: jump
  it; it sits there dazed and takes double damage). At half health it speeds up, throws
  three at a time, and its landings shake rubble down from the spire. Beating it clears
  the level.
- **Electric fences:** pylons on the ground throw up a curtain of lightning that reaches the
  rock above (or the sky), so it can't be jumped. They cycle: dead, a blinking warning with
  sparks, then live for about 2.5 seconds. Touching a live curtain shocks you and throws you
  back; wait for it to die, then run through. Fences in view crackle as they come on, and
  a shock buzzes loudly.
- **Health and respawns:** you have 8 HP. Touching a beacon makes it your respawn point, and
  retries are unlimited.
- **Diamonds:** they are scattered along the route, and the upper ledges hold the most.
- **Options:** sets the difficulty (Chill, Normal, Degen), which scales the damage you take and
  how often bots fire. It is saved to SRAM with the best score.

Art direction follows `cover.png` and the project skill in `.claude/skills/diamond-hands-gba/`.
The wassie's poses and effects follow the player sprite sheet there (`sprite-sheet.png`):
- the wassie has a gold rim light, a broad bill and a red neck scarf
- it squashes on a hard landing and leans back when it skids
- it runs in a six-step cycle, pitched forward and bobbing, one foot reaching ahead while
  the other kicks up behind, with the cannon carried along
- it sees stars when hit. Knocked out in the air, it tumbles down to the floor first; the
  knockout count only starts once it lands, where it slumps, falls flat and lets go of the
  cannon
- the cannon is a chunky gunmetal piece on its own palette: a glowing power cell, a carry
  handle with a cyan sight, the diamond insignia, magenta vents, a finned barrel and a big
  muzzle ring with a white-hot core
- dust puffs behind its heels when it runs, sprays ahead when it skids, and kicks up both
  ways on take-off and landing
- wind streaks show over a hard fall
- a forward shot throws a ring of light at the muzzle, and the laser bolt has a ringed head

## Layout

- `logic/`: all game rules. Tile physics, the player, villains, the boss, scenes, levels and the
  test probe. `no_std` and integer-only, tested on the host.
  - Levels are ASCII maps in `logic/src/levels/`. The legend is in `logic/src/level.rs`,
    including the scenery pictures (`DECOR`: slots, screens, signs) drawn over a block
    of their letter. Each
    level also carries its boss dialogue; places on the world map and the unlock rules are in
    `logic/src/levels.rs`.
  - The pause menu's state is in `logic/src/game.rs`; what it lists comes from
    `logic/src/controls.rs` (button bindings) and `logic/src/inventory.rs` (the bag's items).
    A new item needs an entry there and an icon in `game/src/art/menu.rs`.
  - Sol City is painted in GBA-Studio, not in ASCII, as thirteen rooms in `project/studio/rooms/`
    (the world is laid out in `project/studio/world.json`): `beach`, `ocean-drive` (the
    hub), `jurassic-zoo`, `marina`, `beach-tunnels`, `storm-drain`, `service-tunnels`,
    `crab-lair`, `hotel`, `club`, `arcade`, `back-alley` and `wormhole-hq`, in the
    `sol-day`, `sol-jungle` and `sol-interior` tilesets (pictures under
    `project/generated/`). Depth doors are `door` entities paired by `link`; `cracked-block`
    and `chrome-block` are the Cannonball's and the Bass Cannon's blocks, and the two gears
    are the `gear-cannonball` and `gear-bass` pickups (owned once taken, so a replay finds
    them again). Blocks the wassie can shoot
    apart are entities too: `sand-block`, `dock-crate` and `soil-block` (16x16, feet on
    the 8 px grid, over air). The zoo's pens are closed by `zoo-fence` posts (map `6`, feet
    on the floor): dead until the breaker is thrown, then a curtain as tall as a dino that
    turns every dino back and shocks the wassie. Walkways of the zoo's one-way platforms
    run over the pens (row 28 over the hilltop, row 32 over the east paddock), so the way
    through never crosses a live fence. `build.rs` puts only the blocks' marker in the map;
    `logic/src/block.rs` makes them solid wherever they are now, drops any with nothing
    under them (rock, or another block it overlaps by a tile), and shatters one that
    lands on the wassie or a villain. A band of light sweeps across each one every two
    seconds, as on a loading skeleton: the `<block>-sheen` sprites, derived from the
    blocks' own art by `python3 tools/block-sheen.py` (it never overwrites a sheet that
    is already there unless given `--force`, so a hand-repainted one stays). `logic/build.rs` stitches them where
    they sit on the world map (collision and entities, and the zookeeper's and cosmonaut's
    `talk` properties) and writes the map rows, dialogue and camera zones at compile time.
    The camera stays inside a room and cuts to the next at a doorway, where the screen goes
    black for a frame while the next room's tileset loads.
    Edit it in the studio; the tests and the route bot then play exactly what the ROM draws.
  - Ethereum City is seven rooms: `eth-office` (`eth-office-day` tileset), `eth-avenue`
    and `eth-plaza` (`eth-brownstone-day`), `eth-subway` and `eth-sewer`
    (`eth-underground`: a clean subway, plus the Solana Trenches' sewer tiles), `eth-tower`
    and `ape-roof` (`eth-skyscraper-day`), all under the day sky and skyline. They were
    laid out by `tools/eth-city-day/build-rooms.py` (tile-level plans autotiled with the
    tilegen block layout, decor stamped from
    `project/generated/tilesets/eth-day-manifest.json`; `--preview DIR` draws them
    without the studio); running it again replaces those rooms, so edit them in the
    studio now. Entity types: `bad-cop` (map `z`), `emerald` (`i`, worth its
    `collectible` value in charges), `cl207` (`I`, lines in its `talk` property, hands
    over the shield), `ape-boss` (`B`), `laser-grid` (`7`), `gas-pump` (`8`), the
    breakable `gpu-rig` (`9`) and `plasma-crate` (`0`), the talking `hotdog-wassie`,
    `doorman-wassie`, `degen-wassie` and `old-miner` (`c`), and decor only the ROM draws
    (`pigeon`, `taxi`, `pedestrian`, `rat`, `bat`, `eth-flag`, `steam-vent`). The
    sewer's `zoo-breaker` brings the power back for the tower's `power-gate`s.
    The shield is gear bit 14 of the file's part mask (`GEAR_SHIELD`, beside the jetpack's).
  - Satoshi Canyon is six rooms, one 360x120-tile map: `btc-canyon`, `btc-town` and
    `btc-gorge` (tileset `satoshi-day`, under the day sky and mesas), `satoshi-mine`,
    `satoshi-deep` and `inscriber-vault` (`satoshi-deep`, over the cavern backdrop). They
    were laid out by `tools/satoshi-canyon/build-rooms.py` (tile-level plans autotiled
    with the tilegen block layout, decor stamped from
    `project/generated/tilesets/satoshi-day-manifest.json`; `--preview DIR` draws them
    without the studio); running it again replaces those rooms, so edit them in the
    studio now. A level holds at most 240 actors (this one uses 237), so adding pickups or
    enemies means taking some out. Entity types: `brick-block`, `ore-block` and
    `plasma-crate` (map `1`, `2`, `0`), `stalactite` (`3`), `btc-puppet` (`5`, a hostage:
    lines in its `talk` property; freed once the Bad Cops that start near it are beaten,
    it opens the `h` gates), `inscriber` (`B`), `cl207` (`I`) and the talking
    `sheriff-`, `barkeep-`, `prospector-` and `cowgirl-wassie` (`c`). The machinery
    (`logic/src/rig.rs`): `lever` (`!`, `channel` 1-15), `wagon` (`_`, `channel`, `dx` and
    `dy` to its other stop in tiles, `look` cart, lift or bucket; channel 0 shuttles),
    `signer` (`?`), `vault-door` (`]`) and `iron-gate` (`[`, `channel`; unused so far).
    Decor only the ROM draws: `vulture`, `tumbleweed`, `roadrunner`, `lizard`,
    `prairie-dog`, `chicken`, `horse`, `cowfolk`, `windmill`, `campfire`, `butterfly`,
    `balloon`, `glowfly`, `mole`, `btc-flag`, `miner-worker`, `drip`, `steam-vent`, `bat`
    and `rat`. The route bot's way through, with its lever shots and wagon rides, is in
    `logic/src/levels/satoshi_canyon.rs`, and `logic/tests/satoshi.rs` checks the design
    with a reachability explorer (`logic/tests/support/reach.rs`) that plays the real
    physics: everything can be reached, and the keys need their puzzles.
  - The `studio` feature marks the build as the studio ROM: only it can play studio-made
    levels. Without it (the code-drawn ROM), Sol City, Ethereum City and Satoshi Canyon
    show on the map as coming soon.
- `project/`: the same game with its art and music moved into GBA-Studio. Sprites, fonts,
  palettes and music are files in `project/assets/` registered in `project/studio/`,
  edited in the studio (see `project/AGENTS.md`); `project/src/` is `game/src/` with its
  sprite and glyph painting replaced by loading those sheets (`src/art/studio.rs`, generated).
  It plays all five levels with the menus, map and saves of the code-drawn ROM: Sol City,
  Ethereum City and Satoshi Canyon are drawn from their studio rooms
  (`src/sol_city/draw.rs`), the first two levels by the code-drawn renderer. Sol City also builds as a ROM of its own
  (`--features sol-city --bin sol-city`).
  - GBA-Studio's runtime (`pecten_studio_rt`, compiled into the ROM) and build helper
    (`pecten_studio_build`, run by `build.rs`) are git dependencies on
    [smolgroot/gba-studio](https://github.com/smolgroot/gba-studio), pinned to a commit in
    `project/Cargo.toml`; no local checkout of the studio is needed to build. The studio's
    MCP server only edits `studio/`. To take a newer studio, bump `rev` there; to build
    against a local checkout, add a `[patch."https://github.com/smolgroot/gba-studio"]`
    section to `project/.cargo/config.toml` (the comment in `Cargo.toml` shows it).
- `game/`: the code-drawn agb ROM. It reads buttons, steps `logic`, draws, and saves to SRAM.
  - All art is drawn in code, in `game/src/art/` (`casino.rs` and `trenches.rs` for the
    Trenches, after `.claude/skills/diamond-hands-gba/sprite-sheet-SBF.png` and
    `level2-casino-mockup.png`), except the splash, the wassie's portrait, SAM, the Sentry bot and the Guard. The splash
    is `cover.png` cropped and fitted to 16 palettes by `scripts/make-splash.py` (needs
    Pillow), which writes the tiles, palettes and a preview to `game/gfx/`. SAM's poses and
    portrait are cut from the SBF sprite sheet at gameplay size by `scripts/make-sam.py`
    (review them in `game/gfx/sam.png`); only his current pose sits in sprite VRAM. The Sentry
    bot's and the Guard's (the casino's ninja bot) poses are cut from
    `lvl1-bot-sprite-sheet.png` and `lvl2-bot-ninja-sprite-sheet.png` by
    `scripts/make-bots.py` (review in `game/gfx/sentry.png` and `ninja.png`); a pose is
    loaded only while something on screen shows it. Rerun a
    script when its source changes; the ROM includes those files as they are.
  - Music is tracker modules in `game/music/*.xm`, played by agb-tracker on the mixer
    (`game/src/music.rs` picks the cue from the scene); the blaster effects stay on the DMG
    channels (`game/src/sound.rs`). The songs are written in code by
    `game/music/src/soundtrack.py` with synthesized instruments: run
    `python3 game/music/src/soundtrack.py` after changing it. Cues: title, Badlands, boss,
    level clear, knocked out. The Trenches still play the Badlands' theme.
  - It builds with its own nightly toolchain and target (`game/rust-toolchain.toml`,
    `game/.cargo/config.toml`), so it is excluded from the workspace.
- `harness/`: headless ROM tests on the [gba-wasm](https://github.com/smolgroot/gba-wasm) core,
  which must be checked out next to this repo.

## Build and run

Install agb-gbafix once:

```sh
cargo install agb-gbafix
```

Then:

```sh
./scripts/build-rom.sh            # → dist/diamond-hands.gba
./scripts/build-rom.sh --dev      # → dist/diamond-hands-dev.gba: every level open on the map
(cd game && cargo run --release)  # play in mgba-qt
```

The studio ROM (the same game, art and Sol City from GBA-Studio) builds from `project/`.
It is the one releases ship:

```sh
./scripts/build-rom.sh --studio   # → dist/diamond-hands-studio.gba (or Build in GBA-Studio)
(cd project && cargo build --release --features sol-city --bin sol-city)       # Sol City alone
(cd project && cargo build --features demo --bin sol-city)                     # ... the route bot plays it in god mode
```

### Moving art out of code

The first ROM drew its art in code at boot. `tools/` brings it into files, repeatably:

```sh
cargo run -p export-art -- <dir>               # runs game/src/art on the host (against agb-shim) and writes PNGs
python3 tools/import-art.py <dir>              # copies them to project/assets, registers them as studio sprites
python3 tools/gen-art-bindings.py <dir>        # writes project/src/art/studio.rs, the code that loads them
python3 tools/compare-shots.py <old> <new>     # pixel diff of harness screenshots (DIAMOND_HANDS_SHOTS)
```

The studio ROM is checked against the original: the harness's 368 scenes, saved from each ROM,
are compared pixel for pixel (`compare-shots.py`). Sprites that moved to files draw
identically; what still differs is listed under known limitations.

The dev ROM (`DEV` in the title screen's corner) opens every level on the world map from
a new file, so the Trenches can be played without beating the Badlands. It changes only
what the map lets you start: nothing extra is saved, and a level beaten there counts as a
first clear.

### CI and releases

Every push builds both ROMs and runs the logic tests with and without `--features studio`,
then the harness on the code-drawn ROM. Both ROMs are uploaded as workflow artifacts
(`diamond-hands-studio.gba`, `diamond-hands-classic.gba`). Pushing a `v*` tag publishes a
GitHub release with the studio ROM as `diamond-hands-<tag>.gba` and the code-drawn ROM
beside it as `diamond-hands-classic-<tag>.gba`. The harness doesn't boot the studio ROM yet.

To play in gba-wasm, load `dist/diamond-hands.gba` in its browser UI (`pnpm dev` in `../gba-wasm`).

## Test

```sh
cargo test -p diamond_hands_logic    # rules, boss phases, map checks, route-bot clears
cargo test -p diamond_hands_logic --features studio   # the same, as the studio ROM plays
cargo test -p diamond_hands_harness  # boots the ROM on gba-wasm (needs dist/diamond-hands.gba)
```

The logic tests also check every map for authoring mistakes: unreachable steps, spawns inside
rock, the arena size, and diamonds on floating rock that the jetpack can't reach. They also
check that the dialogue fits the box and the font. A route bot then plays each level in god
mode and must beat the boss. Satoshi Canyon's design has checks of its own; the slowest,
that every beacon has a way back to town, runs only on request:
`cargo test --release -p diamond_hands_logic --features studio --test satoshi -- --include-ignored`.

Each frame, the ROM mirrors a `Probe` struct into EWRAM. The harness finds it by its `DHPR` magic, then checks:
- scene flow
- running, jumping, firing
- pausing
- SRAM persistence
- hovering, and diagonal and downward aim
- the world map: locked and coming-soon places, and unlocking the Trenches by clearing the
  Badlands, which survives a power cycle
- the pause menu's tabs, items and inspect card, and that closing it neither fires nor
  moves the level on
- that the ROM matches the host-side model frame by frame while the route bot clears the
  Badlands, including the boss dialogue

Set `DIAMOND_HANDS_SHOTS=<dir>` to have the harness save screenshots (PPM) of the title, map,
hovering, aiming, each line of dialogue, the level-clear sequence, each pause-menu page and
every area of the Trenches, SAM's attacks and the exchange (`t2-*`).

## Known limitations

- Both ROMs play the first two levels. Sol City plays in the studio ROM only (`project/`;
  the code-drawn ROM shows it as coming soon). The studio's dev build (its `dev` build
  command, `--features dev`) opens it on the map without beating the first two bosses;
  it is also in a ROM of its own (`--features sol-city --bin sol-city`). Its pause menu
  and the map come from the code-drawn renderer; switching to or from them shows one
  blank frame. Its dialogue box is made of sprites (the room's four layers leave no
  background for it), and the scene behind it isn't dimmed as in the other levels.
  Ethereum City and Satoshi Canyon are the same: studio ROM only. The Trenches, Ethereum City and Satoshi Canyon borrow the Badlands' music.
- Sol City plays its own song, an untitled reggae by the gnome
  (`project/src/sol_city/music.rs`). The `.mod` currently renders silent in agb-tracker
  because every sample has a repeat length of 1 word; the author needs to set each
  sample's repeat-length word to 0. A fixed copy is at
  `/tmp/claude-1000/-home-user-repos-diamond-hands/5dd62e7a-a1ca-4619-9a71-c01c106c8ed8/scratchpad/modchk/reggae-fixed.mod`
  (a scratch path that may not outlast the session).
- The studio ROM's dev build also carries GBA-Studio's debug map (`dev` turns on the
  runtime's `debug-map` feature, which the dev profile's missing debug assertions would
  otherwise leave out). In the studio's Play panel the overlays then draw the wassie's
  hitbox, the collision cells, the room borders and the camera over Sol City. The levels
  drawn in code have no studio map, so they show nothing. Sol City's enemies come from
  the game's own logic, not from studio entities, so the entity list and their hitboxes
  stay empty.
- The studio's entity types carry behaviours from the runtime's library: `hazard` on the
  bots that hurt on touch (sentry, crawler, drone, mine, dealer, guard, dino, blockade and
  crab bots), `collectible` on the diamond, coin, heal and plasma cell, `ability-pickup` on
  the jetpack (ability 0) and `checkpoint` on the beacon. They say what each type does; the
  bots' own moves stay in `logic` (a crawler's tell and lunge, a guard's burst, a sentry
  that walks to the ledge don't fit the library's patrol or shooter). The game reads one
  thing from them: a diamond, a coin or a heal is worth the `value` of its type's
  `collectible` behaviour, or of the placed entity's own `value`. `logic/build.rs` writes it
  into the level (`Level::worth`), so the worth is tuned in the studio, not in code. A level
  drawn in code pays one each, and a heal of `HEAL_AMOUNT`.
- Still drawn in code in the studio ROM: terrain tiles and the day-to-night lighting, the
  sky and city backdrops, the dialogue box, the pause menu's icons and the
  splash (made from `cover.png` by `scripts/make-splash.py`). `export-art` already writes
  the skies, cities and dialogue box as PNGs; moving them needs the renderer rebuilt on
  the studio's room view.
- The art in `project/assets/` came from running the code-drawn art (and, for Sol City, a
  script), so it is as it was, not redrawn by hand. Open and edit any PNG in the studio.
- The world map is a first pass too, drawn by `tools/world-map/draw-map.py` after the
  mockup `.claude/mockup/map-world-mockup.png` into
  `project/generated/backgrounds/world-map.png` (240x160, one palette of 15 colours), which
  both ROMs include. A redraw at that size drops straight in; the places and the wassie's
  road between them are `MAP` and `ROADS` in `logic/src/levels.rs`. The older picture in
  `project/assets/backgrounds/world-map.png` is no longer used.
- Sol City's redesign art is a first pass, scripted into `project/generated/` by
  `tools/sol-city/draw-{tiles,sprites,backgrounds}.py` and `build-rooms.py` until it is
  redrawn by hand. The weakest are the sand crab, the sunbather and the pterodactyl.
  Tilesets `sol-day`, `sol-jungle` and `sol-interior` (plus `zoo-jungle` and
  `zoo-service-tunnels`), backgrounds `sol-sky`, `sol-skyline`, `sol-deco`, `sol-aqua`,
  `zoo-sky` and `zoo-jungle-far`, and `sol-*` sprites: the door, gear and gear HUD, bass ring,
  park and zoo gates, lever, lift, shock, speaker stack, neon sign, tiki torch, brazier,
  tour jeep, convertible, boat, jetski, blimp, ice cart, flag, folk, NPCs and portraits, and
  the ambient life (seagull, flamingo, beach ball, sand crab, fish, dolphin, pelican,
  parrot, compy, bronto, pterodactyl, sunbather, volleyball, dancer, disco ball, coconut,
  water glint). A sheet redrawn at the same size and frame layout drops straight in.
- Sol City's gear is level-scoped: it is wiped when the level is cleared and re-earned on a
  replay, and never carries into other levels. The Bag icons for the Cannonball and the
  Bass Cannon are simple. The zoo has no block puzzle yet. The old `harbor` room was
  merged into `ocean-drive` and removed; it is recoverable from git.
- Ethereum City's art is a first pass, drawn or cut by script into `project/generated/`
  until it is redrawn by hand:
  - `sprites/bad-cop.png` (32x32: idle 0-3, walk 4-9, attack 10-15, hit 16-19, defeat
    20-24) and `sprites/bad-cop-shot.png` (16x16, 5 frames) are cut from the mockup
    `.claude/mockup/bad-cop-bot-mockup.png` by `tools/eth-city/bad-cop-sheet.py`.
  - Drawn by `tools/eth-city/draw-art.py`, to redraw: `sprites/ape-boss.png` (64x64,
    20 frames: idle 0-1, walk 2-5, chest pound 6-7, crouch 8, airborne 9, slam 10, throw
    11-12, charge 13-14, stunned 15, hit 16, death 17-19), `sprites/ape-boss-portrait.png`
    (32x32), `sprites/ape-rubble.png` (16x16, 2), `sprites/plasma-shield.png` (64x64:
    hum 0-3, hit 4-5) and `backgrounds/eth-city-sky.png` and `eth-city-skyline.png`
    (256x160). A sheet redrawn at the same size and frame layout drops straight in.
    (Its `sprites/emerald.png` and `sprites/shield-hud.png` are no longer used.)
  - The daytime redesign's art, to redraw: the tilesets
    `tilesets/eth-office-day.png`, `eth-brownstone-day.png`, `eth-skyscraper-day.png` and
    `eth-underground.png` (tiles 0-159 keep the tilegen layout, decor stamps after them,
    listed in `tilesets/eth-day-manifest.json`; the sewer rows are the Trenches' own
    tiles) and `backgrounds/eth-day-sky.png` and `eth-day-skyline.png` (256x160), drawn by
    `tools/eth-city-day/draw-tiles.py`; and the sprites drawn by
    `tools/eth-city-day/draw-sprites.py`: `sprites/laser-grid.png` (16x16 pieces),
    `gas-pump.png` (16x32: idle, fill), `gpu-rig.png` and `plasma-crate.png` (16x16;
    `tools/block-sheen.py` derives `gpu-rig-sheen.png` and `plasma-crate-sheen.png`),
    `eth-citizens.png` (32x32: the Hot Dog Wassie, Doorman, Degen Wassie and Old Miner,
    idle and talking, and passers-by walking) with `eth-citizens-portrait.png` (32x32) on
    `palettes/eth-citizens.png`, `pigeon.png`, `rat.png`, `bat.png`, `steam-puff.png`
    (16x16), `eth-flag.png` (16x32) and `taxi.png` (64x32).
- Drawn by `tools/emerald-shield-fence.py`, to redraw: `sprites/emerald-gem.png` (the
  diamond pickup recoloured in the shield's greens, 16x16: still 0, glint 1),
  `sprites/shield-icons.png` (the HUD's shield, 8x8: whole 0, half 1, spent 2) and
  `sprites/zoo-fence.png` (a zoo fence post, 8x32 with the post in the bottom 24 rows:
  dead 0, live 1; the author's `fence-8x8` lightning crackles around it while live).
- Satoshi Canyon's daytime art is a first pass, drawn into `project/generated/` by
  `tools/satoshi-canyon/draw-day-{tiles,backgrounds,sprites}.py` (they skip files that
  exist unless given `--force`), to redraw: `tilesets/satoshi-day.png` and
  `satoshi-deep.png` (tiles 0-159 keep the tilegen layout, decor stamps after them,
  listed in `tilesets/satoshi-day-manifest.json`); `backgrounds/satoshi-day-sky.png`,
  `satoshi-day-mesas.png` and `satoshi-deep-back.png` (256x160); and, all on
  `palettes/canyon-life.png` (15 colours), the sprites `canyon-lever` (16x16: off, on,
  mid), `canyon-signer` (16x32: dark, lit x2), `canyon-wagon` and `canyon-lift` (32x16:
  parked, rolling x2; the deck's surface at row 8), `canyon-bucket` (32x32, deck at row
  24), `canyon-vault` (32x64: 0-3 lamps lit 0-3, half open, open), `canyon-gate` (16x32),
  `canyon-keys` (8x8: empty, signed), `vulture` (32x16), `tumbleweed`, `roadrunner`,
  `prairie-dog`, `chicken`, `campfire`, `mole` (16x16), `lizard` (16x8), `butterfly`,
  `glowfly`, `drip` (8x8), `horse`, `windmill`, `balloon`, `miner-worker`,
  `western-folk` and `western-portraits` (32x32: sheriff, barkeep, prospector, cowgirl),
  `cowfolk` (32x32, three walkers), `btc-flag` (16x32), and the redrawn
  `brick-block-day`, `ore-block-day` (block + 8 sheen frames), `stalactite-day` and
  `mine-cart-day`. Frame orders are in each sprite's document in `studio/sprites/`.
- The rest of Satoshi Canyon's art is from the first version, drawn by
  `tools/satoshi-canyon/draw-art.py`, to redraw:
  `sprites/inscriber.png` (64x64, after the author's Bitcoin Cyborg mockup in
  `.claude/mockup/bitcoin-cyborg.gif`, 21 frames: idle 0-1, walk 2-5, gaze 6-7, laser 8-9,
  inscribe 10-11, pickaxe raised 12, slam 13, stuck 14, Halving 15-16, hit 17, death
  18-20), `sprites/inscriber-portrait.png` (32x32), `sprites/inscriber-laser.png` (32x8,
  2), `sprites/sat-glyph.png` (16x16, 4), `sprites/btc-puppet.png` (32x32: idle 0-1,
  cheer 2-3; after the author's Bitcoin Puppet reference) and
  `sprites/btc-puppet-portrait.png` (32x32). Its old tilesets, backgrounds and
  `stalactite`, `mine-cart`, `brick-block` and `ore-block` pictures are no longer shown.
- GBA-Studio sprites can name a shared palette file (`palette` in the sprite document, added
  for this); an already-open studio from before that change drops the field. Restart it.
- Sprite VRAM is full. Each level's own sprites load while it is on screen (`LevelArt` in
  `game/src/render.rs`): BERA 3000 and the arrival ship in the Badlands, the casino's in the
  Trenches. Even alone the casino's don't fit, so they come in two halves swapped as the
  camera goes: the floors' (bots, elevator, terminal) and the arena's (SAM, the penguin).
- The world map is loaded each time it opens and dropped when it closes: its tiles don't
  fit in background VRAM beside a level's. Moving between the
  Badlands and the Trenches repaints the backdrop over three frames for the same reason.
- `World` keeps its actor table on the heap, and `Game` its `World`: built on the IWRAM
  stack they overflowed it at boot.
- Saves from before the casino (version 5) are moved over with an empty wallet: version 5
  kept no diamond balance. A run saved part-way through the old Trenches starts the
  rebuilt level from the top.
- Background VRAM is nearly full too. All eight screenblocks are taken, so the pause menu
  borrows the dialogue box's unused rows, and while it is open the dialogue text lends it
  its tiles. The menu is drawn on an 8x8 grid so each glyph is one shared tile, and a page
  needs about 170-230 tiles. Switching tabs takes about a tenth of a second, and the new
  page wipes in over a few frames.

If a harness test fails, try the ROM in mGBA. If it behaves correctly there, the bug is in gba-wasm:
1. Record it in gba-wasm as a failing test or a `TASKS.md` entry.
2. Mark the harness test `#[ignore = "gba-wasm: …"]`.

## Website

The showcase site is a [VitePress](https://vitepress.dev) project in `site/` (custom theme matching wassie.wtf:
its MUI palette and Londrina Solid). `cd site && npm ci && npm run dev` to preview it; pushes to `master`
deploy it to GitHub Pages. Set `SITE_BASE=/` to build for a root domain.
