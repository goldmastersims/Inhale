//! (inhale) This fork's game, as the read stage knows it: Kirby and the Forgotten Land - Nintendo Switch 2 Edition +
//! Star-Crossed World, build 395fc326. What it has that upstream's game does not:
//!
//! - its code title has no files: the game's files are a data title of their own (no exefs, a romfs), which the game
//!   mounts as add-on content (host/nn_aoc.c). The game folder holds each such title as `aoc/<title id>/romfs`,
//!   beside an empty `romfs/`;
//! - its .nup's metadata has no name record, so the name is known here by the title id, as upstream's is;
//! - what its data must hold for the game to start ([`NEEDED`]).
//!
//! Upstream's files call into this module at a few lines marked `(inhale)`; everything else of the game is here.

use crate::nup::{NONE, Nup, Title};
use std::path::{Path, PathBuf};

/// main's build id, its start: the version this port is made for.
pub const BUILD: &str = "395fc326";

/// The code title's id (main.npdm's program id).
pub const TITLE_ID: u64 = 0x0400_4D30_0C5A_E001;

/// The game's name as the game writes it (its .nup has no name record).
pub const NAME: &str = "Kirby and the Forgotten Land - Nintendo Switch 2 Edition + Star-Crossed World";

/// The game folder's folder of the data titles, each in `<title id>/romfs` (host/hos_main.c finds it beside the image).
pub const AOC: &str = "aoc";

/// What the data romfs must hold for the game's start, each as (its name, a folder?).
pub const NEEDED: [(&str, bool); 3] = [("ubin/Step/Map", true), ("gfx/Common", true), ("fdg/Archive.dat", false)];

/// The name of a title of this game, by its id.
#[must_use]
pub fn known_name(id: u64) -> Option<&'static str> {
    (id == TITLE_ID).then_some(NAME)
}

/// Whether a title is a data title: a romfs and no code.
#[must_use]
pub fn is_data_title(t: &Title) -> bool {
    t.exefs == NONE && t.romfs != NONE
}

/// The package's data titles, in its order.
#[must_use]
pub fn data_titles(nup: &Nup) -> Vec<&Title> {
    nup.titles.iter().filter(|t| is_data_title(t)).collect()
}

/// A data title's folder under the game folder's (or a dump's) `aoc/`: its id, 16 hex digits.
#[must_use]
pub fn title_folder(t: &Title) -> String {
    format!("{:016x}", t.id)
}

/// The romfs that holds the game's data in a dump folder: its own `romfs/` when that holds files, else the first data
/// title's under `aoc/` that does (`aoc/<title id>/romfs`, in the order of their names). `None`: neither.
#[must_use]
pub fn data_romfs(dump: &Path) -> Option<PathBuf> {
    let full = |p: &Path| std::fs::read_dir(p).is_ok_and(|mut e| e.next().is_some());
    let own = dump.join("romfs");
    if full(&own) {
        return Some(own);
    }
    let mut titles: Vec<PathBuf> =
        std::fs::read_dir(dump.join(AOC)).into_iter().flatten().flatten().map(|e| e.path().join("romfs")).collect();
    titles.sort();
    titles.into_iter().find(|p| full(p))
}

/// The first of [`NEEDED`] that a data romfs folder lacks, or `None`.
#[must_use]
pub fn missing(romfs: &Path) -> Option<&'static str> {
    NEEDED
        .iter()
        .find(|(name, dir)| {
            let p = romfs.join(name);
            !(if *dir { p.is_dir() } else { p.is_file() })
        })
        .map(|(name, _)| *name)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn title(exefs: u32, romfs: u32) -> Title {
        Title { index: 0, id: 0x0100_4d30_0c5a_f001, root: 0, exefs, romfs, version: 0, meta: (0, 0) }
    }

    #[test]
    fn a_data_title_has_a_romfs_and_no_code() {
        assert!(is_data_title(&title(NONE, 3)));
        assert!(!is_data_title(&title(2, 3)));
        assert!(!is_data_title(&title(NONE, NONE)));
        assert_eq!(title_folder(&title(NONE, 3)), "01004d300c5af001");
        assert_eq!(known_name(TITLE_ID), Some(NAME));
        assert_eq!(known_name(0x0400_4860_24DE_C000), None);
    }

    #[test]
    fn the_data_romfs_is_the_own_one_when_it_has_files_else_a_data_titles() {
        let d = crate::nup::tests::scratch("kirby-data-romfs");
        std::fs::create_dir_all(d.join("romfs")).unwrap();
        assert_eq!(data_romfs(&d), None);
        let data = d.join("aoc/01004d300c5af001/romfs");
        std::fs::create_dir_all(d.join("aoc/01004d300c5af000/romfs")).unwrap();
        std::fs::create_dir_all(data.join("gfx/Common")).unwrap();
        assert_eq!(data_romfs(&d), Some(data.clone()));
        assert_eq!(missing(&data), Some("ubin/Step/Map"));
        std::fs::create_dir_all(data.join("ubin/Step/Map")).unwrap();
        std::fs::create_dir_all(data.join("fdg")).unwrap();
        assert_eq!(missing(&data), Some("fdg/Archive.dat"));
        std::fs::write(data.join("fdg/Archive.dat"), b"x").unwrap();
        assert_eq!(missing(&data), None);
        std::fs::write(d.join("romfs/a"), b"x").unwrap();
        assert_eq!(data_romfs(&d), Some(d.join("romfs")));
        let _ = std::fs::remove_dir_all(&d);
    }
}
