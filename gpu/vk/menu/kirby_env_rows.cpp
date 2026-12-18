// (inhale) The Insert menu's rows for this game's switches that were environment variables only: Handheld scene size
// (HOS_SCENE_HEIGHT) and Dynamic resolution (HOS_DYNAMIC_RES) after the Profile, Centre in front speakers
// (HOS_AUDIO_CENTRE) after the Speaker layout, Graphics queue order (HOS_KIRBY_QUEUE_ORDER) on the Debug tab. The host
// reads each once, the variable over the row's line (host/kirby_option.h, host/kirby_res.c), so each applies after a
// restart, and a row whose variable is set is locked. vk_menu.cpp's row_shown hides them while the other game runs
// (kirby_row). And Frame rate (HOS_KIRBY_FPS, 30, 60, 120 or a rate of Frame rate cap's) after Dynamic resolution, and its
// Frame rate cap under Match frame rate cap: the host asks for them every present (HOS_OPT_KIRBY_FPS, HOS_OPT_KIRBY_FPS_CAP,
// host/kirby_fps.c), so they apply in play. Keep speed under 20 FPS (HOS_KIRBY_KEEP_SPEED,
// 1 or 0) after it, the same way (HOS_OPT_KIRBY_KEEP_SPEED). Distant animation (HOS_KIRBY_FAR, 0 1 or 2) after that, the
// same way (HOS_OPT_KIRBY_FAR, host/kirby_far.c). Draw distance (HOS_KIRBY_LOD, 0 to 3) after that: the host asks at each
// stage file's open (HOS_OPT_KIRBY_LOD, host/kirby_lod.c), so it applies at the next area. Full detail models
<<<<<<< HEAD
// (HOS_KIRBY_LOD_MODEL, 1 or 0) after that, the same way (HOS_OPT_KIRBY_FULL_LOD, host/kirby_lod_model.c). And Expanded
// pipeline guesser after that: Compile shaders All at the next start (gpu/vk/kirby_guess.h), locked while
// RX_VK_COMPILE_SHADERS or the build's compile_shaders=1 decides.
=======
// (HOS_KIRBY_LOD_MODEL, 1 or 0) after that, the same way (HOS_OPT_KIRBY_FULL_LOD, host/kirby_lod_model.c).
>>>>>>> 09f3a25 (feat: distant animation (#1))
#include "menu_module.h"
#include "../compat/inhale_env.h"   // (env_int)

#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>

#include "vk_paths.h"   // (game_dir_path: the build's compile_shaders=)

namespace mkwvk {

namespace {
/// The Frame rate cap row's rates by its value (host/kirby_fps.c kirby_fps_caps, vk_menu.cpp kirby_fps_rate: the same)
constexpr int kFpsCaps[] = {144, 160, 165, 180, 240, 1000};
/// The Frame rate row's arrows in the order shown, 30, 60, 120, Match frame rate cap, its values kept as they were saved
/// before Match (0 60, 1 30, 2 120): round at the ends, as a row of choices goes
int frame_rate_step(int now, int dir) {
    static const int order[] = {1, 0, 2, 3};
    int at = 0;
    for (int i = 0; i < 4; i++)
        if (order[i] == now) at = i;
    return order[(at + (dir < 0 ? 3 : 1)) % 4];
}
const char* locked_by(const char* name) {
    // (as the host reads them: an on/off switch is set when it is there at all, the height when it is a number)
    if (!strcmp(name, "HOS_KIRBY_FPS")) {   // (a choice only at 30, 60, 120 or a cap of kFpsCaps, as host/kirby_fps.c reads it)
        const int fps = env_int(name, 0);
        bool cap = false;
        for (const int c : kFpsCaps) cap = cap || fps == c;
        return fps == 30 || fps == 60 || fps == 120 || cap
                   ? "Set by HOS_KIRBY_FPS (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
    }
    if (!strcmp(name, "HOS_KIRBY_KEEP_SPEED")) {   // (a choice only at 0 or 1, as host/kirby_fps.c reads it)
        const int on = env_int(name, -1);
        return on == 0 || on == 1
                   ? "Set by HOS_KIRBY_KEEP_SPEED (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
	}
        if (!strcmp(name, "HOS_KIRBY_LOD")) {   // (a choice only at 0 to 3, as host/kirby_lod.c reads it)
        const int level = env_int(name, -1);
        return level >= 0 && level <= 3
                   ? "Set by HOS_KIRBY_LOD (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
    }
    if (!strcmp(name, "HOS_KIRBY_LOD_MODEL")) {   // (a choice only at 0 or 1, as host/kirby_lod_model.c reads it)
        const int on = env_int(name, -1);
        return on == 0 || on == 1
                   ? "Set by HOS_KIRBY_LOD_MODEL (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
    }
    if (!strcmp(name, "HOS_KIRBY_FAR")) {   // (a choice only at 0, 1 or 2, as host/kirby_far.c reads it)
        const int reach = env_int(name, -1);   // (not "far": a Windows header macro)
        return reach >= 0 && reach <= 2
                   ? "Set by HOS_KIRBY_FAR (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
    }
<<<<<<< HEAD
    if (!strcmp(name, "HOS_KIRBY_FAR")) {   // (a choice only at 0, 1 or 2, as host/kirby_far.c reads it)
        const int reach = env_int(name, -1);   // (not "far": a Windows header macro)
        return reach >= 0 && reach <= 2
                   ? "Set by HOS_KIRBY_FAR (inhale_env.txt or the environment): remove that line to choose here."
                   : nullptr;
    }
=======
>>>>>>> 09f3a25 (feat: distant animation (#1))
    if (!strcmp(name, "HOS_SCENE_HEIGHT") ? env_int(name, -1) < 0 : !getenv(name)) return nullptr;
    if (!strcmp(name, "HOS_SCENE_HEIGHT"))
        return "Set by HOS_SCENE_HEIGHT (inhale_env.txt or the environment): remove that line to choose here.";
    if (!strcmp(name, "HOS_DYNAMIC_RES"))
        return "Set by HOS_DYNAMIC_RES (inhale_env.txt or the environment): remove that line to choose here.";
    if (!strcmp(name, "HOS_AUDIO_CENTRE"))
        return "Set by HOS_AUDIO_CENTRE (inhale_env.txt or the environment): remove that line to choose here.";
    return "Set by HOS_KIRBY_QUEUE_ORDER (inhale_env.txt or the environment): remove that line to choose here.";
}
/// (the Expanded pipeline guesser: Compile shaders chosen without the row, as vk_draw.cpp compile_level_all reads it)
const char* guess_locked() {
    if (getenv("RX_VK_COMPILE_SHADERS"))
        return "Set by RX_VK_COMPILE_SHADERS (or --compile-shaders): remove it to choose here.";
    std::ifstream f(game_dir_path() / "inhale_options.ini");   // (a path outside the ANSI code page too: vk_paths.h)
    for (std::string line; std::getline(f, line);)
        if (!line.compare(0, 16, "compile_shaders="))
            return std::atoi(line.c_str() + 16) == 1 ? "On already: this build was made with Compile shaders on All." : nullptr;
    return nullptr;
}
} // namespace

MENU_MODULE(kirby_env_rows) {
    menu::tab("graphics")
        .row({.key = "handheld_scene_size",
              .label = "Handheld scene size",
              .help = "The size the handheld profile draws the scene at, stretched to the screen. Smaller is faster on a slow "
                      "graphics card, such as a laptop's integrated one. Applies after a restart.",
              .value = &opts.scene_size,
              .lo = 0, .hi = 4,
              .choices = {"1920 x 1080", "1600 x 900", "1280 x 720", "960 x 540", "640 x 360"},
              .restart = true,
              .preset_exempt = true,
              .shown = [] { return opts.handheld != 0; },
              .locked = [] { return locked_by("HOS_SCENE_HEIGHT"); }}, menu::after("handheld_profile"))
        .row({.key = "kirby_dynamic_res",
              .label = "Dynamic resolution",
              .help = "On: the game lowers the scene's size under load, as on the console. Off keeps it at the Output "
                      "resolution's. Applies after a restart.",
              .kind = menu::Kind::Toggle,
              .value = &opts.kirby_dynres,
              .lo = 0, .hi = 1,
              .restart = true,
              .preset_exempt = true,
              .shown = [] { return opts.handheld == 0; },
              .locked = [] { return locked_by("HOS_DYNAMIC_RES"); }}, menu::after("handheld_scene_size"))
        .row({.key = "kirby_frame_rate",
              .label = "Frame rate",
              .help = "60 is the game's. 30 draws half the frames at the same game speed, for a graphics card that holds "
                      "30 but swings under 60. On a card that stays under 30 it is slower than 60: leave it at 60 there. "
                      "120 draws twice the frames at the same game speed, for a screen of 120 Hz or more. Match frame rate "
                      "cap runs at the Frame rate cap below it, also at the same game speed. Applies at once.",
              .value = &opts.kirby_fps,
              .lo = 0, .hi = 3,
              .choices = {"60", "30", "120", "Match frame rate cap"},
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_KIRBY_FPS"); },
              .step_fn = frame_rate_step}, menu::after("kirby_dynamic_res"))
        .row({.key = "kirby_frame_rate_cap",
              .label = "Frame rate cap",
              .help = "The frame rate Match frame rate cap runs at, for a screen of that refresh rate or more. 1000 is "
                      "unlocked: as fast as the PC can, still at the game's speed; with V-Sync on, the screen's refresh "
                      "rate is the limit. Past 120 it is new: if something moves too fast or too slow, go back to 60 and "
                      "report it. Applies at once.",
              .value = &opts.kirby_fps_cap,
              .lo = 0, .hi = 5,
              .choices = {"144", "160", "165", "180", "240", "1000 (unlocked)"},
              .preset_exempt = true,
              .shown = [] { return opts.kirby_fps == 3; },
              .locked = [] { return locked_by("HOS_KIRBY_FPS"); }}, menu::after("kirby_frame_rate"))
        .row({.key = "kirby_keep_speed",
              .label = "Keep speed under 20 FPS",
              .help = "Off is the game's: under 20 frames a second it goes into slow motion. On keeps the game's speed "
                      "down to 10 frames a second, with larger steps than the game's makers allowed: turn it off if "
                      "something passes through a wall or a floor. Applies at once.",
              .kind = menu::Kind::Toggle,
              .value = &opts.kirby_keep_speed,
              .lo = 0, .hi = 1,
              .preset_exempt = true,
<<<<<<< HEAD
              .locked = [] { return locked_by("HOS_KIRBY_KEEP_SPEED"); }}, menu::after("kirby_frame_rate_cap"))
=======
.locked = [] { return locked_by("HOS_KIRBY_KEEP_SPEED"); }}, menu::after("kirby_frame_rate_cap"))
>>>>>>> 09f3a25 (feat: distant animation (#1))
        .row({.key = "kirby_distant_animation",
              .label = "Distant animation",
              .help = "How far away objects and enemies animate at the full frame rate. The game's: past a middle "
                      "distance at half of it, further at a quarter, and the farthest stand still. Middle distance: "
                      "only the farthest stand still. All distances: every object in view. Applies at once.",
              .value = &opts.kirby_far,
              .lo = 0, .hi = 2,
              .choices = {"The game's", "Middle distance", "All distances"},
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_KIRBY_FAR"); }}, menu::after("kirby_keep_speed"))
        .row({.key = "kirby_draw_distance",
              .label = "Draw distance",
              .help = "How far away enemies, items and scenery are drawn before they fade out in the game's large areas "
                      "(the world map, the Arena, the wide parts of some stages), where they pop in at the edge of a wide "
                      "view, and how far some Star-Crossed World stages draw their land. 2x, 4x and 8x draw them that "
                      "much further, at some cost to the graphics card. Most stages draw everything already. Applies "
                      "when the next area loads.",
              .value = &opts.kirby_lod,
              .lo = 0, .hi = 3,
              .choices = {"The game's", "2x", "4x", "8x"},
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_KIRBY_LOD"); }}, menu::after("kirby_distant_animation"))
        .row({.key = "kirby_full_detail_models",
              .label = "Full detail models",
              .help = "Off is the game's: far away, most models are drawn with a coarser copy of about half their "
                      "triangles, so they change shape as you come near. On draws every model at full detail at any "
                      "distance, at some cost to the graphics card. Applies at once.",
              .kind = menu::Kind::Toggle,
              .value = &opts.kirby_full_lod,
              .lo = 0, .hi = 1,
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_KIRBY_LOD_MODEL"); }}, menu::after("kirby_draw_distance"))
        .row({.key = "kirby_pipeline_guesser",
              .label = "Expanded pipeline guesser",
              .help = "Off: the shader step at the start builds the pipelines your play has needed before. On: the next "
                      "start's shader step also builds the many more the expanded pipeline guesser predicts, once. Using it "
                      "substantially increases how long the shader precompilation step takes (about 3 minutes on a fast "
                      "PC, much longer on a slower one). It should reduce the stutters the standard step leaves, but it "
                      "will not eliminate all of them. Applies at the next start.",
              .kind = menu::Kind::Toggle,
              .value = &opts.kirby_guess,
              .lo = 0, .hi = 1,
              .restart = true,
              .preset_exempt = true,
              .locked = guess_locked}, menu::after("kirby_full_detail_models"));
    menu::tab("audio")
        .row({.key = "centre_to_front",
              .label = "Centre in front speakers",
              .help = "In a 5.1 mix, the centre channel also goes to the front pair, so a headset's virtual surround or a "
                      "driver that drops the centre still plays it. Applies after a restart.",
              .kind = menu::Kind::Toggle,
              .value = &opts.centre_front,
              .lo = 0, .hi = 1,
              .restart = true,
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_AUDIO_CENTRE"); }}, menu::after("audio_output"));
    menu::tab("debug")
        .row({.key = "kirby_queue_order",
              .label = "Graphics queue order",
              .help = "The order the game's graphics work reaches your PC in. Arrival is v0.2.0's, in which the crystal "
                      "covering of the Star-Crossed World stages vanishes for single frames: try it only if the picture "
                      "goes wrong where an older version drew it right. Applies after a restart.",
              .kind = menu::Kind::Toggle,
              .value = &opts.queue_order,
              .lo = 0, .hi = 1,
              .choices = {"Arrival", "The game's"},
              .restart = true,
              .preset_exempt = true,
              .locked = [] { return locked_by("HOS_KIRBY_QUEUE_ORDER"); }});
}

} // namespace mkwvk
