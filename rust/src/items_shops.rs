//! Items, fusions, shops & medallium summary for Yo-kai Watch 3.
//!
//! Mirrors `tools/items_shops.py`.

use std::path::Path;

use crate::capsule::count_tag;

pub fn run_cli_summary(dir: &Path) -> i32 {
    let rd = |rel: &str| std::fs::read(dir.join(rel));
    let (Ok(it), Ok(cb), Ok(sl), Ok(asb), Ok(dc)) = (
        rd("data/res/item/item_config_0.03.46.cfg.bin"),
        rd("data/res/shop/combine_config_0.03.43.cfg.bin"),
        rd("data/res/shop/def_shoplist.cfg.bin"),
        rd("data/res/shop/another_shop.cfg.bin"),
        rd("data/res/character/dictionary_config_0.03.23.cfg.bin"),
    ) else {
        eprintln!("error: required files missing in {}", dir.display());
        return 1;
    };
    let ct = |b: &[u8], t: &str| count_tag(b, t).unwrap_or(0);
    let j = serde_json::json!({
        "souls": ct(&it, "ITEM_SOUL"),
        "consume": ct(&it, "ITEM_CONSUME"),
        "creatures": ct(&it, "ITEM_CREATURE"),
        "important": ct(&it, "ITEM_IMPORTANT"),
        "flag_manage": ct(&it, "ITEM_FLAG_MANAGE"),
        "equipment": ct(&it, "ITEM_EQUIPMENT"),
        "bt_battle": ct(&it, "ITEM_HACKSLASH_BATTLE"),
        "bt_equipment": ct(&it, "ITEM_HACKSLASH_EQUIPMENT"),
        "hidden_treasure": ct(&it, "ITEM_HIDDEN_TREASURE"),
        "combines": ct(&cb, "COMBINE_INFO"),
        "shops": ct(&sl, "SHOP_LIST_INFO"),
        "another_shop_items": ct(&asb, "SHOP_ITEM"),
        "dictionary_entries": ct(&dc, "DICTIONARY_PARAM"),
        "dictionary_legends": ct(&dc, "LEGEND_DATA_CONFIG"),
    });
    println!("{}", serde_json::to_string_pretty(&j).unwrap());
    0
}
