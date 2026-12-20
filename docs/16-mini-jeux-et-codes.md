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

- **`qr_config_0.01r.cfg.bin`** (`130 432` o, `2 532` nœuds, `.data` `0x0090C224`) : `QR2_INFO` (`2 228 × 52 = 115 856`), `QR1_INFO` (`256 × 52 = 13 312`).
- **`password_config_0.05.05.cfg.bin`** (`3 008` o, `61` nœuds, `.data` `0x0090C208`) : `PASSWORD_INFO` (`59 × 48 = 2 832`).
- `[à confirmer]` Règles exactes de validation/récompenses côté `.code` pour `Yo-kai Watch Final Check`, repas et différences régionales QR/MDP (EU vs JP/US).
