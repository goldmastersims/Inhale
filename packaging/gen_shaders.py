"""The tree's own shaders compiled for a release, as upstream's `mise run shaders` makes them: gen/shaders and the
renderer's SPIR-V headers its STAMP names (builder/crates/gen-shaders, `all --pinned`), run with the pinned Rust and
the crates Cargo.lock pins, offline (scripts/inhale_builder.py's), and the glslang tools.lock pins. Nothing compiled is
checked in: a release's pack carries them (build-driver's sources::generated_shaders), and the third-party objects'
compile refuses a tree without them. packaging/release.sh runs it on the checkout.

    python3 -I packaging/gen_shaders.py --cache work/pkg/rust --work work/pkg/rust-gen-shaders --glslang <program>
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))   # (python -I leaves the scripts' folder off the path)
import inhale_builder  # noqa: E402
import rust_toolchain  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--cache", required=True, help="the pinned Rust's and the crates' downloads")
    p.add_argument("--work", required=True, help="where gen-shaders is built")
    p.add_argument("--glslang", required=True, help="tools.lock's glslang for this system (inhale-packager tools install)")
    a = p.parse_args(argv)
    cache, work = os.path.abspath(a.cache), os.path.abspath(a.work)
    bin_dir = rust_toolchain.toolchain(cache, rust_toolchain.host())
    exe = ".exe" if os.name == "nt" else ""
    env = dict(os.environ)
    for k in ("RUSTUP_TOOLCHAIN", "CARGO_BUILD_TARGET", "RUSTFLAGS"):
        env.pop(k, None)
    env.update({
        "PATH": os.pathsep.join([bin_dir, env.get("PATH", "")]),
        "RUSTC": os.path.join(bin_dir, "rustc" + exe),
        "CARGO_HOME": inhale_builder.offline_cargo_home(cache, work),
        "CARGO_TARGET_DIR": os.path.join(work, "target"),
        "INHALE_GLSLANG": os.path.abspath(a.glslang),
    })
    cmd = [os.path.join(bin_dir, "cargo" + exe), "run", "-q", "--locked", "--offline", "-p", "gen-shaders", "--",
           "all", "--pinned"]
    print("gen_shaders: %s (Rust %s)" % (" ".join(cmd[1:]), rust_toolchain.RUST_VERSION), flush=True)
    return subprocess.run(cmd, cwd=ROOT, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
