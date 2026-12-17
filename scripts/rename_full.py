"""The project's own name through the tree: upstream's name becomes this fork's, in file names and in text.

    python -I scripts/rename_full.py            (what would change: counts, the paths renamed, what is kept)
    python -I scripts/rename_full.py --write    (do it)

The imported files call the project by upstream's name: output files, environment variables, include guards, the
player's texts, the comments. This script maps all of it, case by case (lower, Capital, UPPER), with one rule, so
that it can be run again after every upstream sync and so that scripts/sync_upstream.py can put upstream's files
through the same rule before it merges them (map_path, map_text). A second run changes nothing.

Kept as they are:
  - whole files: the provenance and credit documents, the readme and the design notes (they speak of upstream as
    upstream), the notes for coding agents (AGENTS.md, CLAUDE.md, .claude/: the same), the sync script and this one
    with their test (it has upstream's spellings as its input), everything under third_party/ (each part's tree hash
    is checked, scripts/check_third_party.py), the renderer's own shader sources and their compiled headers (a header
    names the hash of the source it was compiled from, and the name is only in their comments), the script that holds
    the shader text upstream changed in AMD's FSR 3 passes (scripts/shaders.py: those headers are compiled from
    it, and its functions have the name) and the check that cuts those functions out of it by their names
    (tests/test_fsr3fi_hud_mask.py), and the other game's item table with its test (an item of that game has
    the name);
  - the marks `(longshot)`, `(longshot: ...)`, `(longshot-amd)`, `(version 26, longshot)` on upstream's changes to
    the code it took from others and to the renderer's interface: they say whose change it is, and they stay true; and
    such a mark escaped in a check's regular expression, so the check still finds it;
  - the two variables the vendored a64-kit reads by name;
  - upstream's repository, the address of its mod repository's list, the issues and pull requests a comment names,
    and launcher issue references.
Two spans have an answer of their own. The window's application id, which is under upstream's domain (FIXED). And
upstream's tracker where the program shows it or opens it (TRACKER): in a text for the player, which has no
`https://` before it, in a link that starts a string, and in a link that opens a new report. It becomes a host that
never resolves: this fork has no tracker, and its problems are not upstream's to receive.
The Rust workspace's lock file (Cargo.lock) is put back in cargo's order after the rename (sort_lock): the crates with
the name sort under the new one, and a build that runs cargo without --locked would write it again in that order.

A length written after a string that holds the name, as in memcpy(path + n, "<name>_env.txt", 17) or
strstr(line, "] <name> ") ... at + 11), follows the string's new length (LENGTH): the two names are not as long as
each other. So does a Rust slice's end before a byte string in the same statement, as in
&b[..19] != b"<name> running 1\0" or f[0x428..0x433].copy_from_slice(b"<name>\0") (SLICE).

Tracked and untracked files are both covered (ignored ones are not). A tracked file is renamed with `git mv`, which
stages the rename and nothing else. Standard library and git only.
"""
import argparse
import collections
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = "longshot", "inhale"

KEEP_FILES = {"PROVENANCE.md", "gpu/PROVENANCE.md", "host/PROVENANCE.md", "CREDITS.md", "README.md", "CONTRIBUTING.md",
              "AGENTS.md", "CLAUDE.md",
              "docs/design.md", "scripts/sync_upstream.py", "scripts/rename_full.py", "tests/test_sync_rules.py",
              "scripts/shaders.py", "tests/test_fsr3fi_hud_mask.py",
              "game/oot_cheat_items.h", "tests/test_cheat_items.py"}
