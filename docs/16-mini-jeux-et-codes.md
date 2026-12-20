# 16 — Mini-jeux, Aspirateur Yo-kai, Tunnel sans fin, Loterie, QR & Mots de passe

Outil : [`tools/minigames.py`](../tools/minigames.py).

## 1. Mini-jeux & activités vérifiés (`data/tables.json`)

| Activité | Fichier | Taille | Tag principal (`count × stride`) | `.data` |
|---|---|---|---|---|
| Aspirateur Yo-kai | `cleaner_base_rew_0.03.51.cfg.bin` | `256` o | `BASE_DATA` (`7 × 24 = 168`) | `0x0090C76C` |
| Aspirateur (niveaux) | `cleaner_level_setting_0.01.cfg.bin` | `352` o | `LEVEL_DATA` (`9 × 20 = 180`) | — |
| Tunnel sans fin | `enen_tunnel_event.cfg.bin` | `24 800` o | `ENEN_TUNNEL_EVENT_PARAM` (`97 × 24`), `PATTERN` (`290 × 44`) | `0x0090C7D4` |
| Mini-jeux musicaux | `music_game_0.03.38.cfg.bin` | `19 888` o | `MUSIC_GAME_INFO` (`34 × 36`), `REWARD_ITEM` (`680 × 24`) | `0x0090C248` |
| Loterie | `lottery_config_0.03.03.cfg.bin` | `6 208` o | `LOTTERY_INFO_RANK` (`20 × 12`), `PRIZE` (`132 × 28`) | `0x0090C5F0` |
| Billets à gratter | `scratch_config_0.03.21.cfg.bin` | `10 992` o | `SCRATCH_INFO_RANK` (`108 × 12`), `PRIZE` (`270 × 16`) | `0x0090C5EC` |
| Combat de robots | `robotbattle_variable_config.cfg.bin` | `432` o | `VALUE_INFO` (`17 × 16 = 272`) | `0x0090C758` |
| Clown Pierrot | `pierrot_def_0.01t.cfg.bin` | `560` o | `HACKSLASH_ITEM_OBJ_PARAM` (`3 × 64 = 192`) | `0x0090C738` |

## 2. Codes QR & Mots de passe

- **`qr_config_0.01r.cfg.bin`** (`130 432` o, `2 532` nœuds, `.data` `0x0090C224`) : `QR2_INFO` (`2 228 × 52 = 115 856`, descripteur `.code` @ `0x008145F4`), `QR1_INFO` (`256 × 52 = 13 312`, `@0x00814594`). Distribution vérifiée des 4 derniers champs : `QR1_INFO` `256/256` = `(0, 1, 1, 0)` ; `QR2_INFO` `2 176` = `(0, 1, 1, 0)`, `49` = `(0, 1, 1, -2007456897)`, `2` = `(0, 1, 1, -561984726)`, `1` = `(0, 10, 1, 0)`.
- **`password_config_0.05.05.cfg.bin`** (`3 008` o, `61` nœuds, `.data` `0x0090C208`) : `PASSWORD_INFO` (`59 × 48 = 2 832`, `59/59` terminés par `(0, 1, 1, 0)`), associé aux écrans `PasswordText` (`0x0073959C`, `0x0073C410`).
- **Mini-jeu Repas (`DinnerGame`) & contrôle régional SKU vérifiés dans `.code`** :
  - Mini-jeu des repas piloté par **`seq/musicgame/DinnerGameMenu_00338.xq`** (`14 804` o, référence `.code` @ `0x008EB630`) et les effets `DinnerGameEffect` / `DinnerGameGoldedGrainEffect` / `DinnerGameMarkerEffect` / `DinnerGameEnemyMarkerEffect` (`0x008E4E5C..0x008E4EA4`).
  - Différences régionales : les SKU européens (`CTR-P-ALZP` EN / `CTR-P-ALZF` FR) partagent strictement les mêmes tables `qr_config_0.01r.cfg.bin` et `password_config_0.05.05.cfg.bin` (dans `/yw_a.fa` identique bit à bit, cf. [21-differences-en-fr.md](21-differences-en-fr.md)) ; l'identification de SKU/langue repose sur l'enum langue `1`/`3` (`0x0010C5F8`, `0x00125C60`) et l'ID SKU (`0x00527420..0x005276BC`).
  - `Yo-kai Watch Final Check` : vérification d'achèvement/progression s'appuyant sur les drapeaux de quêtes (`CheckQuestNecessaryCondition` @ `0x008E61B4`, `CheckOnayamaiNecessaryCondition` @ `0x008E6194`) et le Médallium (`game1.yw` section `0x0B`).
