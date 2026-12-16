#!/bin/bash
# What the Windows installer carries besides inhale-builder, fetched (packaging/pins.txt) into work/pkg/windows-deps (or
# $DEPS): each part once, kept while its version stays the same. inhale-builder carries every build tool itself
# (tools.lock: packaging/release.sh windows), so only the window's needs are here. Runs in the build image
# (packaging/linux/docker.sh windows) or on any Linux.
#
#   python/    CPython for Windows (python-build-standalone) with tkinter: the builder's window, which needs no other module
set -euo pipefail
cd "$(dirname "$0")/../.."
DEPS=${DEPS:-$PWD/work/pkg/windows-deps}
mkdir -p "$DEPS"
F() { python3 -I packaging/fetch.py "$@"; }
ver() { F version "$1" windows; }
done_for() { [ -f "$DEPS/.$1" ] && [ "$(cat "$DEPS/.$1")" = "$2" ]; }
mark() { echo "$2" > "$DEPS/.$1"; }

# ---- Python for Windows, with tkinter ----
PY_MARK="$(ver python)-tk"
if ! done_for python "$PY_MARK"; then
    rm -rf "$DEPS/python"
    F unpack python windows "$DEPS"
    rm -rf "$DEPS/python/Lib/test" "$DEPS/python/Lib/idlelib" "$DEPS/python/Lib/turtledemo" "$DEPS/python/Lib/ensurepip"
    [ -f "$DEPS/python/pythonw.exe" ] && [ -d "$DEPS/python/Lib/tkinter" ] || { echo "the Windows Python has no pythonw.exe or tkinter"; exit 1; }
    find "$DEPS/python" -name __pycache__ -prune -exec rm -rf {} +
    mark python "$PY_MARK"
fi
echo "deps in $DEPS: $(du -sh "$DEPS" | cut -f1)"
