"""Where the builder's window finds inhale-builder and the profile it builds (packaging/gui/places.py): the program by
the names build_driver::play plays by, the AppImage's copy first, then the Windows install's, then a checkout's; the
profile RecompLauncher's {config}/Inhale (packaging/recomplauncher.json), so the window and the launcher build the same
one; the environment inhale-builder and the game start in has none of the AppImage's or its Python's; and a v0.8 game
folder's saves are copied into the profile as build_driver::play::carry_saves copies the others: once, into a profile
with no saves, the settings only when the profile has none, the old ones kept.

    python -I -B tests/test_packaging_places.py
"""
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging" / "gui"))
import places  # noqa: E402


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return str(path)


def main():
    failures = []
    play = (ROOT / "builder" / "crates" / "build-driver" / "src" / "play.rs").read_text(encoding="utf-8")
    names = re.search(r"pub const NAMES: \[&str; 2\] = \[([^\]]*)\];", play)
    if not names or tuple(re.findall(r'"([^"]+)"', names.group(1))) != places.NAMES:
        failures.append("build_driver::play::NAMES is not places.NAMES %s" % (places.NAMES,))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        inst, checkout, appimage = d / "Inhale", d / "checkout", d / "data" / "Inhale"
        win = touch(inst / "Inhale.exe")
        lin = touch(inst / "Inhale")
        dev = touch(checkout / "target" / "release" / "inhale-builder")
        copy = touch(appimage / "Inhale")
        cases = [
            (places.program({}, str(inst), windows=True), win, "the Windows install's"),
            (places.program({}, str(inst), windows=False), lin, "a version folder's on Linux"),
            (places.program({}, str(checkout), windows=False), dev, "a checkout's"),
            (places.program({"INHALE_BUILDER_PROGRAM": copy}, str(checkout), windows=False), copy, "the AppImage's copy"),
            (places.program({"INHALE_BUILDER_PROGRAM": str(d / "gone")}, str(inst), windows=False), None, "a copy gone"),
            (places.program({}, str(d), windows=False), None, "none"),
        ]
        for got, want, what in cases:
            if got != want:
                failures.append("program, %s: %s, expected %s" % (what, got, want))
    profiles = [
        (places.profile({"APPDATA": r"C:\Users\p\AppData\Roaming"}, windows=True),
         os.path.join(r"C:\Users\p\AppData\Roaming", "Inhale")),
        (places.profile({"XDG_CONFIG_HOME": "/x/config", "HOME": "/home/p"}, windows=False), os.path.join("/x/config", "Inhale")),
        (places.profile({"XDG_CONFIG_HOME": "relative", "HOME": "/home/p"}, windows=False), os.path.join("/home/p", ".config", "Inhale")),
        (places.profile({"HOME": "/home/p"}, windows=False), os.path.join("/home/p", ".config", "Inhale")),
    ]
    for got, want in profiles:
        if got != want:
            failures.append("profile: %s, expected %s" % (got, want))
    manifest = json.loads((ROOT / "packaging" / "recomplauncher.json").read_text(encoding="utf-8"))
    if manifest["start"]["args"] != ["--profile", "{config}/Inhale"]:
        failures.append("recomplauncher.json plays another profile than {config}/Inhale: places.profile follows it")
    dirty = {"APPDIR": "/a", "APPIMAGE": "/a.AppImage", "LD_LIBRARY_PATH": "/a/lib", "PYTHONHOME": "/p", "PYTHONUTF8": "1",
             "ARGV0": "x", "OWD": "/", "TCL_LIBRARY": "/t", "TK_LIBRARY": "/k", "INHALE_BUILDER_PROGRAM": "/c",
             "HOME": "/home/p", "DISPLAY": ":0", "PATH": "/usr/bin"}
    clean = places.env(dirty)
    if clean != {"HOME": "/home/p", "DISPLAY": ":0", "PATH": "/usr/bin"}:
        failures.append("env keeps %s" % sorted(set(clean) - {"HOME", "DISPLAY", "PATH"}))
    launcher_profile = (ROOT / "builder" / "crates" / "launcher-profile" / "src" / "lib.rs").read_text(encoding="utf-8")
    for name, value in (("SAVES", places.SAVES), ("SETTINGS_DIR", places.SETTINGS_DIR), ("SETTINGS", places.SETTINGS),
                        ("SETTINGS_OLD", places.SETTINGS_OLD)):
        if 'pub const %s: &str = "%s";' % (name, value) not in launcher_profile:
            failures.append("launcher_profile::%s is not places.%s %r" % (name, name, value))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        user, prof = d / "Games" / "Inhale" / "user", d / "profile"
        if places.carry_saves(str(prof), str(user)) or prof.exists():
            failures.append("carry_saves: no old saves, yet something was made")
        (user / "save" / "0000").mkdir(parents=True)
        (user / "save" / "0000" / "file").write_bytes(b"slot")
        (user / "inhale_options.ini").write_bytes(b"dlss=1\n")
        (user / "recordings").mkdir()
        if not places.carry_saves(str(prof), str(user)):
            failures.append("carry_saves: the old saves were not copied")
        elif (prof / "saves" / "save" / "0000" / "file").read_bytes() != b"slot" or \
                (prof / "settings" / "settings.ini").read_bytes() != b"dlss=1\n":
            failures.append("carry_saves: the save or the settings are not in the profile's saves/save and settings/settings.ini")
        if sorted(os.listdir(prof / "saves")) != ["save"] or sorted(os.listdir(prof)) != ["saves", "settings"]:
            failures.append("carry_saves: the profile holds %s, %s" % (os.listdir(prof), os.listdir(prof / "saves")))
        if not (user / "save" / "0000" / "file").is_file():
            failures.append("carry_saves: the old save was not kept")
        (user / "save" / "0000" / "file").write_bytes(b"newer")
        if places.carry_saves(str(prof), str(user)) or (prof / "saves" / "save" / "0000" / "file").read_bytes() != b"slot":
            failures.append("carry_saves: a profile with saves got the old ones again")
        kept = d / "kept"
        kept.mkdir()
        (kept / "settings").mkdir()
        (kept / "settings" / "settings.toml").write_bytes(b"own\n")
        if not places.carry_saves(str(kept), str(user)) or (kept / "settings" / "settings.ini").exists():
            failures.append("carry_saves: a profile with its own settings got the old ones")
    for f in failures:
        print("FAIL:", f)
    print("%d failures" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
