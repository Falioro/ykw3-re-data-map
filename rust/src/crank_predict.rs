//! Crank-a-kai predictor (74 BBQ + Springdale coins) for Yo-kai Watch 3.
//!
//! Mirrors `tools/crank_predict.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::capsule::roll_weighted_prize;
use crate::cfgbin;
use crate::yw_save::{decrypt_game_yw, decrypt_head_yw, parse_save_sections, parse_u32_auto};

#[derive(Debug, Clone)]
pub struct SaveXorshift128 {
    pub state: [u32; 4],
}

impl SaveXorshift128 {
    pub fn new(state: [u32; 4]) -> Self {
        Self { state }
    }
    pub fn from_seed(seed: u32) -> Self {
        let mut st = [0x6C07_8966u32, 0xDD52_54A5, 0xB952_3B81, 0x03DF_95B3];
        if seed != 0 {
            let mut x = seed;
            for (i, slot) in st.iter_mut().enumerate().take(3) {
                x = (x ^ (x >> 30))
                    .wrapping_mul(0x6C07_8965)
                    .wrapping_add(i as u32 + 1);
                *slot = x;
            }
        }
        Self { state: st }
    }
    pub fn next_u32(&mut self) -> u32 {
        let [s0, s1, s2, s3] = self.state;
        let mut t = s0 ^ (s0 << 11);
        t ^= t >> 8;
        let w = s3 ^ (s3 >> 19) ^ t;
        self.state = [s1, s2, s3, w];
        w
    }
    pub fn next_mod(&mut self, modulus: u32) -> u32 {
        let val = self.next_u32();
        if modulus == 0 {
            val
        } else {
            val % modulus
        }
    }
}

pub fn load_prize_pools(prize_cfg: &[u8]) -> Result<HashMap<u32, Vec<(u32, i32)>>, String> {
    let t_pool = crc32fast::hash(b"CPSL_PRIZE_TABLE_INFO");
    let t_row = crc32fast::hash(b"CPSL_PRIZE_TABLE_INFO_DATA");
    let mut pools: HashMap<u32, Vec<(u32, i32)>> = HashMap::new();
    let mut cur_pool: Option<u32> = None;
    for (off, crc, nf) in cfgbin::walk_nodes(prize_cfg)? {
        if crc == t_pool {
            let v = cfgbin::node_values(prize_cfg, off, nf, None)?;
            let pid = v[0].as_u32();
            cur_pool = Some(pid);
            pools.entry(pid).or_default();
        } else if crc == t_row {
            if let Some(pid) = cur_pool {
                let v = cfgbin::node_values(prize_cfg, off, nf, None)?;
                let prize_id = v[0].as_u32();
                let weight = if v.len() > 1 {
                    (v[1].as_i64() as i32).max(1)
                } else {
                    1
                };
                pools.entry(pid).or_default().push((prize_id, weight));
            }
        }
    }
    Ok(pools)
}

pub fn run_cli_list_coins(machine_cfg: &Path, json_out: bool) -> i32 {
    let buf = match std::fs::read(machine_cfg) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let tcrc = crc32fast::hash(b"CPSL_MACHINE_INFO_DATA");
    let nodes = match cfgbin::walk_nodes(&buf) {
        Ok(n) => n,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let mut rows = Vec::new();
    for (off, crc, nf) in nodes {
        if crc != tcrc {
            continue;
        }
        let Ok(v) = cfgbin::node_values(&buf, off, nf, None) else {
            continue;
        };
        let coin_crc = v[0].as_u32();
        let pools: Vec<u32> = v.iter().skip(4).take(4).map(|x| x.as_u32()).collect();
        rows.push((coin_crc, pools));
    }
    if json_out {
        let j: Vec<_> = rows
            .iter()
            .enumerate()
            .map(|(i, (c, p))| serde_json::json!({"index": i, "coin_crc32": c, "pool_ids": p}))
            .collect();
        println!("{}", serde_json::to_string_pretty(&j).unwrap());
    } else {
        for (i, (c, p)) in rows.iter().enumerate() {
            let ps = p
                .iter()
                .map(|x| format!("0x{x:08X}"))
                .collect::<Vec<_>>()
                .join(", ");
            println!("#{i:03} coin=0x{c:08X} pools=[{ps}]");
        }
    }
    0
}

pub fn run_cli_predict(
    prize_cfg: &Path,
    pool_id_str: &str,
    seed_str: Option<&str>,
    state_args: Option<&[String]>,
    steps: usize,
    json_out: bool,
) -> i32 {
    let pool_id = match parse_u32_auto(pool_id_str) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 2;
        }
    };
    let buf = match std::fs::read(prize_cfg) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let pools = match load_prize_pools(&buf) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let Some(rows) = pools.get(&pool_id) else {
        eprintln!("Pool 0x{pool_id:08X} introuvable.");
        return 2;
    };
    if rows.is_empty() {
        eprintln!("Pool 0x{pool_id:08X} introuvable.");
        return 2;
    }
    let st = if let Some(sa) = state_args {
        if sa.len() != 4 {
            eprintln!("error: --state requires 4 integers");
            return 2;
        }
        [
            parse_u32_auto(&sa[0]).unwrap_or(0),
            parse_u32_auto(&sa[1]).unwrap_or(0),
            parse_u32_auto(&sa[2]).unwrap_or(0),
            parse_u32_auto(&sa[3]).unwrap_or(0),
        ]
    } else {
        let seed = seed_str.and_then(|s| parse_u32_auto(s).ok()).unwrap_or(0);
        SaveXorshift128::from_seed(seed).state
    };

    let mut rng = SaveXorshift128::new(st);
    let total: u32 = rows.iter().map(|&(_, w)| w.max(0) as u32).sum();
    if total == 0 {
        eprintln!("error: total weight is 0");
        return 1;
    }
    let mut draws = Vec::with_capacity(steps);
    for step in 1..=steps {
        let roll = rng.next_mod(total);
        let prize = roll_weighted_prize(rows, roll).unwrap_or(0);
        draws.push((step, roll, total, prize));
    }
    if json_out {
        let j: Vec<_> = draws
            .iter()
            .map(|&(s, r, t, p)| {
                serde_json::json!({"step": s, "roll": r, "total_weight": t, "prize_id": p})
            })
            .collect();
        println!("{}", serde_json::to_string_pretty(&j).unwrap());
    } else {
        for (s, r, t, p) in draws {
            println!("#{s:02} roll={r}/{t} -> prize=0x{p:08X}");
        }
    }
    0
}

pub fn run_cli_from_save(head: &Path, game: &Path, json_out: bool) -> i32 {
    let (Ok(hb), Ok(gb)) = (std::fs::read(head), std::fs::read(game)) else {
        eprintln!("error: cannot read save files");
        return 1;
    };
    let head_plain = match decrypt_head_yw(&hb) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let game_plain = match decrypt_game_yw(&gb, &head_plain) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let secs = parse_save_sections(&game_plain).unwrap_or_default();
    let Some(s02) = secs.iter().find(|s| s.id == 0x02) else {
        eprintln!("Section 0x02 introuvable dans game1.yw.");
        return 2;
    };
    let start = s02.offset + 8;
    let end = (start + s02.size).min(game_plain.len());
    let hex_str = game_plain[start..end]
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect::<Vec<_>>()
        .join(" ");
    if json_out {
        println!(
            "{}",
            serde_json::to_string_pretty(&serde_json::json!({
                "section_id": "0x02",
                "size": s02.size,
                "hex": hex_str,
            }))
            .unwrap()
        );
    } else {
        println!("Section 0x02 ({} B): {hex_str}", s02.size);
    }
    0
}
