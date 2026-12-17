//! (inhale) The sprint-walk mod on this fork's game (build 395fc326): its Walk is the host's keyboard's, which needs no
//! site, so the mod is not held back there for the Sprint's two sites the build has no place for (the Walk key walked
//! in this game before upstream moved it into the mod). Any other mod with a site the build does not place is.

use super::native_not_here;
use crate::mods::{Enabled, Manifest};
use std::borrow::Cow;

fn manifest(id: &'static str) -> Manifest {
    Manifest {
        id: Cow::Borrowed(id),
        name: Cow::Borrowed("A mod"),
        version: Cow::Borrowed("1.0.0"),
        permissions: Cow::Borrowed(&["hooks.unsafe"]),
        sites: Cow::Borrowed(&["sprint.link", "sprint.stance"]),
        settings: Cow::Borrowed(&[]),
        enabled: Enabled::Always,
        required: false,
    }
}

#[test]
fn sprint_walk_is_not_held_back_on_the_kirby_build_and_its_sites_still_hold_others() {
    host_sys::fake::set_build("1.0.0", &format!("{:0<40}", game_core::kirby::BUILD));
    let walk = native_not_here(&manifest("system/sprint-walk"));
    let other = native_not_here(&manifest("system/other"));
    host_sys::fake::set_build("1.0.0", "e0f3ccfaf50065ae4ea01eb5aeb13b1a45da3348");
    let upstream = native_not_here(&manifest("system/sprint-walk"));
    host_sys::fake::set_build("", "");
    assert_eq!(walk, None, "the Walk needs no site");
    assert!(other.is_some_and(|w| w.contains("sprint.link")), "another mod with the same sites is held back");
    assert_eq!(upstream, None, "upstream's game places them");
}

// (inhale) Upstream's game's mods held back on this game, and its rows hidden there (crate::kirby): a built-in script
// mod named as one of them, with one setting the menu shows, through the loader's start and the menu's publish.

use super::tests::config;
use super::{Loader, State};
use crate::call::ModId;
use crate::disk::{Disk, MemDisk};
use crate::script::{ScriptHost, ScriptMod, StartError, Stop};
use crate::services::Services;
use crate::value::Value;
use game_sites::MainThread;
use std::path::Path;
use std::sync::Arc;

/// A script host that starts every mod and does nothing else.
struct Quiet;
impl ScriptHost for Quiet {
    fn start(&mut self, _: &MainThread, _: &mut Services, _: &ScriptMod) -> Result<(), StartError> {
        Ok(())
    }
    fn frame_begin(&mut self, _: &MainThread, _: u64) {}
    fn fire(&mut self, _: &MainThread, _: &mut Services, _: u16, _: &Value, _: Option<&ModId>) {}
    fn settle(&mut self, _: &MainThread, _: &mut Services) {}
    fn frame_end(&mut self, _: &MainThread) {}
    fn stop(&mut self, _: &MainThread, _: &ModId, _: &str) {}
    fn reap(&mut self, _: &MainThread) -> Vec<(ModId, Stop)> {
        Vec::new()
    }
}

/// The built-in script mod `system/<name>` with one toggle `key` the menu shows, started on `build`: its row's state and
/// why, and its setting's row (whether it shows) when the menu has one.
fn start_on(build: &str, name: &str, key: &str) -> (State, String, Option<bool>) {
    host_sys::fake::set_build("1.0.0", build);
    let disk = Arc::new(MemDisk::new());
    let dir = format!("/g/system_mods/{name}");
    disk.put(
        format!("{dir}/mod.toml"),
        format!(
            "id = \"system/{name}\"\nname = \"{name}\"\nversion = \"1.0.0\"\napi = \"0.3\"\nruntime = \"js\"\n\
             entry = \"main.js\"\n\n[[settings]]\nid = \"{key}\"\ntype = \"toggle\"\nlabel = \"Glow\"\ndefault = true\n\
             store = \"options\"\nplace = {{ tab = \"graphics\" }}\n"
        ),
    );
    disk.put(format!("{dir}/main.js"), "");
    disk.make_dirs(Path::new("/p"));
    let mut cfg = config(&disk, &[]);
    cfg.system_table = crate::system::SystemTable {
        mods: vec![crate::system::SystemEntry {
            name: name.to_owned().into(),
            sha256: "0".repeat(64).into(),
            on: true,
            always: true,
            required: false,
        }]
        .into(),
        ipc: Vec::new().into(),
    };
    let main = MainThread::for_tests();
    let mut services = Services::for_tests(Arc::clone(&disk) as Arc<dyn Disk>);
    let mut l = Loader::new(cfg);
    l.start(&main, &mut services);
    l.frame(&main, &mut services, &mut Quiet);
    l.frame(&main, &mut services, &mut Quiet);
    let row = &l.rows()[l.row(&format!("system/{name}")).expect("its row")];
    let settings = services.settings.borrow();
    settings.publish_menu(&services.storage.borrow());
    let shown = settings.menu().rows().iter().find(|r| r.key == key).map(|r| r.shown);
    host_sys::fake::set_build("", "");
    (row.state, row.why.clone(), shown)
}

const KIRBY: &str = "395fc326000000000000000000000000000000000";
const UPSTREAM: &str = "e0f3ccfaf50065ae4ea01eb5aeb13b1a45da3348";

#[test]
fn upstream_s_game_s_mods_are_held_back_on_this_game_alone() {
    let (state, why, shown) = start_on(KIRBY, "fov", "glow");
    assert_eq!(state, State::Held, "held back: {why}");
    assert!(why.contains(crate::kirby::HELD_WHY), "{why}");
    assert_eq!(shown, None, "a held mod's rows are not the menu's");
    let (state, why, _) = start_on(UPSTREAM, "fov", "glow");
    assert_eq!(state, State::Running, "upstream's game: {why}");
    let (state, why, _) = start_on(KIRBY, "lamp", "glow");
    assert_eq!(state, State::Running, "a mod not listed: {why}");
}

#[test]
fn upstream_s_game_s_rows_are_hidden_on_this_game_alone() {
    assert_eq!(start_on(KIRBY, "audio", "microphone").2, Some(false), "the microphone's row, this game");
    assert_eq!(start_on(UPSTREAM, "audio", "microphone").2, Some(true), "upstream's game");
    assert_eq!(start_on(KIRBY, "audio", "volume").2, Some(true), "a row not listed");
    assert_eq!(start_on(KIRBY, "cheats", "inv_x").2, Some(false), "every one of a mod listed whole");
}

#[test]
fn every_mod_and_row_listed_is_one_upstream_has() {
    // (a mod or a setting upstream renames would no longer be held or hidden: each must still be one of game/mods)
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../mods");
    let settings = |name: &str| -> Vec<String> {
        let text = std::fs::read_to_string(root.join(name).join("mod.toml")).unwrap_or_else(|e| panic!("{name}: {e}"));
        text.lines().filter_map(|l| l.strip_prefix("id = \"")?.strip_suffix('"').map(str::to_owned)).collect()
    };
    for id in crate::kirby::HELD {
        assert!(!settings(id.trim_start_matches("system/")).is_empty(), "{id}");
    }
    for (id, key) in crate::kirby::HIDDEN {
        let ids = settings(id.trim_start_matches("system/"));
        assert!(key == "*" || ids.iter().any(|k| k == key), "{id}: no setting {key}");
    }
}
