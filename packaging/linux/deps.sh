#!/bin/bash
# What the Linux AppImage carries besides inhale-builder, fetched (packaging/pins.txt) into work/pkg/linux-deps (or $DEPS):
# each part once, kept while its version stays the same. inhale-builder carries every build tool itself (tools.lock:
# packaging/release.sh), so only the packer is here. Run it in the build image (packaging/linux/docker.sh).
#
#   appimagetool, runtime-x86_64   the packer and the runtime it puts in front of the image
set -euo pipefail
cd "$(dirname "$0")/../.."
DEPS=${DEPS:-$PWD/work/pkg/linux-deps}
mkdir -p "$DEPS"
F() { python3 -I packaging/fetch.py "$@"; }
ver() { F version "$1" linux; }
done_for() { [ -f "$DEPS/.$1" ] && [ "$(cat "$DEPS/.$1")" = "$2" ]; }
mark() { echo "$2" > "$DEPS/.$1"; }

# ---- appimagetool and its runtime ----
if ! done_for appimagetool "$(ver appimagetool)-$(ver appimage-runtime)"; then
    cp "$(F path appimagetool linux)" "$DEPS/appimagetool" && chmod +x "$DEPS/appimagetool"
    cp "$(F path appimage-runtime linux)" "$DEPS/runtime-x86_64"
    mark appimagetool "$(ver appimagetool)-$(ver appimage-runtime)"
fi

echo "deps in $DEPS: $(du -sh "$DEPS" | cut -f1)"
