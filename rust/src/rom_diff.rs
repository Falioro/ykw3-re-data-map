//! Multi-ROM NCSD/NCCH/ExeFS/SMDH/RomFS inspector & comparator with SKU redaction.
//!
//! Mirrors `tools/rom_diff.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;

use serde_json::{json, Value};

use crate::arc0::{ARC0_HEADER_SIZE, ARC0_MAGIC};
use crate::lzss::{
    extract_and_verify_code, hex_upper, read_exheader_info, sha256_hex_upper, ExHeaderInfo,
    EXPECTED_BASE_VADDR,
};
use crate::romfs::{list_romfs_files, RomFsFile};

pub const REDACTED_SKU_RANGES: [(u32, u32); 2] =
    [(0x008A_7B76, 0x008A_7B86), (0x008A_7BBE, 0x008A_7BCE)];

fn overlaps_redacted(start_vaddr: u32, end_vaddr: u32) -> bool {
    REDACTED_SKU_RANGES
        .iter()
        .any(|&(rs, re)| start_vaddr < re && end_vaddr > rs)
}

fn segment_for_vaddr(vaddr: u32, exh: &ExHeaderInfo) -> &'static str {
    if vaddr >= exh.text_vaddr && vaddr < exh.text_vaddr + exh.text_alloc() as u32 {
        ".text"
    } else if vaddr >= exh.ro_vaddr && vaddr < exh.ro_vaddr + exh.ro_alloc() as u32 {
        ".ro"
    } else if vaddr >= exh.data_vaddr && vaddr < exh.data_vaddr + exh.data_alloc() as u32 {
        ".data"
    } else {
        "unknown"
    }
}

pub fn decode_region_lockout(mask: u32) -> Vec<&'static str> {
    if mask == 0x7FFF_FFFF {
        return vec!["REGION_FREE"];
    }
    let mut out = Vec::new();
    for (bit, label) in [
        (0x01u32, "JP"),
        (0x02, "USA"),
        (0x04, "EU"),
        (0x08, "AU"),
        (0x10, "CN"),
        (0x20, "KR"),
        (0x40, "TW"),
    ] {
        if (mask & bit) != 0 {
            out.push(label);
        }
    }
    out
}

pub fn diff_code_buffers(base: &[u8], other: &[u8], exh: &ExHeaderInfo, redact: bool) -> Value {
    let common = base.len().min(other.len());
    let mut raw_ranges: Vec<(usize, usize)> = Vec::new();
    let mut diff_bytes = 0usize;
    for i in 0..common {
        if base[i] != other[i] {
            diff_bytes += 1;
            if let Some(last) = raw_ranges.last_mut() {
                if i == last.1 {
                    last.1 = i + 1;
                    continue;
                }
            }
            raw_ranges.push((i, i + 1));
        }
    }
    let total_diff = diff_bytes + base.len().abs_diff(other.len());
    let mut seg_counts: BTreeMap<&'static str, usize> = BTreeMap::new();
    let mut ranges = Vec::new();
    for (start, end) in raw_ranges {
        let sv = EXPECTED_BASE_VADDR + start as u32;
        let ev = EXPECTED_BASE_VADDR + end as u32;
        let seg = segment_for_vaddr(sv, exh);
        *seg_counts.entry(seg).or_insert(0) +=
            (start..end).filter(|&i| base[i] != other[i]).count();
        let is_redacted = redact && overlaps_redacted(sv, ev);
        let (b_hex, o_hex, b_asc, o_asc) = if is_redacted {
            (
                "<REDACTED_SKU_16B>".to_string(),
                "<REDACTED_SKU_16B>".to_string(),
                "<REDACTED_SKU_16B>".to_string(),
                "<REDACTED_SKU_16B>".to_string(),
            )
        } else {
            let take = (end - start).min(48);
            let suf = if end - start > 48 { "..." } else { "" };
            let bs = &base[start..start + take];
            let os = &other[start..start + take];
            let asc = |buf: &[u8]| -> String {
                buf.iter()
                    .map(|&b| {
                        if (0x20..0x7F).contains(&b) {
                            b as char
                        } else {
                            '.'
                        }
                    })
                    .collect()
            };
            (
                format!("{}{suf}", hex_upper(bs)),
                format!("{}{suf}", hex_upper(os)),
                format!("{}{suf}", asc(bs)),
                format!("{}{suf}", asc(os)),
            )
        };
        ranges.push(json!({
            "start_vaddr": format!("0x{sv:08X}"),
            "end_vaddr": format!("0x{:08X}", ev - 1),
            "file_offset": format!("0x{start:06X}"),
            "length": end - start,
            "segment": seg,
            "redacted": is_redacted,
            "base_hex": b_hex,
            "other_hex": o_hex,
            "base_ascii": b_asc,
            "other_ascii": o_asc,
        }));
    }
    json!({
        "base_size": base.len(),
        "other_size": other.len(),
        "same_size": base.len() == other.len(),
        "total_diff_bytes": total_diff,
        "segment_diff_bytes": seg_counts,
        "range_count": ranges.len(),
        "ranges": ranges,
    })
}

