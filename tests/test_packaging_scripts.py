"""The release packages' scripts: each shell script parses (bash -n; AppRun with sh -n), and what the installer
(packaging/windows/inhale.nsi) removes or points at is something packaging/windows/build.sh stages: a name build.sh does
not make would leave the uninstaller deleting nothing, or a shortcut pointing nowhere. AppRun runs inhale-builder from
the version folder it copies it into. AppRun, the installer's shortcuts and its last page start inhale-builder on the
profile RecompLauncher's manifest starts it on (packaging/recomplauncher.json, `start`), so the game built from any of
them is the same one. Every scripts/*.py a packaging script or a workflow runs is in the
tree: a sync can take one away (scripts/renhdrum.py, at upstream's 2500534d8 range). release.sh compiles the tree's
shaders before the game's Rust, whose build reads them.

    python -I -B tests/test_packaging_scripts.py
"""
from pathlib import Path
import json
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
    if not {"inhale.ico", "licenses", "Inhale.exe", "recomplauncher.json"} <= staged:
        failures.append("build.sh's stage, as read here, is %s: the check no longer reads it" % sorted(staged))
    # (RemoveOurs: what an update and the uninstaller remove; the folders inhale-builder makes there are asked about)
    ours = nsi[nsi.index("!macro RemoveOurs"):nsi.index("!macroend")]
    removed = re.findall(r'(?:RMDir /r|Delete) "\$INSTDIR\\([\w.-]+)"', ours)
    # (python\ and gui\: the window of earlier versions, which an update takes away)
    for name in removed:
        if name not in staged and name not in ("uninstall.exe", "python", "gui"):
            failures.append("inhale.nsi removes $INSTDIR\\%s, which build.sh does not stage" % name)
    for name in staged - set(removed):
        failures.append("build.sh stages %s, which inhale.nsi's RemoveOurs leaves behind" % name)
    # (the rest of the script: what it installs, starts and points the shortcuts at; builds\ and cache\ are
    # inhale-builder's, asked about)
    rest = nsi.replace(ours, "")
    for top in set(re.findall(r'(?:\$INSTDIR|\$\{STAGE\})\\([\w.-]+)', rest)) - {"uninstall.exe", "builds", "cache"}:
        if top not in staged:
            failures.append("inhale.nsi names %s, which build.sh does not stage" % top)
    # (what starts the game: RecompLauncher's start, its {config} as each place names it)
    manifest = json.loads((ROOT / "packaging" / "recomplauncher.json").read_text(encoding="utf-8"))["start"]
    if manifest["args"] != ["--profile", "{config}/Inhale"] or "Inhale.exe" not in manifest["program"]:
        failures.append("recomplauncher.json starts %s: the check no longer reads it" % manifest)
    want = '"$INSTDIR\\Inhale.exe" \'--profile "$APPDATA\\Inhale"\''
    starts = re.findall(r'^\s*CreateShortcut "[^"]+" (.*?) "\$INSTDIR\\inhale\.ico"$', rest, re.M)
    if len(starts) != 2 or set(starts) != {want}:
        failures.append("inhale.nsi's shortcuts start %s, not %s" % (starts, want))
    if "Exec '\"$INSTDIR\\Inhale.exe\" --profile \"$APPDATA\\Inhale\"'" not in rest:
        failures.append("inhale.nsi's last page does not start Inhale.exe --profile $APPDATA\\Inhale")
    # (AppRun: the builder copied out of the read-only image into the version folder, and started on the profile)
    run = apprun.read_text(encoding="utf-8")
    if 'PROGRAM="$VERSION_DIR/Inhale"' not in run or not run.rstrip().endswith('exec "$PROGRAM" --profile "$CONFIG/Inhale" "$@"'):
        failures.append("AppRun does not end starting its copy of inhale-builder, Inhale, on $CONFIG/Inhale")
    appimage = (ROOT / "packaging" / "linux" / "appimage.sh").read_text(encoding="utf-8")
    if 'cp "$FULL" "$L/Inhale"' not in appimage or "usr/lib/inhale/Inhale" not in run:
        failures.append("appimage.sh and AppRun do not agree where the image carries inhale-builder")
    # (a script a sync took away, which a release or CI job still runs: scripts/renhdrum.py went at upstream 4)
    for named in sorted((ROOT / "packaging").rglob("*.sh")) + [apprun] + sorted((ROOT / ".github").rglob("*.yml")):
        for script in sorted(set(re.findall(r"scripts/[\w./-]+\.py", named.read_text(encoding="utf-8")))):
            if not (ROOT / script).is_file():
                failures.append("%s runs %s, which the tree does not have" % (named.relative_to(ROOT), script))
    # (the game's Rust reads the compiled shaders, gen/shaders: a checkout that has none, as CI's, fails without them)
    lines = [l for l in (ROOT / "packaging" / "release.sh").read_text(encoding="utf-8").splitlines()
             if not l.lstrip().startswith("#")]
    at = lambda text: next((i for i, l in enumerate(lines) if text in l), None)
    gen, rust = at("packaging/gen_shaders.py"), at("inhale_builder.py game-rust")
    if gen is None or rust is None or gen > rust:
        failures.append("release.sh builds the game's Rust (line %s of its code) before it compiles the shaders (%s)"
                        % (rust, gen))
    for f in failures:
        print("FAIL:", f)
    print("%d names staged, %d failures" % (len(staged), len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
