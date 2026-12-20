# 09 — Stats cachées (IV), EXP, niveaux, Gemmes d'Âme & Cercles

Outil : [`tools/yokai.py`](../tools/yokai.py).

## 1. Tables vérifiées (`data/tables.json`)

- **`chara_base_0.03.25.cfg.bin`** (`192 160` o, `1 822` nœuds) : `CHARA_BASE_YOKAI_INFO` (`951 × 140 = 133 140`), `CHARA_BASE_INFO` (`860 × 68 = 58 480`), `CHARA_BASE_PART` (`3 × 16 = 48`).
- **`chara_param_0.03.25.cfg.bin`** (`213 392` o, `1 284` nœuds) :
  - `CHARA_PARAM_INFO` (`1 156 × 180 = 208 080`) == `BATTLE_CHARA_PARAM_INFO` (`1 156 × 48 = 55 488`).
  - `CHARA_EVOLVE_INFO` (`39 × 16 = 624`), `CHARA_RANDOM_ACT_INFO` (`31 × 44 = 1 364`).
  - `CHARA_PARAM_HP_INFO` (`6 × 16 = 96`) : paliers vérifiés `[80→0, 89→330, 98→370, 107→400, 116→440, 125→498]`.
  - `CHARA_PARAM_AGI_INFO` (`3 × 16 = 48`) : paliers vérifiés `[82→0, 88→80, 95→180]`.
- **`combine_config_0.03.43.cfg.bin`** (`4 608` o, `113` nœuds) : `COMBINE_INFO` (`111 × 40 = 4 440` o, fusions d'objets et de Yo-kai).
- **`gym_config_0.01.cfg.bin`** (`12 928` o, `473` nœuds) : `GYM_BOSS_SINGLE_INFO` (`35 × 48 = 1 680`), `GYM_TOURNAMENT_ENC_INFO_DATA` (`80 × 16 = 1 280`), `GYM_BOSS_RUSH_ENC_INFO_DATA` (`28 × 16 = 448`).

## 2. Gemmes d'Âme (Soulcery)

Dans **`item_config_0.03.46.cfg.bin`** (`208 048` o, `5 031` nœuds) :
- `ITEM_SOUL` (`707 × 80 = 56 560`) == `ITEM_SOUL_SKILL` (`707 × 12 = 8 484`) == `ITEM_SOUL_REF_SOUL_SKILL` (`707 × 16 = 11 312`).
- `ITEM_SOUL_SRC_CHARA` (`689 × 12 = 8 268`) et `ITEM_SOUL_REF_SOUL_SRC_CHARA` (`685 × 16 = 10 960`).
- Descripteur `.code` : `ITEM_SOUL_REF_SOUL_SKILL` @ `0x00817618`.

## 3. Cercles de Yo-kai

- **`yokai_circle_config_0.01s.cfg.bin`** (`4 144` o, `221` nœuds) : `YOKAI_CIRCLE_INFO` (`30 × 40 = 1 200`, 30 cercles) et `YOKAI_CIRCLE_INFO_DATA` (`129 × 16 = 2 064`, membres).
- Référence `.data` : `0x0090C5E4` → `0x008E9FA8`.

## 4. Courbes d'EXP (`1..99`), Multiplicateurs d'Âmes & Stats/IV dans `.code`

- **Table des 7 courbes d'EXP** (`.ro` **`0x008A7868..0x008A7880`**, `7 × float32`, référencée à **`0x003EFDF0`** et **`0x003EFEC0`**) :
  - `k = [1.00, 0.80, 0.87, 0.94, 1.06, 1.13, 1.20]` (`0x3F800000 .. 0x3F99999A`).
  - Fonction **`0x003EFDF4..0x003EFEBC`** : borne `cmp r5, #0x63` (`99` @ `0x003EFE10`), indice `type = [chara_param + 0x44] >> 12` (`0x003EFE64..0x003EFE6C`), appelle `0x001FEA60(L, 3)` ($L^3$) et calcule `uint32(k[type] * L^3 - k[type] * (L - 1)^3)`.
- **Multiplicateurs de rang des Gemmes d'Âme** (`.ro` **`0x008A7910..0x008A7924`**, `6 × float32`, référencée à **`0x003EF110`**) :
  - Rangs `E..S` = **`[1.00, 1.08, 1.16, 1.24, 1.32, 1.40]`**.
- **Formule exacte des 5 stats (`PV, FOR, ESP, DÉF, VIT`) & IV cachés** (**`0x003F08DC..0x003F0A00`**, second interpolateur **`0x007C6ECC..0x007C6F90`**) :
  - Boucle `r5 = 0..4` (`cmp r5, #5`, `strh r0, [r4], #2`), lit `1/98.0f` (`0x3C272F05` @ `0x003F0A00` et `0x007C6F78`) et borne chaque stat dans `[1, 999]` (`0x3E7` @ `0x003F09FC`) :
    `Stat_i = clamp(floor(Base1_i + (Base99_i - Base1_i + iv1_i) * ((Lv - 1) / 98.0) + iv2_i + flat_i), 1, 999)`.
