# 10 — Recrutement, Blaster, Parfums, Build-a-Nyan, Auras & Médailles Rêve

Outil : [`tools/yokai.py`](../tools/yokai.py).

## 1. Recrutement étendu, Blaster & Parfums

- **`CHARA_FRIEND_RATE_INFO`** (`chara_param_0.03.25.cfg.bin`, `10 × 168 = 1 680` o, descripteur `.code` @ `0x00816BF8`) : paliers de taux d'amitié.
- **Mini-jeu d'amitié (Dream Blaster)** : piloté par `seq/battle/BattleMenu_Ex_Blaster.xq` (`25 032` o, `XQ32`, chemin `.data` `0x0090C55C` → `0x008EBC80`).
- **Objets consommables (nourriture, Parfums, Fruit Défendu)** : `ITEM_CONSUME` (`item_config_0.03.46.cfg.bin`, `365 × 100 = 36 500` o).
- **Table complète des paliers de recrutement (`CHARA_FRIEND_RATE_INFO`, `10` lignes × `38` champs) & bonus (`BTL_FRIEND_BONUS_INFO`, `16` lignes dans `battle_config_0.03.08.cfg.bin`)** :
  - Lignes `0..1` : `0` (non recrutable / boss). Lignes `2..9` : dénominateur de base `D ∈ {8, 16, 32, 64, 128, 256, 512, 1024}` (`1/D` = `12,5 %` jusqu'à `0,0977 %`).
  - Champs `[1..4]` : nourriture préférée (4 paliers : `[10, 15, 20, 25]` pour `D=8` jusqu'à `[1, 1, 2, 3]` pour `D=1024`) ; `[5]` neutre (`10 → 1`) ; `[6]` détestée (`-10 → -0.05`) ; `[7]` Popularité (`15 → 1`) ; `[8]` Superstar/Blaster (`37.5 → 4.5`) ; `[9]` facteur flottant (`0.35 → 0.03`) ; `[17..26]` 10 paliers de jauge Blaster/cœurs (`1.8..20` pour `D=8` jusqu'à `0.4..5` pour `D=1024`) ; `[30..32]` 3 paliers Parfums/sanctuaire (`5/15/30` jusqu'à `0.8/2.5/5`) ; `[35..37]` bonus additionnels (`10/15/20` jusqu'à `1/1/2`).
  - `BTL_FRIEND_BONUS_INFO` ajoute `8` types de bonus (`1..8`) à 2 paliers (`3` / `6`, valeurs `10..60`) combinés lors du tirage de combat (`0x00694F2C..0x00694F48` via `btl_rand_range` `0x00675490`).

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
