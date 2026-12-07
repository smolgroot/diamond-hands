//! Conversations: a few lines between the wassie and a boss before the fight, or a
//! guide on arrival. The text is typed out a character per frame; A finishes the line,
//! then moves to the next.

/// Characters a dialogue row may hold, so it fits beside the portrait in the ROM's big
/// font (8 pixels a character).
pub const ROW_CHARS: usize = 22;
/// Rows per line of dialogue.
pub const MAX_ROWS: usize = 3;
/// Characters (spaces excluded) a line may show at once. The ROM draws one object per
/// character and the GBA has 128, shared with the scene behind the dialogue box.
pub const MAX_GLYPHS: usize = 72;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Speaker {
    Wassie,
    Bera,
    /// The grey cat in the yellow hazmat suit who meets the wassie on CryptoTerra.
    Cl207,
    /// The Trenches boss.
    Sam,
    /// The casino's penguin cashier.
    Penguin,
    /// MagicEden's zookeeper, in Sol City.
    Keeper,
    /// The wassie in a cosmonaut suit who minds the Wormhole portal.
    Cosmo,
    /// The Big Crab Bot, the boss of the lair under Sol City's beach.
    CrabBot,
    /// Smolsnip, half crab and half wassie, the Big Crab Bot's prisoner.
    Smolsnip,
    /// BORED KONG, the giant ape on the roof of Ethereum City's tallest tower.
    Ape,
    /// The Bitcoin Puppet, held by Bad Cop bots in Satoshi Canyon's jail.
    Puppet,
    /// THE INSCRIBER, the boss of the Satoshi mines.
    Inscriber,
    /// The hot dog wassie with the cart on Ethereum City's Mainnet Avenue.
    Vendor,
    /// The doorman outside Kong Tower's sealed front door, on Merge Plaza.
    Doorman,
    /// The degen wassie on a bench in the Mainnet St subway station.
    Degen,
    /// The old miner down in the sewers under Ethereum City, who still remembers
    /// proof of work.
    Miner,
    /// The sheriff of Satoshi Canyon's town.
    Sheriff,
    /// The barkeep of its saloon.
    Barkeep,
    /// The old prospector, lantern in hand.
    Prospector,
    /// The cowgirl with the lasso.
    Cowgirl,
    /// The lifeguard wassie on Sol City's beach.
    Lifeguard,
    /// The DJ wassie at the pool party club.
    Dj,
    /// The surfer wassie down at the marina.
    Surfer,
}

impl Speaker {
    pub fn name(self) -> &'static str {
        match self {
            Speaker::Wassie => "WASSIE",
            Speaker::Bera => "BERA 3000",
            Speaker::Cl207 => "CL207",
            Speaker::Sam => "SAM",
            Speaker::Penguin => "WADDLES",
            Speaker::Keeper => "ZOOKEEPER",
            Speaker::Cosmo => "COSMO WASSIE",
            Speaker::CrabBot => "BIG CRAB BOT",
            Speaker::Smolsnip => "SMOLSNIP",
            Speaker::Ape => "BORED KONG",
            Speaker::Puppet => "BITCOIN PUPPET",
            Speaker::Inscriber => "THE INSCRIBER",
            Speaker::Vendor => "HOT DOG WASSIE",
            Speaker::Doorman => "DOORMAN",
            Speaker::Degen => "DEGEN WASSIE",
            Speaker::Miner => "OLD MINER",
            Speaker::Sheriff => "SHERIFF",
            Speaker::Barkeep => "BARKEEP",
            Speaker::Prospector => "PROSPECTOR",
            Speaker::Cowgirl => "COWGIRL",
            Speaker::Lifeguard => "LIFEGUARD",
            Speaker::Dj => "DJ WASSIE",
            Speaker::Surfer => "SURFER WASSIE",
        }
    }
}

#[derive(Debug)]
pub struct Line {
    pub speaker: Speaker,
    pub rows: &'static [&'static str],
}

impl Line {
    /// Characters across all rows, spaces included: the typing length.
    pub fn len(&self) -> usize {
        self.rows.iter().map(|r| r.len()).sum()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// The first `shown` characters, split back into rows.
    pub fn visible(&self, shown: usize) -> impl Iterator<Item = &'static str> + '_ {
        let mut left = shown;
        self.rows.iter().map(move |row| {
            let n = left.min(row.len());
            left -= n;
            &row[..n]
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::levels;

    #[test]
    fn visible_types_out_row_by_row() {
        let line = Line {
            speaker: Speaker::Wassie,
            rows: &["AB", "CDE"],
        };
        assert_eq!(line.len(), 5);
        assert!(line.visible(0).eq(["", ""]));
        assert!(line.visible(3).eq(["AB", "C"]));
        assert!(line.visible(9).eq(["AB", "CDE"]));
    }

    /// Every line fits the box and only uses characters the ROM's font has.
    #[test]
    fn every_line_fits_and_is_printable() {
        const FONT: &[u8] = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!:/-+.<>,'? ";
        let arrivals = (0..levels::ALL.len() as u8).filter_map(levels::arrival);
        let all = levels::ALL
            .iter()
            .flat_map(|l| [l.boss_talk, l.call].into_iter().chain(l.npcs.iter().copied()))
            .chain(arrivals.map(|a| a.lines))
            .chain(crate::game::MERCHANT_LINES);
        for lines in all {
            for line in lines {
                assert!(!line.is_empty() && line.rows.len() <= MAX_ROWS, "{line:?}");
                let glyphs = line.rows.iter().flat_map(|r| r.bytes()).filter(|&c| c != b' ').count();
                assert!(glyphs <= MAX_GLYPHS, "{glyphs} glyphs: {line:?}");
                for row in line.rows {
                    assert!(row.len() <= ROW_CHARS, "too wide: {row}");
                    assert!(row.bytes().all(|c| FONT.contains(&c)), "unprintable: {row}");
                }
            }
        }
    }
}
