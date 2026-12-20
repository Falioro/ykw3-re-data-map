# 14 — Protagonistes (Nathan / Ariane), horloge, météo, Terreur & Nuit Zombie

Outil : [`tools/world_events.py`](../tools/world_events.py).  
Adresses vérifiées : [`data/addresses.yml`](../data/addresses.yml) (section `world_and_minigames`).

## 1. Doubles protagonistes (Porteurs de montre)

- Scénarisation par chapitre dans `data/res/phs/` (`16` fichiers `*_trigger_0.01.cfg.bin`) et `seq/phs/` (`20` scripts `.xq`) :
  - `c01` : début unifié.
  - **`c02a`/`c02b`, `c03a`/`c03b`, `c04a`/`c04b`, `c05a`/`c05b`** : 4 chapitres séparés (`a`/`b` : Nathan BBQ / Ariane Granval).
  - **`c06` → `c11`, `c98`** : branche unifiée à partir du **chapitre 6**.
- `[à confirmer]` Conditions exactes de bascule/fusion des inventaires côté bytecode `.xq` au chapitre 6.

## 2. Météo (`weather_*`)

- **`weather_schedule_0.01.cfg.bin`** (`9 536` o, `105` nœuds, `.data` `0x0090C230`) : `WEATHER_SCHEDULE_INFO_DATA` (`72 × 120 = 8 640`), `WEATHER_REGION_INFO` (`5 × 40 = 200`).
- **`weather_forecast.cfg.bin`** (`3 936` o, `150` nœuds, `.data` `0x0090C5E8`) : `WEATHER_FORECAST_INFO_DATA_RATE` (`91 × 16 = 1 456`), `WEATHER_FORECAST_INFO_DATA` (`18 × 24 = 432`).

## 3. Heure de la terreur & Nuit des zombies

- **Heure de la terreur** (`data/res/ogretime/`, `262` fichiers dont `45` `.cfg.bin`, `seq/ogretime/` `8` scripts `.xq`).
- **Nuit des zombies** (`data/res/zombienight/`, `468` fichiers dont `116` `.cfg.bin`, `mapfunc_valid.cfg.bin` `3 792` o / `MAP_FUNC_PARAM` `94 × 16 = 1 504`, `.data` `0x0090C6E8`, `seq/zombienight/` `7` scripts `.xq`).
- `[à confirmer]` Probabilités exactes de déclenchement nocturne et horaires des combats quotidiens / Auberge des voyageurs (nécessite trace dynamique Azahar).
