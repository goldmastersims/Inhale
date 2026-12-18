#!/bin/bash
# The release's inhale-builder for one system, made on Linux the way upstream's release jobs make theirs
# (docs/dev/reference/releases.md, "The release workflow"), with upstream's own tools: scripts/inhale_builder.py and
# inhale-packager. Runs in the packaging image (packaging/linux/docker.sh release <system>): Ubuntu 22.04, so what is
# linked with the system's compiler (inhale-packager) asks for glibc 2.35 at most.
#
#   packaging/release.sh linux      -> work/pkg/dist/inhale-builder-<version>-linux-x64
#   packaging/release.sh windows    -> work/pkg/dist/inhale-builder-<version>-windows-x64.exe
#
# and beside each RecompLauncher's zip, inhale-builder-<version>-<platform>-recomplauncher.zip (the program as
# Inhale or a windowed Inhale.exe, and packaging/recomplauncher.json). The program is one self-contained file:
# the tracked tree, the third-party objects, the game's Rust prebuilt (libinhale_rs.a, RenHDrum's code in it) and
# tools.lock's build tools for the system, in the pack appended to it. Downloads, each checked by its
# SHA-256: the pinned Rust and the crates Cargo.lock pins (scripts/rust_toolchain.py), and tools.lock's archives.
# Nothing is signed, and no release key is carried (builder/crates/release/src/trust.rs): this fork's builders fetch
# no release.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
SYSTEM=${1:?usage: packaging/release.sh linux|windows}
case "$SYSTEM" in
    linux)   PLATFORM=linux-x64;   EXE=   ;;
    windows) PLATFORM=windows-x64; EXE=.exe ;;
    *) echo "usage: packaging/release.sh linux|windows" >&2; exit 2 ;;
esac
VERSION=${INHALE_VERSION:-$(git describe --tags --long --always --match "v[0-9]*" 2>/dev/null || echo dev)}
JOBS=${JOBS:-$(nproc)}
B=$ROOT/work/pkg
W=$B/$PLATFORM
DIST=$B/dist
RUST=$B/rust                      # (the pinned Rust's and the crates' downloads, kept between runs)
PY=(python3 -I)
mkdir -p "$W" "$DIST"

# ---- inhale-packager, for this Linux: the job's tool, never shipped ----
"${PY[@]}" scripts/inhale_builder.py packager --cache "$RUST" --work "$B/rust-packager" --out "$B/inhale-packager" \
    --jobs "$JOBS"
PK=$B/inhale-packager

# ---- the program, which carries nothing yet ----
PROGRAM=$W/inhale-builder$EXE
if [ "$SYSTEM" = linux ]; then
    # (tools.lock's clang and sysroot link it against glibc 2.35, the game's floor)
    eval "$("${PY[@]}" scripts/inhale_builder.py link-tools "$B/link-tools" | sed -n 's/^\(llvm\|sysroot\)=/LINK_\1=/p')"
    "${PY[@]}" scripts/inhale_builder.py build --target linux --linker "$LINK_llvm/bin/clang" --sysroot "$LINK_sysroot" \
        --cache "$RUST" --work "$B/rust-builder-linux" --out "$PROGRAM" --jobs "$JOBS"
else
    MINGW=$("${PY[@]}" scripts/inhale_builder.py llvm-mingw "$B/llvm-mingw")
    # (llvm-mingw's Linux build, for what is compiled for Windows here: the game's Rust's C, the third-party objects
    # and the dry run. The name is upstream's, which the rename keeps: third_party/a64-kit reads it too)
    export LONGSHOT_MINGW=$MINGW
    "${PY[@]}" scripts/inhale_builder.py build --target windows --llvm-mingw "$MINGW" --cache "$RUST" \
        --work "$B/rust-builder-windows" --out "$PROGRAM" --jobs "$JOBS"
fi

# ---- the tree's shaders ----
# (the tree's own shaders, compiled in the checkout with the pinned glslang for this Linux: nothing compiled is checked
# in, the pack carries them, and the game's Rust (game/crates/api's build script, for the system mods' effects) and the
# compile below refuse a tree without them)
"$PK" tools install "$B/glslang" --system linux-x64 --cache "$B/tools-cache" --only glslang
"${PY[@]}" packaging/gen_shaders.py --cache "$RUST" --work "$B/rust-gen-shaders" \
    --glslang "$B/glslang/toolchain/glslang/bin/glslang"

# ---- the game's Rust, prebuilt: a player's build links it, with no Rust on their PC (build-compile's rust.rs) ----
"${PY[@]}" scripts/inhale_builder.py game-rust --target "$SYSTEM" --cache "$RUST" --work "$B/rust-game-$SYSTEM" \
    --out "$W/rust" --jobs "$JOBS"

# ---- the tools, and the third-party objects compiled with them in a tree of this commit's files ----
rm -rf "$W/tree"
mkdir -p "$W/tree"
git ls-files -z | tar --null -T - -cf - | tar -xf - -C "$W/tree"
{ echo gen/shaders; sed -n 's/^out  //p' gen/shaders/STAMP; } | tar -T - -cf - | tar -xf - -C "$W/tree"
"$PK" tools install "$W/bundle" --system "$PLATFORM" --cache "$B/tools-cache"
ln -sfn "$W/bundle/tools" "$W/tree/tools"
rm -rf "$W/objects"
RX_TARGET=$SYSTEM "$PK" compile --work "$W/objects-work" --root "$W/tree" --third-party-objects "$W/objects" \
    --jobs "$JOBS"

# ---- the pack, appended to the program: the release's file ----
FULL=$DIST/inhale-builder-$VERSION-$PLATFORM$EXE
"$PK" release sources --out "$W/sources.pack" --version "$VERSION" --root "$ROOT" --third-party-objects "$W/objects" \
    --add "inhale-rs/prebuilt/$PLATFORM/libinhale_rs.a=$W/rust/libinhale_rs.a" \
    --tools "$W/bundle/tools"
"$PK" release attach "$PROGRAM" "$W/sources.pack" --out "$FULL"
"${PY[@]}" scripts/inhale_builder.py check "$FULL"

# ---- a player's build's dry run from that file: every unit there, every third-party object taken from the set ----
if [ "$SYSTEM" = linux ]; then
    "$PK" release dry-run "$FULL" --work "$W/dry-run" --cache "$W/dry-run-cache" --clean
else
    rm -rf "$W/unpacked"
    "$PK" release unpack "$W/sources.pack" "$W/unpacked"
    RX_TARGET=windows "$PK" release dry-run "$PK" --root "$W/unpacked" --work "$W/dry-run" --cache "$W/dry-run-cache"
fi

# ---- RecompLauncher's zip ----
"$PK" release recomplauncher "$FULL" --out "$DIST" --root "$ROOT"
ls -l "$FULL" "$DIST/inhale-builder-$VERSION-$PLATFORM-recomplauncher.zip"