KEEP_DIRS = ("third_party/", "gpu/vk/shaders/", "gpu/vk/host_shaders/", ".claude/")
# (spans that stay, tried before the name itself at each place)
KEEP_TEXT = [r"\(longshot(?=[):,]| (?!v\d|\{)|-amd\b)",    # the marks on upstream's changes (not a crate's name, nor
             #                                                a program and its version, "(longshot v3.0.9)", "{}")
             r"\(version \d+, longshot\)",                  # the same on a member of the renderer's interface
             r"\\\(version \d+, longshot\\\)",              # that mark in a check's regular expression
             r"LONGSHOT_MINGW", r"LONGSHOT_LIGHT_PASSES",   # read by third_party/a64-kit
             r"longshot_(?:quickjs\.c|qjs_\w+)",            # a file of third_party/quickjs-ng's and its functions: kept
             r"(?i:magicbeandev/longshotmods/raw/branch/main/longshot-repo\.json)",   # upstream's mod repository's list
             r"(?i:magicbeandev/longshot)",                 # upstream's repository and tracker
             r"LongshotLauncher#\d+",                      # an issue of upstream's launcher
             r"(?:Item|Weapon_Range)_Longshot",             # the other game's item of that name (game-core travel.rs),
             r'"Hookshot", "Longshot"', r'"Longshot", "Item_Longshot"',   # and its row and choice (game/mods/cheats)
             r"LongshotHud",                                # the FSR 3 patch's function (gpu/vk/shaders/, kept whole)
             r"Longshot Display",                           # a font's family, as its file names it (builder/crates/ui/fonts)
             r"longshot (?:content [a-z]+(?: [a-z]+)*|ainb schema)(?: \d+)?"]   # a mod file's format line, a hash's
#                                                    seed (game/crates/content: its vectors and players' ids hold them)
# (whole spans with an answer of their own. The window's application id is under upstream's domain, and this fork has
# no domain: a plain name, so the two projects' windows are not taken for one program)
FIXED = {"dev.magicbean.Longshot": "inhale"}
# (upstream's tracker, tried before KEEP_TEXT: with no scheme before it, or with the scheme at a string's start, and
# /issues after it; or with /issues/new after it. `https://.../issues/52` in a comment fits none of them and stays)
UPSTREAM = re.escape("git.magicbean.dev/MagicBeanDev/Longshot")
TRACKER = r"(?:(?<!https://)|(?<=[\"']https://))%s(?=/issues)|%s(?=/issues/new)" % (UPSTREAM, UPSTREAM)
TRACKER_NEW = "tracker.inhale.invalid"
RULE = re.compile("(?P<tracker>%s)|(?P<fixed>%s)|(?P<keep>%s)|(?P<name>longshot|Longshot|LONGSHOT)"
                  % (TRACKER, "|".join(map(re.escape, FIXED)), "|".join(KEEP_TEXT)))
CASES = {OLD: NEW, OLD.capitalize(): NEW.capitalize(), OLD.upper(): NEW.upper()}
# (a string, then in the same statement the first number that ends an argument or a sum before a closing bracket: taken
# for the string's length where it is that length, with or without the end's zero)
LENGTH = re.compile(r'"((?:[^"\\\n]|\\.)*)"([^;"\n]*?[,+]\s*)(\d+)(?=\s*\))')
# (a Rust slice [..n] or [a..n], a and n decimal or hex, then in the same statement a byte string of n - a characters: n
# is taken for its end)
SLICE = re.compile(r'\[(0x[0-9A-Fa-f]+|\d+)?\.\.(0x[0-9A-Fa-f]+|\d+)\]([^;"\n]*?)b"((?:[^"\\\n]|\\.)*)"')


LOCK = "Cargo.lock"


def _version_key(version):
    return [(0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"[.+-]", version)]


def _dependency_key(line):
    """A lock's dependency entry, `"name"` or `"name version"` or `"name version (source)"`: by name, then version"""
    words = line.strip().rstrip(",").strip('"').split(" ")
    return words[0], _version_key(words[1]) if len(words) > 1 else []


def sort_lock(text):
    """A Cargo.lock's packages sorted as cargo writes them, by name then version, and each one's dependencies the same"""
    head, *blocks = text.split("\n[[package]]\n")

    def dependencies(m):
        entries = sorted((line for line in m.group(2).split("\n") if line.strip()), key=_dependency_key)
        return m.group(1) + "\n".join(entries) + "\n" + m.group(3)

    def package_key(block):
        name = re.search(r'^name = "([^"]*)"', block, re.M)
        version = re.search(r'^version = "([^"]*)"', block, re.M)
        return (name.group(1) if name else "", _version_key(version.group(1)) if version else [])
    blocks = sorted((re.sub(r"(dependencies = \[\n)(.*?\n)(\])", dependencies, b, flags=re.S) for b in blocks),
                    key=package_key)
    return "\n[[package]]\n".join([head] + blocks)


def kept_file(path):
    """path: relative to the root, with /"""
    return path in KEEP_FILES or path.startswith(KEEP_DIRS)


