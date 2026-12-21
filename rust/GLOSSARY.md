# Glossary — Yo-kai Watch 3 Domain & Rust Mapping

| Python Tool | Rust Module | Subcommand | Description |
|---|---|---|---|
| `tools/l5cc.py` | `src/l5cc.rs` | `ykw3 l5cc` | L5CC decompressor (methods 0–4 + zlib detection for method 5). |
| `tools/lzss.py` | `src/lzss.rs` | `ykw3 lzss` | NCCH crypto pre-check, ExeFS SHA-256 check, and reverse-LZSS `.code` extractor. |
| `tools/cfgbin.py` | `src/cfgbin.rs` | `ykw3 cfgbin` | CfgBin format sniffer (`t2b-32`/`t2b-64`/`rdbn`/`compressed`), parser & stride analyzer (`buf[-0x0A]` encoding). |
| `tools/rng.py` | `src/rng.rs` | `ykw3 rng` | `Lcg`, `Xorshift128`, and `Mt19937` (`0x10DCD`). |
| `tools/yw_save.py` | `src/yw_save.rs` | `ykw3 save` | `YWCipher` (`head.yw`), key derivation, pure-Rust AES-128-CCM (`game%d.yw`), TLV section parser. |
| `tools/arc0_extract.py` | `src/arc0.rs` | `ykw3 arc0` | `ARC0` (`yw_a.fa`, `yw_lg_*.fa`) verifier, indexer & extractor. |
| `tools/romfs_extract.py` | `src/romfs.rs` | `ykw3 romfs` | IVFC Level-3 RomFS parser & selective glob extractor. |
| `tools/rom_diff.py` | `src/rom_diff.rs` | `ykw3 rom-diff` | Multi-ROM NCSD/NCCH/ExeFS/SMDH/RomFS/ARC0 inspector & comparator with SKU redaction. |
| `tools/xq.py` | `src/xq.rs` | `ykw3 xq` | `XQ32` & `XPCK` inspector. |
| `tools/capsule.py` | `src/capsule.rs` | `ykw3 capsule` | Crank-a-kai machines, prizes & weighted roll helper. |
| `tools/crank_predict.py` | `src/crank_predict.rs` | `ykw3 crank-predict` | Crank-a-kai predictor (`list-coins`, `predict`, `from-save`). |
| `tools/yokai.py` | `src/yokai.rs` | `ykw3 yokai` | Yo-kai summary, catalog, exact EXP curve & stat calculator. |
| `tools/items_shops.py` | `src/items_shops.rs` | `ykw3 items-shops` | Items, fusions, shops & medallium summary. |
| `tools/battle_calc.py` | `src/battle_calc.rs` | `ykw3 battle-calc` | 3×3 battle damage/hit modifiers & table parsers. |
| `tools/busters_t.py` | `src/busters_t.rs` | `ykw3 busters-t` | Busters T missions, dungeons, traps & boss phases summary. |
| `tools/minigames.py` | `src/minigames.rs` | `ykw3 minigames` | Tunnel, rhythm, lottery, scratch, QR & password summary. |
| `tools/world_events.py` | `src/world_events.rs` | `ykw3 world-events` | Maps, quests, creatures, trophies & weather summary. |
| `tools/validate.py` | `src/validate.rs` | `ykw3 validate` | Read-only `data/tables.json` validator (`--phase`, `--lang`, `--strict`). |
| `tools/azahar_gdb.py` | `src/azahar_gdb.rs` | `ykw3 azahar-gdb` | Native TCP GDB RSP client (`read-prng`, `read-mem`). |
