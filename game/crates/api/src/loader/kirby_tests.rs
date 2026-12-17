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
