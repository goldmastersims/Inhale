# Kirby and the Forgotten Land (`system/kirby`)

A system mod of this fork, always on: this game's own hook sites and its own rows in the Insert menu. Its sites name
build 395fc326 alone, so on any other build the mod is held back ("not available for your game version"), its rows
with it.

## Sites

`sites.toml` places nine engine sites in main, each a C callback of the host (`host/kirby_sites.c`, declared in
`game/crates/host-sys/src/kirby.rs`, installed by `game/crates/game-core/src/kirby.rs`):

- `kirby.farStepOne`, `kirby.farNotPastOne`, `kirby.farNotPastTwo`: far objects updated at the frame rate, their
  first two distance steps skipped (`docs/design.md`, "far objects at 30 and 15 updates a second");
- `kirby.wideBuilder`, `kirby.wideBuilderOther`, `kirby.wideFrame`, `kirby.wideFrustum`, `kirby.wideUi`,
  `kirby.wideEffects`: the picture wider than 16:9, its camera, its frustum, the HUD and the effects
  (`host/kirby_wide.c`).

`builder/crates/sites/tests/kirby_repository.rs` checks that every site is placed on this build and none on another.

## Settings and keys

Its `mod.toml` declares the nine rows that were the renderer's before upstream's mod API (One controller per player,
Depth of field, Shadow resolution, Handheld scene size, Dynamic resolution, Frame rate, Keep speed under 20 FPS,
Centre in front speakers, Graphics queue order), each under the key it had in `inhale_options.ini`
(`tests/test_menu_ini_keys.py`). The host reads them through the settings snapshot (`game/settings_abi.h`,
`host/kirby_option.h`), and an environment switch that set one before still chooses for the run, which its row then
says. The renderer reads Depth of field and the Frame rate (`gpu/vk/settings/kirby_settings.cpp`, the Frame rate for
`gpu/vk/vk_stats.cpp` `fps_cap_now`).

Their texts are translated in `strings/<lang>.json`, keyed by the English (`tests/test_kirby_strings.py`).

## API and permissions

A Rust system mod with no code of its own and no permission: its sites' callbacks are the host's, its settings' effects
the host's and the renderer's.

## Testing

The game-free checks `tests/test_kirby_*.py`, the sites' `cargo test -p sites --test kirby_repository`, and a run of
the game: `docs/design.md` says what each row and site does in it.
