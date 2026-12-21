//! World, weather, quests, creatures & trophies summary inspector for Yo-kai Watch 3.
//!
//! Mirrors `tools/world_events.py`.

use std::path::Path;

use crate::capsule::count_tag;

pub fn run_cli_summary(dir: &Path) -> i32 {
    let rd = |rel: &str| std::fs::read(dir.join(rel));
    let (Ok(ma), Ok(qu), Ok(cr), Ok(tr), Ok(we)) = (
        rd("data/res/map/map_config.cfg.bin"),
        rd("data/res/quest/quest_config_0.03.09.cfg.bin"),
        rd("data/res/item/creature_dictionary.cfg.bin"),
        rd("data/res/sys/trophy_config_0.01.cfg.bin"),
        rd("data/res/weather/weather_schedule_0.01.cfg.bin"),
    ) else {
        eprintln!("error: required files missing in {}", dir.display());
        return 1;
    };
    let ct = |b: &[u8], t: &str| count_tag(b, t).unwrap_or(0);
    let j = serde_json::json!({
        "maps": ct(&ma, "MAP_INFO"),
        "quests": ct(&qu, "QUEST_CONFIG"),
        "quest_phases": ct(&qu, "QUEST_PHASE"),
        "creatures": ct(&cr, "CREATURE_DICTIONARY_INFO"),
        "trophies": ct(&tr, "TROPHY_INFO"),
        "weather_schedules": ct(&we, "WEATHER_SCHEDULE_INFO_DATA"),
    });
    println!("{}", serde_json::to_string_pretty(&j).unwrap());
    0
}
