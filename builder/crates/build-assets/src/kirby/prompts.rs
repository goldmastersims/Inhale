//! This game's button icons redrawn for a controller face: the Xbox, PlayStation or Steam Deck labels, or the keys,
//! instead of the Switch's (after v3's `nx2/kirby_prompts.py`).
//!
//! The game draws its on-screen button prompts (`lyt/Cmn/BtnIcon`) from one label texture per Switch button,
//! `BtnIconA^t` and so on, in the SARC [`PARTS`] in its `timg/__Combined.bntx`: 128x128 BC5 (192x192 for the Large
//! ones), R the label's silhouette seen from outside (255 outside, 0 over the whole label, its letter too), G its
//! ink. This writes the face's icon of the pad input a Switch button is bound to by default over each of those, in
//! the same place and size, so the SARC's size does not change. Four more archives hold a copy of `BtnIconA^t` of
//! their own, which their layouts find before the common one's, so each is redrawn too (issue #14: the world map's DLC
//! stage bubble showed the Switch's A). The inline text icons are the cells of a text font ([`FONT`]), redrawn the
//! same way.
//!
//! Each file goes to `prompts/<face>/<its path>` as a stored .cmp ([`super::wrap_stored`]), with its variants beside
//! it (`.var` for `.cmp`): each label's texture bytes with the icon of every pad input (every key, for the keyboard),
//! which `host/prompts.c` writes over the first for the controls the player set.

use crate::cache::Cache;
use crate::font::outline::Outline;
use crate::kirby::{unwrap, wrap_stored};
use crate::prompts::faces::{self, PADS};
use crate::prompts::icons::Icons;
use crate::prompts::keys;
use crate::raster::Image;
use crate::texture::{self, Texture, bc4_decode, bc4_encode, gob_offset};
use build_core::key::Key;
use build_core::report::Reporter;
use build_core::{Error, Result, fsx};
use std::collections::HashMap;
use std::path::{Path, PathBuf};

/// The common button-icon layout's archive.
pub const PARTS: &str = "lyt/Cmn/BtnIcon/Parts.arc.cmp";
/// Every archive holding a label (the others: `BtnIconA^t` only), the common one first; host/prompts.c
/// icon_archives serves them.
pub const ARCHIVES: [&str; 5] = [
    PARTS,
    "lyt/Wmap/MarkerDlcStage/Body.arc.cmp",
    "lyt/Arena/Entry/Parts.arc.cmp",
    "lyt/Cmn/HeroPanel/Parts.arc.cmp",
    "lyt/MgameBall/Game/Parts.arc.cmp",
];
/// The labels' texture archive in each.
const BNTX: &str = "timg/__Combined.bntx";
/// The label textures redrawn and the Switch button each shows. Not here: the Joy-Con's SL and SR, the sticks and the
/// plus-shaped d-pad: no pad input has an icon for them.
pub const LABELS: [(&str, &str); 14] = [
    ("BtnIconA^t", "a"),
    ("BtnIconB^t", "b"),
    ("BtnIconX^t", "x"),
    ("BtnIconY^t", "y"),
    ("BtnIconL^t", "l"),
    ("BtnIconR^t", "r"),
    ("BtnIconZL^t", "zl"),
    ("BtnIconZR^t", "zr"),
    ("BtnIconPlus^t", "plus"),
    ("BtnIconMinus^t", "minus"),
    ("BtnIconLargeA^t", "a"),
    ("BtnIconLargeB^t", "b"),
    ("BtnIconLargeX^t", "x"),
    ("BtnIconLargeY^t", "y"),
];
/// BC5, a texture's format's high byte.
const BC5: u32 = 0x1E;
/// The variants file's magic.
const VAR_MAGIC: &[u8; 4] = b"KBIV";
/// The inline text icons' font: a BFFNT whose sheets are a BNTX at [`FONT_BNTX`] (1024x1024 BC4, upside down, cells
/// [`FONT_PITCH`] (x, y) apart, 8 to a row). Not its -OLM sibling: that one is RGBA8, 7x7 cells of 139x134, other
/// icons.
pub const FONT: &str = "font/Region/STD/Ext-Operation.bffnt.cmp";
const FONT_BNTX: usize = 0x1000;
const FONT_PITCH: (usize, usize) = (123, 118);
/// The code points of the Switch buttons' icons in [`FONT`] (an MSBT tag's U+F0xx), and the button each is.
pub const FONT_CELLS: [(u32, &str); 18] = [
    (0xF000, "a"),
    (0xF001, "b"),
    (0xF002, "x"),
    (0xF003, "y"),
    (0xF010, "a"),
    (0xF011, "b"),
    (0xF012, "x"),
    (0xF013, "y"),
    (0xF020, "a"),
    (0xF021, "b"),
    (0xF022, "x"),
    (0xF023, "y"),
    (0xF060, "l"),
    (0xF061, "r"),
    (0xF062, "zl"),
    (0xF063, "zr"),
    (0xF094, "plus"),
    (0xF095, "minus"),
];
/// The keyboard's default key for each Switch button, in `HOS_SW_*` order: the first of each button's keys
/// (host/nn_hid.c key_default), the icons drawn before host/prompts.c points them at the controls.
pub const KEY_DEFAULT: [usize; 16] =
    [0x45, 0x10, 0x20, 0x01, 0x11, 0x43, 0x51, 0x52, 0x5A, 0x58, 0x09, 0x4D, 0x31, 0x32, 0x33, 0x34];