fn sha256_slice(path: &Path, offset: u64, size: u64) -> Result<String, String> {
    use sha2::{Digest, Sha256};
    let mut f = File::open(path).map_err(|e| format!("{}: {e}", path.display()))?;
    f.seek(SeekFrom::Start(offset))
        .map_err(|e| format!("seek: {e}"))?;
    let mut hasher = Sha256::new();
    let mut rem = size as usize;
    let mut buf = vec![0u8; 64 * 1024];
    while rem > 0 {
        let want = rem.min(buf.len());
        let n = f
            .read(&mut buf[..want])
            .map_err(|e| format!("read slice: {e}"))?;
        if n == 0 {
            return Err("Unexpected EOF hashing slice".to_string());
        }
        hasher.update(&buf[..n]);
        rem -= n;
    }
    let mut out = String::with_capacity(64);
    for b in hasher.finalize() {
        use std::fmt::Write as _;
        let _ = write!(out, "{b:02X}");
    }
    Ok(out)
}

pub fn inspect_rom(
    rom_path: &Path,
) -> Result<(Value, Vec<u8>, ExHeaderInfo, Vec<RomFsFile>), String> {
    let rom_size = std::fs::metadata(rom_path)
        .map_err(|e| format!("{}: {e}", rom_path.display()))?
        .len();
    let (raw_code, code_bin, parts, exh, exefs_meta) = extract_and_verify_code(rom_path)?;
    let p0_off = parts[0].offset;

    let mut f = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut id_buf = [0u8; 8];
    f.seek(SeekFrom::Start(p0_off + 0x108))
        .and_then(|_| f.read_exact(&mut id_buf))
        .map_err(|e| format!("read title id: {e}"))?;
    id_buf.reverse();
    let title_id = hex_upper(&id_buf);

    let mut pc_buf = [0u8; 16];
    f.seek(SeekFrom::Start(p0_off + 0x150))
        .and_then(|_| f.read_exact(&mut pc_buf))
        .map_err(|e| format!("read product code: {e}"))?;
    let pc_end = pc_buf.iter().position(|&b| b == 0).unwrap_or(16);
    let product_code = String::from_utf8_lossy(&pc_buf[..pc_end]).into_owned();

    let used_end = parts.iter().map(|p| p.offset + p.size).max().unwrap_or(0);
    let (_, romfs_files) = list_romfs_files(rom_path)?;
    let mut key_files = Vec::new();
    for rf in &romfs_files {
        let low = rf.romfs_path.to_lowercase();
        if low == "/yw_a.fa" || low.starts_with("/yw_lg_") || low.ends_with(".bcsar") {
            let sha = sha256_slice(rom_path, rf.abs_offset_3ds, rf.size)?;
            let mut ent = json!({
                "path": rf.romfs_path,
                "size": rf.size,
                "abs_offset_hex": format!("0x{:09X}", rf.abs_offset_3ds),
                "sha256": sha,
            });
            if low.ends_with(".fa") && rf.size >= ARC0_HEADER_SIZE as u64 {
                let mut ah = [0u8; ARC0_HEADER_SIZE];
                if f.seek(SeekFrom::Start(rf.abs_offset_3ds))
                    .and_then(|_| f.read_exact(&mut ah))
                    .is_ok()
                    && &ah[0..4] == ARC0_MAGIC
                {
                    let dir_word = u32::from_le_bytes(ah[24..28].try_into().unwrap());
                    let file_cnt = u32::from_le_bytes(ah[28..32].try_into().unwrap());
                    ent["arc0_dir_count"] = json!(dir_word & 0xFFFF);
                    ent["arc0_file_count"] = json!(file_cnt);
                }
            }
            key_files.push(ent);
        }
    }

    let mut lang_refs = BTreeSet::new();
    for w in code_bin.windows(8) {
        if &w[0..6] == b"yw_lg_" && w[6].is_ascii_lowercase() && w[7].is_ascii_lowercase() {
            lang_refs.insert(String::from_utf8_lossy(w).into_owned());
        }
    }
    let lang_refs_vec: Vec<String> = lang_refs.into_iter().collect();

    let file_name = rom_path
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("")
        .to_string();
    let info = json!({
        "file_name": file_name,
        "rom_size": rom_size,
        "used_end": used_end,
        "used_end_hex": format!("0x{used_end:08X}"),
        "product_code": product_code,
        "title_id": title_id,
        "exheader": {
            "name": exh.name,
            "compress_exefs_code": exh.compress_exefs_code,
            "text_vaddr": format!("0x{:08X}", exh.text_vaddr),
            "text_size": exh.text_size,
            "ro_vaddr": format!("0x{:08X}", exh.ro_vaddr),
            "ro_size": exh.ro_size,
            "data_vaddr": format!("0x{:08X}", exh.data_vaddr),
            "data_size": exh.data_size,
            "bss_size": exh.bss_size,
        },
        "code": {
            "compressed_size": raw_code.len(),
            "compressed_sha256": sha256_hex_upper(&raw_code),
            "decompressed_size": code_bin.len(),
            "decompressed_size_hex": format!("0x{:X}", code_bin.len()),
            "decompressed_sha256": sha256_hex_upper(&code_bin),
            "exefs_sha256_ok": exefs_meta.code_exefs_header_sha256_matches,
            "lang_refs": lang_refs_vec,
        },
        "romfs": {
            "file_count": romfs_files.len(),
            "key_files": key_files,
        },
    });
    let exh_re = read_exheader_info(rom_path, p0_off)?;
    Ok((info, code_bin, exh_re, romfs_files))
}

