#!/bin/bash
# The Windows installer, made on Linux: packaging/windows/deps.sh, then the install folder staged in work/pkg/win-stage,
# then NSIS (makensis) packs it into work/pkg/dist/Inhale-Setup-x64.exe, and the same folder is zipped into
# work/pkg/dist/Inhale-Windows-x64.zip (RecompLauncher's as well: Inhale.exe and recomplauncher.json at its top). Runs
# in the build image after packaging/release.sh windows: packaging/linux/docker.sh windows runs both.
#
# The install folder (packaging/windows/inhale.nsi copies it whole to %LOCALAPPDATA%\Programs\Inhale), a version folder
# of inhale-builder's (build_driver::play: it builds the game into builds\default and keeps its cache\ beside itself):
#   Inhale.exe  recomplauncher.json   the release's inhale-builder, a windowed program (from RecompLauncher's zip), and
#                                     the launcher's manifest
#   gui\  python\                     Inhale Builder's window (packaging/gui) and its Python, its icon
#   licenses\ LICENSE ...
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD
B=$ROOT/work/pkg
DEPS=${DEPS:-$B/windows-deps}
VERSION=${INHALE_VERSION:-$(git describe --tags --long --always --match "v[0-9]*" 2>/dev/null || echo dev)}
ZIP=$B/dist/inhale-builder-$VERSION-windows-x64-recomplauncher.zip
[ -f "$ZIP" ] || { echo "build.sh: no $ZIP (packaging/release.sh windows makes it)" >&2; exit 1; }
packaging/windows/deps.sh
S=$B/win-stage
rm -rf "$S"
mkdir -p "$S/gui"
git ls-files -z -- LICENSE CREDITS.md README.md PROVENANCE.md | tar --null -T - -cf - | tar -xf - -C "$S"
printf '%s\n' "$VERSION" > "$S/VERSION"
cp -a "$DEPS/python" "$S/"
cp packaging/gui/*.py "$S/gui/"
cp assets/inhale.png assets/inhale.ico "$S/gui/"
cp -a packaging/licenses "$S/licenses"
python3 -I -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2], ['Inhale.exe', 'recomplauncher.json'])" \
    "$ZIP" "$S"
find "$S" -name __pycache__ -prune -exec rm -rf {} +

# ---- the installer ----
NUM=0.0.0
[[ $VERSION =~ ^v([0-9]+\.[0-9]+\.[0-9]+) ]] && NUM=${BASH_REMATCH[1]}
makensis -V2 -DSTAGE="$S" -DVERSION="$VERSION" -DVERNUM="$NUM.0" -DOUT="$B/dist/Inhale-Setup-x64.exe" packaging/windows/inhale.nsi
echo "$B/dist/Inhale-Setup-x64.exe ($VERSION): $(du -h "$B/dist/Inhale-Setup-x64.exe" | cut -f1)"

# ---- the zip: the install folder's contents at its top (no folder around them), sorted, every time stamp the same ----
rm -f "$B/dist/Inhale-Windows-x64.zip"
python3 -I - "$S" "$B/dist/Inhale-Windows-x64.zip" <<'PY'
import os, sys, zipfile
stage, out = sys.argv[1], sys.argv[2]
names = sorted(os.path.relpath(os.path.join(d, f), stage) for d, _, fs in os.walk(stage) for f in fs)
with zipfile.ZipFile(out + ".new", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name in names:
        info = zipfile.ZipInfo(name.replace(os.sep, "/"), (1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (0o100755 if os.access(os.path.join(stage, name), os.X_OK) else 0o100644) << 16
        with open(os.path.join(stage, name), "rb") as f, z.open(info, "w", force_zip64=True) as w:
            while chunk := f.read(1 << 20):
                w.write(chunk)
os.replace(out + ".new", out)
PY
echo "$B/dist/Inhale-Windows-x64.zip ($VERSION): $(du -h "$B/dist/Inhale-Windows-x64.zip" | cut -f1)"