/// The faces, in `HOS_PROMPT_*` order after the Switch's.
pub const FACES: [&str; 5] = ["xbox", "ps4", "ps5", "steamdeck", "keyboard"];
/// The recipe ([`crate::cache`]): another makes the files again.
const RECIPE: &str = "kirby prompts 1";

/// A face's icons and what the controls choose them by: a selector is a pad input's number (`HOS_PAD_*`), or a key
/// code for the keyboard.
pub struct Face {
    icons: Icons,
    /// Each selector the face has an icon for.
    has: Vec<bool>,
    /// The default selector of each Switch button (`HOS_SW_*`).
    defaults: [usize; 16],
}

impl Face {
    /// The face `name`, its icons from Kenney's fonts in `kenney` (the faces') and `keyboard` (the keyboard's).
    pub fn new(name: &str, kenney: &Path, keyboard: &Path) -> Result<Face> {
        if name == "keyboard" {
            let path = keyboard.join(keys::FONT);
            let bytes = std::fs::read(&path).map_err(|e| Error::io(&path, e))?;
            let icons = key_icons(&bytes)?;
            let has = (0..256).map(|k| icons.has(k)).collect();
            return Ok(Face { icons, has, defaults: KEY_DEFAULT });
        }
        let spec = faces::face(name).ok_or_else(|| Error::format("prompts", format!("no face {name}")))?;
        let path = kenney.join(spec.font);
        let bytes = std::fs::read(&path).map_err(|e| Error::io(&path, e))?;
        let icons = Icons::new(name, &[], Some(&bytes))?;
        let has = (0..PADS.len()).map(|p| icons.has(p)).collect();
        Ok(Face { icons, has, defaults: std::array::from_fn(|sw| faces::pad(faces::DEFAULT[sw])) })
    }

    /// How many selectors the variants have a place for: 17 pad inputs, or 256 key codes.
    fn selectors(&self) -> usize {
        self.has.len()
    }

    fn has(&self, sel: usize) -> bool {
        self.has.get(sel).copied().unwrap_or(false)
    }
}

/// The keyboard face's icon for each key code (a Windows virtual key, 1 to 255): Kenney's, a key it has none for as its
/// "ANY" key ([`keys::kenney_name`]).
fn key_icons(bytes: &[u8]) -> Result<Icons> {
    let f = ttf_parser::Face::parse(bytes, 0)
        .map_err(|e| Error::format(keys::FONT, format!("not a font this reads ({e})")))?;
    let mut mapped = std::collections::HashSet::new();
    if let Some(cmap) = f.tables().cmap {
        for s in cmap.subtables {
            if s.is_unicode() {
                s.codepoints(|c| {
                    if let Some(g) = s.glyph_index(c) {
                        mapped.insert(g.0);
                    }
                });
            }
        }
    }
    let outlines = (0..256u32)
        .map(|k| {
            let g = f.glyph_index_by_name(&keys::kenney_name(k)).filter(|g| k > 0 && mapped.contains(&g.0))?;
            Some(Outline::of(&f, g))
        })
        .collect();
    Ok(Icons::of(outlines, f64::from(f.units_per_em())))
}

/// A label's new (R, G): the selector's icon as large as the old ink's box and in its place, R its silhouette seen from
/// outside.
fn redrawn(icons: &Icons, sel: usize, green: &Image) -> Result<(Image, Image)> {
    let (x0, y0, x1, y1) =
        green.threshold(127).bbox().ok_or_else(|| Error::format("prompts", "a label with no ink"))?;
    let m = icons.masks(sel, (x1 - x0).max(y1 - y0));
    let at = |a: usize, b: usize, size: usize| (a as i64 + b as i64 - size as i64).div_euclid(2);
    let (ax, ay) = (at(x0, x1, m.icon.width), at(y0, y1, m.icon.height));
    let (mut ink, mut body) = (Image::grey(green.width, green.height), Image::grey(green.width, green.height));
    ink.place(&m.icon, ax, ay);
    body.place(&m.shape, ax, ay);
    Ok((body.invert(), ink))
}

/// A BC5 texture's place for its block (x, y), from its data's start.
fn bc5_block(t: &Texture, x: usize, y: usize) -> usize {
    gob_offset(x * 16, y, t.gobs, (t.width / 4 * 16).div_ceil(64))
}

