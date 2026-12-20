# 14 — Protagonistes (Nathan / Ariane), horloge, météo, Terreur & Nuit Zombie

Outil : [`tools/world_events.py`](../tools/world_events.py).  
Adresses vérifiées : [`data/addresses.yml`](../data/addresses.yml) (section `world_and_minigames`).

## 1. Doubles protagonistes (Porteurs de montre)

- Scénarisation par chapitre : `data/res/phs/c01..c98/*_trigger_0.01.cfg.bin` (`16` fichiers) et `seq/phs/` (`20` scripts `.xq`).
- `[à confirmer]` Chapitre exact de fusion des inventaires Nathan (BBQ) / Ariane (Granval) dans la logique `.xq`.

## 2. Météo (`weather_*`)

- **`weather_schedule_0.01.cfg.bin`** (`9 536` o, `105` nœuds, `.data` `0x0090C230`) : `WEATHER_SCHEDULE_INFO_DATA` (`72 × 120 = 8 640`), `WEATHER_REGION_INFO` (`5 × 40 = 200`).
- **`weather_forecast.cfg.bin`** (`3 936` o, `150` nœuds, `.data` `0x0090C5E8`) : `WEATHER_FORECAST_INFO_DATA_RATE` (`91 × 16 = 1 456`), `WEATHER_FORECAST_INFO_DATA` (`18 × 24 = 432`).

## 3. Heure de la terreur & Nuit des zombies

- **Heure de la terreur** (`data/res/ogretime/`, `262` fichiers dont `45` `.cfg.bin`, `seq/ogretime/` `8` scripts `.xq`).
- **Nuit des zombies** (`data/res/zombienight/`, `468` fichiers dont `116` `.cfg.bin`, `mapfunc_valid.cfg.bin` `3 792` o / `MAP_FUNC_PARAM` `94 × 16 = 1 504`, `.data` `0x0090C6E8`, `seq/zombienight/` `7` scripts `.xq`).
- `[à confirmer]` Probabilités exactes de déclenchement nocturne et horaires des combats quotidiens / Auberge des voyageurs (nécessite trace dynamique Azahar).
