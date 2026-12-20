# ykw3-re-data-map

Technical reverse-engineering data map for **Yo-kai Watch 3** (Nintendo 3DS, Europe — `CTR-P-ALZP`, Title ID `00040000001D6800`).

> Français : [README.fr.md](README.fr.md) · Legal notice: [LEGAL.md](LEGAL.md) · Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## Scope & Guarantees

- **Zero copyrighted assets**: no ROM, `.code`, `.fa`, `.cfg.bin`, `.xq`, save file, or key is ever stored in this repository ([LEGAL.md](LEGAL.md)).
- **Proof-first**: every technical claim cites its exact file offset or `.code`/RAM address (`0x00100000..0x0097A00C`) verified on `CTR-P-ALZP`. Unverified items requiring dynamic traces or external dumps carry `[à confirmer]`.
- **98 verified `.cfg.bin` tables** in [`data/tables.json`](data/tables.json) — every uniform-stride tag satisfies `count × stride == section_size`.
- **Pure Python 3.10+ stdlib**: all tools in `tools/` and tests in `tests/` require zero external packages.

## Documentation Map (Phases 1–6)

| Phase | System | Document |
|---|---|---|
| 1 | `.3ds`, NCSD, NCCH, ExHeader, ExeFS, `.code` LZSS ARM32 | [docs/00-conteneur.md](docs/00-conteneur.md) |
| 1 | RomFS (IVFC L3), `yw_a.fa` / `yw_lg_en.fa`, `ARC0`/`L5CC` | [docs/01-romfs-arc0.md](docs/01-romfs-arc0.md) |
| 1 | `.cfg.bin` (`T2b-32`, `buf[-0x0A]` encoding flag) | [docs/02-cfgbin.md](docs/02-cfgbin.md) |
| 1–6 | Verified tables index (98 tables in `data/tables.json`) | [docs/03-tables.md](docs/03-tables.md) |
| 1 / 5 | RAM, save files (`head.yw`, `game%d.yw`), AES-128 | [docs/04-ram-et-save.md](docs/04-ram-et-save.md) |
| 1 | `XQ32` scripts & `XPCK` archives (`.pck`, `.xc`) | [docs/05-xq-et-conteneurs.md](docs/05-xq-et-conteneurs.md) |
| 2 | 3×3 battle grid, traps, target ranges & Dream Blaster | [docs/06-combat-grille-3x3.md](docs/06-combat-grille-3x3.md) |
| 2 | Battle formulas, AI, attitudes & official battles | [docs/07-combat-formules-et-ia.md](docs/07-combat-formules-et-ia.md) |
| 1 / 3 | PRNGs (`LCG`, `Xorshift128`, `MT19937`) & Crank-a-kai | [docs/08-rng.md](docs/08-rng.md) |
| 3 | Stats, EXP, Soul Gems & Yo-kai Circles | [docs/09-stats-exp-et-ames.md](docs/09-stats-exp-et-ames.md) |
| 3 | Befriending, Blaster, Perfumes, Build-a-Nyan, Auras & Dream Medals | [docs/10-recrutement-et-originyan.md](docs/10-recrutement-et-originyan.md) |
| 3 | Crank-a-kai (BBQ & Springdale) & Legendaries | [docs/11-bingo-kai-et-legendaires.md](docs/11-bingo-kai-et-legendaires.md) |
| 4 | Busters T dungeons, traps & 97 missions | [docs/12-busters-t-donjons.md](docs/12-busters-t-donjons.md) |
| 4 | Busters T Clu-T-facts, weapons/shields & skills | [docs/13-busters-t-progression.md](docs/13-busters-t-progression.md) |
| 5 | Dual protagonists (Nate/Hailey), weather, Terror Time & Zombie Night | [docs/14-protagonistes-horloge-meteo.md](docs/14-protagonistes-horloge-meteo.md) |
| 5 | Quests (141), encounters, bugs/fish (121×2) & Yo-kai Spots | [docs/15-quetes-monde-et-spots.md](docs/15-quetes-monde-et-spots.md) |
| 5 | Minigames, Yo-kai Cleaner, Hazy Lane, Lottery, QR & Passwords | [docs/16-mini-jeux-et-codes.md](docs/16-mini-jeux-et-codes.md) |
| 6 | Reverse-engineering methodology & Azahar GDB client | [docs/17-methodologie-re.md](docs/17-methodologie-re.md) |
| 6 | Verified catalog counts: Yo-kai, Bosses, Medallium & Abilities | [docs/18-catalogue-yokai-et-boss.md](docs/18-catalogue-yokai-et-boss.md) |
| 6 | Verified catalog counts: Items (1,872), Soul Gems & Busters T Gear | [docs/19-catalogue-objets-et-ames.md](docs/19-catalogue-objets-et-ames.md) |
| 6 | Verified catalog counts: Shops (84), Fusions & Rewards | [docs/20-catalogue-boutiques-fusions.md](docs/20-catalogue-boutiques-fusions.md) |
| All | Refuted hypotheses & tool limits | [docs/99-impasses.md](docs/99-impasses.md) |

## Quick Verification

```powershell
# Standalone CI unit tests (no ROM required)
python -W error::ResourceWarning -m unittest discover -s tests -v

# Strict validation of all 98 tables against your own extracted dump
python tools/validate.py --dir C:\path\to\ykw3\work\extracted --strict
```