/// A BC5 texture of `b` as (R, G).
fn decode_bc5(b: &[u8], t: &Texture) -> Result<(Image, Image)> {
    if t.format >> 8 != BC5 {
        return Err(Error::format("prompts", format!("texture format {:#x}, not BC5", t.format)));
    }
    let (mut red, mut green) = (Image::grey(t.width, t.height), Image::grey(t.width, t.height));
    for by in 0..t.height / 4 {
        for bx in 0..t.width / 4 {
            let at = t.data + bc5_block(t, bx, by);
            let block = b.get(at..at + 16).ok_or_else(|| Error::format("prompts", "a label past its archive"))?;
            for (k, (r, g)) in bc4_decode(&block[..8]).into_iter().zip(bc4_decode(&block[8..])).enumerate() {
                red.px_mut(bx * 4 + k % 4, by * 4 + k / 4)[0] = r;
                green.px_mut(bx * 4 + k % 4, by * 4 + k / 4)[0] = g;
            }
        }
    }
    Ok((red, green))
}

/// The 16 values of a grey image's block (x, y), row by row.
fn block_of(im: &Image, x: usize, y: usize) -> [u8; 16] {
    std::array::from_fn(|k| im.at(x * 4 + k % 4, y * 4 + k / 4))
}

/// `red` and `green` (the texture's size) written over its blocks in `out`, its data at `base`.
fn encode_bc5(out: &mut [u8], base: usize, t: &Texture, red: &Image, green: &Image) {
    for by in 0..t.height / 4 {
        for bx in 0..t.width / 4 {
            let at = base + bc5_block(t, bx, by);
            out[at..at + 8].copy_from_slice(&bc4_encode(&block_of(red, bx, by)));
            out[at + 8..at + 16].copy_from_slice(&bc4_encode(&block_of(green, bx, by)));
        }
    }
}

/// One redrawn texture's variants: its Switch button, where its bytes are (an offset and a length, or a cell's
/// blocks), its default selector and each selector's bytes.
struct Entry {
    sw: usize,
    offset: u32,
    length: u32,
    default: usize,
    blobs: HashMap<usize, Vec<u8>>,
}

/// The variants file: "KBIV", u32 entries, u32 selectors, then per entry u32 Switch button (`HOS_SW_*`), its offset,
/// its length, the place in this file of its table and its default selector; each table is a u32 place in this file
/// for each selector, of that selector's bytes, 0 where it has none; the bytes after the tables, each different one
/// once.
fn pack_var(entries: &[Entry], selectors: usize) -> Vec<u8> {
    let tables = 12 + 20 * entries.len();
    let place = tables + 4 * selectors * entries.len();
    let mut var = VAR_MAGIC.to_vec();
    var.extend_from_slice(&(entries.len() as u32).to_le_bytes());
    var.extend_from_slice(&(selectors as u32).to_le_bytes());
    let (mut tabs, mut body, mut seen) = (Vec::new(), Vec::new(), HashMap::<&[u8], u32>::new());
    for e in entries {
        for v in [e.sw as u32, e.offset, e.length, (tables + tabs.len()) as u32, e.default as u32] {
            var.extend_from_slice(&v.to_le_bytes());
        }
        for sel in 0..selectors {
            let at = match e.blobs.get(&sel) {
                None => 0,
                Some(blob) => *seen.entry(blob).or_insert_with(|| {
                    body.extend_from_slice(blob);
                    (place + body.len() - blob.len()) as u32
                }),
            };
            tabs.extend_from_slice(&at.to_le_bytes());
        }
    }
    var.extend(tabs);
    var.extend(body);
    var
}

/// An archive's bytes (the SARC, unwrapped) with the face's icons in its labels, on the default controls; and its
/// variants (an entry's offset: its texture's in the SARC, its length: from there to its last block's end).
pub fn redraw(parts: &[u8], face: &Face) -> Result<(Vec<u8>, Vec<u8>)> {
    let mut u = parts.to_vec();
    let range = crate::sarc::entries(parts, "a button-icon archive")?
        .into_iter()
        .find(|e| e.name.as_deref() == Some(BNTX))
        .ok_or_else(|| Error::format("prompts", format!("no {BNTX} in the archive")))?
        .range;
    let tex: HashMap<String, Texture> = texture::bntx_textures(&parts[range.clone()])?.into_iter().collect();
    let mut entries = Vec::new();
    for (name, sw) in LABELS {
        let sw = faces::sw(sw);
        let default = face.defaults[sw];
        // (an archive other than the common one holds only some labels)
        let (true, Some(t)) = (face.has(default), tex.get(name)) else { continue };
        let (_, green) = decode_bc5(&parts[range.clone()], t)?;
        let span = bc5_block(t, t.width / 4 - 1, t.height / 4 - 1) + 16;
        let mut blobs = HashMap::new();
        for sel in (0..face.selectors()).filter(|&s| face.has(s)) {
            let (r, g) = redrawn(&face.icons, sel, &green)?;
            let mut scratch = vec![0u8; span];
            encode_bc5(&mut scratch, 0, t, &r, &g);
            if sel == default {
                encode_bc5(&mut u, range.start + t.data, t, &r, &g);
            }
            blobs.insert(sel, scratch);
        }
        entries.push(Entry { sw, offset: (range.start + t.data) as u32, length: span as u32, default, blobs });
    }
    Ok((u, pack_var(&entries, face.selectors())))
}

