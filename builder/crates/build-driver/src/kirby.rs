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

/// A dump's name, which an unpacked dump does not carry: this game's by the program id of the exefs's `main.npdm`
/// (its ACI0), kept in `staging` as a .nup's name is, unless a name is kept there already.
pub fn keep_dump_title(exefs: &Path, staging: &Path) -> Result<()> {
    if game_files::title::kept(staging).0.is_some() {
        return Ok(());
    }
    let Ok(npdm) = std::fs::read(exefs.join("main.npdm")) else { return Ok(()) };
    match lift::whole::files::Npdm::parse(&npdm).ok().and_then(|n| kirby::known_name(n.program_id)) {
        Some(name) => game_files::title::keep(staging, name, None),
        None => Ok(()),
    }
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

/// Whether the game folder `game` plays without the player's copy: its data under `aoc/`, and no index of a .nup in
/// its `data/` for the host to open (host/hos_main.c reads the `romfs/` folder beside the game when there is no index,
/// and checks the .nup when there is one). A .nup's build up to v0.9.1 left that index (issue #70).
#[must_use]
pub fn plays_without_copy(game: &Path) -> bool {
    aoc_romfs(game).is_some() && !build_core::game_layout::data(game).join(game_files::romfs::INDEX_FILE).exists()
}

/// A .nup with data titles: each unpacked into the game folder's `aoc/<title id>/romfs` (a file already whole there
/// is kept), then the data checked, and an empty `romfs/` made beside them, as a dump's build makes, so that the game
/// reads that folder and never the .nup (issue #70). `false`: the package has none.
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
    let romfs = out.join("romfs");
    std::fs::create_dir_all(&romfs).at(&romfs)?;
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("kirby-place-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    /// A dump of this game: exefs, and its files in a data title's `aoc/<title id>/romfs` (`complete`: with all of
    /// [`kirby::NEEDED`]).
    fn dump(d: &Path, complete: bool) -> PathBuf {
        let data = d.join("dump").join(AOC).join("01004d300c5af001").join("romfs");
        std::fs::create_dir_all(d.join("dump").join("exefs")).unwrap();
        for (name, dir) in &kirby::NEEDED[..if complete { 3 } else { 2 }] {
            let p = data.join(name);
            if *dir {
                std::fs::create_dir_all(&p).unwrap();
                std::fs::write(p.join("x.bin"), b"x").unwrap();
            } else {
                std::fs::create_dir_all(p.parent().unwrap()).unwrap();
                std::fs::write(p, b"x").unwrap();
            }
        }
        d.join("dump")
    }

    fn reporter() -> Reporter {
        Reporter::to(build_core::report::Format::Text, Box::new(std::io::sink()))
    }

    #[test]
    fn a_dump_is_named_by_its_program_id() {
        let d = scratch("title");
        let (exefs, staging) = (d.join("exefs"), d.join("staging"));
        std::fs::create_dir_all(&exefs).unwrap();
        std::fs::create_dir_all(&staging).unwrap();
        let npdm = |id: u64| {
            let mut b = vec![0u8; 0x100];
            b[..4].copy_from_slice(b"META");
            b[0x70..0x74].copy_from_slice(&0x80u32.to_le_bytes());
            b[0x74..0x78].copy_from_slice(&0x40u32.to_le_bytes());
            b[0x80..0x84].copy_from_slice(b"ACI0");
            b[0x90..0x98].copy_from_slice(&id.to_le_bytes());
            b
        };
        std::fs::write(exefs.join("main.npdm"), npdm(0x0100_0000_0000_1000)).unwrap(); // (another game's)
        keep_dump_title(&exefs, &staging).unwrap();
        assert_eq!(game_files::title::kept(&staging).0, None);
        std::fs::write(exefs.join("main.npdm"), npdm(kirby::TITLE_ID)).unwrap();
        keep_dump_title(&exefs, &staging).unwrap();
        let named = format!("{}{}", kirby::NAME, game_files::title::SUFFIX);
        assert_eq!(game_files::title::kept(&staging).0, Some(named));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_dumps_data_title_is_linked_into_the_game_folder() {
        let d = scratch("dump");
        let (dump, out, staging) = (dump(&d, true), d.join("game"), d.join("staging"));
        std::fs::create_dir_all(&staging).unwrap();
        std::fs::write(staging.join("romfs.idx"), b"an earlier .nup's").unwrap();
        let placed = place_dump(&dump, &out, &staging, &["romfs.idx"], &reporter()).unwrap().unwrap();
        assert_eq!(placed.files, 3);
        assert!(!staging.join("romfs.idx").exists()); // (the builder's file of a .nup's build: gone)
        assert!(out.join("romfs").is_dir() && std::fs::read_dir(out.join("romfs")).unwrap().next().is_none());
        // (the game folder's data is the dump's: host/hos_main.c finds it beside the image)
        let data = aoc_romfs(&out).unwrap();
        assert!(data.ends_with("aoc/01004d300c5af001/romfs") && data.join("fdg/Archive.dat").is_file());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_dump_short_of_the_games_files_is_refused_and_one_with_its_own_romfs_is_upstreams() {
        let d = scratch("short");
        let (dump, out) = (dump(&d, false), d.join("game"));
        let e = place_dump(&dump, &out, &d, &[], &reporter()).unwrap_err();
        assert_eq!(e.code(), "romfs_incomplete");
        assert!(e.to_string().contains("fdg/Archive.dat"), "{e}");
        assert!(!out.join(AOC).exists());
        // (a dump whose own romfs holds files: upstream's way, nothing placed here)
        std::fs::create_dir_all(dump.join("romfs")).unwrap();
        std::fs::write(dump.join("romfs").join("a.bin"), b"a").unwrap();
        assert!(place_dump(&dump, &out, &d, &[], &reporter()).unwrap().is_none());
        assert!(aoc_romfs(&out).is_none());
        std::fs::remove_dir_all(d).unwrap();
    }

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
