//! NCCH crypto verification, ExeFS SHA-256 check, and reverse-LZSS `.code` extractor.
//!
//! Mirrors `tools/lzss.py`.

use std::fmt::Write as _;
use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;

use sha2::{Digest, Sha256};

pub const FOOTER_SIZE: usize = 8;
pub const PAGE_SIZE: usize = 0x1000;
pub const EXPECTED_BASE_VADDR: u32 = 0x0010_0000;

pub fn sha256_hex_upper(data: &[u8]) -> String {
    let digest = Sha256::digest(data);
    let mut s = String::with_capacity(64);
    for b in digest {
        let _ = write!(s, "{b:02X}");
    }
    s
}

pub fn hex_upper(data: &[u8]) -> String {
    let mut s = String::with_capacity(data.len() * 2);
    for b in data {
        let _ = write!(s, "{b:02X}");
    }
    s
}

#[derive(Debug, Clone)]
pub struct PartitionCryptoInfo {
    pub index: usize,
    pub partition_id: String,
    pub offset: u64,
    pub size: u64,
    pub flags_hex: String,
    pub no_crypto: bool,
    pub fixed_key: bool,
    pub encrypted: bool,
}

#[derive(Debug, Clone)]
pub struct ExHeaderInfo {
    pub name: String,
    pub compress_exefs_code: bool,
    pub compress_flag_offset_abs: u64,
    pub text_vaddr: u32,
    pub text_pages: u32,
    pub text_size: u32,
    pub ro_vaddr: u32,
    pub ro_pages: u32,
    pub ro_size: u32,
    pub data_vaddr: u32,
    pub data_pages: u32,
    pub data_size: u32,
    pub bss_size: u32,
    pub stack_size: u32,
    pub save_data_size: u64,
    pub extdata_id: String,
}

impl ExHeaderInfo {
    pub fn text_alloc(&self) -> usize {
        self.text_pages as usize * PAGE_SIZE
    }
    pub fn ro_alloc(&self) -> usize {
        self.ro_pages as usize * PAGE_SIZE
    }
    pub fn data_alloc(&self) -> usize {
        self.data_pages as usize * PAGE_SIZE
    }
    pub fn total_alloc(&self) -> usize {
        self.text_alloc() + self.ro_alloc() + self.data_alloc()
    }
    pub fn vaddr_contiguous(&self) -> bool {
        self.text_vaddr == EXPECTED_BASE_VADDR
            && self.ro_vaddr == self.text_vaddr + self.text_alloc() as u32
            && self.data_vaddr == self.ro_vaddr + self.ro_alloc() as u32
    }
}

#[derive(Debug, Clone)]
pub struct ExefsSectionMeta {
    pub name: String,
    pub rel_offset: u64,
    pub abs_offset: u64,
    pub size: usize,
    pub sha256: String,
    pub header_sha256: String,
    pub header_sha256_matches: bool,
}

#[derive(Debug, Clone)]
pub struct ExefsMeta {
    pub exefs_offset_abs: u64,
    pub exefs_size: u64,
    pub sections: Vec<ExefsSectionMeta>,
    pub code_exefs_header_sha256_matches: bool,
}

pub type ExtractedCode = (
    Vec<u8>,
    Vec<u8>,
    Vec<PartitionCryptoInfo>,
    ExHeaderInfo,
    ExefsMeta,
);

pub fn decompressed_size(data: &[u8]) -> Result<usize, String> {
    if data.len() < FOOTER_SIZE {
        return Err(format!(
            "LZSS stream too short: {} bytes (need >= {FOOTER_SIZE})",
            data.len()
        ));
    }
    let len = data.len();
    let delta = u32::from_le_bytes(data[len - 4..len].try_into().unwrap()) as usize;
    Ok(delta + len)
}