/// {code point: glyph index} from a BFFNT's CMAP sections (the scan kind: a count, then a code and a glyph index each).
fn font_cells(font: &[u8]) -> HashMap<u32, u32> {
    let word = |at: usize| font.get(at..at + 4).map(|b| u32::from_le_bytes(b.try_into().expect("4 bytes")));
    let mut cells = HashMap::new();
    let mut at = font.windows(4).position(|w| w == b"CMAP");
    let mut hops = 0;
    while let Some(a) = at {
        let (Some(kind), Some(next)) =
            (font.get(a + 16..a + 18).map(|b| u16::from_le_bytes([b[0], b[1]])), word(a + 20))
        else {
            break;
        };
        if kind == 2 {
            for i in 0..word(a + 0x18).unwrap_or(0) as usize {
                if let (Some(code), Some(glyph)) = (word(a + 0x1C + 8 * i), word(a + 0x20 + 8 * i)) {
                    cells.insert(code, glyph);
                }
            }
        }
        hops += 1;
        at = (next >= 8 && hops < 1024).then(|| next as usize - 8);
    }
    cells
}

/// `im` upside down.
fn flip(im: &Image) -> Image {
    let row = im.width * im.channels;
    let mut out = im.clone();
    for (y, dst) in out.data.chunks_exact_mut(row).enumerate() {
        let src = (im.height - 1 - y) * row;
        dst.copy_from_slice(&im.data[src..src + row]);
    }
    out
}

/// A grey image as BC4 blocks, row by row.
fn bc4_blocks(im: &Image) -> Vec<u8> {
    let mut out = Vec::with_capacity(im.width * im.height / 2);
    for by in 0..im.height / 4 {
        for bx in 0..im.width / 4 {
            out.extend_from_slice(&bc4_encode(&block_of(im, bx, by)));
        }
    }
    out
}

/// A text font's bytes (a BFFNT, unwrapped) with the face's icons in the cells of the Switch buttons ([`FONT_CELLS`]),
/// on the default controls, each as large as the old ink's box and in its place, the rest of the file as it is; and
/// its variants, per cell: an entry's offset is the cell's first block's column | its row << 16 and its length its
/// blocks' width | height << 16 (in the sheet as stored, upside down), and each selector's bytes are those blocks, row
/// by row.
pub fn redraw_font(raw: &[u8], face: &Face) -> Result<(Vec<u8>, Vec<u8>)> {
    if raw.get(FONT_BNTX..FONT_BNTX + 4) != Some(b"BNTX") {
        return Err(Error::format("prompts", "no BNTX at the font's sheets"));
    }
    let mut font = raw.to_vec();
    let b = &raw[FONT_BNTX..];
    let t = texture::bntx_textures(b)?
        .into_iter()
        .find(|(n, _)| n == "0")
        .map(|(_, t)| t)
        .ok_or_else(|| Error::format("prompts", "no sheet 0 in the font"))?;
    let mut sheet = flip(&texture::decode(b, &t)?);
    let cells = font_cells(raw);
    let (pw, ph) = FONT_PITCH;
    // (the icon of `sel` as large as the old ink's box, in its place and inside the cell)
    let icon_in = |sel: usize, (x0, y0, x1, y1): (usize, usize, usize, usize)| {
        let m = face.icons.masks(sel, (x1 - x0).max(y1 - y0));
        let mut new = Image::grey(pw, ph);
        let at = |a: usize, b: usize, size: usize, cell: usize| {
            (a as i64 + b as i64 - size as i64).div_euclid(2).max(0).min(cell as i64 - size as i64)
        };
        new.place(&m.icon, at(x0, x1, m.icon.width, pw), at(y0, y1, m.icon.height, ph));
        new
    };
    let mut drawn = Vec::new(); // (the Switch button, the cell's place, its ink's box)
    for (code, sw) in FONT_CELLS {
        let sw = faces::sw(sw);
        let Some(&glyph) = cells.get(&code) else { continue };
        if glyph >= 64 || !face.has(face.defaults[sw]) {
            continue;
        }
        let (x, y) = (glyph as usize % 8 * pw, glyph as usize / 8 * ph);
        if let Some(bx) = sheet.crop(x as i64, y as i64, (x + pw) as i64, (y + ph) as i64).threshold(127).bbox() {
            drawn.push((sw, (x, y), bx));
        }
    }
    for &(sw, (x, y), bx) in &drawn {
        sheet.place(&icon_in(face.defaults[sw], bx), x as i64, y as i64);
    }
    let height = sheet.height;
    let mut mask = Image::grey(sheet.width, height);
    let mut entries = Vec::new();
    for &(sw, (x, y), bx) in &drawn {
        mask.place(&Image::new(pw, ph, 1, &[255]), x as i64, y as i64);
        let sy = height - y - ph; // (the cell's rows as stored)
        let (bx0, by0, bx1, by1) = (x / 4, sy / 4, (x + pw).div_ceil(4), (sy + ph).div_ceil(4));
        // (the blocks as stored, the cell with each icon over the rest as it is: a block holds the cells' edges)
        let (cx, cy) = (bx0 as i64 * 4, height as i64 - by1 as i64 * 4);
        let mut blobs = HashMap::new();
        for sel in (0..face.selectors()).filter(|&s| face.has(s)) {
            let mut part = sheet.crop(cx, cy, bx1 as i64 * 4, height as i64 - by0 as i64 * 4);
            part.place(&icon_in(sel, bx), x as i64 - cx, y as i64 - cy);
            blobs.insert(sel, bc4_blocks(&flip(&part)));
        }
        let (offset, length) = ((by0 << 16 | bx0) as u32, ((by1 - by0) << 16 | (bx1 - bx0)) as u32);
        entries.push(Entry { sw, offset, length, default: face.defaults[sw], blobs });
    }
    let stored = flip(&sheet);
    for (off, data) in
        texture::runs(&t, &stored, None, Some(&flip(&mask)), &|tx, srgb| texture::encode_for(&t, tx, srgb))
    {
        font[FONT_BNTX + off..FONT_BNTX + off + data.len()].copy_from_slice(&data);
    }
    Ok((font, pack_var(&entries, face.selectors())))
}

