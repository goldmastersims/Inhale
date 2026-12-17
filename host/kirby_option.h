/* (inhale) A switch of this game's that has an Insert-menu row as well (game/mods/kirby/mod.toml): the environment
   variable when it is set, read as env_on_or reads it, else the row's value as this run started with it (the settings
   snapshot, HOS_SETTING_START: game/settings_abi.h), else def before the game's first snapshot. The rows apply after a
   restart: the host reads the value where it read the variable alone. */
#pragma once
#include <stdlib.h>

#ifndef INHALE_ENV_H
#include "../gpu/vk/compat/inhale_env.h"
#endif
#include "game_settings.h"

#define kirby_option(env, field, def) \
    (getenv(env) ? !env_value_off(getenv(env)) : HOS_SETTING_START(field, def) != 0)
