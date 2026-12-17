"""This game's hook sites as the tests read them (tests/test_kirby_far.py, tests/test_kirby_wide.py): the kirby mod's
table (game/mods/kirby/sites.toml), each row's entry for build 395fc326, and the C callback each site is installed with
at start, followed from game-core's kirby.rs through host-sys's kirby.rs to host/kirby_sites.c."""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = "395fc326"   # (the table's key: the build id's first digits)
TABLE = ROOT / "game/mods/kirby/sites.toml"
SITES_C = ROOT / "host/kirby_sites.c"
SHARED = ROOT / "game/sites/sites.toml"   # (the core's table, which the other game's build reads)


def rows():
    """{site: (its row, its entry for this game's build or {})}"""
    out = {}
    for d in tomllib.loads(TABLE.read_text(encoding="utf-8"))["site"]:
        out[d["name"]] = (d, d.get("builds", {}).get(BUILD, {}))
    return out


def installed():
    """{site: the C function game-core installs for it} (game-core's kirby.rs pairs a site with host-sys's function,
    which kirby_fns! names the C of)"""
    rust = (ROOT / "game/crates/host-sys/src/kirby.rs").read_text(encoding="utf-8")
    c_of = dict(re.findall(r"^\s*(\w+) => (\w+);", rust, re.M))
    core = (ROOT / "game/crates/game-core/src/kirby.rs").read_text(encoding="utf-8")
    return {site: c_of.get(fn) for site, fn in re.findall(r'\("([\w.]+)", c::(\w+)\(\)\)', core)}


def main_offset(entry, main):
    """The entry's instruction as an offset in main (a table's f_<address> is main + the offset), None for none"""
    return int(entry["fn"][2:], 16) + entry.get("offset", 0) - main if entry.get("fn") else None