pub fn run_cli_inspect(rom: &Path, json_out: bool) -> i32 {
    let (info, _, _, _) = match inspect_rom(rom) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    if json_out {
        println!("{}", serde_json::to_string_pretty(&info).unwrap());
    } else {
        println!(
            "{} | {} | {}",
            info["product_code"].as_str().unwrap_or(""),
            info["title_id"].as_str().unwrap_or(""),
            info["file_name"].as_str().unwrap_or("")
        );
        let sha = info["code"]["decompressed_sha256"].as_str().unwrap_or("");
        println!(
            "  used_end: {} | code: {} ({}...)",
            info["used_end_hex"].as_str().unwrap_or(""),
            info["code"]["decompressed_size_hex"].as_str().unwrap_or(""),
            &sha[..sha.len().min(12)]
        );
        let langs = info["code"]["lang_refs"]
            .as_array()
            .map(|a| {
                a.iter()
                    .filter_map(Value::as_str)
                    .map(|s| format!("'{s}'"))
                    .collect::<Vec<_>>()
                    .join(", ")
            })
            .unwrap_or_default();
        println!(
            "  romfs: {} files | lang=[{langs}]",
            info["romfs"]["file_count"].as_u64().unwrap_or(0)
        );
    }
    0
}

pub fn run_cli_compare(
    base: &Path,
    others: &[std::path::PathBuf],
    no_redact: bool,
    json_out: Option<&Path>,
) -> i32 {
    let redact = !no_redact;
    let (base_info, base_code, base_exh, base_romfs) = match inspect_rom(base) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let base_paths: BTreeSet<&str> = base_romfs.iter().map(|r| r.romfs_path.as_str()).collect();
    let mut comparisons = Vec::new();
    for op in others {
        let (o_info, o_code, _, o_romfs) = match inspect_rom(op) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let cdiff = diff_code_buffers(&base_code, &o_code, &base_exh, redact);
        let o_paths: BTreeSet<&str> = o_romfs.iter().map(|r| r.romfs_path.as_str()).collect();
        let common_count = base_paths.intersection(&o_paths).count();
        println!(
            "[CMP] {} ({}) vs {}: code_diff={} B ({} ranges), romfs={} (common={common_count})",
            o_info["product_code"].as_str().unwrap_or(""),
            o_info["title_id"].as_str().unwrap_or(""),
            base_info["product_code"].as_str().unwrap_or(""),
            cdiff["total_diff_bytes"],
            cdiff["range_count"],
            o_info["romfs"]["file_count"]
        );
        comparisons.push(json!({
            "info": o_info,
            "code_diff": cdiff,
            "romfs_common_count": common_count,
        }));
    }
    if let Some(jp) = json_out {
        let report = json!({
            "base": base_info,
            "comparisons": comparisons,
        });
        if let Some(p) = jp.parent() {
            let _ = std::fs::create_dir_all(p);
        }
        if let Err(e) = std::fs::write(jp, serde_json::to_string_pretty(&report).unwrap()) {
            eprintln!("error: {e}");
            return 1;
        }
        println!("Report written to {}", jp.display());
    }
    0
}
