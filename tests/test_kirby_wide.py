"""This game's cameras at the screen's ratio (host/kirby_wide.c, its hook sites' callbacks in game/kirby_sites.c), game-free.

The hook: an aspect of 16:9 in the register becomes hos_wide_ratio, so the projection the game then builds (p00 = p11 /
aspect, main+0x74dd4c) is the one measured in the game at 21:9 (0.8977 at p11 2.1445); another aspect, or a ratio of 0
(a 16:9 screen), is left as the game made it. The sites: six `after` sites in the build's table
(game/sites/395fc326.../), each at the instruction the hook was measured after, each with its game/sites.def line
naming the callback that hands it the right register; the shared table (the other game's) has none. Also the build id
host/hos_main.c lets through (kirby_wide_ok) is the one whose table has them.

The frustum: the update levels judge an object outside the view by the planes the frustum builder (main+0x627680) makes
from its s0 (vertical angle) and s1 (aspect). A builder shaped like the game's (the callback of the site at its first
instruction, then the side plane from tan(angle / 2) x aspect) must see a sphere beside the 16:9 view but inside a
32:9 one at 32:9, and not at 16:9.

The HUD and menus: the UI hook (after the ld4 at main+0x85a808, rows in v0 and v1) scales the first row of a projection
still at 16:9 by 16:9 over the ratio: the layouts' orthographic 1920 x 1080 and their 2.5D camera (2.537, 4.511) at 32:9
and 21:9. On a picture narrower than 16:9 (16:10, 4:3) it scales the second row by the ratio over 16:9 and leaves the
first: the layouts keep their shape at the picture's whole width (issue #25: they were left, and the present's squeeze
made them 11% too high at 16:10). A world camera already at the ratio and a 16:9 screen are left.

The 2D effects (issue #20, the reporter's last shots): a script hands the effect system each view's projection in memory
(main+0x776334: x1 points at it, 4 x 4 by columns, the view after it). The title's sparkles and a button's stars take
the layouts' orthographic 1920 x 1080 there, a deleted file's explosion their 2.5D camera, neither through the UI
hook's place, so they were drawn over the whole 16:9 window texture and the present stretched them 2 times at 32:9.
The callback of the site after that instruction, run on a guest memory stand-in, must scale the projection's first row
(its second on a narrower picture) as the UI hook does, write nothing else of the block and nothing at all for a world
camera's view or on a 16:9 screen.

    python -I -B tests/test_kirby_wide.py [--cc gcc]
"""
import argparse
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

RUN_ALL_ARGS = ["--cc", "gcc"]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))   # (python -I leaves the check's own folder off the path)
from srccut import block  # noqa: E402

BUILD_ID = "395fc326c2e5b1651d937074f8cfd75de63184d9"
TABLE = ROOT / "game/sites" / BUILD_ID
MAIN = 0x80020000   # (main's base in the lift's image: a table's f_<address> is main + the offset)

