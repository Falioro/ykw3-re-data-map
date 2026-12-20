# 15 — Quêtes, monde, rencontres, insectes/pêche & Yo-kai Spots

Outil : [`tools/world_events.py`](../tools/world_events.py).

## 1. Cartes, apparitions & Yo-kai Spots

- **`map_config.cfg.bin`** (`51 232` o, `797` nœuds) : `MAP_INFO` (`795 × 56 = 44 520`).
- **`habitat_config.cfg.bin`** (`5 136` o, `209` nœuds, `.data` `0x0090C778`) : `HABITAT_INFO` (`207 × 24 = 4 968`).
- **`common_enc_0.01.cfg.bin`** (`80 000` o, `1 135` nœuds, `.data` `0x0090C1A0`) : `ENCOUNT_TABLE` (`349 × 136 = 47 464`), `ENCOUNT_CHARA` (`782 × 40 = 31 280`).
- **`yokaispot_common_0.01.cfg.bin`** (`38 784` o, `746` nœuds, `.data` `0x0090C7A4`) : `YS_NPC` (`310 × 28`), `YS_YOKAI` (`228 × 44`), `YS_DATA` (`202 × 76`).
- **`train_config_0.01.cfg.bin`** (`10 752` o, `216` nœuds) : `TRAIN_STATION` (`22 × 88`), `TRAIN_EVENT_DATA` (`77 × 52`).

## 2. Insectes & pêche (121 espèces × 2 = 242 entrées)

- **`creature_dictionary.cfg.bin`** (`10 336` o, `244` nœuds, `.data` `0x0090C298`) : `CREATURE_DICTIONARY_INFO` (`242 × 40 = 9 680`).
- Invariant inter-tables exact vérifié par `validate.py` : **`CREATURE_DICTIONARY_INFO` (`242`) == `ITEM_CREATURE` (`242`)** dans `item_config_0.03.46.cfg.bin`.
- **`creature_reward_config.cfg.bin`** (`720` o, `24` nœuds) : `CREATURE_BONUS_ITEM` (`16 × 24 = 384`).

## 3. Quêtes, mystères, avis de recherche & trophées

- **`quest_config_0.03.09.cfg.bin`** (`103 984` o, `2 477` nœuds, `.data` `0x0090C1E4`) : **`QUEST_CONFIG` (`141 × 80 = 11 280`)** — **141 quêtes**, `QUEST_PHASE` (`952 × 48 = 45 696`).
- **`quest_layout_0.03.09.cfg.bin`** (`3 568` o) : `DATA_ITEM` (`144 × 24 = 3 456`).
- **`quest_mistery_config_0.01.cfg.bin`** (`2 720` o) : `QUEST_MISTERY_CONFIG` (`25 × 16`), `QUEST_MISTERY_EVIDENCE` (`78 × 20`).
- **`wanted_config_0.01u.cfg.bin`** (`5 456` o, `.data` `0x0090C228`) : `WANTED_INFO` (`58 × 28`), `WANTED_INFO_CHARA` (`90 × 20`).
- **`trophy_config_0.01.cfg.bin`** (`5 248` o, `.data` `0x0090C218`) : **`TROPHY_INFO` (`75 × 32 = 2 400`)** — **75 trophées**.