def map_text(text, count=None):
    """count: a Counter that takes 'renamed' and each kept span"""
    def one(m):
        if m.group("tracker"):
            if count is not None:
                count["renamed"] += 1
            return TRACKER_NEW
        if m.group("fixed"):
            if count is not None:
                count["renamed"] += 1
            return FIXED[m.group("fixed")]
        if m.group("keep"):
            if count is not None:
                count[m.group("keep")] += 1
            return m.group(0)
        if count is not None:
            count["renamed"] += 1
        return CASES[m.group("name")]
    def length(m):
        old, new = m.group(1), RULE.sub(one_quiet, m.group(1))
        chars = len(re.sub(r"\\.", "x", old))   # (an escape is one character: none of these strings has a longer one)
        if new == old or int(m.group(3)) not in (chars, chars + 1):
            return m.group(0)
        if count is not None:
            count["a length after a string"] += 1
        return '"%s"%s%d' % (old, m.group(2), int(m.group(3)) - (len(old) - len(new)))

    def slice_end(m):
        old, new = m.group(4), RULE.sub(one_quiet, m.group(4))
        start, end = int(m.group(1) or "0", 0), int(m.group(2), 0)
        if new == old or end - start != len(re.sub(r"\\.", "x", old)):
            return m.group(0)
        if count is not None:
            count["a length after a string"] += 1
        end -= len(old) - len(new)
        written = m.group(2)
        if written.startswith("0x"):
            written = "0x%x" % end if written[2:] == written[2:].lower() else "0x%X" % end
        else:
            written = "%d" % end
        return '[%s..%s]%sb"%s"' % (m.group(1) or "", written, m.group(3), old)

    def one_quiet(m):
        if m.group("keep"):
            return m.group(0)
        return TRACKER_NEW if m.group("tracker") else FIXED.get(m.group(0)) or CASES[m.group("name")]
    return RULE.sub(one, SLICE.sub(slice_end, LENGTH.sub(length, text)))


def map_path(path):
    """The path a file has after the rename (only the name itself is mapped: no kept span fits a file name)"""
    return path if kept_file(path) else map_text(path)


def map_bytes(path, data):
    """A file's content after the rename; the same bytes for a kept file and for one that is not UTF-8 text"""
    if kept_file(path) or b"\0" in data:
        return data
    try:
        text = map_text(data.decode("utf-8"))
    except UnicodeDecodeError:
        return data
    return (sort_lock(text) if path == LOCK else text).encode("utf-8")


def git_files(*args):
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", *args], stdout=subprocess.PIPE, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true", help="change the files (without it: only say what would change)")
    a = p.parse_args()

    tracked = set(git_files())
    count = collections.Counter()
    changed, moved, not_text = [], [], []
    for path in sorted(tracked | set(git_files("-o", "--exclude-standard"))):
        full = os.path.join(ROOT, path)
        if kept_file(path) or os.path.islink(full) or not os.path.isfile(full):
            continue
        with open(full, "rb") as f:
            data = f.read()
        if RULE.search(path) or re.search(OLD.encode(), data, re.I) or path == LOCK:
            try:
                text = None if b"\0" in data else data.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            if text is None:
                if re.search(OLD.encode(), data, re.I):
                    not_text.append(path)
            else:
                new = map_text(text, count)
                new = (sort_lock(new) if path == LOCK else new).encode("utf-8")
                if new != data:
                    changed.append(path)
                    if a.write:
                        with open(full, "wb") as f:
                            f.write(new)
            if map_path(path) != path:
                moved.append((path, map_path(path)))
    for old, new in moved:
        if a.write:
            if os.path.exists(os.path.join(ROOT, new)):
                sys.exit("%s is in the way of %s" % (new, old))
            # (a folder with the name, as builder/crates/<name>-builder/: git mv makes no folder)
            os.makedirs(os.path.dirname(os.path.join(ROOT, new)), exist_ok=True)
            if old in tracked:
                subprocess.run(["git", "-C", ROOT, "mv", old, new], check=True)
            else:
                os.rename(os.path.join(ROOT, old), os.path.join(ROOT, new))
        print("  %s -> %s" % (old, new))
    for path in not_text:
        print("  not text, left as it is: %s" % path)
    for span, n in sorted(count.items()):
        if span != "renamed":
            print("  kept %5d  %s" % (n, span))
    print("%s: %d places in %d files, %d files renamed" % ("renamed" if a.write else "to rename (--write does it)",
                                                            count["renamed"], len(changed), len(moved)))


if __name__ == "__main__":
    main()
