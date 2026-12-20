# 10 — Recrutement, Blaster, Parfums, Build-a-Nyan, Auras & Médailles Rêve

Outil : [`tools/yokai.py`](../tools/yokai.py).

## 1. Recrutement étendu, Blaster & Parfums

- **`CHARA_FRIEND_RATE_INFO`** (`chara_param_0.03.25.cfg.bin`, `10 × 168 = 1 680` o, descripteur `.code` @ `0x00816BF8`) : paliers de taux d'amitié.
- **Mini-jeu d'amitié (Dream Blaster)** : piloté par `seq/battle/BattleMenu_Ex_Blaster.xq` (`25 032` o, `XQ32`, chemin `.data` `0x0090C55C` → `0x008EBC80`).
- **Objets consommables (nourriture, Parfums, Fruit Défendu)** : `ITEM_CONSUME` (`item_config_0.03.46.cfg.bin`, `365 × 100 = 36 500` o).
- `[à confirmer]` Formule exacte combinant taux de base, nourriture préférée, Parfums, popularité et bonus Blaster (nécessite trace dynamique Azahar).

## 2. Build-a-Nyan / Mon Nyan (`avatar_*`)

- **`avatar_config_0.07.10.cfg.bin`** (`5 312` o, `221` nœuds) : `AVATAR_PARTS_DATA` (`146 × 24 = 3 504`), `AVATAR_COLOR_DATA` (`32 × 24 = 768`), `AVATAR_PARTS_TYPE` (`11 × 28 = 308`).
- **`avatar_buildup_config_0.01.cfg.bin`** (`8 304` o, `441` nœuds) : `AVATAR_BUILD_SKILL` (`100 × 12 = 1 200`), `AVATAR_LEARN_SKILL_INFO` (`69 × 16 = 1 104`), `AVATAR_BUILD_INFO` (`58 × 32 = 1 856`), `AVATAR_BUILD_MAGIC` (`42 × 12 = 504`).
- **`avatar_create_menu_config_0.02d.cfg.bin`** (`464` o, `9` nœuds) : `MENU_AVATAR_INFO` (`7 × 40 = 280`).
- Références `.data` : `0x0090C264` (`avatar_config`), `0x0090C26C` (`avatar_buildup_config`).

## 3. Yo-ki / Auras & Médailles Rêve

- **`aura_config_0.03.19.cfg.bin`** (`6 368` o, `99` nœuds, `.data` `0x0090C278`) : **`97` auras** (`AURA_INFO`, `97 × 64 = 6 208` o, exact).
- **`dream_medal_load_0.05.07.cfg.bin`** (`17 552` o, `580` nœuds, `.data` `0x0090C250`) : `MEDAL_LOAD_VALID` (`202 × 20 = 4 040`), `MEDAL_LOAD_CFG` (`187 × 16 = 2 992`) == `MEDAL_LOAD_CFG_REF_VALID` (`187 × 16 = 2 992`).
- **`summon_setting.cfg.bin`** (`8 048` o, `493` nœuds) : `YOUKAI_SUMMON_INFO` (`491 × 16 = 7 856`).

## 4. Porteurs de montre (Nathan / Ariane)

- Scénarisation duale gérée par `data/res/phs/c01..c98/*_trigger_0.01.cfg.bin` (`16` fichiers) et `seq/phs/` (`20` scripts `.xq`), documentée dans [14-protagonistes-horloge-meteo.md](14-protagonistes-horloge-meteo.md).