pub fn decompress(data: &[u8]) -> Result<Vec<u8>, String> {
    if data.len() < FOOTER_SIZE {
        return Err(format!("LZSS stream too short: {} bytes", data.len()));
    }
    let len = data.len();
    let dec_size = decompressed_size(data)?;
    let top_bottom = u32::from_le_bytes(data[len - 8..len - 4].try_into().unwrap());
    let top = ((top_bottom >> 24) & 0xFF) as usize;
    let bottom = (top_bottom & 0x00FF_FFFF) as usize;
    if top > len || bottom > len || top > bottom {
        return Err(format!(
            "inconsistent LZSS footer: top={top}, bottom={bottom}, size={len}"
        ));
    }
    let mut out = vec![0u8; dec_size];
    out[..len].copy_from_slice(data);
    let mut o = dec_size;
    let mut index = len - top;
    let stop = len - bottom;
    while index > stop {
        index -= 1;
        let mut control = data[index];
        for _ in 0..8 {
            if index <= stop || index == 0 || o == 0 {
                break;
            }
            if (control & 0x80) != 0 {
                if index < 2 {
                    return Err(format!("truncated LZSS backreference at index {index}"));
                }
                index -= 2;
                let segment = (data[index] as usize) | ((data[index + 1] as usize) << 8);
                let length = ((segment >> 12) & 0x0F) + 3;
                let offset = (segment & 0x0FFF) + 2;
                if o < length {
                    return Err(format!("copy length {length} exceeds remaining output {o}"));
                }
                for _ in 0..length {
                    if o + offset >= dec_size {
                        return Err(format!(
                            "backreference out of bounds: {} >= {dec_size}",
                            o + offset
                        ));
                    }
                    let b = out[o + offset];
                    o -= 1;
                    out[o] = b;
                }
            } else {
                if o < 1 {
                    return Err("literal write past start of output buffer".to_string());
                }
                index -= 1;
                o -= 1;
                out[o] = data[index];
            }
            control <<= 1;
        }
    }
    Ok(out)
}

pub fn inspect_ncsd_partitions(rom_path: &Path) -> Result<Vec<PartitionCryptoInfo>, String> {
    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut magic = [0u8; 4];
    f.seek(SeekFrom::Start(0x100))
        .and_then(|_| f.read_exact(&mut magic))
        .map_err(|e| format!("read NCSD: {e}"))?;
    if &magic != b"NCSD" {
        return Err("Not an NCSD (.3ds) file: missing 'NCSD' magic at 0x100".to_string());
    }
    let mut pt = [0u8; 64];
    f.seek(SeekFrom::Start(0x120))
        .and_then(|_| f.read_exact(&mut pt))
        .map_err(|e| format!("read partition table: {e}"))?;
    let mut pids_raw = [0u8; 64];
    f.seek(SeekFrom::Start(0x190))
        .and_then(|_| f.read_exact(&mut pids_raw))
        .map_err(|e| format!("read partition ids: {e}"))?;

    let mut out = Vec::new();
    for idx in 0..8 {
        let off_u = u32::from_le_bytes(pt[idx * 8..idx * 8 + 4].try_into().unwrap()) as u64;
        let sz_u = u32::from_le_bytes(pt[idx * 8 + 4..idx * 8 + 8].try_into().unwrap()) as u64;
        if sz_u == 0 {
            continue;
        }
        let off = off_u * 0x200;
        let sz = sz_u * 0x200;
        f.seek(SeekFrom::Start(off + 0x100))
            .and_then(|_| f.read_exact(&mut magic))
            .map_err(|e| format!("read NCCH: {e}"))?;
        if &magic != b"NCCH" {
            return Err(format!(
                "Partition {idx} at 0x{off:X} missing 'NCCH' magic at +0x100"
            ));
        }
        let mut flags = [0u8; 8];
        f.seek(SeekFrom::Start(off + 0x188))
            .and_then(|_| f.read_exact(&mut flags))
            .map_err(|e| format!("read NCCH flags: {e}"))?;
        let f18f = flags[7];
        let no_crypto = (f18f & 0x04) != 0;
        let fixed_key = (f18f & 0x01) != 0;
        let mut pid_be = pids_raw[idx * 8..idx * 8 + 8].to_vec();
        pid_be.reverse();
        out.push(PartitionCryptoInfo {
            index: idx,
            partition_id: hex_upper(&pid_be).to_lowercase(),
            offset: off,
            size: sz,
            flags_hex: hex_upper(&flags),
            no_crypto,
            fixed_key,
            encrypted: !no_crypto,
        });
    }
    if out.is_empty() || out[0].index != 0 {
        return Err("NCSD Partition 0 is absent".to_string());
    }
    Ok(out)
}

