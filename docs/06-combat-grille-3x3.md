# 06 — Combat 3×3 : grille, pièges, placement & Dream Blaster

Tables vérifiées dans [`data/tables.json`](../data/tables.json) (phase 2) :
- `data/res/battle/battle_config_0.03.08.cfg.bin` (`33 456` o, `961` nœuds)
- `data/res/skill/skill_config_0.03.34.cfg.bin` (`163 616` o, `2 601` nœuds)
- `data/res/skill/skill_btl_config_0.03.34.cfg.bin` (`248 192` o, `6 327` nœuds)
- `data/res/battle/battle_rule_config_0.01.cfg.bin` (`41 648` o, `919` nœuds)
- `data/res/battle/battle_boss_config_0.01.cfg.bin` (`6 640` o, `464` nœuds)
- `data/res/battle/battle_view_config_0.01o.cfg.bin` (`29 776` o, `1 516` nœuds)

## 1. Grille 3×3 & zones d'effet (`SKILL_TARGET_RANGE_INFO`, `BTL_RANGE_CHANGE_INFO`)

La roue YKW1/YKW2 est remplacée par une grille tactique **3×3** (`9` cases `0..8`) :
- `SKILL_TARGET_RANGE_INFO` (`skill_config_0.03.34.cfg.bin`, `74 × 24 = 1 776` o, exact) décrit les motifs de portée.
- `BTL_RANGE_CHANGE_INFO_PATTERN_RANGE` (`skill_btl_config_0.03.34.cfg.bin`, `60 × 20 = 1 200` o, exact) et `BTL_RANGE_CHANGE_INFO_PATTERN` (`36 × 12 = 432` o, exact) gèrent les modifications dynamiques de portée.
- Invariant vérifié : `SKILL_CONFIG_INFO` (`2 497`) == `SKILL_CONFIG_BTL_INFO` (`2 497`).
- Enregistrement des descripteurs dans `.code` : `SKILL_TARGET_RANGE_INFO_LIST_BEG` @ `0x00818DF4`.

## 2. Pièges & effets de cases (`BTL_FIELD_EFF_INFO`)

`BTL_FIELD_EFF_INFO` (`battle_config_0.03.08.cfg.bin`, `48 × 92 = 4 416` o, exact) définit `48` effets de terrain/pièges posés sur les cases de la grille (ex. `mini_HPcure` / `icon_HPcure`, `mini_YPcure` / `icon_YPcure`, pièges numérotés `'1'`, `'2'`, `'3'`, etc.).
- Enregistrement dans `.code` : `BTL_FIELD_EFF_INFO_LIST_BEG` @ `0x0081A4D8`.

## 3. Commandes, liens & Dream Blaster

- `BATTLE_COMMAND_INFO` (`669 × 56 = 37 464` o) == `BATTLE_COMMAND_LINK_INFO` (`669 × 16 = 10 704` o) — invariant exact vérifié par [`tools/validate.py`](../tools/validate.py).
- `BATTLE_COMMAND_STEFF_INFO` (`301 × 44 = 13 244` o) et `BTLSTEFF_INFO` (`131 × 24 = 3 144` o) relient les commandes aux effets visuels/statuts.
- Script du mini-jeu Blaster en combat : `seq/battle/BattleMenu_Ex_Blaster.xq` (`25 032` o, `XQ32` vérifié dans [05-xq-et-conteneurs.md](05-xq-et-conteneurs.md), chemin référencé via `0x0090C55C` → `0x008EBC80`).
- `[à confirmer]` Mapping exact des bits de flags et des délais de déplacement (cooldowns par case) sur la grille 3×3 (nécessite trace dynamique Azahar).
