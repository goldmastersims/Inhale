//! (inhale) This fork's game in the read stage. Its files are data titles of their own ([`game_files::kirby`]), which
//! the game mounts as add-on content: the game folder holds each as `aoc/<title id>/romfs` (host/hos_main.c finds the
//! folder beside the image, host/nn_aoc.c reads it), and the code title's romfs is empty. From a dump the `aoc/` folder
//! is linked into the game folder, as upstream links a dump's `romfs/`; from a .nup each data title is unpacked there
//! (the game reads add-on content from a folder, not through the .nup's index). Like a dump's `romfs/`, they reach the
//! game folder in the read stage, not at the finish's swap: their gigabytes are not staged.

use crate::stages::RomfsPlaced;
use build_core::report::Reporter;
use build_core::{Error, IoContext, Result, fsx};
use game_files::checks;
use game_files::kirby::{self, AOC};
use game_files::nup::{self, Nup, Part};
use std::path::{Path, PathBuf};

/// Free functions of an OS-facing namespace ([`crate::hle::os_facing`]) that reach no system service: they only read
/// the bytes they are given, or keep the library's own count, so they stay lifted rather than stubbed. As stubs, the
/// two that read a vibration file (.bnvib) left its info zeroed and wrote no value, and this game played none of its
/// rumble files (issue #2; tests/test_lifted_vibration_file.py). nn::movie's Initialize, IsInitialized and Finalize
/// count the library's users and allocate its TLS slot: as stubs the slot stayed 0, the game's allocator-context
/// slot, and the movie threads' data went into the game's pool (issue #43; tests/test_tls_slot_reuse.py).
pub const LIFTED: [&str; 5] = [
    "_ZN2nn3hid18ParseVibrationFileEPNS0_17VibrationFileInfoEPNS0_26VibrationFileParserContextEPKvm",
    "_ZN2nn3hid22RetrieveVibrationValueEPNS0_14VibrationValueEiPNS0_26VibrationFileParserContextE",
    "_ZN2nn5movie10InitializeEv",
    "_ZN2nn5movie13IsInitializedEv",
    "_ZN2nn5movie8FinalizeEv",
];

/// The game's data under a game folder's `aoc/`, or `None` (the game's files are in its `romfs/`, upstream's way).
#[must_use]
pub fn aoc_romfs(game: &Path) -> Option<PathBuf> {
    kirby::data_romfs(game).filter(|d| d.starts_with(game.join(AOC)))
}

/// What a data romfs lacks, said as a player can act on.
fn check(data: &Path, source: &str) -> Result<()> {
    match kirby::missing(data) {
        None => Ok(()),
        Some(m) => Err(Error::player(
            "romfs_incomplete",
            format!(
                "{source} does not hold all of the game's files (no {m} in {}): a game built from it could not start. \
                 Dump the game again and choose the complete dump.",
                data.display()
            ),
        )),
    }
}

/// A dump whose files are a data title's: its `aoc/` linked into the game folder, an empty `romfs/` beside it, and
/// `own` (the builder's files of a .nup's build: its index, its notes) removed from `staging`. `None`: the dump's own
/// romfs holds the files.
pub fn place_dump(dump: &Path, out: &Path, staging: &Path, own: &[&str], r: &Reporter) -> Result<Option<RomfsPlaced>> {
    let Some(data) = kirby::data_romfs(dump).filter(|d| d.starts_with(dump.join(AOC))) else { return Ok(None) };
    check(&data, &format!("The dump {}", dump.display()))?;
    let from = dump.join(AOC);
    checks::refuse_dump_links(&from)?;
    for f in own {
        fsx::remove_file(&staging.join(f))?;
    }
    let romfs = out.join("romfs");
    std::fs::create_dir_all(&romfs).at(&romfs)?;
    if fsx::link_tree(&from, &out.join(AOC))? == fsx::Placed::Copied {
        r.warn("romfs_copied", "The game's files were copied into the game folder (they are on another drive): 11 GB.");
    }
    let files = fsx::files_under(&from)?.len();
    r.log(format!("the game's files: {files} files of the dump's {AOC}/ linked into the game folder"));
    Ok(Some(RomfsPlaced { files, remove: own.iter().map(|f| f.to_string()).collect(), ..RomfsPlaced::default() }))
}

/// A .nup with data titles: each unpacked into the game folder's `aoc/<title id>/romfs` (a file already whole there
/// is kept), then the data checked. `false`: the package has none.
pub fn place_nup(n: &Nup, out: &Path, r: &Reporter) -> Result<bool> {
    let titles = kirby::data_titles(n);
    if titles.is_empty() {
        return Ok(false);
    }
    let source = format!("Your .nup file {}", n.path().display());
    for t in titles {
        let at = out.join(AOC).join(kirby::title_folder(t));
        let done = nup::extract(n, t, &at, Some(Part::Romfs), &mut |_| {})?;
        if let Some(first) = done.damaged.first() {
            return Err(Error::player(
                "nup_damaged",
                format!(
                    "{source} has {} damaged files in its data title {} (the first: {first}): dump the game again.",
                    done.damaged.len(),
                    kirby::title_folder(t)
                ),
            ));
        }
        r.log(format!(
            "data title {}: {} files unpacked into the game folder ({} MB), the rest kept",
            kirby::title_folder(t),
            done.files,
            done.bytes >> 20
        ));
    }
    match aoc_romfs(out) {
        Some(data) => check(&data, &source)?,
        None => {
            return Err(Error::player(
                "romfs_incomplete",
                format!("{source} has no game files in its data titles: dump the game again."),
            ));
        }
    }
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_lifted_ones_are_os_facing_and_would_be_stubbed() {
        for name in LIFTED {
            assert!(crate::hle::os_facing(name), "{name}");
        }
    }

    /// A module importing `imports` (functions), the way the image's discovery reads one.
    fn module(name: &str, symbols: Vec<game_files::nso::Symbol>) -> game_files::nso::Nso {
        let seg = |name| game_files::nso::Segment { name, offset: 0, size: 0 };
        game_files::nso::Nso {
            name: name.into(),
            build_id: String::new(),
            bss_size: 0,
            segments: [seg(".text"), seg(".rodata"), seg(".data")],
            image: Vec::new(),
            mod0: 0,
            bss: (0, 0),
            dynamic: Default::default(),
            symbols,
            relocs: Vec::new(),
            eh_funcs: Vec::new(),
        }
    }

    fn symbol(name: &str, defined: bool) -> game_files::nso::Symbol {
        game_files::nso::Symbol { name: name.into(), kind: 2, bind: 1, defined, value: 0, size: 0 }
    }

    #[test]
    fn the_lift_leaves_them_lifted_and_stubs_the_rest() {
        // (main imports the five and another OS-facing function; the sdk defines them all; the host has none)
        let other = "_ZN2nn3hid10InitializeEv";
        let main = module("main", LIFTED.iter().chain([&other]).map(|n| symbol(n, false)).collect());
        let sdk = module("sdk", LIFTED.iter().chain([&other]).map(|n| symbol(n, true)).collect());
        let host = lift::whole::host::Host::default();
        let set = crate::hle::hle_set(&[main, sdk], &host);
        assert!(set.symbols.contains(other), "an OS-facing import is stubbed");
        for name in LIFTED {
            assert!(!set.symbols.contains(name), "{name} stubbed: the game needs the SDK's own");
        }
    }
}
