"""The release packages' scripts: each shell script parses (bash -n; AppRun with sh -n), and what the installer
(packaging/windows/inhale.nsi) removes or points at is something packaging/windows/build.sh stages: a name build.sh does
not make would leave the uninstaller deleting nothing, or a shortcut pointing nowhere. AppRun runs inhale-builder from
the version folder it copies it into and names it to the window as packaging/gui/places.py reads it, and it drops what
the window drops from the environments it starts. Every scripts/*.py a packaging script or a workflow runs is in the
tree: a sync can take one away (scripts/renhdrum.py, at upstream's 2500534d8 range).

    python -I -B tests/test_packaging_scripts.py
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RUN_ALL_SKIP = {"windows": "needs bash and sh: the scripts run on Linux"}


def staged_names(build_sh):
    """The names build.sh puts at the top of the stage folder $S"""
    names = set()
    m = re.search(r"git ls-files -z -- ([^|]+)\|", build_sh)
    if m:
        names |= set(m.group(1).split())
    names |= set(re.findall(r'"\$S/([\w.-]+)', build_sh))   # (cp ... "$S/gui/", mkdir -p "$S/gui" ...)
    for listed in re.findall(r"extractall\(sys\.argv\[2\], \[([^]]+)\]", build_sh):   # (from RecompLauncher's zip)
        names |= set(re.findall(r"'([\w.-]+)'", listed))
    for line in re.findall(r'^cp -a ((?:"\$DEPS/[\w-]+" )+)"\$S/"', build_sh, re.M):
        names |= set(re.findall(r'\$DEPS/([\w-]+)', line))
    return names


def main():
    failures = []
    apprun = ROOT / "packaging" / "linux" / "AppRun"
    for script in sorted((ROOT / "packaging").rglob("*.sh")) + [apprun]:
        if not script.stat().st_mode & 0o100:   # (docker.sh and the release workflow start them by their path)
            failures.append("%s is not executable" % script.relative_to(ROOT))
        if script == apprun:
            continue
        r = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        if r.returncode:
            failures.append("bash -n %s: %s" % (script.relative_to(ROOT), r.stderr.strip()))
    r = subprocess.run([shutil.which("sh") or "sh", "-n", str(apprun)], capture_output=True, text=True)
    if r.returncode:
        failures.append("sh -n packaging/linux/AppRun: %s" % r.stderr.strip())
    build_sh = (ROOT / "packaging" / "windows" / "build.sh").read_text(encoding="utf-8")
    nsi = (ROOT / "packaging" / "windows" / "inhale.nsi").read_text(encoding="utf-8")
    staged = staged_names(build_sh)
    if not {"python", "gui", "licenses", "Inhale.exe", "recomplauncher.json"} <= staged:
        failures.append("build.sh's stage, as read here, is %s: the check no longer reads it" % sorted(staged))
    # (RemoveOurs: what an update and the uninstaller remove; the folders inhale-builder makes there are asked about)
    ours = nsi[nsi.index("!macro RemoveOurs"):nsi.index("!macroend")]
    removed = re.findall(r'(?:RMDir /r|Delete) "\$INSTDIR\\([\w.-]+)"', ours)
    for name in removed:
        if name not in staged and name != "uninstall.exe":
            failures.append("inhale.nsi removes $INSTDIR\\%s, which build.sh does not stage" % name)
    for name in staged - set(removed):
        failures.append("build.sh stages %s, which inhale.nsi's RemoveOurs leaves behind" % name)
    for path in set(re.findall(r'(?:\$INSTDIR|\$\{STAGE\})\\([\w.-]+\\[\w.\\-]+)', nsi)):
        top, rest = path.split("\\", 1)
        if top not in staged:
            failures.append("inhale.nsi names %s, not under a folder build.sh stages" % path)
        # (the icons are the builder's, assets/inhale.ico and .png: build.sh copies them into gui/)
        elif top == "gui" and not ((ROOT / "assets" / rest) if rest.endswith((".ico", ".png")) else (ROOT / "packaging/gui" / rest)).is_file():
            failures.append("inhale.nsi names gui\\%s, which the tree does not have" % rest)
        elif top == "python" and rest not in ("pythonw.exe", "python.exe"):
            failures.append("inhale.nsi names python\\%s" % rest)
    # (AppRun: the builder copied out of the read-only image into the version folder, and named to the window)
    sys.path.insert(0, str(ROOT / "packaging" / "gui"))
    import places
    run = apprun.read_text(encoding="utf-8")
    if 'export INHALE_BUILDER_PROGRAM="$PROGRAM"' not in run or 'PROGRAM="$VERSION_DIR/Inhale"' not in run:
        failures.append("AppRun does not name its copy of inhale-builder, Inhale, to the window")
    if "Inhale" not in places.NAMES or "INHALE_BUILDER_PROGRAM" not in places.DROP:
        failures.append("places.py no longer reads INHALE_BUILDER_PROGRAM or plays Inhale: AppRun names it so")
    m = re.search(r"\$1 ~ /\^\(([\w|]+)\)/", run)
    if not m or set(m.group(1).split("|")) != set(places.DROP):
        failures.append("AppRun's clean() drops %s, places.DROP %s: the same names" % (m and m.group(1), places.DROP))
    appimage = (ROOT / "packaging" / "linux" / "appimage.sh").read_text(encoding="utf-8")
    if 'cp "$FULL" "$L/Inhale"' not in appimage or "usr/lib/inhale/Inhale" not in run:
        failures.append("appimage.sh and AppRun do not agree where the image carries inhale-builder")
    # (a script a sync took away, which a release or CI job still runs: scripts/renhdrum.py went at upstream 4)
    for named in sorted((ROOT / "packaging").rglob("*.sh")) + [apprun] + sorted((ROOT / ".github").rglob("*.yml")):
        for script in sorted(set(re.findall(r"scripts/[\w./-]+\.py", named.read_text(encoding="utf-8")))):
            if not (ROOT / script).is_file():
                failures.append("%s runs %s, which the tree does not have" % (named.relative_to(ROOT), script))
    for f in failures:
        print("FAIL:", f)
    print("%d names staged, %d failures" % (len(staged), len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
