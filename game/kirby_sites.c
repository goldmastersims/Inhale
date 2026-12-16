/* (inhale) The engine's callbacks at this fork's game's hook sites (game/sites/395fc326c2e5b1651d937074f8cfd75de63184d9/
   sites.toml, game/sites.def's block of this game), each on from the start. The sites are only in that build's table, so
   another build never reaches them. */
#include "game_host.h"   /* (what the host gives the game: host/game_host.h) */
#include "sites.h"
#include <string.h>

void kirby_wide_aspect(uint64_t *v);   /* (host/kirby_wide.c) */
void kirby_wide_ui(uint64_t *r0, uint64_t *r1);

/* ---- far objects at the frame rate: the first two distance steps skipped (docs/design.md, "far objects at 30 and 15
   updates a second") */
/* (allow: the level 1 branch of an object past the first step is never taken) */
int kirby_site_far_never(Ctx *A64_NOESC c) {
    (void)c;
    return 0;
}

/* (branch: the near object's branch, and the one of an object not past the second step, always taken) */
int kirby_site_far_always(Ctx *A64_NOESC c) {
    (void)c;
    return 1;
}

/* ---- the cameras at the screen's ratio: the aspect in s9, s8, s0 or s1 */
int kirby_site_wide_s9(Ctx *A64_NOESC c) {
    kirby_wide_aspect(c->vreg[9]);
    return 0;
}

int kirby_site_wide_s8(Ctx *A64_NOESC c) {
    kirby_wide_aspect(c->vreg[8]);
    return 0;
}

int kirby_site_wide_s0(Ctx *A64_NOESC c) {
    kirby_wide_aspect(c->vreg[0]);
    return 0;
}

int kirby_site_wide_s1(Ctx *A64_NOESC c) {
    kirby_wide_aspect(c->vreg[1]);
    return 0;
}

/* ---- the HUD and menus at their 16:9 shape: a 2D layer's projection as rows, v0 the first, v1 the second */
int kirby_site_wide_ui(Ctx *A64_NOESC c) {
    kirby_wide_ui(c->vreg[0], c->vreg[1]);
    return 0;
}

/* ---- the 2D effects at their 16:9 shape: the projection's first two rows out of the script's block at x1 (by columns:
   row 0 is every fourth word from +0, row 1 from +4), through kirby_wide_ui, and the words it changed stored back. The
   script writes the block again each frame, so a projection is changed once */
int kirby_site_wide_effects(Ctx *A64_NOESC c) {
    uint32_t m[2][4], o[2][4];
    uint64_t r[2][2];
    for (int i = 0; i < 8; i++) m[i & 1][i >> 1] = (uint32_t)recomp_load32(c, c->x[1] + 16 * (uint64_t)(i >> 1) + 4 * (uint64_t)(i & 1));
    memcpy(o, m, sizeof m);
    memcpy(r, m, sizeof m);
    kirby_wide_ui(r[0], r[1]);
    memcpy(m, r, sizeof m);
    for (int i = 0; i < 8; i++)
        if (m[i & 1][i >> 1] != o[i & 1][i >> 1])
            recomp_store32(c, c->x[1] + 16 * (uint64_t)(i >> 1) + 4 * (uint64_t)(i & 1), m[i & 1][i >> 1]);
    return 0;
}
