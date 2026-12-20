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

## 4. Points ouverts

- `[à confirmer]` Coefficients exacts de croissance des courbes d'EXP (`1..99`) et distribution des IV cachés dans `.code`.
