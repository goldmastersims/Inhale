#!/bin/bash
# The Linux AppImage: Inhale Builder's window, its Python, and the release's inhale-builder (packaging/release.sh linux),
# which carries the sources and every build tool, so a player needs no compiler and nothing is downloaded. No game data
# and nothing made from it is in it. AppRun copies inhale-builder out into a version folder before it runs it.
#
#   packaging/linux/deps.sh            (the window's Python, the packer: packaging/linux/docker.sh runs all three)
#   packaging/release.sh linux         -> work/pkg/dist/inhale-builder-<version>-linux-x64
#   packaging/linux/appimage.sh        -> work/pkg/dist/Inhale-x86_64.AppImage
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD
B=$ROOT/work/pkg
DEPS=${DEPS:-$B/linux-deps}
APPDIR=$B/AppDir
VERSION=${INHALE_VERSION:-$(git describe --tags --long --always --match "v[0-9]*" 2>/dev/null || echo dev)}
FULL=$B/dist/inhale-builder-$VERSION-linux-x64
[ -f "$FULL" ] || { echo "appimage.sh: no $FULL (packaging/release.sh linux makes it)" >&2; exit 1; }

rm -rf "$APPDIR"
L=$APPDIR/usr/lib/inhale
T=$APPDIR/usr/share/inhale
mkdir -p "$L" "$T/packaging"
cp "$FULL" "$L/Inhale.x86_64"
chmod 755 "$L/Inhale.x86_64"
printf '%s\n' "$VERSION" > "$L/VERSION"   # (AppRun copies the program again when this changes)
cp -a packaging/gui "$T/packaging/"
cp assets/inhale.png "$T/packaging/gui/inhale.png"
cp -a packaging/licenses "$T/licenses"
cp LICENSE CREDITS.md README.md PROVENANCE.md "$T/"
find "$T" -name __pycache__ -prune -exec rm -rf {} +

# ---- Python, and the AppDir's own files ----
cp -a "$DEPS/python" "$APPDIR/usr/python"
cp packaging/linux/AppRun "$APPDIR/AppRun"
cp packaging/linux/inhale-builder.desktop "$APPDIR/"
cp assets/inhale.png "$APPDIR/inhale-builder.png"
mkdir -p "$APPDIR/usr/share/icons/hicolor/512x512/apps"
cp assets/inhale.png "$APPDIR/usr/share/icons/hicolor/512x512/apps/inhale-builder.png"

OUT=$B/dist/Inhale-x86_64.AppImage
rm -f "$OUT"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$DEPS/appimagetool" --runtime-file "$DEPS/runtime-x86_64" --comp zstd "$APPDIR" "$OUT"
echo "$OUT ($VERSION): $(du -h "$OUT" | cut -f1)"
