"""The two rules a sync with Longshot stands on (scripts/rename_full.py, scripts/sync_upstream.py), on texts and lists
made here: no clone of Longshot, no game.

  - the tracker: Longshot's tracker becomes this fork's host in a text shown to the player, in a link that starts a
    string and in a link that opens a new report, and stays in a comment that names an issue or a pull request;
    a second pass changes nothing;
  - a folder with the name (builder/crates/<name>-builder/ since Longshot 4) is renamed with its files, in a scratch
    repository with a copy of the script, and a second run there finds nothing;
  - the marks on Longshot's changes stay, with a version before the name too, and so does the text of a file kept
    whole (the script that holds the shader text its compiled headers are checked against), and a check's regular
    expression for a mark;
  - what a sync applies: a file of the other game (oot_*) is taken like any file, new or changed, and a file Longshot
    removed and this fork changed is not, nor a change to a file not tracked here;
  - the paths a sync takes: Longshot 4's builder, game side and Rust workspace, and none of its brand art or the
    other game's assets;
  - the Rust workspace's lock file put back in cargo's order after the rename (packages and dependencies, versions by
    number).

    python -I -B tests/test_sync_rules.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rename_full  # noqa: E402
import sync_upstream  # noqa: E402

UP = "git.magicbean.dev/MagicBeanDev/Longshot"
NEW = "tracker.inhale.invalid"
# (a text of Longshot, the same text here)
TEXTS = [
    # shown to the player: no scheme
    ('"To send it, open %s/issues, choose New issue"' % UP, '"To send it, open %s/issues, choose New issue"' % NEW),
    ('{"Open %s/issues/14 and attach", "Abra %s/issues/14 e anexe"},' % (UP, UP),
     '{"Open %s/issues/14 and attach", "Abra %s/issues/14 e anexe"},' % (NEW, NEW)),
    # a link that starts a string
    ('kIssueUrl = "https://%s/issues/14";' % UP, 'kIssueUrl = "https://%s/issues/14";' % NEW),
    ('ISSUE_URL = "https://%s/issues/%%d" %% ISSUE' % UP, 'ISSUE_URL = "https://%s/issues/%%d" %% ISSUE' % NEW),
    ("URL = 'https://%s/issues/14'" % UP, "URL = 'https://%s/issues/14'" % NEW),
    # a link that opens a new report, wherever it is
    ('#define FORM "https://%s/issues/new?template=a.yml"' % UP, '#define FORM "https://%s/issues/new?template=a.yml"' % NEW),
    ('"Report it: https://%s/issues/new/choose"' % UP, '"Report it: https://%s/issues/new/choose"' % NEW),
    # named in a comment: stays
    ("/// ice and snow (https://%s/issues/123," % UP, "/// ice and snow (https://%s/issues/123," % UP),
    ("// review of https://%s/pulls/9, finding 4" % UP, "// review of https://%s/pulls/9, finding 4" % UP),
    ('"see https://%s/issues/52"' % UP, '"see https://%s/issues/52"' % UP),
    # the repository itself: stays
    ("upstream: https://%s.git" % UP, "upstream: https://%s.git" % UP),
    ('REMOTE = "%s"' % UP.lower(), 'REMOTE = "%s"' % UP.lower()),
    # upstream's mod repository's list, a real address: whole (a repository list elsewhere follows the rename)
    ('url: "https://git.magicbean.dev/MagicBeanDev/LongshotMods/raw/branch/main/longshot-repo.json",',
     'url: "https://git.magicbean.dev/MagicBeanDev/LongshotMods/raw/branch/main/longshot-repo.json",'),
    ('"https://site.example/longshot-repo.json"', '"https://site.example/inhale-repo.json"'),
    # the name beside it is still renamed, and a length after a string follows the string
    ('longshot_log("Open %s/issues");' % UP, 'inhale_log("Open %s/issues");' % NEW),
    ('memcpy(p, "%s/issues", %d)' % (UP, len(UP) + 7), 'memcpy(p, "%s/issues", %d)' % (NEW, len(NEW) + 7)),
    # and a Rust slice's end before a byte string of that length (crash/src/store.rs reads the run's marker so)
    (r'if &b[..19] != b"Longshot running 1\0" {', r'if &b[..17] != b"Inhale running 1\0" {'),
    (r'b[..19].copy_from_slice(b"Longshot running 1\0");', r'b[..17].copy_from_slice(b"Inhale running 1\0");'),
    # with a start, in hex (build-driver/src/sources.rs writes a PE string table so), and not when it is not the length
    (r'f[0x428..0x431].copy_from_slice(b"longshot\0");', r'f[0x428..0x42f].copy_from_slice(b"inhale\0");'),
    (r'f[3..12].copy_from_slice(b"longshot\0");', r'f[3..10].copy_from_slice(b"inhale\0");'),
    (r'f[0..12].copy_from_slice(b"longshot\0");', r'f[0..12].copy_from_slice(b"inhale\0");'),
    # the other game's item of that name keeps it, in the save's names and in the cheats mod's choice and row
    ('    "Item_Longshot",', '    "Item_Longshot",'),
    ('    "Weapon_Range_Longshot",', '    "Weapon_Range_Longshot",'),
    ('options = ["None", "Hookshot", "Longshot"]', 'options = ["None", "Hookshot", "Longshot"]'),
    ('      ["Longshot", "Item_Longshot", "have"],', '      ["Longshot", "Item_Longshot", "have"],'),
    ('options = ["Game\'s", "Longshot"]', 'options = ["Game\'s", "Inhale"]'),
    # the shaders' text is kept whole (KEEP_DIRS), and so is a name of it where a check reads it
    ('matches("FfxBoolean LongshotHud(").count()', 'matches("FfxBoolean LongshotHud(").count()'),
    # a font's family name is the one its file holds, which the windows and the UI ask for by name; its file's is renamed
    ('out property <string> display: "Longshot Display";', 'out property <string> display: "Longshot Display";'),
    ('const LONGSHOT_DISPLAY: &[u8] = include_bytes!("fonts/LongshotDisplay-Black.ttf");',
     'const INHALE_DISPLAY: &[u8] = include_bytes!("fonts/InhaleDisplay-Black.ttf");'),
    # a mod file's format line is the format's, whoever reads it, and a hash's seed the hash's (content's vectors)
    ('let h = fnv64_part(0xcbf2_9ce4_8422_2325, b"longshot content place");',
     'let h = fnv64_part(0xcbf2_9ce4_8422_2325, b"longshot content place");'),
    ('const SCHEMA_HEAD: &str = "longshot ainb schema 1\\n";', 'const SCHEMA_HEAD: &str = "longshot ainb schema 1\\n";'),
    ('if lines.next()?? != "longshot content pack 1" {', 'if lines.next()?? != "longshot content pack 1" {'),
    # a file of third_party/ named after Longshot keeps its name where it is named; the library built from it does not
    ('for file in ["longshot_quickjs.c", "libregexp.c"] {', 'for file in ["longshot_quickjs.c", "libregexp.c"] {'),
    ('build.compile("longshot_quickjs");', 'build.compile("inhale_quickjs");'),
    ("pub fn longshot_qjs_poll_soon(ctx: *mut JSContext);", "pub fn longshot_qjs_poll_soon(ctx: *mut JSContext);"),
    # the marks on Longshot's changes: they say whose change it is
    ("/* (longshot) the Longshot log */", "/* (longshot) the Inhale log */"),
    ("// (longshot-amd) a second scratch", "// (longshot-amd) a second scratch"),
    # nor a program's name and its version in brackets (build-driver's bug report names a log's)
    ('"inhale_log.1.txt: the run before\'s log (longshot v3.0.9)",', '"inhale_log.1.txt: the run before\'s log (inhale v3.0.9)",'),
    ('logs_text += &format!(" (longshot {})", last.version);', 'logs_text += &format!(" (inhale {})", last.version);'),
    # a crate's name in brackets is not a mark
    ("carries them (longshot-builder dev release)", "carries them (inhale-builder dev release)"),
    ("/* (version 26, longshot) asked by longshot_ctl */", "/* (version 26, longshot) asked by inhale_ctl */"),
    # a check's regular expression for that mark: the check reads the mark as it stays
    (r're.search(r"\(\*ask\)\(\);\n    /\* \(version 42, longshot\)", longshot_api)',
     r're.search(r"\(\*ask\)\(\);\n    /\* \(version 42, longshot\)", inhale_api)'),
]


def folder_rename():
    """--write on a tracked file under a folder with the name: git mv makes no folder, so the script makes it"""
    with tempfile.TemporaryDirectory() as tmp:
        os.mkdir(os.path.join(tmp, "scripts"))
        shutil.copy(os.path.join(ROOT, "scripts", "rename_full.py"), os.path.join(tmp, "scripts"))
        os.makedirs(os.path.join(tmp, "crates", "longshot-builder"))
        with open(os.path.join(tmp, "crates", "longshot-builder", "Cargo.toml"), "w") as f:
            f.write('name = "longshot-builder"\n')
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "add", "-A"], check=True)
        run = [sys.executable, "-I", os.path.join(tmp, "scripts", "rename_full.py")]
        out = subprocess.run(run + ["--write"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert out.returncode == 0, out.stdout
        with open(os.path.join(tmp, "crates", "inhale-builder", "Cargo.toml")) as f:
            assert f.read() == 'name = "inhale-builder"\n'
        again = subprocess.run(run, stdout=subprocess.PIPE, text=True, check=True).stdout
        assert again.rstrip().endswith(": 0 places in 0 files, 0 files renamed"), again


def main():
    for old, new in TEXTS:
        got = rename_full.map_text(old)
        assert got == new, "%r\n  became   %r\n  expected %r" % (old, got, new)
        assert rename_full.map_text(got) == got, "a second pass changed %r" % got

    # (a kept file: this text is compiled into a header under gpu/vk/shaders/, which is kept too)
    shader = b'"FfxBoolean LongshotSame(FfxInt32x2 iPx)\\n"'
    assert rename_full.map_bytes("scripts/shaders.py", shader) == shader
    assert rename_full.map_bytes("scripts/ffx_sdk.py", shader) == shader.replace(b"Longshot", b"Inhale")

    tracked = {"nx2/lift.py", "nx2/oot_shadow.py", "host/oot_fov.c", "scripts/inhale_ctl.py"}
    changes = [("A", "nx2/oot_new.py"), ("M", "nx2/oot_shadow.py"), ("D", "host/oot_fov.c"), ("M", "nx2/oot_patches.py"),
               ("M", "scripts/longshot_ctl.py"), ("M", "scripts/forge.py"), ("M", "nx2/lift.py")]
    take, skip = sync_upstream.split(changes, tracked)
    assert take == ["nx2/oot_new.py", "nx2/oot_shadow.py", "host/oot_fov.c", "scripts/longshot_ctl.py", "nx2/lift.py"], take
    assert skip == [("nx2/oot_patches.py", "not tracked here"), ("scripts/forge.py", "not tracked here")], skip
    # (a file Longshot removed and this fork changed: a removal git cannot apply stops the whole apply, so it is left
    # out and listed; one removed with no change here is applied)
    take, skip = sync_upstream.split([("D", "host/oot_fov.c"), ("D", "nx2/lift.py")], tracked, {"nx2/lift.py"})
    assert take == ["host/oot_fov.c"], take
    assert skip == [("nx2/lift.py", "removed in Longshot, changed here")], skip

    # (the paths a sync takes: Longshot 4's Rust trees, and none of its brand art or the other game's assets)
    def taken(path):
        return any(path == p or path.startswith(p + "/") for p in sync_upstream.PATHS)
    for path in ("builder/crates/sites/src/lib.rs", "game/mods/fog/sites.toml", "longshot-rs/Cargo.toml", "Cargo.lock",
                 ".cargo/config.toml", "tools.lock", "assets/addresses.ini"):
        assert taken(path), "a sync does not take %s" % path
    for path in ("assets/longshot.png", "assets/longshot.ico", "assets/branding/longshot-hero.png",
                 "assets/pipeline_states/README.md", "assets/profiles/guest.profile.xz", "assets/saves/a.sav"):
        assert not taken(path), "a sync takes %s" % path
    # (the lock file back in cargo's order: a crate with the name sorts under the new one, and its dependencies too)
    lock = ('version = 4\n\n[[package]]\nname = "image"\nversion = "0.10.0"\n\n[[package]]\nname = "image"\n'
            'version = "0.9.1"\n\n[[package]]\nname = "longshot-builder"\nversion = "0.1.0"\ndependencies = [\n'
            ' "image 0.10.0",\n "image 0.9.1",\n "longshot-game",\n "lz4",\n]\n\n[[package]]\nname = "longshot-game"\n'
            'version = "0.1.0"\n\n[[package]]\nname = "lz4"\nversion = "1.0.0"\n')
    want = ('version = 4\n\n[[package]]\nname = "image"\nversion = "0.9.1"\n\n[[package]]\nname = "image"\n'
            'version = "0.10.0"\n\n[[package]]\nname = "inhale-builder"\nversion = "0.1.0"\ndependencies = [\n'
            ' "image 0.9.1",\n "image 0.10.0",\n "inhale-game",\n "lz4",\n]\n\n[[package]]\nname = "inhale-game"\n'
            'version = "0.1.0"\n\n[[package]]\nname = "lz4"\nversion = "1.0.0"\n')
    got = rename_full.map_bytes("Cargo.lock", lock.encode()).decode()
    assert got == want, got
    assert rename_full.map_bytes("Cargo.lock", got.encode()).decode() == want
    assert rename_full.map_bytes("game/x.lock", lock.encode()).decode() == rename_full.map_text(lock)   # (that file alone)
    folder_rename()
    print("sync rules: %d texts through the rename, twice; what a sync applies; the paths it takes; the lock file's order; a folder renamed" % len(TEXTS))


if __name__ == "__main__":
    main()