FIXTURE = r'''
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
volatile float hos_wide_ratio;
const char hos_main_build_id[] = BUILD;
void kirby_wide_aspect(uint64_t *v);
void kirby_wide_ui(uint64_t *r0, uint64_t *r1);
int kirby_wide_ok(void);
typedef struct { uint64_t x[32]; uint64_t vreg[32][2]; } Ctx;
#define A64_NOESC
/* Guest memory from 0x5000 for the effect view's hook, and how many words it stored */
static uint8_t guest[256];
static int stores;
static uint64_t recomp_load32(Ctx *c, uint64_t a) { uint32_t v; (void)c; memcpy(&v, guest + (a - 0x5000), 4); return v; }
static void recomp_store32(Ctx *c, uint64_t a, uint32_t v) { (void)c; memcpy(guest + (a - 0x5000), &v, 4); stores++; }
/* game/kirby_sites.c's callbacks of the sites after main+0x776334 (x1 the script's block, the projection by columns and
   the view after it) and main+0x627680 */
FX_CALLBACK
FRUSTUM_CALLBACK
static void fx_site(Ctx *c) { (void)FX_NAME(c); }
/* The builder's start with its site's callback, then one side plane: visible when the sphere's distance to it is under
   its radius */
static int builder_sees(Ctx *c, float x, float z, float r) {
    (void)FRUSTUM_NAME(c);
    float angle, aspect;
    memcpy(&angle, &c->vreg[0][0], 4);
    memcpy(&aspect, &c->vreg[1][0], 4);
    const float h = atanf(tanf(angle * 0.5f) * aspect);
    return x * cosf(h) - z * sinf(h) < r;
}
int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "ui")) {   /* ui <ratio> <m00> <m11>: the first row and the second after the hook */
        hos_wide_ratio = (float)atof(argv[2]);
        float r0[4] = {(float)atof(argv[3]), 0.0f, 0.0f, 0.25f}, r1[4] = {0.0f, (float)atof(argv[4]), 0.0f, 0.5f};
        uint64_t v0[2], v1[2];
        memcpy(v0, r0, 16), memcpy(v1, r1, 16);
        kirby_wide_ui(v0, v1);
        memcpy(r0, v0, 16), memcpy(r1, v1, 16);
        printf("%.6f %.4f %.6f %.4f\n", r0[0], r0[3], r1[1], r1[3]);
        return 0;
    }
    if (argc > 1 && !strcmp(argv[1], "fx")) {   /* fx <ratio> <m00> <m11>: m00, m03, m11, m13, m02, m12 after, words changed outside the two rows, stores */
        hos_wide_ratio = (float)atof(argv[2]);
        float m[20], n[20];
        for (int i = 0; i < 20; i++) m[i] = 100.0f + (float)i;
        m[0] = (float)atof(argv[3]), m[4] = 0.0f, m[8] = 0.5f, m[12] = 0.25f;   /* (the first row: every fourth from 0) */
        m[1] = 0.0f, m[5] = (float)atof(argv[4]), m[9] = 0.75f, m[13] = 0.5f;   /* (the second: every fourth from 1) */
        memcpy(guest + 0x20, m, sizeof m);
        Ctx c;
        memset(&c, 0, sizeof c);
        c.x[1] = 0x5020;
        fx_site(&c);
        memcpy(n, guest + 0x20, sizeof n);
        int others = 0;
        for (int i = 0; i < 20; i++) others += (i >= 16 || (i & 3) > 1) && n[i] != m[i];
        printf("%.6f %.4f %.6f %.4f %.4f %.4f %d %d\n", n[0], n[12], n[5], n[13], n[8], n[9], others, stores);
        return 0;
    }
    if (argc > 1 && !strcmp(argv[1], "frustum")) {
        hos_wide_ratio = (float)atof(argv[2]);
        Ctx c;
        memset(&c, 0, sizeof c);
        uint32_t angle = 0x3f5f66f4u, aspect = 0x3fe38e39u;   /* world+0x300's: 50 degrees, 16 / 9 (probed at 32:9) */
        memcpy(&c.vreg[0][0], &angle, 4);
        memcpy(&c.vreg[1][0], &aspect, 4);
        /* at 10 ahead the half-width is 8.29 at 16:9 and 16.58 at 32:9: a sphere of radius 1 at 12 is between */
        printf("%d %d\n", builder_sees(&c, 12.0f, 10.0f, 1.0f), builder_sees(&c, 4.0f, 10.0f, 1.0f));
        return 0;
    }
    hos_wide_ratio = (float)atof(argv[1]);
    float a = (float)atof(argv[2]), p11 = 2.1445f;
    if (argc > 3) a = 16.0f / 9.0f;
    uint64_t v[2] = {0, 0x1234};
    memcpy(v, &a, 4);
    kirby_wide_aspect(v);
    memcpy(&a, v, 4);
    printf("%.4f %.4f %d %llx\n", a, p11 / a, kirby_wide_ok(), (unsigned long long)v[1]);
    return 0;
}
'''


# (site, offset in main, the register the callback hands on: "s<n>", or the UI's rows, or the effect view's block)
WIDE = (("kirby.wideBuilder", 0x74dc80, "vreg[9]"),       # ldr s9, [x8, #0x10]   (the builder at main+0x74dc50)
        ("kirby.wideBuilderOther", 0x74dd80, "vreg[8]"),  # ldr s8, [x8, #0x10]   (the builder at main+0x74dd4c)
        ("kirby.wideFrame", 0x80e20c, "vreg[0]"),         # fdiv s0, s0, s1       (c16's aspect)
        ("kirby.wideFrustum", 0x627680, "vreg[1]"),       # adrp x8, ...          (the frustum builder's first)
        ("kirby.wideUi", 0x85a808, "vreg[0], c->vreg[1]"),  # ld4 {v0.4s-v3.4s}, [x8]   (f_8087a75c: the camera's rows)
        ("kirby.wideEffects", 0x776334, "x[1]"))          # ldr x1, [x9, #0x10]   (f_807962e4: the script's block)
