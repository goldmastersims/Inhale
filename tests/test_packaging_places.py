"""Where the builder's window finds inhale-builder and the profile it builds (packaging/gui/places.py): the program by
the names build_driver::play plays by, the AppImage's copy first, then the Windows install's, then a checkout's; the
profile RecompLauncher's {config}/Inhale (packaging/recomplauncher.json), so the window and the launcher build the same
one; and the environment inhale-builder and the game start in has none of the AppImage's or its Python's.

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
        lin = touch(inst / "Inhale.x86_64")
        dev = touch(checkout / "target" / "release" / "inhale-builder")
        copy = touch(appimage / "Inhale.x86_64")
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
    for f in failures:
        print("FAIL:", f)
    print("%d failures" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
