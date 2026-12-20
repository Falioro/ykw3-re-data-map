# 12 — Busters T : donjons procéduraux, pièges & missions

Outil : [`tools/busters_t.py`](../tools/busters_t.py).  
Adresses vérifiées : [`data/addresses.yml`](../data/addresses.yml) (section `hackslash`).

## 1. Missions & ruines (`mission_5.00.33.cfg.bin`)

- **`MISSION_CONFIG_INFO`** (`97 × 116 = 11 252` o, exact) — **97 missions Busters T**.
- **`MISSION_RUINS_INFO`** (`14 × 48 = 672` o, exact) — **14 ruines**.
- **`INFINITE_ORDER_ITEM`** (`14 × 16 = 224` o, exact).
- Descripteurs `.code` : `MISSION_CONFIG_INFO` @ `0x0081EB7A`, `INFINITE_ORDER_ITEM` @ `0x0081ECAC`.

## 2. Génération procédurale (`data/res/map/random/`)

| Fichier | Taille | Nœuds | Tag principal (`count × stride`) |
|---|---|---|---|
| `dungeon_5.00.43.cfg.bin` | `1 824` o | `50` | `RANDOMMAP_DUNGEON_CONFIG` (`48 × 32 = 1 536`) |
| `floordata_5.00.43.cfg.bin` | `9 296` o | `309` | `RANDOMMAP_LOTTERY_DATA` (`171 × 24 = 4 104`), `RANDOMMAP_FLOOR_CONFIG` (`38 × 68 = 2 584`) |
| `placementpattern_5.00.38.cfg.bin` | `18 048` o | `643` | `RANDOMMAP_ITEM_INFO` (`504 × 28 = 14 112`), `RANDOMMAP_TRAP_INFO` (`107 × 28 = 2 996`) |
| `mapparts_data.cfg.bin` | `864` o | `22` | `ROOM_DEFINE_PARTS` (`8 × 28 = 224`), `MAP_PARTS_CONFIG` (`4 × 24 = 96`) |
| `mapparts_common.cfg.bin` | `1 136` o | `20` | `MAP_PARTS_COMMON` (`18 × 48 = 864`) |
| `dungeon/d00..d09_01_tbox_dungeon_5.03.02.cfg.bin` | `10` fichiers | — | Tables de coffres par donjon |

## 3. Rencontres & boss temps réel

- `hackslash_encount_0.02b.cfg.bin` (`66 304` o) : `ENEMY_SELECTION` (`124 × 16`), `HS_ENCOUNT_TABLE` (`98 × 208`).
- `hackslash_boss_config_5.01.05.cfg.bin` (`8 368` o) : `BOSS_PHASE_INFO_PAHSE` (`81 × 16 = 1 296`), `BOSS_DIRECTION_INFO_DATA` (`51 × 24 = 1 224`).
- `223 / 255` empreintes CRC-32 de `hackslash_variable_config.cfg.bin` (`255 × 16`) sont référencées directement dans `.text` (`0x00446000..0x004FD7FF`).
- **Graine PRNG d'étage de donjon & paramètres d'équipe T vérifiés dans `.code`** :
  - **Initialisation PRNG d'un étage** (`0x004701D0..0x00470204`, même schéma répété à `0x00483798..0x004837BC`, `0x00487B1C..0x00487B38`, `0x0049F4BC..0x0049F4E0`, `0x004D3324..0x004D333C` + graine maître transmise à `0x0047C6B8` depuis `0x0070A46C` via `0x00950FDC`) :
    1. Tire une graine 32 bits depuis `xs128_global_next(0)` (`0x00123240`).
    2. Initialise une instance locale `Xorshift128` via `0x00779D48(floor_rng, seed)` + `1` pas de chauffe `0x00779E4C(floor_rng)`.
    3. Tous les tirages de salle/objets/ennemis de l'étage appellent `0x00779E00(floor_rng, max)` (`19` sites dans `0x004456E8..0x004D3360`).
  - **Équipe T & rôles** : contrôlés côté `.code` par les commandes natives `CheckHackSlashPlayerCharaID` (`0x008E5A70`), `GetHackSlashPlayerRole` (`0x008E5BB4`), `IsHackSlashPreBossFloor` (`0x008E62B8`), `IsHackSlashBossFloor` (`0x008E62D0`), `IsFreeHackSlashInventory` (`0x008E64A0`) et les sections Busters T `0x23` (`1 784` o : `0x24..0x31`) dans `game1.yw`.
