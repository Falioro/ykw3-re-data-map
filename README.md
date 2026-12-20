# ykw3-re-data-map

Technical reverse-engineering data map for **Yo-kai Watch 3** (Nintendo 3DS, Europe — `CTR-P-ALZP`, Title ID `00040000001D6800`).

> Français : [README.fr.md](README.fr.md) · Legal notice: [LEGAL.md](LEGAL.md) · Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## Scope & Guarantees

- **Zero copyrighted assets**: no ROM, `.code`, `.fa`, `.cfg.bin`, `.xq`, save file, or key is ever stored in this repository ([LEGAL.md](LEGAL.md)).
- **Proof-first**: every technical claim cites its exact file offset or `.code`/RAM address (`0x00100000..0x0097A00C`) verified on `CTR-P-ALZP`. Unverified points carry `[à confirmer]`.
- **Pure Python 3.10+ stdlib**: all tools in `tools/` and tests in `tests/` require zero external packages.

## Documentation Map

| Phase | System | Document |
|---|---|---|
| 1 | `.3ds`, NCSD, NCCH, ExHeader, ExeFS, `.code` LZSS ARM32 | [docs/00-conteneur.md](docs/00-conteneur.md) |
| 1 | RomFS (IVFC L3), `yw_a.fa` / `yw_lg_en.fa`, `ARC0`/`L5CC` | [docs/01-romfs-arc0.md](docs/01-romfs-arc0.md) |
| 1 | `.cfg.bin` (`T2b-32`, `buf[-0x0A]` encoding flag) | [docs/02-cfgbin.md](docs/02-cfgbin.md) |
| 1–6 | Verified tables index (`data/tables.json`) | [docs/03-tables.md](docs/03-tables.md) |
| 1 / 5 | RAM, save files (`head.yw`, `game%d.yw`), AES-128 | [docs/04-ram-et-save.md](docs/04-ram-et-save.md) |
| 1 | `XQ32` scripts & `XPCK` archives (`.pck`, `.xc`) | [docs/05-xq-et-conteneurs.md](docs/05-xq-et-conteneurs.md) |
| 1 / 3 | PRNGs (`LCG`, `Xorshift128`, `MT19937`) & Crank-a-kai | [docs/08-rng.md](docs/08-rng.md) |
| All | Refuted hypotheses & tool limits | [docs/99-impasses.md](docs/99-impasses.md) |

## Quick Verification

```powershell
# Standalone CI unit tests (no ROM required)
python -W error::ResourceWarning -m unittest discover -s tests -v

# Strict validation against your own extracted tables
python tools/validate.py --dir C:\path\to\ykw3\work\extracted --strict
```
