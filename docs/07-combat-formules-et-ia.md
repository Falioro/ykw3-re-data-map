# 07 — Formules de combat, IA, Attitudes & Combats officiels

Outil : [`tools/battle_calc.py`](../tools/battle_calc.py).  
Adresses vérifiées : [`data/addresses.yml`](../data/addresses.yml) (section `battle_3x3`).

## 1. Résolution centralisée des constantes (`battle_variable_config_0.01.cfg.bin`)

- `227` entrées `VALUE_INFO` (`227 × 16 = 3 632` o, exact) indexées par CRC-32 IEEE.
- `110 / 227` empreintes CRC-32 apparaissent directement dans les pools littéraux `.text` de `work/code.bin` (`0x00667C00..0x006C88FF` et `0x007D3800..0x007E60FF`).
- Accesseur : **`btl_var_get_float(crc32, default)`** @ **`0x0066F6C4`** (singleton `.data` @ **`0x00906510`**).
- Générateur aléatoire de combat : **`btl_rand_range(channel, max)`** @ **`0x00675490`** (tableau de contextes Xorshift128 `.bss` @ **`0x00951D98`**, pas `16` o).

## 2. Sous-systèmes vérifiés dans `work/code.bin`

| Sous-système | Adresse `.code` | Constantes `battle_variable_config` observées |
|---|---|---|
| Dégâts bruts & compatibilité | `0x00671514`, `0x0068F860..0x0068F9CC` | `base_dmg` (`0x00671514`) → plage optionnelle (`0x0066FAFC`) → affinité (`0x0066F7EC` : `1.25 / 1.0 / 0.75` @ `0x68FD3C..0x68FD44`) |
| Finalisation dégâts, crit & plancher | `0x0068FB40..0x0068FD0C` | Modificateurs talents/crit (`vmla.f32` @ `0x68FC5C`), garde `0.5` (`0x68FEDC`), plancher `1` PV (`moveq r4, #1` @ `0x68FCEC`) |
| Précision / chances de toucher | `0x006906B0..0x00690798` | Bornes `98.0 / 5.0 / 75.0 / 98.0` (`0x69078C..0x690798`) |
| Modificateurs Garde / Buffs | `0x00691580` | Facteurs `1.5 / 0.5 / 1.5 / 0.5 / 0.2` (`0x691624..0x691640`) |
| Variance aléatoire des dégâts | `0x00691CE0` | Plage `90..110 %` (`0x691D5C..0x691D60`, `0x692394..0x692398`) |
| Compatibilité élémentaire | `0x0069C800` | `1.25 / 1.0 / 0.75` (`0x69C948..0x69C950`) |
| Tirage pondéré / Crit & bonus | `0x006ADDF0..0x006ADF08` | Paliers `0 / 20 / 30 / 50 / 80 / 100 %` (`0x6ADEEC..0x6ADF08`) |

## 3. Ordre des tours, Purification, EXP & Argent

- **`BTL_TURN_WAIT_TIME_INFO`** (`battle_config_0.03.08.cfg.bin`, `94 × 24 = 2 256` o, exact) : `[vitesse, attente_t0, attente_t1, attente_t2]` (ex. vitesse `1 → [156, 187, 123]`, vitesse `5 → [155, 186, 122]`, vitesse `8 → [154, 185, 121]`).
- **`BTL_PURIFY_EXP_INFO`** (`120 × 24 = 2 880` o, exact) : `[seuil_niv, exp0, exp1, exp2]` (ex. `5 → [12, 18, 26]`, `10 → [25, 35, 45]`).
- **`BTL_DROP_TABLE_INFO`** (`124 × 20 = 2 480` o, exact) et `battle_reward_0.03.29.cfg.bin` (`BTL_RWD_TITLE`, `9 × 28 = 252` o).

## 4. IA, Attitudes & Combats officiels (compétitif)

- **`battle_ai_0.01v.cfg.bin`** (`36 320` o, `1 594` nœuds) : `107` préréglages `BTL_CMD_AI_PRESET_DATA`, `130` sous-blocs `BTL_CMD_AI_PRESET_DATA_SUB`, `671` actions `BTL_CMD_AI_PRESET_DATA_SUB_ACT` (`671 × 32 = 21 472` o, exact).
- **`battle_rule_config_0.01.cfg.bin`** (`41 648` o, `919` nœuds) : `134` ensembles de règles `BTL_RULE_INFO` et `515` lignes `BTL_RULE_INFO_RULE_DATA` (`515 × 72 = 37 080` o, exact) couvrant les restrictions des combats officiels/compétitifs.
- **`battle_boss_config_0.01.cfg.bin`** (`6 640` o, `464` nœuds) : `61` définitions `BOSS_PHASE_INFO`, `111` phases `BOSS_PHASE_INFO_PAHSE` (`111 × 16 = 1 776` o, exact), `56` transitions.
- **`chara_ability_5.00.40.cfg.bin`** (`95 328` o, `2 383` nœuds) : `519` talents `CHARA_ABILITY_CONFIG_INFO`, `520` entrées d'effets `CHARA_ABILITY_CONFIG_INFO_EFF_DATA` (`520 × 92 = 47 840` o, exact).
- **Charge d'Âmultime, Lueurs (Wisps) & pondération des attitudes vérifiées** :
  - **Jauge d'Âmultime** (`0x006A2E00..0x006A2E54`) : stockée en `uint16` à `[battle_mgr + 0x7710 + slot*2]`, plafonnée à **`100`** (`0x053F48F2` dans `battle_variable_config`). Les gains par action (`0x0068F220..0x0068F2EC`) tirent uniformément via `0x0066FAFC` dans `[10, 15]` (`0xD2A5AA85..0xFF714A8B`) et `[15, 20]` (`0x75E60293..0x49EB3DCA`).
  - **Lueurs (Wisps)** (`battle_config_0.03.08.cfg.bin`) : bonus de niveau `BTL_SPIRIT_APPEAR_LV_INFO` (`Δlv >= 5 → +10 %`, `Δlv >= 0 → +5 %`, `Δlv < 0 → 0 %`) + courbe temporelle `BTL_SPIRIT_APPEAR_TIME_INFO` (`6 s → 5 %`, `12 s → 5 %`, `18 s → 10 %`, `24 s → 15 %`, `30 s → 20 %`, `36 s → 25 %`, `42 s → 30 %`, `48 s → 35 %`, `54 s → 40 %`).
  - **Attitudes (`1..12`)** (`battle_ai_0.01v.cfg.bin`) : `12` blocs `BTL_AI_GAMBIT_INFO` totalisant `101` règles `BTL_AI_GAMBIT_INFO_DATA` (`[cond_crc32, poids_atk, poids_tech, poids_envout, poids_garde, flag_cible]`), complétés par `BTL_AI_SP_RATE_INFO` (`[8,10,15,20]`, `[17,15,20,30]`, `[15,22,30,90]`) et `BTL_AI_PURIFY_RATE_INFO` (`5 × 7` probabilités `0..90 %`).
