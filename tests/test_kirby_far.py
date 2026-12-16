"""Far animated objects at the frame rate (game/sites/395fc326.../, game/kirby_sites.c), game-free.

The game sorts each animated object into an update level by its distance to the camera (f_80901dc0: level 1 every
second frame, level 2 one in four). Three branches change, as v3's nx2/kirby_far.py changed their words before the builder
moved to Rust (docs/design.md, "far objects at 30 and 15 updates a second"):

  main+0x8e21a0  b.mi  (past step 1, no step 2: level 1)   never taken   (an allow site whose callback answers 0)
  main+0x8e21f4  b.pl  (not past step 1: near)             always taken  (a branch site whose callback answers 1)
  main+0x8e2180  b.pl  (not past step 2: on to step 1)     always taken  (a branch site whose callback answers 1)

Checked: each site is in the build's own table at that instruction, with that form; the table's words match the game's
branch there (its condition and register fields; the target is masked); its game/sites.def line names a callback of
game/kirby_sites.c that answers so, compiled and called; each has its HOS_SITE_OUTCOME line (a worker thread's branch);
and the shared table, which the other game's build reads, has none of them.

    python -I -B tests/test_kirby_far.py [--cc gcc]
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
# (site, offset in main, the game's word there, the form, the answer)
FAR = (("kirby.farStepOne", 0x8e21a0, 0x54fffa64, "allow", 0),      # b.mi #0x8e20ec
       ("kirby.farNotPastOne", 0x8e21f4, 0x540001a5, "branch", 1),  # b.pl #0x8e2228
       ("kirby.farNotPastTwo", 0x8e2180, 0x54000305, "branch", 1))  # b.pl #0x8e21e0


def word_matches(signature, word):
    """The signature's first word (value/mask, ? nibbles) against the game's word"""
    first = signature.split()[0]
    value, _, mask = first.partition("/")
    if not mask:
        mask = "".join("0" if c == "?" else "f" for c in value)
        value = value.replace("?", "0")
    return word & int(mask, 16) == int(value, 16) & int(mask, 16)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default="gcc")
    args = parser.parse_args()
    bad = []
    defs = {d["name"]: d for d in tomllib.loads((TABLE / "sites.toml").read_text(encoding="utf-8"))["site"]}
    locs = {d["name"]: d for d in tomllib.loads((TABLE / "locations.toml").read_text(encoding="utf-8"))["site"]}
    host = (ROOT / "game/sites.def").read_text(encoding="utf-8")
    engine = {n: fn for _, n, fn in re.findall(r'^HOS_SITE_ENGINE\((\w+), "([^"]+)", (\w+)\)', host, re.M)}
    outcome = set(re.findall(r'^HOS_SITE_OUTCOME\(\w+, "([^"]+)"\)', host, re.M))
    shared = (ROOT / "game/sites/sites.toml").read_text(encoding="utf-8")
    sites_c = (ROOT / "game/kirby_sites.c").read_text(encoding="utf-8")
    calls = []
    for site, off, word, form, answer in FAR:
        d, loc = defs.get(site, {}), locs.get(site, {})
        if d.get("at") != form or d.get("thread") != "worker":
            bad.append("%s: not a worker thread's %s site in the build's table" % (site, form))
        at = int(loc.get("function", "f_0")[2:], 16) + loc.get("offset", 0) - MAIN if loc else None
        if at != off:
            bad.append("%s: at main+%s, expected main+%#x" % (site, "%#x" % at if at is not None else "nowhere", off))
        # (a site with its own signature there: it must fit the game's branch; one `in` another's function borrows it)
        if "signature" in loc and loc.get("signature_offset") == loc.get("offset") and not word_matches(loc["signature"], word):
            bad.append("%s: the signature does not fit the game's word %08x" % (site, word))
        if site not in outcome:
            bad.append("%s: no HOS_SITE_OUTCOME line (it changes the outcome on a worker thread)" % site)
        if '"%s"' % site in shared:
            bad.append("%s: in the shared table, which the other game's build reads" % site)
        if site not in engine:
            bad.append("%s: no HOS_SITE_ENGINE line" % site)
            continue
        calls.append((site, engine[site], answer))
    if bad:
        raise SystemExit("FAIL:\n  " + "\n  ".join(bad))
    fixture = ["#include <stdint.h>", "#include <stdio.h>", "typedef struct { uint64_t x[32]; } Ctx;", "#define A64_NOESC"]
    fixture += sorted({block(sites_c, "int %s(Ctx *A64_NOESC c)" % fn) for _, fn, _ in calls})
    fixture.append("int main(void) { Ctx c = {{0}}; %s return 0; }" % " ".join(
        'printf("%%d\\n", %s(&c));' % fn for _, fn, _ in calls))
    with tempfile.TemporaryDirectory(prefix="kirby-far-") as tmp:
        src, exe = Path(tmp) / "far.c", Path(tmp) / "far.exe"
        src.write_text("\n".join(fixture) + "\n", encoding="utf-8")
        subprocess.run([args.cc, "-std=c11", "-Wall", "-Werror", str(src), "-o", str(exe)], check=True)
        got = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.split()
    for (site, fn, answer), g in zip(calls, got):
        if g != str(answer):
            bad.append("%s: %s answers %s, expected %d" % (site, fn, g, answer))
    if bad:
        raise SystemExit("FAIL:\n  " + "\n  ".join(bad))
    print("PASS: the three distance branches in the build's table at their instructions, as the game's words there;"
          " the allow answered 0, the two branches 1; outcome lines; none in the shared table")


if __name__ == "__main__":
    main()
