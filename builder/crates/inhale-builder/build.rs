//! The sources a release carries (crate build_driver::sources): the pack `INHALE_SOURCES` names, made by
//! `inhale-builder dev release sources`, embedded in the program; none when it is unset (a developer's build).

use std::path::PathBuf;

fn main() {
    println!("cargo:rerun-if-env-changed=INHALE_SOURCES");
    let out = PathBuf::from(std::env::var("OUT_DIR").expect("cargo sets OUT_DIR")).join("sources.rs");
    let code = match std::env::var("INHALE_SOURCES").ok().filter(|v| !v.trim().is_empty()) {
        Some(path) => {
            let path = std::fs::canonicalize(path.trim()).expect("INHALE_SOURCES names a file");
            println!("cargo:rerun-if-changed={}", path.display());
            format!("/// The sources this release carries.\npub static SOURCES: &[u8] = include_bytes!({:?});\n", path)
        }
        None => "/// None: a developer's build.\npub static SOURCES: &[u8] = &[];\n".to_string(),
    };
    std::fs::write(&out, code).expect("OUT_DIR is writable");
}
