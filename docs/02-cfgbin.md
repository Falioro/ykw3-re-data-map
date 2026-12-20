# 02 — Format `.cfg.bin` (`T2b-32`)

Outil : [`tools/cfgbin.py`](../tools/cfgbin.py) et validateur [`tools/validate.py`](../tools/validate.py).

## 1. En-tête & pied T2b-32

- **En-tête (`0x00..0x10`)** : `<4I` → `(nodes, string_table_offset, string_table_size, string_count)`.
- **Nœuds** : début à `0x10`, chaque nœud débute par `<I` (`tag_crc32`), `uint8` (`fields`), puis un masque de types sur 2 bits aligné sur 4 octets (`type_bytes = ((1 + (fields + 3) // 4 + 3) // 4) * 4`), puis `fields × 4` octets (`0=String`, `1=Int`, `2=Float`).
- **Alignement** : `walk_end + node_walk_gap_bytes == string_table_offset` (`0 <= gap < 16`).
- **Key Table** : alignée sur `0x10` après la table de chaînes ; chaque clé `(crc32, rel_off)` est vérifiée via `zlib.crc32(name) & 0xFFFFFFFF`.
- **Pied T2b (`len - 0x10`)** : magic `01 74 32 62` (`"t2b"`).

## 2. Spécificité YKW3 : drapeau d'encodage à `buf[-0x0A]`

Dans YKW3, l'octet **`buf[len(buf) - 0x0A]`** distingue l'encodage des chaînes :
- `0x00` → **CP932** (ex. `data/res/map/yokaispot_common_dbg_0.01.cfg.bin`, chaînes `'看板Ａ'`).
- `0x01` → **UTF-8** (ex. `data/res/text/*_text_en.cfg.bin`, `data/res/keyboard/keyboard_setting.cfg.bin`).

*(L'octet `buf[-0x0B]` vaut `0x01` dans les deux cas — voir [99-impasses.md](99-impasses.md).)*

## 3. Vérification exhaustive

Scan complet de `14 827` fichiers `.cfg.bin` (`9 186` dans `yw_a.fa` + `5 641` dans `yw_lg_en.fa`) : **0 erreur**, tous en format `t2b-32`.