/// A file's variants' path: `.var` for `.cmp`.
fn var_of(path: &Path) -> PathBuf {
    path.with_extension("var")
}

/// Each face's files ([`FACES`]) in `out/<face>/`, from the data romfs in `data` and Kenney's fonts under `root`'s
/// `third_party/`, made again only when what they are made from changed (`work`: the work folder, whose `assets/`
/// caches them).
pub fn make(data: &Path, root: &Path, out: &Path, work: &Path, r: &Reporter) -> Result<()> {
    let (kenney, keyboard) = (root.join("third_party/kenney_input"), root.join("third_party/kenney_input_keyboard"));
    let cache = Cache::open(&work.join("assets"));
    let mut key = Key::new();
    key.text("recipe", RECIPE);
    let mut sources: Vec<&str> = vec![FONT];
    sources.extend(ARCHIVES);
    let sources: Vec<&str> = sources.into_iter().filter(|rel| *rel == PARTS || data.join(rel).is_file()).collect();
    for rel in &sources {
        cache.key_file(&mut key, rel, &data.join(rel))?;
    }
    cache.key_tree(&mut key, "kenney", &kenney, ".otf")?;
    cache.key_tree(&mut key, "kenney keyboard", &keyboard, ".otf")?;
    let mut outputs = Vec::new();
    for face in FACES {
        for rel in &sources {
            let p = out.join(face).join(rel);
            outputs.push(var_of(&p));
            outputs.push(p);
        }
    }
    if cache.fresh("kirby-prompts", &key) {
        r.log("prompts: the button icons made from the same files: kept");
        return cache.save();
    }
    cache.forget("kirby-prompts")?;
    let mut read = HashMap::new();
    for rel in &sources {
        let p = data.join(rel);
        let bytes = std::fs::read(&p).map_err(|e| Error::io(&p, e))?;
        read.insert(*rel, unwrap(&bytes).map_err(|e| Error::format(*rel, e))?);
    }
    let made: Vec<Result<()>> = std::thread::scope(|s| {
        let jobs: Vec<_> = FACES
            .iter()
            .map(|&face| {
                let (read, kenney, keyboard) = (&read, &kenney, &keyboard);
                s.spawn(move || -> Result<()> {
                    let f = Face::new(face, kenney, keyboard)?;
                    for (rel, bytes) in read {
                        let (new, var) = if *rel == FONT { redraw_font(bytes, &f)? } else { redraw(bytes, &f)? };
                        let p = out.join(face).join(rel);
                        fsx::write_atomic(&p, &wrap_stored(&new))?;
                        fsx::write_atomic(&var_of(&p), &var)?;
                    }
                    Ok(())
                })
            })
            .collect();
        jobs.into_iter()
            .map(|j| j.join().unwrap_or_else(|_| Err(Error::format("prompts", "a face's worker stopped"))))
            .collect()
    });
    made.into_iter().collect::<Result<Vec<()>>>()?;
    cache.record("kirby-prompts", &key, &outputs)?;
    r.log(format!("prompts: the button icons of {} faces, {} files each", FACES.len(), sources.len()));
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const W: usize = 128;

    fn root() -> PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../..")
    }

    fn face(name: &str) -> Face {
        let r = root();
        Face::new(name, &r.join("third_party/kenney_input"), &r.join("third_party/kenney_input_keyboard")).unwrap()
    }

    fn put(d: &mut [u8], at: usize, v: &[u8]) {
        d[at..at + v.len()].copy_from_slice(v);
    }

    /// A BNTX of these 128x128 BC5 textures (16 GOBs high blocks), each 0x20000 bytes from 0x10000.
    fn bntx(names: &[&str]) -> Vec<u8> {
        let mut b = vec![0u8; 0x10000 + 0x20000 * names.len()];
        put(&mut b, 0x24, &(names.len() as u32).to_le_bytes());
        put(&mut b, 0x28, &0x100u64.to_le_bytes());
        for (i, name) in names.iter().enumerate() {
            let (brti, nm, mips) = (0x8000 + 0x200 * i, 0x4000 + 0x40 * i, 0x6000 + 0x10 * i);
            put(&mut b, 0x100 + 8 * i, &(brti as u64).to_le_bytes());
            put(&mut b, brti + 0x60, &(nm as u64).to_le_bytes());
            put(&mut b, nm, &(name.len() as u16).to_le_bytes());
            put(&mut b, nm + 2, name.as_bytes());
            put(&mut b, brti + 0x1C, &(BC5 << 8 | 1).to_le_bytes());
            put(&mut b, brti + 0x24, &(W as u32).to_le_bytes());
            put(&mut b, brti + 0x28, &(W as u32).to_le_bytes());
            put(&mut b, brti + 0x34, &4u32.to_le_bytes());
            put(&mut b, brti + 0x70, &(mips as u64).to_le_bytes());
            put(&mut b, mips, &((0x10000 + 0x20000 * i) as u64).to_le_bytes());
        }
        b
    }

    /// A ring (or a disc, `width` 0) of 255 on 0 in a `w` x `h` image, centred at (cx, cy).
    fn ring(w: usize, h: usize, (cx, cy, r): (f64, f64, f64), width: f64) -> Image {
        let mut im = Image::grey(w, h);
        for y in 0..h {
            for x in 0..w {
                let d = ((x as f64 + 0.5 - cx).powi(2) + (y as f64 + 0.5 - cy).powi(2)).sqrt();
                if d <= r && (width == 0.0 || d >= r - width) {
                    im.px_mut(x, y)[0] = 255;
                }
            }
        }
        im
    }

    fn texture(b: &[u8], name: &str) -> Texture {
        texture::bntx_textures(b).unwrap().into_iter().find(|(n, _)| n == name).unwrap().1
    }

    /// A SARC whose BNTX holds these textures, each a label: a ring in G (its ink) on R 255.
    fn labeled(names: &[&str]) -> Vec<u8> {
        let mut b = bntx(names);
        let (red, green) = (Image::new(W, W, 1, &[255]), ring(W, W, (64.0, 64.0, 28.0), 4.0));
        for name in names {
            let t = texture(&b, name);
            encode_bc5(&mut b, t.data, &t, &red, &green);
        }
        crate::sarc::tests::build(&[(BNTX, &b)])
    }

    fn bntx_range(arc: &[u8]) -> std::ops::Range<usize> {
        crate::sarc::entries(arc, "test").unwrap().into_iter().find(|e| e.name.as_deref() == Some(BNTX)).unwrap().range
    }

    #[test]
    fn a_bc5_label_reads_back_and_the_other_texture_stays() {
        let mut b = bntx(&["one^t", "two^t"]);
        let before = b[0x30000..0x50000].to_vec();
        let (green, red) = (ring(W, W, (64.0, 64.0, 40.0), 0.0), ring(W, W, (64.0, 64.0, 40.0), 0.0).invert());
        let t = texture(&b, "one^t");
        encode_bc5(&mut b, t.data, &t, &red, &green);
        assert_eq!(b[0x30000..0x50000], before[..]); // (the second texture's blocks)
        let (r2, g2) = decode_bc5(&b, &t).unwrap();
        for (got, want) in [(r2, red), (g2, green)] {
            let diff: u64 = got.data.iter().zip(&want.data).map(|(&a, &b)| u64::from(a.abs_diff(b))).sum();
            assert!(diff / (W * W) as u64 <= 2); // (a flat disc: BC4 holds it to a level or two at the rim)
        }
    }

    /// The variants: a table per label, the default selector's bytes the ones in the archive, each place in the file.
    fn check_variants(out: &[u8], var: &[u8], labels: usize) {
        let word = |at: usize| u32::from_le_bytes(var[at..at + 4].try_into().unwrap()) as usize;
        assert_eq!(&var[..4], VAR_MAGIC);
        assert_eq!((word(4), word(8)), (labels, PADS.len()));
        let mut seen = std::collections::HashSet::new();
        for i in 0..labels {
            let (sw, off, span, tab, default) =
                (word(12 + 20 * i), word(16 + 20 * i), word(20 + 20 * i), word(24 + 20 * i), word(28 + 20 * i));
            seen.insert((sw, off));
            let at = word(tab + 4 * default);
            assert_eq!(var[at..at + span], out[off..off + span]);
            for sel in 0..PADS.len() {
                let at = word(tab + 4 * sel);
                assert!(at == 0 || at + span <= var.len());
            }
        }
        assert_eq!(seen.len(), labels); // (each label's texture once)
    }

    #[test]
    fn a_redraw_changes_only_the_labels_blocks() {
        let mut names: Vec<&str> = LABELS.iter().map(|l| l.0).collect();
        names.push("BtnIconBase^t");
        let arc = labeled(&names);
        let (out, var) = redraw(&arc, &face("xbox")).unwrap();
        assert_eq!(out.len(), arc.len());
        let s = bntx_range(&arc).start;
        let changed: Vec<usize> = (0..arc.len()).filter(|&i| arc[i] != out[i]).collect();
        assert!(!changed.is_empty());
        // (BtnIconBase's blocks are not a label's)
        assert!(changed.iter().all(|&i| (s + 0x10000..s + 0x10000 + 0x20000 * LABELS.len()).contains(&i)));
        let nb = &out[bntx_range(&out)];
        let (r, g) = decode_bc5(nb, &texture(nb, "BtnIconA^t")).unwrap();
        let (x0, _, x1, _) = g.threshold(127).bbox().unwrap();
        assert!(x1 - x0 > 40); // (the new icon is drawn, about the old one's size)
        assert_eq!(r.at(0, 0), 255); // (R is 255 outside the label)
        check_variants(&out, &var, LABELS.len());
    }

    #[test]
    fn an_archive_holding_one_label_has_that_one_redrawn() {
        // (issue #14: the DLC marker's archive, and three others, hold a BtnIconA^t of their own and no other label)
        let arc = labeled(&["BtnIconA^t", "BtnIconBase^t"]);
        let (out, var) = redraw(&arc, &face("xbox")).unwrap();
        let s = bntx_range(&arc).start;
        let changed: Vec<usize> = (0..arc.len()).filter(|&i| arc[i] != out[i]).collect();
        assert!(!changed.is_empty() && changed.iter().all(|&i| (s + 0x10000..s + 0x30000).contains(&i)));
        check_variants(&out, &var, 1);
        assert_eq!(u32::from_le_bytes(var[12..16].try_into().unwrap()) as usize, faces::sw("a"));
    }

    #[test]
    fn the_keyboard_face_has_a_key_for_each_code() {
        let f = face("keyboard");
        assert_eq!(f.selectors(), 256);
        assert!((1..256).all(|k| f.has(k)) && !f.has(0));
        assert!(f.defaults.iter().all(|&k| f.has(k)));
        assert_ne!(f.icons.masks(0x45, 32).icon.data, f.icons.masks(0x46, 32).icon.data); // (E and F)
    }

    #[test]
    fn a_fonts_cells_are_redrawn_and_the_rest_kept() {
        let mut b = vec![0u8; 0x1000 + 0x80000];
        put(&mut b, 0, b"BNTX");
        put(&mut b, 0x24, &1u32.to_le_bytes());
        put(&mut b, 0x28, &0x100u64.to_le_bytes());
        put(&mut b, 0x100, &0x800u64.to_le_bytes());
        put(&mut b, 0x860, &0x400u64.to_le_bytes());
        put(&mut b, 0x400, &1u16.to_le_bytes());
        b[0x402] = b'0';
        put(&mut b, 0x81C, &0x1D01u32.to_le_bytes());
        put(&mut b, 0x824, &1024u32.to_le_bytes());
        put(&mut b, 0x828, &1024u32.to_le_bytes());
        put(&mut b, 0x834, &4u32.to_le_bytes());
        put(&mut b, 0x870, &0x600u64.to_le_bytes());
        put(&mut b, 0x600, &0x1000u64.to_le_bytes());
        let t = texture(&b, "0");
        let (pw, ph) = FONT_PITCH;
        let mut sheet = Image::grey(1024, 1024);
        for g in [2, 3] {
            // (cells 2 and 3: a ring each, in the sheet the right way up)
            let (x, y) = (g % 8 * pw, g / 8 * ph);
            sheet.place(&ring(pw, ph, (55.0, 55.0, 45.0), 8.0), x as i64, y as i64);
        }
        for (off, data) in texture::runs(&t, &flip(&sheet), None, None, &|tx, s| texture::encode_for(&t, tx, s)) {
            put(&mut b, off, &data);
        }
        let mut font = vec![0u8; FONT_BNTX + b.len() + 0x1000];
        put(&mut font, FONT_BNTX, &b);
        let mut cmap = b"CMAP".to_vec();
        cmap.extend_from_slice(&0x28u32.to_le_bytes());
        for v in [0u32, 0xFFFF] {
            cmap.extend_from_slice(&v.to_le_bytes());
        }
        cmap.extend_from_slice(&[2, 0, 0, 0]); // (kind 2, the scan's)
        for v in [0u32, 2, 0xF000, 2, 0xF002, 3] {
            cmap.extend_from_slice(&v.to_le_bytes());
        }
        put(&mut font, 0x100, &cmap);
        assert_eq!(font_cells(&font), HashMap::from([(0xF000, 2), (0xF002, 3)]));
        let (out, var) = redraw_font(&font, &face("xbox")).unwrap();
        assert_eq!(out.len(), font.len());
        assert_eq!(out[..FONT_BNTX], font[..FONT_BNTX]); // (the header, as it was)
        let nb = &out[FONT_BNTX..];
        let got = flip(&texture::decode(nb, &texture(nb, "0")).unwrap());
        let cell = |im: &Image, g: usize| im.crop((g * pw) as i64, 0, (g * pw + pw) as i64, ph as i64).data;
        assert_ne!(cell(&got, 2), cell(&sheet, 2)); // (A: drawn)
        let word = |at: usize| u32::from_le_bytes(var[at..at + 4].try_into().unwrap()) as usize;
        assert_eq!(&var[..4], VAR_MAGIC);
        assert_eq!((word(4), word(8)), (2, PADS.len())); // (a cell each for A and X)
        let (off, span, tab, default) = (word(16), word(20), word(24), word(28));
        assert_eq!((off & 0xFFFF, off >> 16), (2 * pw / 4, (1024 - ph) / 4)); // (cell 2's first block, as stored)
        let at = word(tab + 4 * default);
        assert!(at > 0 && (span & 0xFFFF) * (span >> 16) * 8 + at <= var.len());
        // (the default's bytes are the blocks the file holds: host/prompts.c writes the others over them)
        let mut stored = Vec::new();
        for by in 0..span >> 16 {
            for bx in 0..span & 0xFFFF {
                let p = t.block_at((off & 0xFFFF) + bx, (off >> 16) + by);
                stored.extend_from_slice(&nb[p..p + 8]);
            }
        }
        assert_eq!(var[at..at + stored.len()], stored[..]);
        assert_eq!(got.crop(4 * pw as i64, 0, 1024, ph as i64).bbox(), None); // (nothing past the two cells)
    }

    #[test]
    fn every_archive_the_romfs_holds_is_written_with_its_variants_and_kept_after() {
        let d = std::env::temp_dir().join(format!("kirby-prompts-{}", std::process::id()));
        let (data, out, work) = (d.join("romfs"), d.join("out"), d.join("work"));
        let marker = "lyt/Wmap/MarkerDlcStage/Body.arc.cmp";
        let labels: Vec<&str> = LABELS.iter().map(|l| l.0).collect();
        for (rel, names) in [(PARTS, labels), (marker, vec!["BtnIconA^t", "BtnIconBase^t"])] {
            let p = data.join(rel);
            std::fs::create_dir_all(p.parent().unwrap()).unwrap();
            std::fs::write(p, wrap_stored(&labeled(&names))).unwrap();
        }
        let r = Reporter::to(build_core::report::Format::Text, Box::new(std::io::sink()));
        make(&data, &root(), &out, &work, &r).unwrap();
        for face in FACES {
            for rel in [PARTS, marker] {
                let p = out.join(face).join(rel);
                assert!(p.is_file() && var_of(&p).is_file(), "{}", p.display());
            }
            assert!(!out.join(face).join("lyt/Arena").exists()); // (not in this romfs: nothing written)
            assert!(!out.join(face).join(FONT).exists());
        }
        let before = unwrap(&std::fs::read(data.join(marker)).unwrap()).unwrap();
        let after = unwrap(&std::fs::read(out.join("ps5").join(marker)).unwrap()).unwrap();
        assert_ne!(after, before); // (its A redrawn)
        let stamp = std::fs::metadata(out.join("xbox").join(PARTS)).unwrap().modified().unwrap();
        make(&data, &root(), &out, &work, &r).unwrap();
        assert_eq!(std::fs::metadata(out.join("xbox").join(PARTS)).unwrap().modified().unwrap(), stamp); // (kept)
        std::fs::remove_dir_all(d).unwrap();
    }
}
