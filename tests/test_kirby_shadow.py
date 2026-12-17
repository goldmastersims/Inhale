"""Game-free test of host/kirby_shadow.c: the Shadow resolution row for this game, the console size of the shadow map in
basil/ScnCommon.bin (1400, then the handheld's 980, at 0x173ec40) raised as the file is read: 2800 at level 1, 4096 at
level 2, and left alone at level 0 or a level it does not know, for another file, a read that does not hold the pair
whole, or bytes that are not the ones known. The handheld size is never changed. The sizes in the fixture are the
game's (numbers, no game data).

The level is the row's (game/mods/kirby/mod.toml kirby_shadow_resolution) as the run started, its Auto resolved from
the renderer's memory tier as upstream's shadows mod resolves its own (game's on Minimum and Low, High on Balanced and a
tier not known, Highest from High up); with no settings or no renderer, Auto at a tier not known.

And the source around it: kirby_res.c's read calls it; the row takes a restart (the file is read once), with help and
hints whose sizes are the patch's and whose memory is the map's three targets (a D16 depth and two R16 blur targets,
6 bytes a texel); upstream's Shadow resolution, the shadows mod's, is held back here with its sites.

    python -I tests/test_kirby_shadow.py --cxx clang++
"""
import argparse
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

RUN_ALL_ARGS = ["--cxx", "{cxx}"]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))   # (python -I leaves the check's own folder off the path)
from srccut import block  # noqa: E402

FIXTURE = r'''
#include <assert.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "game/settings_abi.h"
#include "game/settings_caps.h"

void hos_log(const char *fmt, ...) { va_list ap; va_start(ap, fmt); vprintf(fmt, ap); va_end(ap); printf("\n"); }
/* (the settings the run started with and the renderer's status: none until set) */
static LsSettings start;
static LsRendererStatus status;
static int have_start, have_status;
const LsSettings *game_settings_at_start(void) { return have_start ? &start : NULL; }
const LsRendererStatus *rx_status(void) { return have_status ? &status : NULL; }
int kirby_shadow_level(int row, int tier);
int kirby_shadow_patch(const char *guest, int64_t off, uint8_t *buf, uint64_t n, int level);
void kirby_shadow_read(const char *guest, int64_t off, uint8_t *buf, uint64_t n);

#define AT 0x173ec40
static const uint32_t game[2] = {1400, 980};
static uint8_t file[AT + 0x100];
static const char *path = "aoc1:/basil/ScnCommon.bin";

static void fresh(void) { memset(file, 0xab, sizeof file); memcpy(file + AT, game, sizeof game); }
static uint32_t at(int k) { uint32_t v; memcpy(&v, file + AT + 4 * k, 4); return v; }
static int around(void) { return file[AT - 1] == 0xab && file[AT + sizeof game] == 0xab; }
static int same(void) { return !memcmp(file + AT, game, sizeof game) && around(); }

int main(void) {
    /* High and Highest: the console size only, the bytes around stay */
    fresh();
    assert(kirby_shadow_patch(path, 0, file, sizeof file, 1) == 1 && at(0) == 2800 && at(1) == 980 && around());
    fresh();
    assert(kirby_shadow_patch(path, 0, file, sizeof file, 2) == 1 && at(0) == 4096 && at(1) == 980 && around());
    /* a read from further on that holds the pair */
    fresh();
    assert(kirby_shadow_patch(path, AT - 0x10, file + AT - 0x10, 0x20, 2) == 1 && at(0) == 4096);
    /* Game's, and a level this build does not know: left */
    const int keep[] = {0, 3, -1};
    for (unsigned i = 0; i < sizeof keep / sizeof *keep; i++) {
        fresh();
        assert(kirby_shadow_patch(path, 0, file, sizeof file, keep[i]) == 0 && same());
    }
    /* another file; a read that ends inside the pair; one that starts inside it: left */
    fresh();
    assert(kirby_shadow_patch("aoc1:/basil/App.bin", 0, file, sizeof file, 2) == 0 && same());
    assert(kirby_shadow_patch(path, 0, file, AT + 4, 2) == 0 && same());
    assert(kirby_shadow_patch(path, AT + 4, file + AT + 4, 0x10, 2) == 0 && same());
    assert(kirby_shadow_patch(NULL, 0, file, sizeof file, 2) == 0 && same());
    /* bytes that are not the ones known (another version of the file), a console size already larger among them: left */
    fresh();
    file[AT + 4] ^= 1;
    assert(kirby_shadow_patch(path, 0, file, sizeof file, 2) == 0 && at(0) == 1400 && at(1) == (980 ^ 1));
    fresh();
    const uint32_t big = 8192;
    memcpy(file + AT, &big, 4);
    assert(kirby_shadow_patch(path, 0, file, sizeof file, 1) == 0 && at(0) == 8192);
    /* the level: the row's, Auto by the memory tier (1 Minimum ... 5 Ultra, 0 not known) */
    for (int tier = 0; tier <= 5; tier++) {
        assert(kirby_shadow_level(1, tier) == 0 && kirby_shadow_level(2, tier) == 1 && kirby_shadow_level(3, tier) == 2);
        assert(kirby_shadow_level(0, tier) == (tier == 1 || tier == 2 ? 0 : tier >= 4 ? 2 : 1));
    }
    assert(kirby_shadow_level(7, 5) == 2 && kirby_shadow_level(-1, 1) == 0);   /* (another value: Auto's) */
    /* the read's own choice: the row as the run started, Auto with no settings or no renderer */
    have_start = 1, start.kirby_shadow_resolution = 3, have_status = 1, status.memory_tier = 1, fresh();
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(at(0) == 4096 && at(1) == 980);
    start.kirby_shadow_resolution = 1, fresh();
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(same());
    start.kirby_shadow_resolution = 0, status.memory_tier = 5, fresh();
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(at(0) == 4096);
    have_start = 0, fresh();
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(at(0) == 4096);
    have_status = 0, fresh();
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(at(0) == 2800);
    /* another file or another version of it: nothing applied */
    kirby_shadow_read("aoc1:/basil/App.bin", 0, file + 0, 0);
    fresh(), file[AT + 4] ^= 1;
    kirby_shadow_read(path, 0, file, sizeof file);
    assert(at(0) == 1400);
    puts("ok");
    return 0;
}
'''


