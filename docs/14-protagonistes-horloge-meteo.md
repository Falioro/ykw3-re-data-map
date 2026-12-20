# 14 — Protagonistes (Nathan / Ariane), horloge, météo, Terreur & Nuit Zombie

Outil : [`tools/world_events.py`](../tools/world_events.py).  
Adresses vérifiées : [`data/addresses.yml`](../data/addresses.yml) (section `world_and_minigames`).

## 1. Doubles protagonistes (Porteurs de montre)

- Scénarisation par chapitre dans `data/res/phs/` (`16` fichiers `*_trigger_0.01.cfg.bin`) et `seq/phs/` (`20` scripts `.xq`) :
  - `c01` : début unifié.
  - **`c02a`/`c02b`, `c03a`/`c03b`, `c04a`/`c04b`, `c05a`/`c05b`** : 4 chapitres séparés (`a`/`b` : Nathan BBQ / Ariane Granval).
  - **`c06` → `c11`, `c98`** : branche unifiée à partir du **chapitre 6** (`seq/phs/c06_trigger_0.01.xq` : `76` fonctions, `181` instructions, `495` arguments).
- **Bascule & fusion des inventaires prouvées dans `.code` et `game1.yw`** :
  - Avant le chapitre 6, Nathan et Ariane disposent chacun de leur propre sous-arbre d'inventaire et d'équipe dans `game1.yw` (`0x03` `12 132` o + `0x08` `2 916` o pour Nathan ; `0x18` `11 928` o + `0x1D` `2 916` o pour Ariane — cf. [04-ram-et-save.md](04-ram-et-save.md)).
  - Les scripts `.xq` interrogent le protagoniste actif via `GetPlayerVarID` (`0x008E5AD4`) et les inventaires local/global via `GetItemNum` (`0x008E606C`), `GetKeyItemNum` (`0x008E6078`), `GetGlobalItemGetFlag` (`0x008E5DB8`) ; dès `c06_trigger_0.01.xq` (branche unifiée `c06..c11`), les deux inventaires convergent vers l'inventaire partagé.

## 2. Météo (`weather_*`)

- **`weather_schedule_0.01.cfg.bin`** (`9 536` o, `105` nœuds, `.data` `0x0090C230`) : `WEATHER_SCHEDULE_INFO_DATA` (`72 × 120 = 8 640`), `WEATHER_REGION_INFO` (`5 × 40 = 200`).
- **`weather_forecast.cfg.bin`** (`3 936` o, `150` nœuds, `.data` `0x0090C5E8`) : `WEATHER_FORECAST_INFO_DATA_RATE` (`91 × 16 = 1 456`, paliers `0, 0, 4, 8, 10, 15, ...` assortis de conditions bytecode XQ en Base64), `WEATHER_FORECAST_INFO_DATA` (`18 × 24 = 432`).

## 3. Heure de la terreur, Nuit des zombies, Combats quotidiens & Auberge

- **Heure de la terreur** (`data/res/ogretime/`, `262` fichiers dont `45` `.cfg.bin`, `ogretime_def_0.01t.cfg.bin` : `10` `HACKSLASH_MAP_ITEM_PARAM` + `3` `HACKSLASH_ITEM_OBJ_PARAM`, `seq/ogretime/` `8` scripts `.xq`, compteur natif `GetOgreTimeCount` @ `0x008E635C`).
- **Nuit des zombies** (`data/res/zombienight/`, `468` fichiers dont `116` `.cfg.bin`, `zombienight_def.cfg.bin` : `23` `HACKSLASH_MAP_ITEM_PARAM` + `3` `HACKSLASH_ITEM_OBJ_PARAM`, `mapfunc_valid.cfg.bin` `3 792` o / `MAP_FUNC_PARAM` `94 × 16 = 1 504`, `.data` `0x0090C6E8`, `seq/zombienight/` `7` scripts `.xq`, prédicats `IsClearZombieNightMission` @ `0x008E6164` et `IsClearZombieNightMissionForMap` @ `0x008E621C`).
- **Horloge, combats quotidiens & Auberge des voyageurs (commandes natives `.code` vérifiées)** :
  - Horloge RTC vs horloge interne : `GetStandardTimeHour` (`0x008E62F4`), `GetStandardTimeNow` (`0x008E642C`), `GetTimeHour` (`0x008E6308`), `GetTimeNow` (`0x008E6440`), `IsTimeLock` (`0x008E5F58`), `GetWeatherNow` (`0x008E6460`), `GetDetailWeatherNow` (`0x008E644C`).
  - Drapeaux quotidiens & demi-journée séparés par région : `GetOneDayBitFlag` (`0x008E5ED4`, RTC réel), `GetOneDayInGameBitFlag` (`0x008E5E1C`, Granval), `GetOneDayInGameUSABitFlag` (`0x008E5E00`, BBQ), `GetHalfDayInGameBitFlag` (`0x008E5E34`).
  - Auberge des voyageurs : apparition NPC/StreetPass pilotée par `appear_sasurai_npc` (`0x008E64C8`).
