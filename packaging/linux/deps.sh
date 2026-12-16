#!/bin/bash
# What the Linux AppImage carries besides inhale-builder, fetched (packaging/pins.txt) into work/pkg/linux-deps (or $DEPS):
# each part once, kept while its version stays the same. inhale-builder carries every build tool itself (tools.lock:
# packaging/release.sh), so only the window's needs are here. Run it in the build image (packaging/linux/docker.sh).
#
#   python/    CPython (python-build-standalone) with tkinter: the builder's window, which needs no other module
#   appimagetool, runtime-x86_64   the packer and the runtime it puts in front of the image
set -euo pipefail
cd "$(dirname "$0")/../.."
DEPS=${DEPS:-$PWD/work/pkg/linux-deps}
mkdir -p "$DEPS"
F() { python3 -I packaging/fetch.py "$@"; }
ver() { F version "$1" linux; }
done_for() { [ -f "$DEPS/.$1" ] && [ "$(cat "$DEPS/.$1")" = "$2" ]; }
mark() { echo "$2" > "$DEPS/.$1"; }

# ---- Python with tkinter ----
PY_MARK="$(ver python)-tk"
if ! done_for python "$PY_MARK"; then
    rm -rf "$DEPS/python"
    F unpack python linux "$DEPS"
    "$DEPS/python/bin/python3" -I -c "import tkinter"
    rm -rf "$DEPS/python/lib/python3.12/test" "$DEPS/python/lib/python3.12/idlelib" "$DEPS/python/lib/python3.12/ensurepip" \
        "$DEPS/python/lib/python3.12/turtledemo"
    find "$DEPS/python" -name __pycache__ -prune -exec rm -rf {} +
    mark python "$PY_MARK"
fi

# ---- appimagetool and its runtime ----
if ! done_for appimagetool "$(ver appimagetool)-$(ver appimage-runtime)"; then
    cp "$(F path appimagetool linux)" "$DEPS/appimagetool" && chmod +x "$DEPS/appimagetool"
    cp "$(F path appimage-runtime linux)" "$DEPS/runtime-x86_64"
    mark appimagetool "$(ver appimagetool)-$(ver appimage-runtime)"
fi

echo "deps in $DEPS: $(du -sh "$DEPS" | cut -f1)"
