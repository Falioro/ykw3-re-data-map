//! IVFC Level-3 RomFS parser and selective extractor for unencrypted `.3ds` ROMs.
//!
//! Mirrors `tools/romfs_extract.py`.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

pub const CHUNK_SIZE: usize = 4 * 1024 * 1024;
pub const SENTINEL: u32 = 0xFFFF_FFFF;

#[derive(Debug, Clone)]
pub struct IvfcLayout {
    pub romfs_offset_abs: u64,
    pub romfs_size: u64,
    pub level3_offset_abs: u64,
    pub dir_entry_offset_rel_l3: u64,
    pub dir_entry_size: usize,
    pub file_entry_offset_rel_l3: u64,
    pub file_entry_size: usize,
    pub file_data_offset_abs: u64,
}

#[derive(Debug, Clone)]
pub struct RomFsFile {
    pub romfs_path: String,
    pub size: u64,
    pub l3_data_rel: u64,
    pub abs_offset_3ds: u64,
}

fn align_up(val: u64, align: u64) -> u64 {
    (val + align - 1) & !(align - 1)
}

pub fn parse_ivfc_layout(rom_path: &Path, part0_offset: Option<u64>) -> Result<IvfcLayout, String> {
    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let p0 = match part0_offset {
        Some(o) => o,
        None => {
            let mut magic = [0u8; 4];
            f.seek(SeekFrom::Start(0x100))
                .and_then(|_| f.read_exact(&mut magic))
                .map_err(|e| format!("read NCSD: {e}"))?;
            if &magic != b"NCSD" {
                return Err("Missing NCSD magic at 0x100".to_string());
            }
            let mut b = [0u8; 8];
            f.seek(SeekFrom::Start(0x120))
                .and_then(|_| f.read_exact(&mut b))
                .map_err(|e| format!("read part0: {e}"))?;
            let p0_u = u32::from_le_bytes(b[0..4].try_into().unwrap()) as u64;
            let p0_sz = u32::from_le_bytes(b[4..8].try_into().unwrap()) as u64;
            if p0_sz == 0 {
                return Err("Partition 0 is empty".to_string());
            }
            p0_u * 0x200
        }
    };

    let mut magic = [0u8; 4];
    f.seek(SeekFrom::Start(p0 + 0x100))
        .and_then(|_| f.read_exact(&mut magic))
        .map_err(|e| format!("read NCCH: {e}"))?;
    if &magic != b"NCCH" {
        return Err(format!("Missing NCCH magic at 0x{:X}", p0 + 0x100));
    }
    let mut flag = [0u8; 1];
    f.seek(SeekFrom::Start(p0 + 0x18F))
        .and_then(|_| f.read_exact(&mut flag))
        .map_err(|e| format!("read flag: {e}"))?;
    if (flag[0] & 0x04) == 0 {
        return Err(format!(
            "Partition 0 is encrypted (NCCH+0x18F=0x{:02X})",
            flag[0]
        ));
    }

    let mut rd = [0u8; 8];
    f.seek(SeekFrom::Start(p0 + 0x1B0))
        .and_then(|_| f.read_exact(&mut rd))
        .map_err(|e| format!("read romfs desc: {e}"))?;
    let romfs_abs = p0 + u32::from_le_bytes(rd[0..4].try_into().unwrap()) as u64 * 0x200;
    let romfs_sz = u32::from_le_bytes(rd[4..8].try_into().unwrap()) as u64 * 0x200;

    let mut ivfc = [0u8; 0x60];
    f.seek(SeekFrom::Start(romfs_abs))
        .and_then(|_| f.read_exact(&mut ivfc))
        .map_err(|e| format!("read IVFC: {e}"))?;
    if &ivfc[0..4] != b"IVFC" {
        return Err(format!("Missing IVFC magic at 0x{romfs_abs:X}"));
    }
    let master_hash_sz = u32::from_le_bytes(ivfc[8..12].try_into().unwrap()) as u64;
    let blk_log2 = u32::from_le_bytes(
        ivfc[0x0C + 2 * 0x18 + 16..0x0C + 2 * 0x18 + 20]
            .try_into()
            .unwrap(),
    );
    let block_size = 1u64 << blk_log2;
    let level3_rel = align_up(0x60 + master_hash_sz, block_size);
    let level3_abs = romfs_abs + level3_rel;

    let mut l3 = [0u8; 0x28];
    f.seek(SeekFrom::Start(level3_abs))
        .and_then(|_| f.read_exact(&mut l3))
        .map_err(|e| format!("Truncated Level-3 RomFS header: {e}"))?;
    let u = |o: usize| u32::from_le_bytes(l3[o..o + 4].try_into().unwrap());
    if u(0) != 0x28 {
        return Err(format!(
            "Unexpected RomFS Level-3 header size: 0x{:X}",
            u(0)
        ));
    }
    Ok(IvfcLayout {
        romfs_offset_abs: romfs_abs,
        romfs_size: romfs_sz,
        level3_offset_abs: level3_abs,
        dir_entry_offset_rel_l3: u(0x0C) as u64,
        dir_entry_size: u(0x10) as usize,
        file_entry_offset_rel_l3: u(0x1C) as u64,
        file_entry_size: u(0x20) as usize,
        file_data_offset_abs: level3_abs + u(0x24) as u64,
    })
}

