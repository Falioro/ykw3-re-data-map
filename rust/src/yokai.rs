//! Yo-kai stats, EXP curve, and catalog inspector for Yo-kai Watch 3.
//!
//! Mirrors `tools/yokai.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::cfgbin;

pub const EXP_CURVE_COEFFS: [f64; 7] = [1.00, 0.80, 0.87, 0.94, 1.06, 1.13, 1.20];
pub const SOUL_RANK_MULTS: [f64; 6] = [1.00, 1.08, 1.16, 1.24, 1.32, 1.40];

pub fn exp_to_next_level(level: i32, curve_type: usize) -> Result<i32, String> {
    if !(2..=99).contains(&level) {
        return Ok(0);
    }
    if curve_type >= EXP_CURVE_COEFFS.len() {
        return Err(format!(
            "curve_type must be in 0..{}",
            EXP_CURVE_COEFFS.len() - 1
        ));
    }
    let k = EXP_CURVE_COEFFS[curve_type];
    let l = level as f64;
    let p = (level - 1) as f64;
    Ok((k * l * l * l - k * p * p * p) as i32)
}

pub fn compute_stat_exact(
    base1: i32,
    base99: i32,
    level: i32,
    iv1: i32,
    iv2: i32,
    flat: i32,
) -> Result<i32, String> {
    if !(1..=99).contains(&level) {
        return Err("level must be in 1..99".to_string());
    }
    let val = (base1 as f64
        + (base99 - base1 + iv1) as f64 * ((level - 1) as f64 / 98.0)
        + iv2 as f64
        + flat as f64) as i32;
    Ok(val.clamp(1, 999))
}

fn count_tag(buf: &[u8], tag: &str) -> usize {
    let tcrc = crc32fast::hash(tag.as_bytes());
    cfgbin::walk_nodes(buf)
        .map(|ns| ns.into_iter().filter(|&(_, c, _)| c == tcrc).count())
        .unwrap_or(0)
}

fn load_text_map(buf: &[u8]) -> HashMap<u32, String> {
    let tcrc = crc32fast::hash(b"NOUN_INFO");
    let (Ok(strs), Ok(nodes)) = (cfgbin::read_string_table(buf), cfgbin::walk_nodes(buf)) else {
        return HashMap::new();
    };
    let mut out = HashMap::new();
    for (off, crc, nf) in nodes {
        if crc != tcrc {
            continue;
        }
        if let Ok(v) = cfgbin::node_values(buf, off, nf, Some(&strs)) {
            if v.len() >= 6 {
                if let cfgbin::CfgValue::Str(s) = &v[5] {
                    out.insert(v[0].as_u32(), s.clone());
                    continue;
                }
            }
            if v.len() >= 2 {
                if let cfgbin::CfgValue::Str(s) = &v[1] {
                    out.insert(v[0].as_u32(), s.clone());
                }
            }
        }
    }
    out
}

pub fn run_cli_summary(dir: &Path) -> i32 {
    let rd = |rel: &str| std::fs::read(dir.join(rel));
    let (Ok(cb), Ok(cp), Ok(lg), Ok(ci), Ok(au)) = (
        rd("data/res/character/chara_base_0.03.25.cfg.bin"),
        rd("data/res/character/chara_param_0.03.25.cfg.bin"),
        rd("data/res/character/legend_config_0.01.cfg.bin"),
        rd("data/res/character/yokai_circle_config_0.01s.cfg.bin"),
        rd("data/res/aura/aura_config_0.03.19.cfg.bin"),
    ) else {
        eprintln!("error: required files missing in {}", dir.display());
        return 1;
    };
    let j = serde_json::json!({
        "yokai_base": count_tag(&cb, "CHARA_BASE_YOKAI_INFO"),
        "chara_param": count_tag(&cp, "CHARA_PARAM_INFO"),
        "evolutions": count_tag(&cp, "CHARA_EVOLVE_INFO"),
        "friend_rates": count_tag(&cp, "CHARA_FRIEND_RATE_INFO"),
        "legendaries": count_tag(&lg, "LEGEND_DATA_CONFIG"),
        "circles": count_tag(&ci, "YOKAI_CIRCLE_INFO"),
        "circle_members": count_tag(&ci, "YOKAI_CIRCLE_INFO_DATA"),
        "auras": count_tag(&au, "AURA_INFO"),
    });
    println!("{}", serde_json::to_string_pretty(&j).unwrap());
    0
}

pub fn run_cli_catalog(dir: &Path, lang: &str, limit: usize, format: &str) -> i32 {
    let Ok(cb) = std::fs::read(dir.join("data/res/character/chara_base_0.03.25.cfg.bin")) else {
        eprintln!("error: chara_base missing in {}", dir.display());
        return 1;
    };
    let names = std::fs::read(dir.join(format!("data/res/text/chara_text_{lang}.cfg.bin")))
        .ok()
        .map(|b| load_text_map(&b))
        .unwrap_or_default();
    let tcrc = crc32fast::hash(b"CHARA_BASE_YOKAI_INFO");
    let nodes = cfgbin::walk_nodes(&cb).unwrap_or_default();
    let mut items = Vec::new();
    for (off, crc, nf) in nodes {
        if crc != tcrc {
            continue;
        }
        if limit > 0 && items.len() >= limit {
            break;
        }
        if let Ok(v) = cfgbin::node_values(&cb, off, nf, None) {
            let cid = v[0].as_u32();
            let name_crc = v.get(4).map_or(0, |x| x.as_u32());
            let tribe = v.get(11).map_or(0, |x| x.as_i64());
            let name = names.get(&name_crc).cloned().unwrap_or_default();
            items.push((items.len(), cid, name, tribe));
        }
    }
    if format == "json" {
        let j: Vec<_> = items
            .iter()
            .map(|(i, cid, nm, tr)| {
                serde_json::json!({
                    "index": i,
                    "id_crc32": format!("0x{cid:08X}"),
                    "name": nm,
                    "tribe": tr,
                })
            })
            .collect();
        println!("{}", serde_json::to_string_pretty(&j).unwrap());
    } else {
        println!("| # | ID CRC32 | Name | Tribe |\n|---:|---|---|---:|");
        for (i, cid, nm, tr) in items {
            println!("| {i} | `0x{cid:08X}` | {nm} | {tr} |");
        }
    }
    0
}
