//! (inhale) The lifted code's first trap in the crash block (docs/design.md, "issue #4"): its address at 576 and its
//! kind's label at 584 (host/hos_crash_record.h), written by host/kirby_trap_note.c's note as the game crashes. The
//! record's reason says "hos_fatal" alone, and a report can come without the log, so the record carries them.

/// The labels host/kirby_trap_note.c writes: any other bytes are read as none, so nothing else of the game's memory
/// reaches the record by this line.
const KINDS: [&str; 6] = ["trap", "branch to a non-function", "indirect call", "indirect jump", "svc", "other"];

/// The trap's address and label in block `b`, None when there is none.
#[must_use]
pub fn at(b: &[u8]) -> Option<(u64, String)> {
    let pc = u64::from_le_bytes(b.get(576..584)?.try_into().ok()?);
    let label = b.get(584..608)?;
    let n = label.iter().position(|&c| c == 0)?;
    let kind = std::str::from_utf8(&label[..n]).ok()?;
    KINDS.contains(&kind).then(|| (pc, kind.to_owned()))
}

#[cfg(test)]
mod tests {
    use super::at;

    fn block(pc: u64, label: &[u8]) -> Vec<u8> {
        let mut b = vec![0u8; 1024];
        b[576..584].copy_from_slice(&pc.to_le_bytes());
        b[584..584 + label.len()].copy_from_slice(label);
        b
    }

    #[test]
    fn a_noted_trap_is_read_and_anything_else_is_none() {
        assert_eq!(at(&block(0x8090_1dc0, b"indirect call")), Some((0x8090_1dc0, "indirect call".into())));
        assert_eq!(at(&block(0, b"")), None, "no trap noted");
        assert_eq!(at(&block(0x10, b"svc #0x26")), None, "a label not of the list");
        assert_eq!(at(&block(0x10, &[b'x'; 24])), None, "no end to the label");
        assert_eq!(at(&[0u8; 600]), None, "a block too short");
    }
}
