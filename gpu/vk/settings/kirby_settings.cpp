// (inhale) This game's settings the renderer reads (game/mods/kirby/mod.toml, abi "renderer"), and which game runs. Depth of
// field from the game's snapshot into the options (gpu/vk/kirby_post.h, which leaves the game's DoF programs out); the Frame
// rate read from the snapshot where it is used (kirby_fps_cap, on any thread; host/kirby_fps.c reads the same row). The rows
// are the mod's; the game's menu draws them as any setting's.
#include "settings/kirby_settings.h"

#include "settings/module.h"
#include "settings/settings_apply.h"
#include "inhale_env.h"   // (env_int)

namespace mkwvk {

namespace {
/// Which game runs, as the host says once before the first frame (HOS_OPT_OOT_GAME, renderer_option_set): -1 until it
/// says (a renderer built alone), 1 the other game, 0 this fork's
std::atomic<int> other_game{-1};
}  // namespace

bool menu_oot_rows() { return other_game.load(std::memory_order_relaxed) != 0; }
bool menu_hold_oot_rows() { return !menu_oot_rows(); }

bool kirby_option_set(int id, int value) {
    if (id != HOS_OPT_OOT_GAME) return false;
    other_game.store(value != 0, std::memory_order_relaxed);
    if (!value && opts.hdr == 2) opts.hdr = 1;   // (HDR's Native held at Expanded here: kirby_hdr)
    return true;
}

// HDR's Native held at Expanded in this game: it presents an SDR picture and never asks for HDR10, so Native would show the
// same picture with upstream's tone mapper over nothing (docs/design.md#2026-11-26-hdr-in-this-game); the file keeps the
// player's value. Before the host says which game runs, kirby_option_set holds it
int kirby_hdr(int hdr) { return hdr == 2 && other_game.load(std::memory_order_relaxed) == 0 ? 1 : hdr; }

// The Frame rate's 30, HOS_KIRBY_FPS over it: the game draws 30 (host/kirby_fps.c)
int kirby_fps_cap() {
    static const int kirby_env = env_int("HOS_KIRBY_FPS", 0);
    return kirby_env == 30 || (kirby_env != 60 && settings_now().kirby_frame_rate) ? 30 : 0;   // (the snapshot: any thread)
}

ON_SETTINGS(kirby, "depth_of_field") {
    opts.dof = now.depth_of_field;
}

} // namespace mkwvk
