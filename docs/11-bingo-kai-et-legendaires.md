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
- **Répartition vérifiée des `5` machines (`CPSL_MACHINE_INFO` → `CPSL_MACHINE_INFO_DATA`)** :
  - **Machine 0 (Granval / Springdale, type `0`)** : **`72` pièces** (`Red Coin` … `Legend Coin`, `Feast Coin`).
  - **Machine 1 (BBQ / St. Peanutsburg, type `0`)** : **`72` pièces** (même ensemble de `72` pièces que la Machine 0, `m0 == m1`, réparties par 4 groupes régionaux `field[3]` : `0x0EF914E1`, `0x7E93E06E`, `0x97F0455B`, `0xE0F775CD`).
  - **Machine 2 (type `2`)** : `1` entrée spéciale (Oni Crank-a-kai / Oni Orbs).
  - **Machine 3 (type `1`)** : `1` entrée spéciale.
  - **Machine 4 (type `3`)** : `1` entrée (`Red Coin`).
- **Jointure exacte vérifiée vers `CPSL_PRIZE_TABLE_INFO[0]` (`270` tables uniques)** : les colonnes `field[4..7]` de `CPSL_MACHINE_INFO_DATA` portent les 4 hashes CRC-32 de pools par rang/tier (`22/23`, `78/80`, `85/86`, `85/86` correspondances exactes).
- Textes EN : `capsule_text_en.cfg.bin` (`67 488` o, `739` entrées `TEXT_INFO`, `739 × 24 = 17 736` o).
