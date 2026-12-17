//! (inhale) This fork's game's engine callbacks: Kirby and the Forgotten Land, build 395fc326. Its hook sites are a
//! built-in mod's table (`game/mods/kirby/sites.toml`), each an engine feature's whose callback is the host's C
//! (`host/kirby_sites.c`, over `host/kirby_wide.c`'s state, declared in host-sys's `kirby.rs`): installed here as a
//! [`Handler::C`], as the core's zstd and present callbacks are ([`crate::engine::callbacks`] takes these at its one
//! marked line). Another build has no place for the sites, so nothing here runs there.

use game_sites::Handler;
use host_sys::kirby as c;

use crate::engine::EngineCallback;

/// The build's id, as its sites table names it.
pub const BUILD: &str = "395fc326";

/// Whether the game running is this build (the generated image's id; none under the stand-in host, so tests run as
/// upstream's game).
#[must_use]
pub fn running() -> bool {
    host_sys::info::build_id().to_ascii_lowercase().starts_with(BUILD)
}

/// The sites and their C callbacks, in the table's order.
#[must_use]
pub fn callbacks() -> Vec<EngineCallback> {
    [
        ("kirby.farStepOne", c::far_never()),
        ("kirby.farNotPastOne", c::far_always()),
        ("kirby.farNotPastTwo", c::far_always()),
        ("kirby.wideBuilder", c::wide_s9()),
        ("kirby.wideBuilderOther", c::wide_s8()),
        ("kirby.wideFrame", c::wide_s0()),
        ("kirby.wideFrustum", c::wide_s1()),
        ("kirby.wideUi", c::wide_ui()),
        ("kirby.wideEffects", c::wide_effects()),
    ]
    .into_iter()
    .map(|(site, f)| EngineCallback { site, handler: Handler::C(f) })
    .collect()
}

#[cfg(test)]
mod tests {
    use game_sites::SiteId;

    /// Every site of the table has its callback here, and every callback its site: one forgotten would leave an
    /// outcome site with none, and the game's far objects at the game's own rates.
    #[test]
    fn every_kirby_site_has_its_callback() {
        let ours: Vec<&str> = super::callbacks().iter().map(|c| c.site).collect();
        let table: Vec<&str> = SiteId::all().map(|s| s.name()).filter(|n| n.starts_with("kirby.")).collect();
        assert_eq!(ours, table);
    }
}
