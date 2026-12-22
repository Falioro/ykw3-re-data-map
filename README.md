# ykw3-re-data-map

[![Tests](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml)
[![Release v1.3.0](https://img.shields.io/badge/release-v1.3.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)
[![Docs: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%26%20data-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE-docs.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-blue.svg)](https://www.python.org/)

[Français](README.fr.md) | [English](README.md) | [Changelog](CHANGELOG.md) | [Contributing](CONTRIBUTING.md) | [License](LICENSE)

> **Yo-kai Watch 3DS RE Ecosystem:** [YKW1 Data Map](https://github.com/Falioro/ykw1-re-data-map) · [YKW2 Psychic Specters Data Map](https://github.com/Falioro/ykw2-re-data-map) · **[YKW3 Data Map](https://github.com/Falioro/ykw3-re-data-map)**

Technical reverse-engineering data map of **Yo-kai Watch 3** (Nintendo 3DS,
Europe): NCSD/NCCH/ExeFS/RomFS containers, `ARC0` archives, `.cfg.bin` T2b
tables, `XQ32`/`XPCK` files, PRNGs, AES-128 save crypto, 3×3 battle engine,
Busters T, world/minigame tables, and verified `.code` addresses — accompanied
by standalone Python tools (standard library only) so every claim can be
independently re-verified.

**Evidence discipline:** every claim cites its exact **file offset** or
**`.code`/RAM address**. Anything unproven is marked `[à confirmer]`. No ROMs,
`.code` binaries, extracted game assets, saves, or encryption keys are stored in
this repository (see [LEGAL.md](LEGAL.md)).

## Measured Target

| Field | Value |
|---|---|
| Game | Yo-kai Watch 3 (Level-5) — **Europe** (`CTR-P-ALZP`, archive name `En,Fr,De,Es,It`) |
| Media | `.3ds` (CCI/NCSD), `4 GiB` (`4,294,967,296` B, used `0xD6B64000`), **decrypted** |
| Product Code | `CTR-P-ALZP` |
| Title ID | `00040000001D6800` |
| Decompressed `.code` | `0x828000` bytes (`8,552,448` B), ARM32 base `0x00100000` |

## Systems Map

*(Detailed technical notes in `docs/` are written in French with exact hex offsets, `.code` addresses, and Rizin/Python proofs.)*

| # | Page | System | Status |
|---|---|---|---|
| 00 | [Container](docs/00-conteneur.md) | NCSD / NCCH / ExHeader / ExeFS / `.code` LZSS (`0x828000` B, EN-only `yw_lg_en`, SMDH EU+AU `0x0C`) | ✅ |
| 01 | [RomFS & ARC0](docs/01-romfs-arc0.md) | IVFC L3, `yw_a.fa` (`53,128` files), `yw_lg_en.fa` (`9,010` files), L5CC, 100% CRC32, `ARC0::FindFile` (`0x001F4880`) | ✅ |
| 02 | [CfgBin](docs/02-cfgbin.md) | `.cfg.bin` T2b-32 format (`buf[-0x0A]` CP932/UTF-8 flag, `14,827` files scanned, `0` errors) | ✅ |
| 03 | [Tables](docs/03-tables.md) | `98` validated `.cfg.bin` tables in `data/tables.json` (`count × stride == section_size`) | ✅ |
| 04 | [RAM & Save](docs/04-ram-et-save.md) | `head.yw` (`420` B, **`YWCipher`**), `sys1.yw` (`188` B), **`game1.yw` (`113,856` B, AES-128-CCM `0x00352FE8` + `46` `0xFFFE` sections decrypted bit-for-bit)** | ✅ |
| 05 | [`XQ32` & `XPCK`](docs/05-xq-et-conteneurs.md) | `XQ32` (`4,679` `.xq`: `func=24`, `jump=12`, `instr=12`, `arg=8`) & `XPCK` (`1,670` `.pck`, `17,295` `.xc`) | ✅ |
| 06 | [3×3 Battle Grid](docs/06-combat-grille-3x3.md) | 3×3 grid 9-bit masks (`74×24`), traps (`48×92`), move cooldowns (`0x00697C74`: `8..45`), Blaster gauge (`0x0067E088`, cap `1,000`) | ✅ |
| 07 | [Battle Formulas & AI](docs/07-combat-formules-et-ia.md) | `110/227` `battle_variable_config` in `.text`, Soultimate gauge (`0x006A2E00`, cap `100`), Wisps (`LV`/`TIME`), `12` Attitudes (`101` gambits) | ✅ |
| 08 | [RNG (PRNG)](docs/08-rng.md) | LCG (`0x0017DEE0`), global/inst Xorshift128 (`0x00123240`/`0x00779D48`), MT19937 (`0x002B1AA0`), Crank-a-kai per-coin state (`0x00518700`) | ✅ |
| 09 | [Stats, EXP & Soul Gems](docs/09-stats-exp-et-ames.md) | 7 EXP curves (`.ro 0x008A7868`, `0x003EFDF4`), 5-stat+IV formula (`0x003F08DC`, `1/98.0f`, `1..999`), Soul rank mults (`0x008A7910`), Circles (`30`) | ✅ |
| 10 | [Befriending & Originyan](docs/10-recrutement-et-originyan.md) | `CHARA_FRIEND_RATE_INFO` (`10×38`, `D=8..1024`), `BTL_FRIEND_BONUS_INFO` (`16`), Blaster, Build-a-Nyan (`avatar_*`), Auras (`97`), Dream Medals (`187`) | ✅ |
| 11 | [Crank-a-kai & Legendaries](docs/11-bingo-kai-et-legendaires.md) | `legend_config` (`8`), `5` machines (`72` Springdale + `72` BBQ + `3` special), `field[4..7]` → `270` prize pools | ✅ |
| 12 | [Busters T Dungeons](docs/12-busters-t-donjons.md) | `97` missions, `14` ruins, `48` dungeons, `223/255` `hackslash_variable_config` in `.text`, floor PRNG seed (`0x004701D0`) & T-team cmds | ✅ |
| 13 | [Busters T Progression](docs/13-busters-t-progression.md) | `45` BT weapons/shields (`ITEM_HACKSLASH_EQUIPMENT`), `59` BT items, Clu-T-facts (`thunt_menu`), `820` cmds, `1,403` technics, `348` abilities | ✅ |
| 14 | [Watchers, Weather & Nights](docs/14-protagonistes-horloge-meteo.md) | Nate/Hailey (`phs/*`, ch.6 `0x03`/`0x18` merge), weather (`72`/`91`), Terror Time (`262`), Zombie Night (`468`), daily/clock/Manor native cmds | ✅ |
| 15 | [Quests, World & Spots](docs/15-quetes-monde-et-spots.md) | `141` quests, `25` mysteries, `58` wanted, `795` maps, `207` habitats, `349` encounter tables, `242` bugs/fish (`121×2`), `75` trophies | ✅ |
| 16 | [Minigames & Codes](docs/16-mini-jeux-et-codes.md) | Cleaner, Hazy Lane (`97`), Music (`34`), Dinner (`DinnerGameMenu_00338.xq`), Lottery, Scratch, QR (`2,228 + 256`), Passwords (`59`), Final Check | ✅ |
| 17 | [RE Methodology](docs/17-methodologie-re.md) | End-to-end workflow: `lzss`/`arc0`/`cfgbin`/`xq`, Rizin `0.9.1`, `.text` CRC-32 correlation, Azahar GDB (`-g 24689`) | ✅ |
| 18 | [Yo-kai & Boss Catalog](docs/18-catalogue-yokai-et-boss.md) | Verified counts & schemas: `CHARA_BASE` (`951`), `CHARA_PARAM` (`1,156`), `BOSS_PARTS` (`311`), Medallium (`698`), `SKILL_CONFIG` (`2,497`) | ✅ |
| 19 | [Items & Soul Gems Catalog](docs/19-catalogue-objets-et-ames.md) | Verified exact breakdown of all `1,872` items (`== item_text_en NOUN_INFO`): Souls, Consume, Creatures, Equipment, Busters T gear | ✅ |
| 20 | [Shops & Fusions Catalog](docs/20-catalogue-boutiques-fusions.md) | Verified counts: `84 == 84` shops, `another_shop` (`155`), `purchase_campaign` (`208`), `combine_config` (`111`), Friendbook (`75`) | ✅ |
| 21 | [EN vs FR Differences](docs/21-differences-en-fr.md) | `CTR-P-ALZP` (`001D6800`) vs `CTR-P-ALZF` (`001D6900`): `yw_a.fa` bit-identical SHA-256, `93` B `.code` diff, `3,032` localized assets | ✅ |
| 22 | [Multi-Region Comparison (6 SKUs)](docs/22-comparaison-roms-multi-regions.md) | EU `ALZP/ALZF/ALZD/ALZI/ALZS` + USA `ALZE`: `data/skus.json`, REA v7.2.0 clustering, `ARC0+0x28..0x37` diff, US `.text` shift map (`-0x10`), `98/98` tables in 5 EU langs | ✅ |
| 99 | [Dead Ends](docs/99-impasses.md) | Refuted hypotheses (`yw3_a.fa` vs `yw_a.fa`, T2b `-0x0B` vs `-0x0A`, `XQ32` strides, Mt. Wildwood HTTP 403) | — |

✅ proven · 🟡 partial (open `[à confirmer]` points) · ❌ unknown

## Tools (`tools/` — Python stdlib only)

| Script | Purpose |
|---|---|
| `tools/lzss.py` | Extract and decompress ExeFS `.code` from a decrypted `.3ds` ROM (0-byte diff vs `ctrtool`) |
| `tools/romfs_extract.py` | Selective IVFC Level 3 RomFS extractor (`yw_a.fa`, `yw_lg_en.fa`) |
| `tools/l5cc.py` | Decompress Level-5 L5CC streams (methods `0`..`4`) |
| `tools/arc0_extract.py` | List, verify (100% CRC-32), and extract entries from `yw_a.fa` / `yw_lg_en.fa` |
| `tools/cfgbin.py` | CfgBin T2b-32 parser & CLI inspector (YKW3 `buf[-0x0A]` CP932/UTF-8 fix, `count × stride`) |
| `tools/xq.py` | Inspect and decompress `XQ32` scripts (`.xq`) and `XPCK` archives (`.pck`, `.xc`) |
| `tools/validate.py` | Read-only validator checking extracted `.cfg.bin` tables against [`data/tables.json`](data/tables.json) |
| `tools/rng.py` | Bit-exact `Lcg` (`0x0017DEE0`), `Xorshift128` (`0x00123240`/`0x00758D7C`), and `Mt19937` (`0x002B1AA0`) |
| `tools/yw_save.py` | Bit-exact **`YWCipher`** (`head.yw`), pure-stdlib **AES-128-CCM** (`game1.yw` key derivation + decrypt + `0xFFFE` section parser), and CRC-32 IEEE |
| `tools/capsule.py` | Inspect Crank-a-kai machines, prize tables, rank rates, and deterministic weighted draws |
| `tools/crank_predict.py` | CLI Crank-a-kai predictor (74 BBQ + Springdale coins, `Xorshift128` `0x00518700`, `from-save` support) |
| `tools/battle_calc.py` | 3×3 battle damage/accuracy modifier helpers and `BTL_TURN_WAIT_TIME_INFO` / `BTL_FIELD_EFF_INFO` / `VALUE_INFO` parsers |
| `tools/yokai.py` | Summarize Yo-kai base/param, evolutions, friend rates, legendaries, circles, and auras |
| `tools/busters_t.py` | Summarize Busters T missions (`97`), ruins (`14`), dungeons (`48`), traps, bosses, gear, and variables |
| `tools/world_events.py` | Summarize maps (`795`), quests (`141`), creatures (`242`), trophies (`75`), and weather schedules |
| `tools/minigames.py` | Summarize Hazy Lane (`97`), music games (`34`), lottery, scratch-off, QR (`2,228 + 256`), and passwords (`59`) |
| `tools/items_shops.py` | Summarize all `1,872` items, `111` fusions, `84` shops, and Medallium counts |
| `tools/azahar_gdb.py` | Minimal pure-stdlib TCP GDB RSP client for live Azahar (`-g 24689`) RAM/PRNG reads |
| `tools/rom_diff.py` | Multi-ROM NCSD/NCCH/ExeFS/SMDH/RomFS/`ARC0` inspector & comparator with automatic 16 B SKU redaction (`--redact`) |

## Rust CLI mirror (`rust/` — `ykw3`)

A standalone pure-Rust mirror of all 19 Python tools lives in [`rust/`](rust/)
with zero Python runtime dependency (including pure-Rust FIPS 197 + RFC 3610
AES-128-CCM, SHA-256 multi-ROM comparator, IVFC Level-3 RomFS extractor, and
native TCP GDB RSP client) and verified differential parity (`cargo test`).
`tools/` and `tests/` remain completely untouched.

| Python tool | Rust subcommand |
|---|---|
| `tools/l5cc.py` | `ykw3 l5cc <input> [-o <out>]` |
| `tools/lzss.py` | `ykw3 lzss <rom> [-o <out>] [--compressed-out <file>]` |
| `tools/romfs_extract.py` | `ykw3 romfs <rom> [--list \| --pattern <glob>]` |
| `tools/arc0_extract.py` | `ykw3 arc0 --archive <fa> [--list \| --name <path>]` |
| `tools/cfgbin.py` | `ykw3 cfgbin <path> [--tags] [--dump N]` |
| `tools/xq.py` | `ykw3 xq <file.xq/.pck/.xc>` |
| `tools/validate.py` | `ykw3 validate --dir <dir> [--phase N] [--lang LG] [--strict]` |
| `tools/rng.py` | `ykw3 rng {lcg\|xorshift\|mt19937} [--seed N] [--count N]` |
| `tools/yw_save.py` | `ykw3 save {inspect\|decrypt} ...` |
| `tools/capsule.py` | `ykw3 capsule [--machine-cfg F] [--prize-cfg F]` |
| `tools/crank_predict.py` | `ykw3 crank-predict {list-coins\|predict\|from-save} ...` |
| `tools/battle_calc.py` | `ykw3 battle-calc --base N [--elem F] [--guard] [--crit]` |
| `tools/yokai.py` | `ykw3 yokai {summary\|catalog\|exp\|stats} ...` |
| `tools/busters_t.py` | `ykw3 busters-t --dir <dir>` |
| `tools/world_events.py` | `ykw3 world-events --dir <dir>` |
| `tools/minigames.py` | `ykw3 minigames --dir <dir>` |
| `tools/items_shops.py` | `ykw3 items-shops --dir <dir>` |
| `tools/azahar_gdb.py` | `ykw3 azahar-gdb {read-prng\|read-mem} ...` |
| `tools/rom_diff.py` | `ykw3 rom-diff {inspect\|compare} ...` |

```powershell
cd rust
cargo build --release
cargo test            # unit tests + Rust-vs-Python differential parity
cargo clippy --all-targets -- -D warnings
```

## Quick Start

```powershell
# 1. Autonomous unit tests (no ROM required, CI-ready)
python -W error::ResourceWarning -m unittest discover -s tests -v

# 2. Read-only strict validation of all 98 extracted tables
python tools/validate.py --dir C:\path\to\ykw3\work\extracted --strict

# 3. Full test suite with local artifacts (kept outside the Git repo)
$env:YKW3_ROM_PATH = "C:\path\to\Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds"
$env:YKW3_WORK_DIR = "C:\path\to\ykw3\work"
$env:YKW3_DIR      = "C:\path\to\ykw3\work\extracted"
python -W error::ResourceWarning -m unittest discover -s tests -v
```

## FAQ

- **Why is the main archive named `yw_a.fa` instead of `yw3_a.fa`?**
  In Yo-kai Watch 3 EU (`CTR-P-ALZP`), the RomFS root contains `yw_a.fa` (`1,808,973,332` B) and `yw_lg_en.fa` (`189,018,504` B) — see [docs/01-romfs-arc0.md](docs/01-romfs-arc0.md) and [docs/99-impasses.md](docs/99-impasses.md).
- **Why are some pages marked 🟡 instead of ✅?**
  Pages containing any `[à confirmer]` note (for example, dynamic Azahar traces needed for exact save key derivation or full battle/befriend formula details) are marked 🟡 honestly until proved.
- **Why are no ROMs, `.cfg.bin`, or extracted catalogs included?**
  For legality and hygiene ([LEGAL.md](LEGAL.md)). Every test runs offline without copyrighted files, and `tests/test_repo_integrity.py` enforces zero forbidden binaries in Git.

## Licence

- `docs/` and `data/`: [CC BY-NC-SA 4.0](LICENSE-docs.md)
- `tools/`, `tests/`, and `rust/`: [MIT](LICENSE)

## Disclaimer

Independent research project, not affiliated with, associated with, authorised
or endorsed by Nintendo, Level-5, or any of their subsidiaries. No game file is
hosted or distributed here: only notes, structures, measurements, and scripts.
See [LEGAL.md](LEGAL.md).
