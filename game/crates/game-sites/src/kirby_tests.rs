//! (inhale) This fork's game's build in the game's table of placed sites (`table::PLACED`, `build.rs`): its 9 sites,
//! game/mods/kirby's, and no other. Without it every built-in mod with sites ran on that game, none held back
//! (`placed_in_build` said `None`, "a build the tables do not name"), and the kirby sites were not `placed`.

use super::table::PLACED;

#[test]
fn the_kirby_build_is_in_the_placed_table_with_its_sites_alone() {
    let (_, names) = PLACED.iter().find(|(b, _)| *b == "395fc326").expect("the kirby build in PLACED");
    assert_eq!(names.len(), 9, "{names:?}");
    assert!(names.iter().all(|n| n.starts_with("kirby.")), "{names:?}");
    assert!(PLACED.iter().any(|(b, _)| *b == "e0f3ccfa"), "upstream's game's build stays");
}
