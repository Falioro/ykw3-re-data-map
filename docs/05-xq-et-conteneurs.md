# 05 — Scripts `XQ32` (`.xq`) & archives `XPCK` (`.pck`, `.xc`)

Outil : [`tools/xq.py`](../tools/xq.py).

## 1. Format `XQ32` (`4 679` fichiers `.xq` dans `yw_a.fa`)

En-tête `0x20` octets : magic `XQ32` (`0x00..0x04`), puis `<10H` (`0x04..0x18`) :
`(func_count, func_off_w, jump_off_w, jump_count, instr_off_w, instr_count, arg_off_w, arg_count, global_count, str_off_w)`,
tous les offsets en mots de 4 octets (`off = off_w × 4`), suivis de 5 flux **L5CC** :

| Section | Pas | Vérification `seq/battle/BattleMenu_001.xq` | Vérification `BattleMenu_Ex_Blaster.xq` | Vérification `cmn_yokaispot_event.xq` |
|---|---|---|---|---|
| `func` | `24` o | `388 × 24 = 9 312` (m=2) | `54 × 24 = 1 296` (m=2) | `1 × 24 = 24` (m=0) |
| `jump` | `12` o | `1 344 × 12 = 16 128` (m=1) | `408 × 12 = 4 896` (m=1) | `1 × 12 = 12` (m=0) |
| `instr` | `12` o | `8 096 × 12 = 97 152` (m=1) | `2 434 × 12 = 29 208` (m=1) | `17 × 12 = 204` (m=1) |
| `arg` | `8` o | `15 695 × 8 = 125 560` (m=1) | `4 615 × 8 = 36 920` (m=1) | `27 × 8 = 216` (m=1) |
| `str` | var. | `14 257` o CP932 (m=1) | `3 313` o CP932 (m=1) | `32` o CP932 (m=0) |

## 2. Format `XPCK` (`1 670` `.pck` et `17 295` `.xc` dans `yw_a.fa`)

En-tête `0x14` octets (`<4sHHHHHHI`) :
- `magic = b"XPCK"`
- `file_count = fc_raw & 0xFFF`, `shift = (fc_raw >> 12) & 0xF`
- `info_off = info_off_w × 4`, `info_size = info_sz_w × 4 == file_count × 12`
- `name_off = name_off_w × 4`, `name_size = name_sz_w × 4` (flux L5CC de noms ASCII NUL-terminés)
- `data_off = data_off_w × 4`, `data_size = data_sz_w × 4`

Vérifications exactes :
- `data/map/e100g002/mapenv.pck` (`1 928` o) : `3` fichiers, `info_size = 3 × 12 = 36`, `data_off = 0x6C`, `0x6C + 455 × 4 = 1 928`.
- `data/character/c000010/c000010_p10.xc` (`389 272` o) : `5` fichiers, `info_size = 5 × 12 = 60`, `data_off = 0x7C`, `0x7C + 97 287 × 4 = 389 272`.
