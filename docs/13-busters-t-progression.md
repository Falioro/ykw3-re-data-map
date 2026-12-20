# 13 — Busters T : Clu-T-facts, armes/boucliers, techniques & talents

Outil : [`tools/busters_t.py`](../tools/busters_t.py).

## 1. Équipements Busters T & Clu-T-facts

Dans **`item_config_0.03.46.cfg.bin`** (`data/tables.json`) :
- `ITEM_HACKSLASH_EQUIPMENT` (`45 × 100 = 4 500` o) == `ITEM_HACKSLASH_EQUIPMENT_SKILL` (`45 × 12 = 540` o) — armes et boucliers Busters T dédiés.
- `ITEM_HACKSLASH_BATTLE` (`59 × 104 = 6 136` o) — consommables en donjon.
- `ITEM_HIDDEN_TREASURE` (`4 × 80 = 320` o) — coffres/trésors cachés.
- `thunt_menu_config_0.03.51.cfg.bin` (`608` o, `THUNT_MENU_CONFIG_INFO` `20 × 20 = 400` o) — interface de chasse au trésor / Clu-T-facts.
- `hackslash_obtaingame.cfg.bin` (`3 888` o, `HS_OBTAINGAME_INFO` `15 × 216 = 3 240` o, `HS_OBTAINGAME_RANK_INFO` `6 × 28 = 168` o) — mini-jeu d'identification/récompenses.

## 2. Commandes, techniques, talents & IA Busters T

- `hackslash_cmd_5.00.09.cfg.bin` (`440 384` o, `HS_CMD_PARAM` `820 × 48 = 39 360`) == `hackslash_cmd_menu_5.00.09.cfg.bin` (`33 824` o, `HS_CMD_MENU_PARAM` `820 × 40 = 32 800`).
- `hackslash_technic_0.01t.cfg.bin` (`39 488` o, `HACKSLASH_TECHNIC_INFO` `1 403 × 28 = 39 284`) == `hackslash_technic_menu_0.01t.cfg.bin` (`28 272` o, `HACKSLASH_TECHNIC_MENU_INFO` `1 403 × 20 = 28 060`).
- `hackslash_chara_ability_0.01t.cfg.bin` (`64 240` o, `CHARA_ABILITY_CONFIG_INFO` `348 × 100 = 34 800`, `CHARA_ABILITY_EFFECT_INFO` `262 × 84 = 22 008`).
- `hackslash_cmd_ai_0.01t.cfg.bin` (`215 952` o, `HACKSLASH_CMD_AI_PRESET_DATA_SUB_ACT` `2 031 × 76 = 154 356`).
- `hackslash_def_0.01t.cfg.bin` (`12 464` o, `HACKSLASH_ITEM_OBJ_PARAM` `99 × 68 = 6 732`, `HACKSLASH_YOKAI_FAMILIY_DATA` `98 × 16 = 1 568`).
- Scripts dédiés : `seq/hackslash/` (`115` fichiers `.xq`).
