# 03 — Index global des tables `.cfg.bin` (`data/tables.json`)

Toutes les tables référencées dans [`data/tables.json`](../data/tables.json) sont vérifiées en lecture seule par :

```powershell
python tools/validate.py --dir C:\chemin\vers\ykw3\work\extracted --strict
```

Chaque entrée contrôle :
1. taille exacte du fichier,
2. pied T2b (`01 74 32 62` à `-0x10`) et encodage (`buf[-0x0A]`),
3. en-tête (`nodes`, `string_table_offset`, `string_table_size`),
4. `walk_end + node_walk_gap_bytes == string_table_offset`,
5. **`count × stride == section_size`** pour chaque tag uniforme,
6. invariants inter-tables (`tag_count_equal`, `tag_count_sum`, `field_range`, `field_sum_in`, `ref_exists`).

*98 tables vérifiées couvrant l'ensemble des Phases 1 à 6 dans [`data/tables.json`](../data/tables.json) (`python tools/validate.py --dir ... --strict` : **98/98 PASS**).*

## Répartition par phase

- **Phase 1 (Socle & Crank-a-kai)** : `2` tables (`capsule_machine_config`, `capsule_prize_config`)
- **Phase 2 (Combat 3×3)** : `19` tables (`battle_*`, `skill_*`, `chara_ability_*`, `battle_reward`, textes EN)
- **Phase 3 (Progression & Recrutement)** : `18` tables (`chara_base`, `chara_param`, `legend_config`, `yokai_circle_config`, `item_config`, `avatar_*`, `aura_config`, `dream_medal_load`, `summon_setting`, `gym_config`, `combine_config`, textes EN)
- **Phase 4 (Mode Busters T)** : `22` tables (`hackslash_*`, `mission_5.00.33`, `thunt_menu_config`, `map/random/*`, textes EN)
- **Phase 5 (Monde, Cycles & Mini-jeux)** : `25` tables (`weather_*`, `habitat_config`, `yokaispot_common`, `common_enc`, `quest_*`, `wanted_config`, `cleaner_*`, `enen_tunnel`, `music_game`, `lottery`, `scratch`, `robotbattle`, `pierrot`, `qr_config`, `password_config`, `creature_*`, `mapfunc_valid`, `train_config`, `trophy_config`, `map_config`)
- **Phase 6 (Catalogues & Textes)** : `12` tables (`dictionary_config`, `another_shop`, `def_shoplist`, `purchase_campaign`, `friendbook_config`, `reward_config`, `ecommerce_config`, textes EN)

*(Voir [03-tables.md](03-tables.md) ci-dessous pour le détail des 23 tables socle.)*

## Lot initial vérifié (23 tables de base)

| Phase | Fichier | Archive | Nœuds | Tag principal | `count × stride = section` |
|---|---|---|---|---|---|
| 1 | `capsule_machine_config_0.02h.cfg.bin` | `yw_a.fa` | 178 | `CPSL_MACHINE_INFO_DATA` | `147 × 48 = 7 056` |
| 1 | `capsule_prize_config_0.02h.cfg.bin` | `yw_a.fa` | 3 563 | `CPSL_PRIZE_TABLE_INFO_DATA` | `2 271 × 32 = 72 672` |
| 2 | `battle_chara_param_0.03.25.cfg.bin` | `yw_a.fa` | 1 471 | `BATTLE_CHARA_PARAM_INFO` | `1 156 × 48 = 55 488` |
| 2 | `battle_config_0.03.08.cfg.bin` | `yw_a.fa` | 961 | `BTL_CMD_COND_DATA` | `153 × 16 = 2 448` |
| 2 | `battle_command_0.01x.cfg.bin` | `yw_a.fa` | 996 | `BATTLE_COMMAND_INFO` | `669 × 56 = 37 464` |
| 2 | `battle_command_link.cfg.bin` | `yw_a.fa` | 671 | `BATTLE_COMMAND_LINK_INFO` | `669 × 16 = 10 704` |
| 2 | `skill_config_0.03.34.cfg.bin` | `yw_a.fa` | 2 601 | `SKILL_CONFIG_INFO` | `2 497 × 64 = 159 808` |
| 2 | `chara_ability_5.00.40.cfg.bin` | `yw_a.fa` | 2 383 | `CHARA_ABILITY_CONFIG_INFO_EFF_DATA` | `520 × 92 = 47 840` |
| 3 | `chara_base_0.03.25.cfg.bin` | `yw_a.fa` | 1 822 | `CHARA_BASE_YOKAI_INFO` | `951 × 140 = 133 140` |
| 3 | `chara_param_0.03.25.cfg.bin` | `yw_a.fa` | 1 284 | `CHARA_PARAM_INFO` | `1 156 × 180 = 208 080` |
| 3 | `legend_config_0.01.cfg.bin` | `yw_a.fa` | 10 | `LEGEND_DATA_CONFIG` | `8 × 92 = 736` |
| 3 | `item_config_0.03.46.cfg.bin` | `yw_a.fa` | 5 031 | `ITEM_SOUL` | `707 × 80 = 56 560` |
| 3 | `avatar_config_0.07.10.cfg.bin` | `yw_a.fa` | 221 | `AVATAR_PARTS_DATA` | `146 × 24 = 3 504` |
| 3 | `aura_config_0.03.19.cfg.bin` | `yw_a.fa` | 99 | `AURA_INFO` | `97 × 64 = 6 208` |
| 3 | `combine_config_0.03.43.cfg.bin` | `yw_a.fa` | 113 | `COMBINE_INFO` | `111 × 40 = 4 440` |
| 4 | `hackslash_boss_config_5.01.05.cfg.bin` | `yw_a.fa` | 529 | `BOSS_PHASE_INFO_PAHSE` | `81 × 16 = 1 296` |
| 4 | `mission_5.00.33.cfg.bin` | `yw_a.fa` | 135 | `MISSION_CONFIG_INFO` | `97 × 116 = 11 252` |
| 5 | `quest_config_0.03.09.cfg.bin` | `yw_a.fa` | 2 477 | `QUEST_PHASE` | `952 × 48 = 45 696` |
| 5 | `map_config.cfg.bin` | `yw_a.fa` | 797 | `MAP_INFO` | `795 × 56 = 44 520` |
| 5 | `weather_schedule_0.01.cfg.bin` | `yw_a.fa` | 105 | `WEATHER_SCHEDULE_INFO_DATA` | `72 × 120 = 8 640` |
| 6 | `chara_text_en.cfg.bin` | `yw_lg_en.fa` | 1 163 | `NOUN_INFO` | `1 159 × 68 = 78 812` |
| 6 | `skill_text_en.cfg.bin` | `yw_lg_en.fa` | 1 848 | `NOUN_INFO` | `1 844 × 68 = 125 392` |
| 6 | `item_text_en.cfg.bin` | `yw_lg_en.fa` | 2 975 | `NOUN_INFO` | `1 872 × 68 = 127 296` |
