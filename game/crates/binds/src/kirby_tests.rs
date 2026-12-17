//! (inhale) This fork's default keys ([`super::KEY_DEFAULT_KIRBY`]), which a player starts with: the crate's other tests
//! run on upstream's table.

use super::{KEY_DEFAULT, KEY_DEFAULT_KIRBY, N, vk};

/// The Kirby layout's buttons, and nothing else of upstream's moved.
#[test]
fn the_kirby_keys_are_its_type_a_layout_and_the_rest_upstreams() {
    let k = KEY_DEFAULT_KIRBY;
    assert_eq!(k[0], [vk::SPACE, vk::RETURN], "A: jump on Space, and Enter for a pad's A through Steam Input");
    assert_eq!(k[1], [b'E', vk::LBUTTON], "B: attack");
    assert_eq!(k[2], [b'F', 0], "X: the stocked item");
    assert_eq!(k[3], [b'Q', 0], "Y: drop the ability, away from the mouse");
    assert_eq!(k[6], [vk::SHIFT, vk::RBUTTON], "L: guard");
    assert_eq!((k[8], k[9]), ([b'Z', 0], [b'X', 0]), "ZL and ZR");
    for i in (0..N).filter(|i| ![0, 1, 2, 3, 6, 8, 9].contains(i)) {
        assert_eq!(k[i], KEY_DEFAULT[i], "control {i} is upstream's");
    }
}

/// No key is a default of two controls: one would press both.
#[test]
fn no_kirby_key_is_two_controls() {
    let mut seen = std::collections::BTreeMap::new();
    for (i, pair) in KEY_DEFAULT_KIRBY.iter().enumerate() {
        for &code in pair.iter().filter(|&&c| c != 0) {
            assert_eq!(seen.insert(code, i), None, "key {code:#x} on control {i} and another");
        }
    }
}
