/* (inhale) The game's rows of the Insert menu (game/menu/rows.c, game/game.h GameMenuRow) as this fork hands them to the
   renderer (host/rx_backend.c, MkwVkHost's game_menu_rows). On the other game's build: all of them. On this game's: only
   Discord status, a feature of no game's (game/discord_rpc.c). The others change that game alone: its field of view,
   text speed and size, title and opening skips, and the menus' layout on an ultrawide screen (game/oot_*.c). */
#include "../game/game.h"
#include <string.h>

int hos_game_is_oot(void);   /* (host/hos_main.c) */

/* (the keys of the rows this game shows) */
static const char *const kirby_keys[] = {"discord_status"};
enum { KIRBY_KEYS = sizeof kirby_keys / sizeof kirby_keys[0] };

const GameMenuRow *kirby_game_menu_rows(int *count) {
    static GameMenuRow kept[KIRBY_KEYS];
    static int kept_n = -1;   /* (made at the first call: the renderer asks once, at the start) */
    int all = 0;
    const GameMenuRow *rows = game_menu_rows(&all);
    if (hos_game_is_oot()) {
        *count = all;
        return rows;
    }
    if (kept_n < 0) {
        int n = 0;
        for (int i = 0; i < all; i++)
            for (int k = 0; k < KIRBY_KEYS; k++)
                if (n < KIRBY_KEYS && !strcmp(rows[i].key, kirby_keys[k])) kept[n++] = rows[i];
        kept_n = n;
    }
    *count = kept_n;
    return kept;
}