SITES_C = (ROOT / "game/kirby_sites.c").read_text(encoding="utf-8")
ENGINE = dict((n, fn) for _, n, fn in re.findall(r'^HOS_SITE_ENGINE\((\w+), "([^"]+)", (\w+)\)', (ROOT / "game/sites.def").read_text(
    encoding="utf-8"), re.M))


def callback(site):
    """The site's callback, cut out of game/kirby_sites.c: its name and its C"""
    name = ENGINE[site]
    return name, block(SITES_C, "int %s(Ctx *A64_NOESC c)" % name)


def table_checks():
    bad = []
    defs = {d["name"]: d for d in tomllib.loads((TABLE / "sites.toml").read_text(encoding="utf-8"))["site"]}
    locs = {d["name"]: d for d in tomllib.loads((TABLE / "locations.toml").read_text(encoding="utf-8"))["site"]}
    shared = (ROOT / "game/sites/sites.toml").read_text(encoding="utf-8")
    for site, off, reg in WIDE:
        d, loc = defs.get(site, {}), locs.get(site, {})
        if d.get("at") != "after":
            bad.append("%s: not an after site in the build's table" % site)
        at = int(loc.get("function", "f_0")[2:], 16) + loc.get("offset", 0) - MAIN if loc else None
        if at != off:
            bad.append("%s: at main+%s, expected main+%#x" % (site, "%#x" % at if at is not None else "nowhere", off))
        if site not in ENGINE:
            bad.append("%s: no HOS_SITE_ENGINE line in game/sites.def" % site)
            continue
        name, text = callback(site)
        hand = "kirby_wide_ui(c->vreg[0], c->vreg[1])" if site == "kirby.wideUi" else (
            "c->x[1]" if site == "kirby.wideEffects" else "kirby_wide_aspect(c->%s)" % reg)
        if hand not in text:
            bad.append("%s: %s does not hand on %s" % (site, name, reg))
        if '"%s"' % site in shared:
            bad.append("%s: in the shared table, which the other game's build reads" % site)
    return bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default="gcc")
    args = parser.parse_args()
    bad = table_checks()
    if bad:
        raise SystemExit("FAIL:\n  " + "\n  ".join(bad))
    (fx_name, fx), (frustum_name, frustum) = callback("kirby.wideEffects"), callback("kirby.wideFrustum")
    with tempfile.TemporaryDirectory(prefix="kirby-wide-") as tmp:
        exe = Path(tmp) / "fixture.exe"
        text = (FIXTURE.replace("FX_CALLBACK", fx).replace("FRUSTUM_CALLBACK", frustum).replace("FX_NAME", fx_name)
                .replace("FRUSTUM_NAME", frustum_name))
        (Path(tmp) / "fixture.c").write_text(text, encoding="utf-8")
        for build, ok in ((BUILD_ID, "1"), ("e0f3ccfaf50065ae4ea01eb5aeb13b1a45da3348", "0")):
            subprocess.run([args.cc, "-std=c11", "-DBUILD=\"%s\"" % build, str(Path(tmp) / "fixture.c"),
                            str(ROOT / "host/kirby_wide.c"), "-o", str(exe), "-lm"], check=True)
            # (ratio, aspect, [16:9 exactly]) -> aspect after, p00 at p11 2.1445, the build let through, the register's top half
            for argv, expect in (
                (("2.388889", "0", "x"), "2.3889 0.8977 %s 1234" % ok),   # 21:9 (3440 x 1440): the game's p00 at 21:9
                (("3.555556", "0", "x"), "3.5556 0.6031 %s 1234" % ok),   # 32:9 (5120 x 1440)
                (("1.6", "0", "x"), "1.6000 1.3403 %s 1234" % ok),        # 16:10: narrower
                (("0", "0", "x"), "1.7778 1.2063 %s 1234" % ok),          # a 16:9 screen: the game's
                (("2.388889", "1.3333"), "1.3333 1.6084 %s 1234" % ok),   # a camera of its own aspect: left
                (("2.388889", "1.7800"), "1.7800 1.2048 %s 1234" % ok),   # near 16:9 is not 16:9
            ):
                got = subprocess.run([str(exe), *argv], capture_output=True, text=True, check=True).stdout.strip()
                if got != expect:
                    bad.append("build %.8s, ratio %s aspect %s: %s, expected %s" % (
                        build, argv[0], "16/9" if len(argv) > 2 else argv[1], got, expect))
            # (ratio) -> the sphere beside the 16:9 view seen, a sphere inside it seen
            for ratio, expect in (("3.555556", "1 1"), ("0", "0 1"), ("2.388889", "1 1")):
                got = subprocess.run([str(exe), "frustum", ratio], capture_output=True, text=True,
                                     check=True).stdout.strip()
                if got != expect:
                    bad.append("build %.8s, frustum at ratio %s: %s, expected %s" % (build, ratio, got, expect))
            # (ratio, m00, m11) -> m00, m03, m11 and m13 after: the 0.25 in m03 and the 0.5 in m13 scale with their row
            for argv, expect in (
                (("3.555556", "0.0010416667", "0.0018518519"), "0.000521 0.1250 0.001852 0.5000"),   # 32:9: the 1920 x 1080 ortho, halved
                (("3.555556", "2.537270", "4.510710"), "1.268635 0.1250 4.510710 0.5000"),           # 32:9: the 2.5D layout camera
                (("2.388889", "0.0010416667", "0.0018518519"), "0.000775 0.1860 0.001852 0.5000"),   # 21:9: by 1.7778 / 2.3889
                (("3.555556", "1.268635", "4.510710"), "1.268635 0.2500 4.510710 0.5000"),           # a world camera at the ratio: left
                (("0", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001852 0.5000"),          # a 16:9 screen: left
                # (a picture narrower than 16:9: the second row by the ratio over 16:9, the first left: the whole width)
                (("1.6", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001667 0.4500"),        # 16:10: the ortho, by 0.9
                (("1.6", "2.537270", "4.510710"), "2.537270 0.2500 4.059639 0.4500"),                # 16:10: the 2.5D layout camera
                (("1.333333", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001389 0.3750"),   # 4:3: by 0.75
                (("1.333333", "2.537270", "4.510710"), "2.537270 0.2500 3.383032 0.3750"),           # 4:3: the 2.5D layout camera
                (("1.6", "2.819194", "4.510710"), "2.819194 0.2500 4.510710 0.5000"),                # 16:10: a world camera at the ratio: left
                # (under 1% narrower: left, as the renderer leaves the bars and the covers there: gpu/vk/kirby_wide.h axis)
                (("1.765", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001852 0.5000"),
            ):
                got = subprocess.run([str(exe), "ui", *argv], capture_output=True, text=True, check=True).stdout.strip()
                if got != expect:
                    bad.append("build %.8s, UI at ratio %s, m00 %s: %s, expected %s" % (build, argv[0], argv[1], got, expect))
            # (ratio, m00, m11) -> m00, m03, m11 and m13 after, m02 and m12 (0.5 and 0.75 before: every word of a row is
            # scaled), words changed outside the two rows, words stored (a row's three that are not 0)
            for argv, expect in (
                (("3.555556", "0.0010416667", "0.0018518519"), "0.000521 0.1250 0.001852 0.5000 0.2500 0.7500 0 3"),   # 32:9: the title's sparkles (ortho)
                (("3.555556", "2.537270", "4.510710"), "1.268635 0.1250 4.510710 0.5000 0.2500 0.7500 0 3"),           # 32:9: a deleted file's explosion (2.5D)
                (("2.388889", "0.0010416667", "0.0018518519"), "0.000775 0.1860 0.001852 0.5000 0.3721 0.7500 0 3"),   # 21:9
                (("3.555556", "0.603142", "2.144510"), "0.603142 0.2500 2.144510 0.5000 0.5000 0.7500 0 0"),           # the world's effects, at the ratio: left
                (("0", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001852 0.5000 0.5000 0.7500 0 0"),          # a 16:9 screen: left
                (("1.6", "0.0010416667", "0.0018518519"), "0.001042 0.2500 0.001667 0.4500 0.5000 0.6750 0 3"),        # 16:10: the second row
                (("1.333333", "2.537270", "4.510710"), "2.537270 0.2500 3.383032 0.3750 0.5000 0.5625 0 3"),           # 4:3
            ):
                got = subprocess.run([str(exe), "fx", *argv], capture_output=True, text=True, check=True).stdout.strip()
                if got != expect:
                    bad.append("build %.8s, effect view at ratio %s, m00 %s: %s, expected %s" % (build, argv[0], argv[1], got, expect))
    if bad:
        raise SystemExit("FAIL:\n  " + "\n  ".join(bad))
    print("PASS: 16:9 cameras at 21:9, 32:9 and 16:10, others and a 16:9 screen left; the update levels' frustum as wide;"
          " the UI and the 2D effects' views at their 16:9 shape at 32:9, 21:9, 16:10 and 4:3; 6 sites in the build's table,"
          " none in the shared one")


if __name__ == "__main__":
    main()