fn decode_utf16_le(bytes: &[u8]) -> String {
    let units: Vec<u16> = bytes
        .as_chunks::<2>()
        .0
        .iter()
        .copied()
        .map(u16::from_le_bytes)
        .collect();
    String::from_utf16_lossy(&units)
}

fn walk_dir(
    dents: &[u8],
    fents: &[u8],
    layout: &IvfcLayout,
    dir_off: usize,
    prefix: &str,
    out: &mut Vec<RomFsFile>,
) {
    let child_dir = u32::from_le_bytes(dents[dir_off + 8..dir_off + 12].try_into().unwrap());
    let first_file = u32::from_le_bytes(dents[dir_off + 12..dir_off + 16].try_into().unwrap());
    let name_len =
        u32::from_le_bytes(dents[dir_off + 20..dir_off + 24].try_into().unwrap()) as usize;
    let dname = decode_utf16_le(&dents[dir_off + 0x18..dir_off + 0x18 + name_len]);
    let cur_path = if dname.is_empty() {
        prefix.to_string()
    } else {
        format!("{prefix}{dname}/")
    };

    let mut foff = first_file;
    while foff != SENTINEL {
        let fo = foff as usize;
        let next_file = u32::from_le_bytes(fents[fo + 4..fo + 8].try_into().unwrap());
        let data_rel = u64::from_le_bytes(fents[fo + 8..fo + 16].try_into().unwrap());
        let data_sz = u64::from_le_bytes(fents[fo + 16..fo + 24].try_into().unwrap());
        let fn_len = u32::from_le_bytes(fents[fo + 28..fo + 32].try_into().unwrap()) as usize;
        let fname = decode_utf16_le(&fents[fo + 0x20..fo + 0x20 + fn_len]);
        out.push(RomFsFile {
            romfs_path: format!("{cur_path}{fname}"),
            size: data_sz,
            l3_data_rel: data_rel,
            abs_offset_3ds: layout.file_data_offset_abs + data_rel,
        });
        foff = next_file;
    }

    let mut coff = child_dir;
    while coff != SENTINEL {
        let co = coff as usize;
        let sibling = u32::from_le_bytes(dents[co + 4..co + 8].try_into().unwrap());
        walk_dir(dents, fents, layout, co, &cur_path, out);
        coff = sibling;
    }
}

pub fn list_romfs_files(rom_path: &Path) -> Result<(IvfcLayout, Vec<RomFsFile>), String> {
    let layout = parse_ivfc_layout(rom_path, None)?;
    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut dents = vec![0u8; layout.dir_entry_size];
    let mut fents = vec![0u8; layout.file_entry_size];
    f.seek(SeekFrom::Start(
        layout.level3_offset_abs + layout.dir_entry_offset_rel_l3,
    ))
    .and_then(|_| f.read_exact(&mut dents))
    .map_err(|e| format!("Truncated RomFS dir table: {e}"))?;
    f.seek(SeekFrom::Start(
        layout.level3_offset_abs + layout.file_entry_offset_rel_l3,
    ))
    .and_then(|_| f.read_exact(&mut fents))
    .map_err(|e| format!("Truncated RomFS file table: {e}"))?;

    let mut out = Vec::new();
    walk_dir(&dents, &fents, &layout, 0, "/", &mut out);
    Ok((layout, out))
}

