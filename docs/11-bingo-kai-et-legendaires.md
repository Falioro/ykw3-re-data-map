# 11 — Bingo-kai / Crank-a-kai (BBQ & Granval) & Légendaires

Voir aussi [08-rng.md](08-rng.md) pour les PRNG vérifiés et [`tools/capsule.py`](../tools/capsule.py).

## 1. Yo-kai légendaires (`legend_config_0.01.cfg.bin`)

- Taille : `928` o, `10` nœuds, encodage `cp932`, alignement `12` o.
- Tag principal : **`LEGEND_DATA_CONFIG`** (`8 × 92 = 736` o, exact) — **8** Yo-kai légendaires scellés.
- Descripteur `.code` : `LEGEND_DATA_CONFIG` @ `0x0082322C`.

## 2. Crank-a-kai / Roue des Rêves (`capsule_*`)

- **`capsule_machine_config_0.02h.cfg.bin`** (`8 448` o, `178` nœuds) :
  - `CPSL_MACHINE_INFO` (`5 × 16 = 80`)
  - `CPSL_MACHINE_INFO_DATA` (`147 × 48 = 7 056`)
  - `CPSL_GET_AURA_DATA` (`6 × 20 = 120`)
  - `CPSL_ROULETTE_PATTERN_INFO` (`4 × 112 = 448`)
- **`capsule_prize_config_0.02h.cfg.bin`** (`104 016` o, `3 563` nœuds) :
  - `CPSL_PRIZE_TABLE_INFO` (`270 × 12 = 3 240`)
  - `CPSL_PRIZE_TABLE_INFO_DATA` (`2 271 × 32 = 72 672`)
  - `CPSL_PRIZE_INFO` (`449 × 48 = 21 552`)
  - `CPSL_LOT_RANK_RATE_INFO_DATA` (`15 × 16 = 240`)
- Textes EN : `capsule_text_en.cfg.bin` (`67 488` o, `739` entrées `TEXT_INFO`, `739 × 24 = 17 736` o).
- `[à confirmer]` Correspondance exacte de chaque type de pièce (BBQ vs Granval, 74 pièces) avec les IDs de `CPSL_PRIZE_TABLE_INFO`.
