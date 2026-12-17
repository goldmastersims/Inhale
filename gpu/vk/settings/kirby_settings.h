// (inhale) This game's part of the renderer's settings (gpu/vk/settings/kirby_settings.cpp): which game runs, as the host
// says once, and what follows from it. Included at the end of settings/options.h, so every file that reads opts has it.
#pragma once

namespace mkwvk {

/// True until the host says this fork's game runs (HOS_OPT_OOT_GAME 0): the other game's paths (kirby_wide.h, vk_draw.cpp)
bool menu_oot_rows();
/// True with this fork's game: the Quality preset Auto (this PC) is not tuned in play then (vk_replay.cpp), its Render
/// resolution not this game's
bool menu_hold_oot_rows();
/// The host's HOS_OPT_OOT_GAME, from renderer_option_set: true when id was it (taken here), false for any other
bool kirby_option_set(int id, int value);
/// The HDR value the renderer presents with, from the snapshot's (settings.cpp's core applier): Native held at Expanded
/// in this game
int kirby_hdr(int hdr);
/// The frame rate cap this game's Frame rate row sets (30), HOS_KIRBY_FPS over it; 0 for none, upstream's then (vk_stats.cpp)
int kirby_fps_cap();

} // namespace mkwvk