def check_source():
    # (kirby_res.c's read hook calls it for every read)
    res = block((ROOT / "host/kirby_res.c").read_text(encoding="utf-8"), "void kirby_read_done(")
    assert "kirby_shadow_read(guest, off, buf, n);" in res, "kirby_read_done no longer calls kirby_shadow_read"
    shadow = (ROOT / "host/kirby_shadow.c").read_text(encoding="utf-8")
    assert "s ? s->kirby_shadow_resolution : 0, st ? st->memory_tier : 0" in block(shadow, "void kirby_shadow_read("), \
        "kirby_shadow_read no longer reads the row the run started with and the renderer's memory tier"
    sizes = [int(x) for x in re.search(r"level == 1 \? (\d+) : level == 2 \? (\d+) : 0;", shadow).groups()]
    assert sizes == [2800, 4096], sizes
    # (the row: the kirby mod's, a restart, the game's and the patch's sizes in its hints; the other game's row, the
    # shadows mod's, held back here with its sites)
    rows = tomllib.loads((ROOT / "game/mods/kirby/mod.toml").read_text(encoding="utf-8"))["settings"]
    (row,) = [r for r in rows if r["id"] == "kirby_shadow_resolution"]
    assert row["options"] == ["Auto", "Game's", "High", "Highest"] and row["default"] == 0 and row["restart"], row
    assert "Applies after a restart." in row["help"] and "sun" not in row["help"] and "host" in row["abi"], row
    assert "Highest on 12 GB" in row["hints"][0] and "High on 8 GB" in row["hints"][0], row["hints"][0]
    for size, hint in zip([1400] + sizes, row["hints"][1:]):
        mb = round(size * size * 6 / 1e6)   # (D16 depth + two R16 blur targets, as the pass trace shows them)
        assert "%d pixels a side" % size in hint and "About %d MB" % mb in hint, (size, mb, hint)
    assert (ROOT / "game/mods/shadows/sites.toml").is_file(), "the shadows mod has no sites: its row shows here too"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cxx", default="c++")
    args = parser.parse_args()
    check_source()
    with tempfile.TemporaryDirectory() as tmp:
        test = Path(tmp) / "test.c"
        test.write_text(FIXTURE, encoding="utf-8")
        exe = Path(tmp) / "test"
        # (-x c before each file: g++ 16 takes the second of two .c files as C++ after a single one)
        subprocess.run([args.cxx, "-std=c11", "-Wall", "-Werror", "-I", str(ROOT), "-x", "c", str(ROOT / "host/kirby_shadow.c"), "-x", "c",
                        str(test), "-o", str(exe)], check=True)
        out = subprocess.run([str(exe)], capture_output=True, text=True)
        sys.stdout.write(out.stdout)
        assert out.returncode == 0 and out.stdout.rstrip().endswith("ok"), out.stderr
    print("test_kirby_shadow: ok")


if __name__ == "__main__":
    main()
