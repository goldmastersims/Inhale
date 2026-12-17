//! (inhale) The Game language row on this fork's game (build 395fc326): its 13 languages, numbered as the host
//! (`host/nn_applet.c` `languages`) and the renderer (`gpu/vk/vk_lang.cpp` `kGameLangs`, the row's choices) number them.
//! The row's value went through upstream's 16 when it was saved as a code and read back: Nederlands, the 9th here, was
//! saved as `pt-BR`, and a code the builder seeded (`nl`, the 10th of upstream's) was the host's `ja`.

use super::{TEST_LOCK, row_code, row_value};
use std::path::Path;

const KIRBY: &str = "395fc326000000000000000000000000000000000";
const UPSTREAM: &str = "e0f3ccfaf50065ae4ea01eb5aeb13b1a45da3348";

/// The language codes of the table that starts at `start` in the tree's file `path`, in order.
fn codes(path: &str, start: &str) -> Vec<String> {
    let text = std::fs::read_to_string(Path::new(env!("CARGO_MANIFEST_DIR")).join("../../..").join(path)).unwrap();
    let table = &text[text.find(start).unwrap_or_else(|| panic!("{path}: {start}"))..];
    let table = &table[..table.find("};").unwrap()];
    table.split("{\"").skip(1).map(|e| e[..e.find('"').unwrap()].to_owned()).collect()
}

#[test]
fn the_row_s_values_are_the_host_s_and_the_renderer_s_on_this_game() {
    let _one = TEST_LOCK.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    let host = codes("host/nn_applet.c", "languages[] = {");
    assert_eq!(host.len(), 13, "{host:?}");
    assert_eq!(codes("gpu/vk/vk_lang.cpp", "kGameLangs[] = {"), host, "the row's choices are the host's languages");
    host_sys::fake::set_build("1.0.0", KIRBY);
    let here: Vec<(i64, Option<String>)> = host.iter().map(|c| (row_value(c), row_code(row_value(c)))).collect();
    let missing = row_value("pt-BR");
    host_sys::fake::set_build("1.0.0", UPSTREAM);
    let upstream = (row_value("nl"), row_code(10));
    host_sys::fake::set_build("", "");
    for (i, (c, (value, code))) in host.iter().zip(here).enumerate() {
        assert_eq!(value, i as i64 + 1, "{c}: the host's place");
        assert_eq!(code.as_deref(), Some(c.as_str()), "{c}: saved as its own code");
    }
    assert_eq!(missing, 0, "a language this game has no texts for is none chosen");
    assert_eq!(upstream, (10, Some("nl".to_owned())), "upstream's game: its 16");
}
