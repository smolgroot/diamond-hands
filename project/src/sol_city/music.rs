//! The soundtrack: the studio's tracks, picked from the game's scene.

use agb::sound::mixer::Mixer;
use agb_tracker::Tracker;
use diamond_hands_logic::{Game, Scene};

use crate::audio::{TRACKS, track};

/// The track the game calls for now.
fn cue(game: &Game) -> usize {
    match game.scene {
        Scene::LevelClear | Scene::Map => track::CLEAR,
        _ if game.world.player.is_dead() && game.world.player.hp <= 0 => track::DOWN,
        // Sol City's own song: "untitled reggae" by the gnome.
        _ => track::THE_GNOME_UNTITLED_REGGAE,
    }
}

pub struct Music {
    tracker: Tracker,
    cue: usize,
}

impl Music {
    pub fn new() -> Self {
        Self { tracker: Tracker::new(&TRACKS[track::THE_GNOME_UNTITLED_REGGAE]), cue: track::THE_GNOME_UNTITLED_REGGAE }
    }

    /// Switches track if the game calls for another, then advances the song one frame.
    /// Call once per frame, before `mixer.frame()`.
    pub fn play(&mut self, game: &Game, mixer: &mut Mixer) {
        let cue = cue(game);
        if cue != self.cue {
            self.tracker.stop(mixer);
            self.tracker = Tracker::new(&TRACKS[cue]);
            self.cue = cue;
        }
        self.tracker.step(mixer);
    }
}
