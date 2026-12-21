//! Minigames, QR codes & passwords summary inspector for Yo-kai Watch 3.
//!
//! Mirrors `tools/minigames.py`.

use std::path::Path;

use crate::capsule::count_tag;

pub fn run_cli_summary(dir: &Path) -> i32 {
    let rd = |rel: &str| std::fs::read(dir.join(rel));
    let (Ok(tu), Ok(mu), Ok(lo), Ok(sc), Ok(qr), Ok(pw)) = (
        rd("data/res/enen_tunnel/enen_tunnel_event.cfg.bin"),
        rd("data/res/music_game/music_game_0.03.38.cfg.bin"),
        rd("data/res/lottery/lottery_config_0.03.03.cfg.bin"),
        rd("data/res/scratch/scratch_config_0.03.21.cfg.bin"),
        rd("data/res/qr/qr_config_0.01r.cfg.bin"),
        rd("data/res/password/password_config_0.05.05.cfg.bin"),
    ) else {
        eprintln!("error: required files missing in {}", dir.display());
        return 1;
    };
    let ct = |b: &[u8], t: &str| count_tag(b, t).unwrap_or(0);
    let j = serde_json::json!({
        "tunnel_events": ct(&tu, "ENEN_TUNNEL_EVENT_PARAM"),
        "music_games": ct(&mu, "MUSIC_GAME_INFO"),
        "music_rewards": ct(&mu, "MUSIC_GAME_REWARD_ITEM"),
        "lottery_prizes": ct(&lo, "LOTTERY_INFO_RANK_PRIZE"),
        "scratch_prizes": ct(&sc, "SCRATCH_INFO_RANK_PRIZE"),
        "qr2_entries": ct(&qr, "QR2_INFO"),
        "qr1_entries": ct(&qr, "QR1_INFO"),
        "passwords": ct(&pw, "PASSWORD_INFO"),
    });
    println!("{}", serde_json::to_string_pretty(&j).unwrap());
    0
}
