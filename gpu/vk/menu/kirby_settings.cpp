// (inhale) This game's settings the renderer reads (game/mods/kirby/mod.toml, abi "renderer"), from the game's
// snapshot into the menu's options: Depth of field (gpu/vk/kirby_post.h, which leaves the game's DoF programs out). The
// Frame rate is read from the snapshot where it is used (vk_menu.cpp fps_cap_now, on any thread; host/kirby_fps.c reads
// the same row). The rows are the mod's; the menu draws them as any setting's.
#include "menu_module.h"
#include "menu/settings_apply.h"

namespace mkwvk {

MENU_SETTINGS(kirby, "depth_of_field") {
    opts.dof = now.depth_of_field;
}

} // namespace mkwvk
