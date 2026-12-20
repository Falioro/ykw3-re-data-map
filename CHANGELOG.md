# Changelog

## 0.8.0 — 2026-12-20 (Comparaison EN vs FR & déchiffrement `head.yw`)
- `docs/21-differences-en-fr.md` (**✅**) : comparaison complète `CTR-P-ALZP` (`00040000001D6800`) vs `CTR-P-ALZF` (`00040000001D6900`) — `yw_a.fa` identique bit-à-bit (`SHA-256 24CF242E...`), `93` octets de diff dans `.code`, `3 032` assets localisés EN ↔ FR.
- `tools/yw_save.py` & `docs/04-ram-et-save.md` : **`YWCipher` déchiffre `head.yw` bit-à-bit** (`420` o → `412` o, `0xFFFE`, noms UTF-8 des 2 protagonistes à `0x20` et `0x38`, `80,1 %` de zéros) ; structure `sys1.yw` (`188` o) et en-tête nonce AES-128-CCM de `game1.yw` (`113 856` o) relevés.
- `docs/20-catalogue-boutiques-fusions.md` (**✅**) : lien vers [21-differences-en-fr.md](docs/21-differences-en-fr.md).
- `tests/test_rng_capsule.py` : ajout `test_ywcipher_head_yw_roundtrip` et test réel optionnel `YKW3_HEAD_YW`.

## 0.7.0 — 2026-12-20 (Passe REA & Rizin : preuves statiques complémentaires)
- `docs/00-conteneur.md` (**✅**) : portée linguistique EN-only prouvée (`yw_lg_en` @ `0x00105530`, `yw_sound_en.bcsar` @ `0x00105504`, SMDH `0x0C` EU+AU, `title[0]` *Sukiyaki*) + entropie REA `6.2047` (`ev_86b3c2b3...`).
- `docs/01-romfs-arc0.md` : chargeur `ARC0` localisé (`0x00125DF0..0x001260BC`).
- `docs/04-ram-et-save.md` : `YWCipher` complet prouvé (`ODD_PRIMES[256]` @ `0x008A752E`, init `0x00777234`, decrypt `0x00213E64`, encrypt `0x00213F00`) et vtable AES-128 (`0x008D723C`, wrappers `0x0031DCAC`/`0x0031DDA4`).
- `docs/08-rng.md` : comptages exacts des appels `BL` (`lcg_next`: 4, `xs128_global`: 12+, `xs128_inst`: 7, `btl_rand_range`: 89).
- `docs/09-stats-exp-et-ames.md` : paliers `CHARA_PARAM_HP_INFO` et `CHARA_PARAM_AGI_INFO` relevés.
- `docs/11-bingo-kai-et-legendaires.md` (**✅**) : répartition exacte des `5` machines (`72` Granval + `72` BBQ + `3` spéciaux) et jointure `field[4..7]` → `CPSL_PRIZE_TABLE_INFO[0]`.
- `docs/14-protagonistes-horloge-meteo.md` : séparation `c02a/b..c05a/b` et unification à partir de `c06` prouvées via `data/res/phs/`.
- `docs/99-impasses.md` : limite du provider Ghidra REA MCP sous Windows pour ARM32 `raw-binary` consignée (`unk_36ba352e...`).

## 0.6.0 — 2026-12-20 (Phases 1 à 6 complètes)
- **Phase 1** : Socle technique (`lzss.py`, `romfs_extract.py`, `l5cc.py`, `arc0_extract.py`, `cfgbin.py` avec drapeau `-0x0A`, `xq.py`, `validate.py`, `rng.py`, `yw_save.py`, `capsule.py`), `data/addresses.yml` (LCG, Xorshift128, MT19937, AES-128, CRC-32), `docs/00..05`, `08`, `99`.
- **Phase 2** : Combat 3×3 (`battle_calc.py`, `docs/06`, `docs/07`), 110/227 empreintes `battle_variable_config` localisées dans `.text` (`0x0066F6C4`, `0x00675490`, `0x0068FC40`, `0x006906B0`, `0x00691580`, `0x00691CE0`, `0x006ADDF0`).
- **Phase 3** : Progression, recrutement, Âmes, Cercles, Build-a-Nyan, Auras, Médailles Rêve & Légendaires (`yokai.py`, `docs/09..11`).
- **Phase 4** : Mode Busters T (`busters_t.py`, `docs/12..13`), 223/255 empreintes `hackslash_variable_config` localisées dans `.text` (`0x00446000..0x004FD7FF`), 97 missions et 14 ruines.
- **Phase 5** : Monde, cycles, météo, Terreur, Nuit Zombie, 141 quêtes, 242 entrées créatures, mini-jeux, QR & mots de passe (`world_events.py`, `minigames.py`, `docs/14..16`).
- **Phase 6** : Catalogues vérifiés (`items_shops.py`, `docs/17..20`), client GDB RSP Azahar (`azahar_gdb.py`) avec tests mock loopback, et **98 tables validées** dans `data/tables.json`.
