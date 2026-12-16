//! This game's assets (Kirby and the Forgotten Land, Switch 2 Edition, build 395fc326): its files are a data title's
//! (`aoc/<title id>/romfs`), and most of them are `.cmp`, a u32 size and then an LZ4 frame.
//!
//! - [`census`]: every shader program of the game, from where this game keeps its shaders (`inhale_shaders.bin`);
//! - [`prompts`]: its button icons redrawn for each other controller face (`prompts/<face>/`).

pub mod prompts;

pub use crate::census::kirby as census;

/// An LZ4 frame's magic.
const LZ4: [u8; 4] = [0x04, 0x22, 0x4D, 0x18];

/// A .cmp's bytes (its u32 size, then an LZ4 frame of independent blocks, as the game's), or the data as it is when
/// it is no .cmp.
pub fn unwrap(data: &[u8]) -> std::result::Result<Vec<u8>, String> {
    if data.get(4..8) != Some(&LZ4) {
        return Ok(data.to_vec());
    }
    let size = u32::from_le_bytes(data[..4].try_into().expect("4 bytes")) as usize;
    let out = frame(&data[4..], size)?;
    if out.len() != size {
        return Err(format!("a .cmp of {} bytes, its size says {size}", out.len()));
    }
    Ok(out)
}

/// An LZ4 frame's data (`size`: what it is said to hold, for the buffer).
fn frame(f: &[u8], size: usize) -> std::result::Result<Vec<u8>, String> {
    let short = || "an LZ4 frame cut short".to_string();
    let (flags, bd) = (*f.get(4).ok_or_else(short)?, *f.get(5).ok_or_else(short)?);
    if flags >> 6 != 1 {
        return Err(format!("an LZ4 frame of version {}", flags >> 6));
    }
    if flags & 0x20 == 0 {
        return Err("an LZ4 frame of linked blocks".to_string());
    }
    let most = match (bd >> 4) & 7 {
        4 => 64 << 10,
        5 => 256 << 10,
        6 => 1 << 20,
        7 => 4 << 20,
        n => return Err(format!("an LZ4 frame of block size {n}")),
    };
    // (the magic, the flags, then the content size and the dictionary's id when they are there, and the header's check)
    let mut at = 6 + if flags & 0x08 != 0 { 8 } else { 0 } + if flags & 0x01 != 0 { 4 } else { 0 } + 1;
    let check = if flags & 0x10 != 0 { 4 } else { 0 };
    let mut out = Vec::with_capacity(size.min(1 << 30));
    loop {
        let word = u32::from_le_bytes(f.get(at..at + 4).ok_or_else(short)?.try_into().expect("4 bytes"));
        at += 4;
        if word == 0 {
            return Ok(out);
        }
        let n = (word & 0x7FFF_FFFF) as usize;
        let block = f.get(at..at.checked_add(n).ok_or_else(short)?).ok_or_else(short)?;
        if word & 0x8000_0000 != 0 {
            out.extend_from_slice(block);
        } else {
            let start = out.len();
            out.resize(start + most, 0);
            let made = lz4_flex::block::decompress_into(block, &mut out[start..]).map_err(|e| format!("LZ4: {e}"))?;
            out.truncate(start + made);
        }
        at += n + check;
    }
}

/// The game's .cmp of `data` with every block stored as it is (LZ4's raw-block flag): 64 KiB independent blocks, no
/// checksum and no size in the frame, as the game's own; a byte of the data is at a place the host works out
/// ([`STORED_HEAD`], [`BLOCK`]) and writes over at the game's start (host/prompts.c).
pub fn wrap_stored(data: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(data.len() + data.len() / BLOCK * 4 + 16);
    out.extend_from_slice(&(data.len() as u32).to_le_bytes());
    // (the magic, the flags: version 1, independent blocks; 64 KiB blocks; the check of those two bytes)
    out.extend_from_slice(&[0x04, 0x22, 0x4D, 0x18, 0x60, 0x40, 0x82]);
    for block in data.chunks(BLOCK) {
        out.extend_from_slice(&(block.len() as u32 | 0x8000_0000).to_le_bytes());
        out.extend_from_slice(block);
    }
    out.extend_from_slice(&[0; 4]); // (the end mark)
    out
}

/// A stored .cmp's block size.
pub const BLOCK: usize = 64 << 10;
/// Where a stored .cmp's data start: its size, then the frame's 7 header bytes (each block then has 4 more before its
/// data).
pub const STORED_HEAD: usize = 4 + 7;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_stored_cmp_reads_back_and_holds_its_data_where_the_host_looks() {
        let data: Vec<u8> = (0..(BLOCK * 2 + 100)).map(|i| (i * 7 % 251) as u8).collect();
        let cmp = wrap_stored(&data);
        assert_eq!(unwrap(&cmp).unwrap(), data);
        // (host/prompts.c: byte i is at STORED_HEAD + i + 4 * (i / BLOCK + 1))
        for i in [0, BLOCK - 1, BLOCK, BLOCK * 2 + 99] {
            assert_eq!(cmp[STORED_HEAD + i + 4 * (i / BLOCK + 1)], data[i]);
        }
    }

    #[test]
    fn a_compressed_frame_reads() {
        let data = b"kirby kirby kirby kirby kirby kirby kirby kirby".repeat(50);
        let block = lz4_flex::block::compress(&data);
        let mut cmp = (data.len() as u32).to_le_bytes().to_vec();
        cmp.extend_from_slice(&[0x04, 0x22, 0x4D, 0x18, 0x60, 0x40, 0x82]);
        cmp.extend_from_slice(&(block.len() as u32).to_le_bytes());
        cmp.extend_from_slice(&block);
        cmp.extend_from_slice(&[0; 4]);
        assert_eq!(unwrap(&cmp).unwrap(), data);
        cmp[0] ^= 1; // (its size another)
        assert!(unwrap(&cmp).unwrap_err().contains("its size says"));
        assert_eq!(unwrap(b"FSHA....").unwrap(), b"FSHA....");
    }
}
