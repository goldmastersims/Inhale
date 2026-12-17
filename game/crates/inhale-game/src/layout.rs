//! The game folder's `cache/` and `logs/`.
//!
//! - `cache/`: the shader and pipeline caches and the button prompts made from the player's controls
//!   (`cache/prompts`). Made for this build and this GPU, several GB: its name says it can be deleted, and the next
//!   start makes it again.
//! - `logs/`: `inhale_log.txt`, the runs before it, and the other logs a run writes. An organized build's (its
//!   image in `data/`, #2708) is `diagnostics/logs/`, as the host's `hos_organized_build` says.
//!
//! Both are made at the start, before anything writes there. What a build from before left loose beside the game is
//! moved into them once: renames in the same folder, never over a file already there (one that cannot move stays,
//! and the log says so). The Vulkan pipeline cache is renamed on the way, from mkw-recomp's `mkw_vk_pipelines*.bin`
//! to `inhale_vk_pipelines*.bin`, and what a cut-short write of it left (a `.tmp`) is deleted; the button prompts an
//! older build made in `prompts/` are deleted, as they are made again in `cache/prompts`. The build's own files, the
//! settings and the saves stay where they are.

use std::path::Path;
use std::sync::Mutex;

/// The logs moved into `logs/`.
const TO_LOGS: &[&str] = &[
    "inhale_log.txt",
    "inhale_log.1.txt",
    "inhale_log.2.txt",
    "inhale_log.3.txt",
    "inhale_log.4.txt",
    "inhale_startup.log",
    "inhale_frames.csv",
];

/// The caches moved into `cache/`.
const TO_CACHE: &[&str] = &[
    "inhale_programs.bin",
    "inhale_programs.idx",
    "inhale_programs.zst.bin",
    "inhale_programs.zst.idx",
    "inhale_module_ids.bin",
    "inhale_pipelines.bin",
    "inhale_pipelines.bin.predicted",
    "inhale_pipelines.bin.predicted_keys",
    "inhale_pipelines.bin.built",
    "inhale_pipelines.bin.running",
    "inhale_pipelines.bin.predicting",
    "inhale_pipelines.bin.built.warming",
    "inhale_computes.bin",
    "inhale_compute_variants.bin",
    "inhale_pipeline_states.bin",
    "inhale_pipeline_states_v1.bin",
    "inhale_prepared.bin",
    "inhale_prepared.bin.warming",
    "inhale_prepare_skipped",
    "inhale_driver_faults.txt",
    "inhale_load_start.txt",
    "inhale_load_start.txt.waited",
];

/// mkw-recomp's name for the Vulkan pipeline cache's files, and ours.
const OLD_PCACHE: &str = "mkw_vk_pipelines";
const NEW_PCACHE: &str = "inhale_vk_pipelines";

/// The program cache's old lock files: nothing holds them now.
const OLD_LOCKS: &[&str] = &["inhale_programs.bin.lock", "inhale_programs.zst.bin.lock"];

/// The button prompts an older build made beside the game: made again in `cache/prompts`.
const MADE_AGAIN: &[&str] =
    &["Common.bntx.zs", "Common.blarc.zs", "Common.key", "Common.blarc.key", "External.bfotf.zs", "rsizetable.mod.zs"];

/// What the layout did, for its log line once the log is open.
#[derive(Debug, Default, Clone, PartialEq, Eq)]
pub struct Moved {
    /// Files moved.
    pub moved: usize,
    /// Files left (one of that name was there already, or the move failed).
    pub kept: usize,
    /// The first file left.
    pub kept_first: Option<String>,
}

static DONE: Mutex<Option<Moved>> = Mutex::new(None);

/// One move, never over a file there, never a folder.
fn move_as(game: &Path, name: &str, dir: &Path, as_name: &str, m: &mut Moved) {
    let from = game.join(name);
    if !from.is_file() {
        return;
    }
    let to = dir.join(as_name);
    if !to.exists() && std::fs::rename(&from, &to).is_ok() {
        m.moved += 1;
        return;
    }
    m.kept += 1;
    if m.kept_first.is_none() {
        m.kept_first = Some(from.to_string_lossy().into_owned());
    }
}