pub fn read_exheader_info(rom_path: &Path, part0_offset: u64) -> Result<ExHeaderInfo, String> {
    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut sz_buf = [0u8; 4];
    f.seek(SeekFrom::Start(part0_offset + 0x180))
        .and_then(|_| f.read_exact(&mut sz_buf))
        .map_err(|e| format!("read exheader size: {e}"))?;
    let exh_size = u32::from_le_bytes(sz_buf);
    if exh_size < 0x400 {
        return Err(format!("ExHeader size too small: 0x{exh_size:X}"));
    }
    let exh_abs = part0_offset + 0x200;
    let mut exh = [0u8; 0x400];
    f.seek(SeekFrom::Start(exh_abs))
        .and_then(|_| f.read_exact(&mut exh))
        .map_err(|e| format!("Truncated ExHeader: {e}"))?;
    let name_end = exh[..8].iter().position(|&b| b == 0).unwrap_or(8);
    let u32_at = |o: usize| u32::from_le_bytes(exh[o..o + 4].try_into().unwrap());
    let u64_at = |o: usize| u64::from_le_bytes(exh[o..o + 8].try_into().unwrap());
    Ok(ExHeaderInfo {
        name: String::from_utf8_lossy(&exh[..name_end]).into_owned(),
        compress_exefs_code: (exh[0x0D] & 0x01) != 0,
        compress_flag_offset_abs: exh_abs + 0x0D,
        text_vaddr: u32_at(0x10),
        text_pages: u32_at(0x14),
        text_size: u32_at(0x18),
        stack_size: u32_at(0x1C),
        ro_vaddr: u32_at(0x20),
        ro_pages: u32_at(0x24),
        ro_size: u32_at(0x28),
        data_vaddr: u32_at(0x30),
        data_pages: u32_at(0x34),
        data_size: u32_at(0x38),
        bss_size: u32_at(0x3C),
        save_data_size: u64_at(0x1C0),
        extdata_id: format!("0x{:016x}", u64_at(0x220)),
    })
}

