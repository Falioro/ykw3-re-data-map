# Changelog

## 0.1.0 — 2026-12-20 (Phase 1 : Socle technique)
- Initialisation du dépôt `ykw3-re-data-map` (MIT code / CC BY-NC-SA 4.0 docs, CI GitHub Actions).
- Outils Python stdlib : `lzss.py`, `romfs_extract.py`, `l5cc.py`, `arc0_extract.py`, `cfgbin.py` (encodage `-0x0A`), `xq.py` (`XQ32`/`XPCK`), `validate.py`, `rng.py`, `yw_save.py`, `capsule.py`.
- Carnet d'adresses vérifiées `data/addresses.yml` (`segments`, `crt0`, `prng`, `save_and_crypto`).
- `data/tables.json` initialisé avec 23 tables vérifiées (`count * stride == section_size`).
- Documentation `docs/00..05`, `docs/08`, `docs/99-impasses.md` et tests `unittest` autonomes.
