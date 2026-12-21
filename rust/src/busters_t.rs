//! Busters T summary inspector for Yo-kai Watch 3.
//!
//! Mirrors `tools/busters_t.py`.

use std::path::Path;

use crate::capsule::count_tag;

pub fn run_cli_summary(dir: &Path) -> i32 {
    let rd = |rel: &str| std::fs::read(dir.join(rel));
    let (Ok(mi), Ok(du), Ok(pl), Ok(bo), Ok(it)) = (
        rd("data/res/hackslash/mission/mission_5.00.33.cfg.bin"),
        rd("data/res/map/random/dungeon_5.00.43.cfg.bin"),
        rd("data/res/map/random/placementpattern_5.00.38.cfg.bin"),
        rd("data/res/hackslash/hackslash_boss_config_5.01.05.cfg.bin"),
        rd("data/res/item/item_config_0.03.46.cfg.bin"),
    ) else {
        eprintln!("error: required files missing in {}", dir.display());
        return 1;
    };
    let ct = |b: &[u8], t: &str| count_tag(b, t).unwrap_or(0);
    let j = serde_json::json!({
        "missions": ct(&mi, "MISSION_CONFIG_INFO"),
        "ruins": ct(&mi, "MISSION_RUINS_INFO"),
        "infinite_orders": ct(&mi, "INFINITE_ORDER_ITEM"),
        "dungeons": ct(&du, "RANDOMMAP_DUNGEON_CONFIG"),
        "random_items": ct(&pl, "RANDOMMAP_ITEM_INFO"),
        "random_traps": ct(&pl, "RANDOMMAP_TRAP_INFO"),
        "boss_phases": ct(&bo, "BOSS_PHASE_INFO_PAHSE"),
        "bt_equipment": ct(&it, "ITEM_HACKSLASH_EQUIPMENT"),
        "bt_battle_items": ct(&it, "ITEM_HACKSLASH_BATTLE"),
    });
    println!("{}", serde_json::to_string_pretty(&j).unwrap());
    0
}
