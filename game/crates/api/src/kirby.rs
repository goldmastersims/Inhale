//! (inhale) Upstream's game's mods and rows on this fork's game (build 395fc326, [`game_core::kirby::running`]).
//!
//! A mod with a hook site the build does not place is held back already (the loader's `native_not_here`). These are
//! the rest: the mods with no site that act on upstream's game alone (its hero's health, its camera, its title screen,
//! its sounds, its maps' names), held back as those are; and the rows of mods that this game uses too, which set what
//! only upstream's game reads (its microphone, its items and aiming, its upscale network and render resolution, its
//! frame cap and time step, its anti-aliasing pass and ray tracing), hidden from the menu as a `shownIf` row is:
//! kept, at their value, and never shown. The v0.8 menu hid the same rows (`gpu/vk/vk_menu.cpp` `is_oot_row`, gone
//! with upstream's menu).

/// The mods held back on this game.
pub const HELD: [&str; 7] = [
    "system/area-names",
    "system/controller-speaker",
    "system/damage",
    "system/fov",
    "system/grass",
    "system/heart-containers",
    "system/skip-title",
];

/// Why one of [`HELD`] is held back, as the Mods tab says it.
pub const HELD_WHY: &str = "not available for your game version: it is made for another game";

/// The rows hidden on this game: a mod's setting by its key, or every one of the mod's (`*`).
pub const HIDDEN: [(&str, &str); 49] = [
    // (the ocarina's microphone)
    ("system/audio", "microphone"),
    ("system/audio", "microphone_gain"),
    ("system/audio", "test_microphone"),
    // (the Debug tab's tools and the inventory; the mods' cheat files still load)
    ("system/cheats", "*"),
    // (its camera's speed, its hero's run, the ocarina's notes, its HUD, its hookshot and items)
    ("system/controls", "camera_speed"),
    ("system/controls", "bind_sprint"),
    ("system/controls", "bind_note_l"),
    ("system/controls", "bind_note_r"),
    ("system/controls", "bind_note_a"),
    ("system/controls", "bind_note_y"),
    ("system/controls", "bind_note_x"),
    ("system/controls", "bind_toggle_hud"),
    ("system/controls", "hookshot_deep_fire"),
    ("system/controls", "hookshot_cancel"),
    ("system/controls", "dualsense_crisp_notes"),
    ("system/controls", "dualsense_hd_triggers"),
    ("system/controls", "ocarina_controls"),
    // (its aiming: the slingshot's, the bow's and the hookshot's, by stick and by mouse)
    ("system/controls", "invert_aim_x"),
    ("system/controls", "invert_aim_y"),
    ("system/controls", "mouse_aim_sensitivity"),
    // (its row of items, which the mouse turns)
    ("system/controls", "mouse_item_choice"),
    ("system/sprint-walk", "sprint"),
    // (its saves and cutscenes)
    ("system/developer", "autosave:"),
    ("system/developer", "skip_cinematics"),
    // (the power menu's Save, which asks its save manager: the menu leaves it out, game/mods/menu/src/kirby.ts)
    ("system/gameplay", "save"),
    // (its upscale network, render resolution and frame cap: this game's are its own rows, game/mods/kirby)
    ("system/graphics", "dlss"),
    ("system/graphics", "dlss_model"),
    ("system/graphics", "dlss_pre_bloom"),
    ("system/graphics", "resolution"),
    ("system/graphics", "dynamic_resolution"),
    ("system/graphics", "drs_min_scale"),
    ("system/graphics", "frame_rate_cap"),
    ("system/graphics", "frame_rate_cap_custom"),
    ("system/graphics", "frame_generation_by"),
    // (its own anti-aliasing pass, by its programs' keys, gpu/vk/vk_draw.cpp game_aa_left_out)
    ("system/graphics", "game_aa"),
    // (ray tracing, built on its scenes: their lamps, materials and lights)
    ("system/graphics", "ray_tracing_preset"),
    ("system/graphics", "rt_ambient_occlusion"),
    ("system/graphics", "rt_global_illumination"),
    ("system/graphics", "rt_lamp_shadows"),
    ("system/graphics", "rt_lantern_lights"),
    ("system/graphics", "rt_reflections"),
    ("system/graphics", "rt_reflections_roughness"),
    ("system/graphics", "rt_sun_shadows"),
    // (the simulated turf around its hero, the Detail heading's page)
    ("system/graphics", "sim_turf_actor_renderer"),
    ("system/graphics", "sim_turf_actor_preset"),
    ("system/graphics", "sim_turf_actor_blades"),
    ("system/graphics", "sim_turf_actor_reach"),
    ("system/graphics", "sim_turf_actor_fade_start"),
    // (HDR's tone mapper: Native's alone, which this game does not have, docs/design.md#2026-11-26-hdr-in-this-game)
    ("system/hdr", "hdr_tone_mapper"),
];

/// The game's languages, those it has texts for (the folders of `romfs/msg/Kirby15`), as the Game language row
/// numbers them on this game (`game_languages::row_stock`): `host/nn_applet.c` `languages` and `gpu/vk/vk_lang.cpp`
/// `kGameLangs` list the same, in this order.
pub const LANGUAGES: [&str; 13] =
    ["en-US", "en-GB", "fr", "fr-CA", "de", "it", "es", "es-419", "nl", "ja", "ko", "zh-Hans", "zh-Hant"];

/// Why mod `id` is held back on this game: [`HELD_WHY`] for one of [`HELD`] while this game runs, else `None`.
#[must_use]
pub fn held_here(id: &str) -> Option<String> {
    (HELD.contains(&id) && game_core::kirby::running()).then(|| HELD_WHY.to_owned())
}

/// Whether mod `mod_id`'s setting `key` has no row on this game: one of [`HIDDEN`] while this game runs.
#[must_use]
pub fn row_hidden(mod_id: &str, key: &str) -> bool {
    HIDDEN.iter().any(|&(m, k)| m == mod_id && (k == "*" || k == key)) && game_core::kirby::running()
}

// (its tests: loader/kirby_tests.rs, through the loader's start and the menu's publish)
