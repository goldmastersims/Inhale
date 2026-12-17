//! (inhale) This fork's game's build in the repository's tables: its sites are game/mods/kirby's alone, each where
//! its entry says, and none of the core's (no core site is looked for by its signature in this game's code:
//! game/crates/site-table/src/tables.rs, `own`). Game-free, like repository.rs.

use sites::{Tables, load};
use std::path::PathBuf;

/// Kirby and the Forgotten Land's build, as game/mods/kirby/sites.toml names it.
const BUILD: &str = "395fc326";

fn game() -> PathBuf {
    PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/../../../game"))
}

#[test]
fn the_kirby_build_places_the_kirby_sites_alone() {
    let tables = Tables::new(game());
    let host = tables.host().unwrap().expect("game/sites/sites.toml");
    let loaded = load(&tables, BUILD, Some(&host)).unwrap().expect("the kirby build is supported");
    assert!(loaded.left_out.iter().all(|l| l.owner != "system/kirby"), "{:?}", loaded.left_out);
    let names: Vec<&str> = loaded.sites.iter().map(|s| s.name.as_str()).collect();
    assert_eq!(names.len(), 9, "{names:?}");
    assert!(names.iter().all(|n| n.starts_with("kirby.")), "a core site in the kirby build: {names:?}");
    let alone: Vec<&str> = loaded.sites.iter().filter(|s| !s.located).map(|s| s.name.as_str()).collect();
    assert!(alone.is_empty(), "sites with no entry for the build: {alone:?}");
    // (the outcome sites, each an engine callback's: game-core's kirby.rs)
    let want: std::collections::BTreeMap<String, String> =
        loaded.sites.iter().filter(|s| s.decides_on_worker()).map(|s| (s.ident(), s.name.clone())).collect();
    let listed: std::collections::BTreeMap<String, String> =
        host.outcome.iter().filter(|(_, n)| n.starts_with("kirby.")).map(|(i, n)| (i.clone(), n.clone())).collect();
    assert_eq!(listed, want);
    assert!(want.values().all(|n| host.engine.contains(n)), "{want:?}");
}
