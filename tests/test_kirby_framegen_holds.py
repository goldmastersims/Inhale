"""Game-free test that frame generation makes its frames in this game (issues #68, #69).

Upstream's rule (#3343, gpu/vk/vk_framegen.cpp fg_holds) holds every frame generation maker (DLSS FG, FSR 3.1's frame
interpolation, the built-in one; Auto and fixed multipliers) while vk_temporal.cpp's temporal_scene_now() says no 3D scene
was drawn in this frame or the two before. temporal_scene_now() is told by the game's request for its gameplay upscale, as
the other game makes it. This game asks for its upscale only when its scene is drawn under 720 lines (gpu/vk/kirby_upscale.h);
at its full size it never does, so frame generation held in all of the game: the FPS counter and RTSS showed 60 at a
fixed 2x where v0.8 showed 120. vk_dlss.cpp's dlss_fg_holds reads the same signal: with DLSS FG chosen beside a temporal
Upscaler, every set DLSS-G made none for was held too (DLSS FG paused), not left to the other makers.

This checks, with no game and no GPU, fg_holds, dlss_fg_holds, temporal_scene_now and temporal_note_scene, and
menu_oot_rows and kirby_option_set (gpu/vk/settings/kirby_settings.cpp), cut out by their text, DLSS FG asked for beside
a temporal Upscaler and DLSS-G short of its inputs (FG_SKIP_INPUTS):
- with this game (the host's HOS_OPT_OOT_GAME 0), neither holds, with no gameplay upscale asked for in 200 frames;
- with the other game, as upstream's: both hold with no 3D scene, let go for the frame of a gameplay upscale and the two
  after, hold again on the third; and both hold before the host says which game runs;
- framegen_record takes both of its holds (Auto's and a fixed multiplier's) from fg_holds, and reads temporal_scene_now
  nowhere else, so the hold above is the one it runs.
tests/test_framegen_holds_2d.py checks framegen_record itself under upstream's rule.

    python -I -B tests/test_kirby_framegen_holds.py --cxx clang++
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # (python -I leaves the check's own folder off the path)
from srccut import block   # noqa: E402

RUN_ALL_ARGS = ["--cxx", "{cxx}"]

ROOT = Path(__file__).resolve().parents[1]
VK = ROOT / "gpu" / "vk"

HARNESS = r'''
#include <atomic>
#include <cstdint>
#include <cstdio>
enum { HOS_OPT_OOT_GAME = 1000 };
struct { int hdr = 0; } opts;
std::atomic<int> other_game{-1};
struct State { std::atomic<uint64_t> asked_frame{0}; };
State& st() { static State s; return s; }
uint64_t frame_no = 0;
uint64_t texture_frame_no() { return frame_no; }
enum { FG_SKIP_NONE, FG_SKIP_INPUTS = 5 };
std::atomic<int> fg_skip{FG_SKIP_INPUTS};   // (DLSS-G made none for want of its inputs)
bool fg_asked() { return true; }            // (DLSS FG by NGX)
bool temporal_wanted() { return true; }     // (a temporal Upscaler chosen)
/* TEMPORAL */
/* KIRBY */
/* HOLDS */
#define CHECK(x, what) do { if (!(x)) { printf("FAIL: frame %llu: %s\n", (unsigned long long)frame_no, what); return 1; } } while (0)
int main() {
    frame_no = 100;
    CHECK(fg_holds() && dlss_fg_holds(), "before the host says which game runs, no 3D scene: upstream's holds");
    kirby_option_set(HOS_OPT_OOT_GAME, 0);
    for (; frame_no < 300; frame_no++) {
        CHECK(!fg_holds(), "this game, no gameplay upscale asked for: frame generation held, no made frames (issues #68, #69)");
        CHECK(!dlss_fg_holds(), "this game, no gameplay upscale asked for: DLSS FG paused, the other makers held (issue #68)");
    }
    other_game = -1;
    kirby_option_set(HOS_OPT_OOT_GAME, 1);
    CHECK(fg_holds() && dlss_fg_holds(), "the other game, no 3D scene: not held");
    temporal_note_scene();
    for (int k = 0; k <= 2; k++, frame_no++)
        CHECK(!fg_holds() && !dlss_fg_holds(), "the other game, a gameplay upscale in this frame or the two before: held");
    CHECK(fg_holds() && dlss_fg_holds(), "the other game, three frames after its gameplay upscale: not held");
    return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cxx", default="c++")
    args = parser.parse_args()
    framegen = (VK / "vk_framegen.cpp").read_text(encoding="utf-8")
    temporal = (VK / "vk_temporal.cpp").read_text(encoding="utf-8")
    kirby = (VK / "settings" / "kirby_settings.cpp").read_text(encoding="utf-8")
    dlss = (VK / "vk_dlss.cpp").read_text(encoding="utf-8")

    record = block(framegen, "bool framegen_record(")
    calls = len(re.findall(r"\bfg_holds\(\)", record))   # (not dlss_fg_holds: DLSS FG's own label, as in v0.8)
    if calls != 2 or "temporal_scene_now" in record:
        sys.exit("FAIL: framegen_record no longer takes Auto's and a fixed multiplier's holds from fg_holds alone "
                 "(%d calls, temporal_scene_now read: %s)" % (calls, "temporal_scene_now" in record))

    source = (HARNESS
              .replace("/* TEMPORAL */", block(temporal, "bool temporal_scene_now() {") + "\n" +
                       block(temporal, "void temporal_note_scene() {"))
              .replace("/* KIRBY */", block(kirby, "bool menu_oot_rows() {") + "\n" +
                       block(kirby, "bool kirby_option_set(int id, int value) {"))
              .replace("/* HOLDS */", block(framegen, "bool fg_holds() {") + "\n" +
                       block(dlss, "bool dlss_fg_holds() {", unique=False)))
    with tempfile.TemporaryDirectory(prefix="kirby-framegen-holds-") as tmp:
        src, exe = Path(tmp) / "holds.cpp", Path(tmp) / "holds"
        src.write_text(source, encoding="utf-8")
        subprocess.run([args.cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(exe)], check=True)
        r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        sys.exit(r.stdout.strip() + r.stderr)
    print("PASS: frame generation and DLSS FG are not held in this game without a gameplay upscale; the other game's "
          "holds as upstream's")


if __name__ == "__main__":
    main()