fn simple_glob_match(pat: &str, text: &str) -> bool {
    let (p, t) = (pat.as_bytes(), text.as_bytes());
    let (mut pi, mut ti) = (0usize, 0usize);
    let (mut star, mut match_i) = (None, 0usize);
    while ti < t.len() {
        if pi < p.len() && (p[pi] == b'?' || p[pi] == t[ti]) {
            pi += 1;
            ti += 1;
        } else if pi < p.len() && p[pi] == b'*' {
            star = Some(pi);
            match_i = ti;
            pi += 1;
        } else if let Some(s) = star {
            pi = s + 1;
            match_i += 1;
            ti = match_i;
        } else {
            return false;
        }
    }
    while pi < p.len() && p[pi] == b'*' {
        pi += 1;
    }
    pi == p.len()
}

pub fn run_cli(
    rom: &Path,
    out_dir: &Path,
    patterns: &[String],
    list: bool,
    preserve_path: bool,
    overwrite: bool,
) -> i32 {
    let (_, files) = match list_romfs_files(rom) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    if list {
        for rf in &files {
            println!(
                "{:>12}  0x{:09X}  {}",
                rf.size, rf.abs_offset_3ds, rf.romfs_path
            );
        }
        return 0;
    }
    let selected: Vec<&RomFsFile> = if !patterns.is_empty() {
        files
            .iter()
            .filter(|rf| {
                let rel = rf.romfs_path.trim_start_matches('/');
                let name = Path::new(&rf.romfs_path)
                    .file_name()
                    .and_then(|s| s.to_str())
                    .unwrap_or("");
                patterns.iter().any(|p| {
                    simple_glob_match(p.trim_start_matches('/'), rel) || simple_glob_match(p, name)
                })
            })
            .collect()
    } else {
        files
            .iter()
            .filter(|rf| {
                let rel = rf.romfs_path.trim_start_matches('/');
                !rel.contains('/') && rel.ends_with(".fa")
            })
            .collect()
    };

    if let Err(e) = std::fs::create_dir_all(out_dir) {
        eprintln!("error: {e}");
        return 1;
    }
    let mut src = match File::open(rom) {
        Ok(f) => f,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let mut buf = vec![0u8; 64 * 1024];
    for rf in selected {
        let dest: PathBuf = if preserve_path {
            out_dir.join(rf.romfs_path.trim_start_matches('/'))
        } else {
            out_dir.join(Path::new(&rf.romfs_path).file_name().unwrap_or_default())
        };
        if let Some(p) = dest.parent() {
            let _ = std::fs::create_dir_all(p);
        }
        if !overwrite && dest.is_file() && dest.metadata().is_ok_and(|m| m.len() == rf.size) {
            println!(
                "Extracted {} ({} B @ 0x{:X}) -> {}",
                rf.romfs_path,
                rf.size,
                rf.abs_offset_3ds,
                dest.display()
            );
            continue;
        }
        if let Err(e) = src.seek(SeekFrom::Start(rf.abs_offset_3ds)) {
            eprintln!("error: {e}");
            return 1;
        }
        let mut dst = match File::create(&dest) {
            Ok(f) => f,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let mut rem = rf.size as usize;
        while rem > 0 {
            let want = rem.min(buf.len());
            let n = match src.read(&mut buf[..want]) {
                Ok(0) => {
                    eprintln!("error: Unexpected EOF extracting {}", rf.romfs_path);
                    return 1;
                }
                Ok(n) => n,
                Err(e) => {
                    eprintln!("error: {e}");
                    return 1;
                }
            };
            if let Err(e) = dst.write_all(&buf[..n]) {
                eprintln!("error: {e}");
                return 1;
            }
            rem -= n;
        }
        println!(
            "Extracted {} ({} B @ 0x{:X}) -> {}",
            rf.romfs_path,
            rf.size,
            rf.abs_offset_3ds,
            dest.display()
        );
    }
    0
}