/// Makes the folders and moves what an older build left, in `game` (the game folder). Exposed for tests.
pub fn arrange(game: &Path) -> Moved {
    let mut m = Moved::default();
    let organized = game.join("data").join("image.bin").is_file();
    let logs = if organized { game.join("diagnostics").join("logs") } else { game.join("logs") };
    let cache = game.join("cache");
    // (a folder that cannot be made: the moves into it fail, and the files stay, counted)
    let _ = std::fs::create_dir(&cache);
    let _ = std::fs::create_dir_all(&logs);
    let _ = std::fs::create_dir(cache.join("prompts"));
    for n in TO_LOGS {
        move_as(game, n, &logs, n, &mut m);
    }
    for n in TO_CACHE {
        move_as(game, n, &cache, n, &mut m);
    }
    let names: Vec<String> = std::fs::read_dir(game)
        .map(|d| d.filter_map(|e| e.ok()?.file_name().into_string().ok()).collect())
        .unwrap_or_default();
    for n in names.iter().filter(|n| n.starts_with(OLD_PCACHE)) {
        let rest = &n[OLD_PCACHE.len()..];
        if n.ends_with(".bin") {
            move_as(game, n, &cache, &format!("{NEW_PCACHE}{rest}"), &mut m);
        }
    }
    move_as(game, "mkw_vk_pipelines.stamp", &cache, "inhale_vk_pipelines.stamp", &mut m);
    // (a write cut short, never read: deleted, as a .tmp or with its writer's own .tmp-<name>)
    for n in names.iter().filter(|n| n.starts_with(OLD_PCACHE) && (n.ends_with(".tmp") || n.contains(".tmp-"))) {
        let _ = std::fs::remove_file(game.join(n));
    }
    for n in OLD_LOCKS {
        let _ = std::fs::remove_file(game.join(n));
    }
    for n in MADE_AGAIN {
        let _ = std::fs::remove_file(game.join("prompts").join(n));
    }
    m
}

/// Makes `cache/`, `cache/prompts` and `logs/` in the game folder and moves the loose caches and logs of a build
/// from before into them. Before anything writes there; once a process, the calls after the first do nothing.
#[unsafe(no_mangle)]
pub extern "C" fn hos_game_layout() {
    let mut done = DONE.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    if done.is_some() {
        return;
    }
    let Some(game) = host_sys::paths::dir(host_sys::paths::Dir::Game) else {
        *done = Some(Moved::default());
        return;
    };
    *done = Some(arrange(&game));
}

/// What [`hos_game_layout`] moved or left, into the log: once the log is open.
#[unsafe(no_mangle)]
pub extern "C" fn hos_game_layout_log() {
    let m = DONE.lock().unwrap_or_else(std::sync::PoisonError::into_inner).clone().unwrap_or_default();
    if m.moved > 0 {
        host_sys::log::info(&format!(
            "game folder: {} logs and shader caches moved into its logs and cache folders",
            m.moved
        ));
    }
    if m.kept > 0 {
        host_sys::log::info(&format!(
            "game folder: {} files stayed where they were (one of that name was there already): {}, ...",
            m.kept,
            m.kept_first.unwrap_or_default()
        ));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn moves_once_renames_the_pipeline_cache_and_never_overwrites() {
        let game = std::env::temp_dir().join(format!("inhale-layout-test-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&game);
        std::fs::create_dir_all(game.join("logs")).unwrap();
        std::fs::write(game.join("inhale_log.txt"), b"old").unwrap();
        std::fs::write(game.join("logs/inhale_log.txt"), b"there").unwrap();
        std::fs::write(game.join("inhale_programs.bin"), b"p").unwrap();
        std::fs::write(game.join("mkw_vk_pipelines_play_2.bin"), b"v").unwrap();
        std::fs::write(game.join("mkw_vk_pipelines.bin.tmp"), b"cut").unwrap();
        let m = arrange(&game);
        assert_eq!(m.moved, 2);
        assert_eq!(m.kept, 1, "the log already in logs/ is not overwritten");
        assert!(game.join("cache/inhale_programs.bin").is_file());
        assert!(game.join("cache/inhale_vk_pipelines_play_2.bin").is_file());
        assert!(!game.join("mkw_vk_pipelines.bin.tmp").exists());
        assert_eq!(std::fs::read(game.join("logs/inhale_log.txt")).unwrap(), b"there");
        let _ = std::fs::remove_dir_all(&game);
    }

    #[test]
    fn an_organized_builds_logs_go_in_diagnostics() {
        let game = std::env::temp_dir().join(format!("inhale-layout-organized-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&game);
        std::fs::create_dir_all(game.join("data")).unwrap();
        std::fs::write(game.join("data/image.bin"), b"").unwrap();
        std::fs::write(game.join("inhale_log.txt"), b"old").unwrap();
        let m = arrange(&game);
        assert_eq!(m.moved, 1);
        assert!(game.join("diagnostics/logs/inhale_log.txt").is_file());
        assert!(!game.join("logs").exists());
        let _ = std::fs::remove_dir_all(&game);
    }
}
