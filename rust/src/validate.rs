//! Read-only validator against `data/tables.json` for Yo-kai Watch 3.
//!
//! Mirrors `tools/validate.py` (supports `--phase`, `--lang`, `--strict`).

use std::collections::HashMap;
use std::path::{Path, PathBuf};

use serde_json::Value;

use crate::cfgbin;

fn default_spec() -> PathBuf {
    let cwd = PathBuf::from("data/tables.json");
    if cwd.is_file() {
        return cwd;
    }
    let manifest = Path::new(env!("CARGO_MANIFEST_DIR"));
    if let Some(parent) = manifest.parent() {
        let cand = parent.join("data").join("tables.json");
        if cand.is_file() {
            return cand;
        }
    }
    cwd
}

fn resolve_file(base_dir: &Path, entry: &Value) -> Option<PathBuf> {
    let ap = entry
        .get("archive_path")
        .and_then(Value::as_str)
        .unwrap_or("");
    let an = entry.get("archive").and_then(Value::as_str).unwrap_or("");
    let stem = Path::new(an)
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("");
    let file = entry.get("file").and_then(Value::as_str).unwrap_or("");
    let cands = [
        if !ap.is_empty() {
            Some(base_dir.join(ap))
        } else {
            None
        },
        if !stem.is_empty() && !ap.is_empty() {
            Some(base_dir.join(stem).join(ap))
        } else {
            None
        },
        Some(base_dir.join(file)),
    ];
    cands.into_iter().flatten().find(|c| c.is_file())
}

fn tag_crc(name: &str) -> u32 {
    if let Some(h) = name.strip_prefix("0x").or_else(|| name.strip_prefix("0X")) {
        u32::from_str_radix(h, 16).unwrap_or(0)
    } else {
        crc32fast::hash(name.as_bytes())
    }
}

