//! Crank-a-kai / Dream Wheel helper for Yo-kai Watch 3.
//!
//! Mirrors `tools/capsule.py`.

use std::path::Path;

use crate::cfgbin;

pub fn count_tag(buf: &[u8], tag: &str) -> Result<usize, String> {
    let tcrc = crc32fast::hash(tag.as_bytes());
    Ok(cfgbin::walk_nodes(buf)?
        .into_iter()
        .filter(|&(_, crc, _)| crc == tcrc)
        .count())
}

pub fn roll_weighted_prize(rows: &[(u32, i32)], rng_value: u32) -> Result<u32, String> {
    let total: i64 = rows
        .iter()
        .filter(|&&(_, w)| w > 0)
        .map(|&(_, w)| w as i64)
        .sum();
    if total <= 0 {
        return Err("total weight must be > 0".to_string());
    }
    let target = (rng_value as i64) % total;
    let mut acc = 0i64;
    for &(pid, w) in rows {
        if w <= 0 {
            continue;
        }
        acc += w as i64;
        if target < acc {
            return Ok(pid);
        }
    }
    Ok(rows.last().unwrap().0)
}

pub fn run_cli(machine_cfg: Option<&Path>, prize_cfg: Option<&Path>) -> i32 {
    if let Some(mp) = machine_cfg {
        let Ok(buf) = std::fs::read(mp) else {
            eprintln!("error: cannot read {}", mp.display());
            return 1;
        };
        let out = serde_json::json!({
            "machine_count": count_tag(&buf, "CPSL_MACHINE_INFO").unwrap_or(0),
            "machine_entry_count": count_tag(&buf, "CPSL_MACHINE_INFO_DATA").unwrap_or(0),
            "aura_count": count_tag(&buf, "CPSL_GET_AURA_DATA").unwrap_or(0),
            "roulette_pattern_count": count_tag(&buf, "CPSL_ROULETTE_PATTERN_INFO").unwrap_or(0),
        });
        println!("{}", serde_json::to_string_pretty(&out).unwrap());
    }
    if let Some(pp) = prize_cfg {
        let Ok(buf) = std::fs::read(pp) else {
            eprintln!("error: cannot read {}", pp.display());
            return 1;
        };
        let out = serde_json::json!({
            "table_count": count_tag(&buf, "CPSL_PRIZE_TABLE_INFO").unwrap_or(0),
            "row_count": count_tag(&buf, "CPSL_PRIZE_TABLE_INFO_DATA").unwrap_or(0),
            "prize_count": count_tag(&buf, "CPSL_PRIZE_INFO").unwrap_or(0),
            "rank_rate_count": count_tag(&buf, "CPSL_LOT_RANK_RATE_INFO_DATA").unwrap_or(0),
        });
        println!("{}", serde_json::to_string_pretty(&out).unwrap());
    }
    0
}