pub fn extract_and_verify_code(rom_path: &Path) -> Result<ExtractedCode, String> {
    let parts = inspect_ncsd_partitions(rom_path)?;
    let p0 = &parts[0];
    if p0.encrypted {
        return Err(format!(
            "Partition 0 at 0x{:X} is encrypted (NCCH+0x18F NoCrypto=False, FixedKey={}); cannot extract statically",
            p0.offset, p0.fixed_key
        ));
    }
    let exh = read_exheader_info(rom_path, p0.offset)?;
    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut exefs_desc = [0u8; 8];
    f.seek(SeekFrom::Start(p0.offset + 0x1A0))
        .and_then(|_| f.read_exact(&mut exefs_desc))
        .map_err(|e| format!("read ExeFS desc: {e}"))?;
    let exefs_off_u = u32::from_le_bytes(exefs_desc[0..4].try_into().unwrap()) as u64;
    let exefs_sz_u = u32::from_le_bytes(exefs_desc[4..8].try_into().unwrap()) as u64;
    let exefs_abs = p0.offset + exefs_off_u * 0x200;

    let mut exefs_hdr = [0u8; 0x200];
    f.seek(SeekFrom::Start(exefs_abs))
        .and_then(|_| f.read_exact(&mut exefs_hdr))
        .map_err(|e| format!("read ExeFS header: {e}"))?;

    let mut sections = Vec::new();
    let mut raw_code: Option<Vec<u8>> = None;
    let mut code_hash_ok = false;

    for idx in 0..10 {
        let name_slice = &exefs_hdr[idx * 16..idx * 16 + 8];
        let name_end = name_slice
            .iter()
            .rposition(|&b| b != 0)
            .map_or(0, |i| i + 1);
        if name_end == 0 {
            continue;
        }
        let sname = String::from_utf8_lossy(&name_slice[..name_end]).into_owned();
        let rel_off =
            u32::from_le_bytes(exefs_hdr[idx * 16 + 8..idx * 16 + 12].try_into().unwrap()) as u64;
        let sz = u32::from_le_bytes(exefs_hdr[idx * 16 + 12..idx * 16 + 16].try_into().unwrap())
            as usize;
        let hash_end = 0x200 - idx * 32;
        let expected_sha = hex_upper(&exefs_hdr[hash_end - 32..hash_end]);
        let abs_off = exefs_abs + 0x200 + rel_off;
        let mut blob = vec![0u8; sz];
        f.seek(SeekFrom::Start(abs_off))
            .and_then(|_| f.read_exact(&mut blob))
            .map_err(|_| format!("Truncated ExeFS section '{sname}'"))?;
        let actual_sha = sha256_hex_upper(&blob);
        let matches = actual_sha == expected_sha;
        sections.push(ExefsSectionMeta {
            name: sname.clone(),
            rel_offset: rel_off,
            abs_offset: abs_off,
            size: sz,
            sha256: actual_sha,
            header_sha256: expected_sha,
            header_sha256_matches: matches,
        });
        if sname == ".code" {
            raw_code = Some(blob);
            code_hash_ok = matches;
        }
    }

    let raw_code = raw_code.ok_or("'.code' section not found in Partition 0 ExeFS")?;
    if !code_hash_ok {
        return Err("ExeFS header SHA-256 mismatch for raw '.code'".to_string());
    }
    let code_bin = if exh.compress_exefs_code {
        decompress(&raw_code)?
    } else {
        raw_code.clone()
    };
    if code_bin.len() != exh.total_alloc() {
        return Err(format!(
            "Decompressed .code size {} (0x{:X}) != ExHeader page alloc sum {} (0x{:X})",
            code_bin.len(),
            code_bin.len(),
            exh.total_alloc(),
            exh.total_alloc()
        ));
    }
    if !exh.vaddr_contiguous() {
        return Err(format!(
            "ExHeader segment virtual addresses are not contiguous from 0x{EXPECTED_BASE_VADDR:08X}"
        ));
    }
    let meta = ExefsMeta {
        exefs_offset_abs: exefs_abs,
        exefs_size: exefs_sz_u * 0x200,
        sections,
        code_exefs_header_sha256_matches: code_hash_ok,
    };
    Ok((raw_code, code_bin, parts, exh, meta))
}

fn fmt_commas(n: usize) -> String {
    let s = n.to_string();
    let mut out = String::new();
    for (i, ch) in s.chars().rev().enumerate() {
        if i > 0 && i % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    out.chars().rev().collect()
}

pub fn run_cli(rom: &Path, output: Option<&Path>, compressed_out: Option<&Path>) -> i32 {
    let (raw_code, code_bin, parts, exh, meta) = match extract_and_verify_code(rom) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let py_bool = |b: bool| if b { "True" } else { "False" };
    println!(
        "ExHeader name='{}', CompressExefsCode={}",
        exh.name,
        py_bool(exh.compress_exefs_code)
    );
    println!(
        "Partitions verified: {} (Part 0 NoCrypto={})",
        parts.len(),
        py_bool(parts[0].no_crypto)
    );
    println!(
        ".code compressed   : {} B (0x{:X})",
        fmt_commas(raw_code.len()),
        raw_code.len()
    );
    println!(
        ".code decompressed : {} B (0x{:X})",
        fmt_commas(code_bin.len()),
        code_bin.len()
    );
    println!(
        "ExeFS SHA-256 ok   : {}",
        py_bool(meta.code_exefs_header_sha256_matches)
    );
    println!(
        "ExHeader contiguous: {}, sum==code: {}",
        py_bool(exh.vaddr_contiguous()),
        py_bool(code_bin.len() == exh.total_alloc())
    );
    if let Some(co) = compressed_out {
        if let Some(parent) = co.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        if let Err(e) = std::fs::write(co, &raw_code) {
            eprintln!("error: {e}");
            return 1;
        }
    }
    if let Some(o) = output {
        if let Some(parent) = o.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        if let Err(e) = std::fs::write(o, &code_bin) {
            eprintln!("error: {e}");
            return 1;
        }
    }
    0
}