pub fn validate_table(buf: &[u8], spec: &Value) -> Vec<String> {
    let mut errors = Vec::new();
    let name = spec
        .get("file")
        .and_then(Value::as_str)
        .unwrap_or("<unknown>");
    if let Some(sz) = spec.get("size").and_then(Value::as_u64) {
        if buf.len() != sz as usize {
            errors.push(format!("{name}: size {} != spec {sz}", buf.len()));
            return errors;
        }
    }
    if !cfgbin::has_footer(buf) {
        errors.push(format!("{name}: missing T2b footer (01 74 32 62 at -0x10)"));
        return errors;
    }
    let enc = cfgbin::footer_encoding(buf);
    if let Some(want_enc) = spec.get("encoding").and_then(Value::as_str) {
        if enc != want_enc {
            errors.push(format!("{name}: encoding '{enc}' != spec '{want_enc}'"));
        }
    }
    let hdr = match cfgbin::parse_header(buf) {
        Ok(h) => h,
        Err(e) => {
            errors.push(format!("{name}: {e}"));
            return errors;
        }
    };
    if let Some(wn) = spec.get("nodes").and_then(Value::as_u64) {
        if hdr.nodes != wn as u32 {
            errors.push(format!("{name}: nodes {} != spec {wn}", hdr.nodes));
        }
    }
    if let Some(so_val) = spec.get("string_table_offset") {
        let want_so = if let Some(n) = so_val.as_u64() {
            Some(n as usize)
        } else {
            so_val
                .as_str()
                .and_then(|s| crate::yw_save::parse_u32_auto(s).ok().map(|v| v as usize))
        };
        if let Some(w) = want_so {
            if hdr.string_table_offset != w {
                errors.push(format!(
                    "{name}: string_table_offset 0x{:X} != spec 0x{w:X}",
                    hdr.string_table_offset
                ));
            }
        }
    }
    let Ok((nodes, walk_end)) = cfgbin::walk_nodes_with_end(buf, 0x10) else {
        errors.push(format!("{name}: node walk failed"));
        return errors;
    };
    let gap = hdr.string_table_offset as isize - walk_end as isize;
    if let Some(sg) = spec.get("node_walk_gap_bytes").and_then(Value::as_i64) {
        if gap != sg as isize {
            errors.push(format!("{name}: node_walk_gap_bytes {gap} != spec {sg}"));
        }
    }
    if !(0..16).contains(&gap) {
        errors.push(format!("{name}: invalid alignment gap {gap} bytes"));
    }

    let mut by_crc: HashMap<u32, Vec<(usize, usize, usize)>> = HashMap::new();
    for (off, crc, nf) in nodes {
        by_crc
            .entry(crc)
            .or_default()
            .push((off, nf, cfgbin::node_size(nf)));
    }
    if let Some(tags) = spec.get("tags").and_then(Value::as_object) {
        for (tname, tspec) in tags {
            let tc = tag_crc(tname);
            let empty = Vec::new();
            let found = by_crc.get(&tc).unwrap_or(&empty);
            let exp_cnt = tspec["count"].as_u64().unwrap_or(0) as usize;
            if found.len() != exp_cnt {
                errors.push(format!(
                    "{name}[{tname}]: count {} != spec {exp_cnt}",
                    found.len()
                ));
                continue;
            }
            if exp_cnt == 0 {
                continue;
            }
            if let Some(st) = tspec.get("stride").and_then(Value::as_i64) {
                if st >= 0 {
                    let bad = found.iter().any(|&(_, _, sz)| sz != st as usize);
                    if bad {
                        errors.push(format!("{name}[{tname}]: unexpected node sizes != {st}"));
                    }
                    if let Some(sec) = tspec.get("section_size").and_then(Value::as_u64) {
                        let tot: usize = found.iter().map(|&(_, _, sz)| sz).sum();
                        if tot != sec as usize {
                            errors.push(format!(
                                "{name}[{tname}]: sum(size) {tot} != section_size {sec}"
                            ));
                        }
                    }
                }
            }
        }
    }
    errors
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

pub fn run_cli(
    dir: &Path,
    spec_path: Option<&Path>,
    phase: Option<i64>,
    lang: &str,
    strict: bool,
) -> i32 {
    let sp = spec_path.map(PathBuf::from).unwrap_or_else(default_spec);
    let text = match std::fs::read_to_string(&sp) {
        Ok(t) => t,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let spec: Value = match serde_json::from_str(&text) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let raw_tables = spec
        .get("tables")
        .and_then(Value::as_array)
        .cloned()
        .unwrap_or_default();
    let mut tables = Vec::new();
    for mut t in raw_tables {
        if let Some(p) = phase {
            if t.get("phase").and_then(Value::as_i64) != Some(p) {
                continue;
            }
        }
        if lang != "en" && t.get("archive").and_then(Value::as_str) == Some("yw_lg_en.fa") {
            let obj = t.as_object_mut().unwrap();
            obj.insert("archive".into(), Value::String(format!("yw_lg_{lang}.fa")));
            let f = obj["file"]
                .as_str()
                .unwrap_or("")
                .replace("_en.cfg.bin", &format!("_{lang}.cfg.bin"));
            obj.insert("file".into(), Value::String(f));
            let ap = obj["archive_path"]
                .as_str()
                .unwrap_or("")
                .replace("_en.cfg.bin", &format!("_{lang}.cfg.bin"));
            obj.insert("archive_path".into(), Value::String(ap));
            obj.remove("size");
            obj.remove("string_table_offset");
            obj.remove("string_table_size");
            obj.remove("node_walk_gap_bytes");
        }
        tables.push(t);
    }

    let mut passed = 0usize;
    let mut skipped = 0usize;
    let mut failed = 0usize;
    for entry in &tables {
        let fname = entry["file"].as_str().unwrap_or("");
        let Some(p) = resolve_file(dir, entry) else {
            if strict {
                println!("[FAIL] {fname}: missing in {}", dir.display());
                failed += 1;
            } else {
                println!("[skip] {fname}");
                skipped += 1;
            }
            continue;
        };
        let Ok(buf) = std::fs::read(&p) else {
            println!("[FAIL] {fname}: read failed");
            failed += 1;
            continue;
        };
        let errs = validate_table(&buf, entry);
        if errs.is_empty() {
            println!(
                "[ OK ] {fname} ({} B, {} nodes)",
                fmt_commas(buf.len()),
                entry["nodes"]
            );
            passed += 1;
        } else {
            for e in errs {
                println!("[FAIL] {e}");
            }
            failed += 1;
        }
    }
    println!(
        "Summary: {passed} passed, {skipped} skipped, {failed} failed (total {})",
        tables.len()
    );
    if failed > 0 {
        1
    } else {
        0
    }
}
