# Changelog

## 0.6.0 — 2026-12-20 (Phases 1 à 6 complètes)
- **Phase 1** : Socle technique (`lzss.py`, `romfs_extract.py`, `l5cc.py`, `arc0_extract.py`, `cfgbin.py` avec drapeau `-0x0A`, `xq.py`, `validate.py`, `rng.py`, `yw_save.py`, `capsule.py`), `data/addresses.yml` (LCG, Xorshift128, MT19937, AES-128, CRC-32), `docs/00..05`, `08`, `99`.
- **Phase 2** : Combat 3×3 (`battle_calc.py`, `docs/06`, `docs/07`), 110/227 empreintes `battle_variable_config` localisées dans `.text` (`0x0066F6C4`, `0x00675490`, `0x0068FC40`, `0x006906B0`, `0x00691580`, `0x00691CE0`, `0x006ADDF0`).
- **Phase 3** : Progression, recrutement, Âmes, Cercles, Build-a-Nyan, Auras, Médailles Rêve & Légendaires (`yokai.py`, `docs/09..11`).
- **Phase 4** : Mode Busters T (`busters_t.py`, `docs/12..13`), 223/255 empreintes `hackslash_variable_config` localisées dans `.text` (`0x00446000..0x004FD7FF`), 97 missions et 14 ruines.
- **Phase 5** : Monde, cycles, météo, Terreur, Nuit Zombie, 141 quêtes, 242 entrées créatures, mini-jeux, QR & mots de passe (`world_events.py`, `minigames.py`, `docs/14..16`).
- **Phase 6** : Catalogues vérifiés (`items_shops.py`, `docs/17..20`), client GDB RSP Azahar (`azahar_gdb.py`) avec tests mock loopback, et **98 tables validées** dans `data/tables.json`.
