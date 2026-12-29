# Changelog

## 1.3.1 — 2026-12-29 (Pack collaboration & sécurité `github-project-blueprint`)
- **Pack collaboration & sécurité** : ajout de `SECURITY.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md` et `.github/ISSUE_TEMPLATE/{bug_report.yml,feature_request.yml,config.yml}`.
- **Hygiène `.gitignore`** : ajout des motifs d'exclusion `.env` / `.env.*`.

## 1.3.0 — 2026-12-22 (Miroir CLI Rust pur `ykw3` & harmonisation écosystème)
- **Miroir CLI Rust pur `ykw3` (`rust/`)** : binaire autonome sans dépendance Python reproduisant les `19` outils Python (`l5cc`, `lzss`, `romfs`, `arc0`, `cfgbin`, `xq`, `validate`, `rng`, `save` avec AES-128-CCM FIPS 197 + RFC 3610 pur Rust, `capsule`, `crank-predict`, `battle-calc`, `yokai`, `busters-t`, `world-events`, `minigames`, `items-shops`, `azahar-gdb` TCP RSP natif, `rom-diff` SHA-256 multi-ROM).
- **Tests & CI** : suite de parité différentielle Rust vs Python (`rust/tests/parity.rs`) et job CI `rust` sur Ubuntu + Windows (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`).
- **Maintenance & architecture** : ajout de `.github/dependabot.yml` (`github-actions` + `cargo` `/rust`) et de `ADR-008` dans `rust/DECISIONS.md` documentant la duplication assumée des parseurs et l'évolution future vers un crate commun `ykw-core`.
- **Écosystème & licences harmonisés** : liens croisés mis à jour vers `ykw1-re-data-map` et `ykw2-re-data-map`, liens cassés vers le dépôt privé `ykw-kaizo` retirés, `rust/` explicitement inclus sous licence MIT dans `LICENSE-docs.md` et les README, badge `Docs: CC BY-NC-SA 4.0` ajouté, `LICENSE-docs.md` vérifié par `tests/test_repo_integrity.py`, et version `rust/Cargo.toml` portée à `1.3.0`.

## 1.2.0 — 2026-12-21 (Comparaison multi-régions des 6 ROMs EU/USA & passe REA v7.2.0)
- **`docs/22-comparaison-roms-multi-regions.md` (**✅**)** & **`data/skus.json`** : cartographie complète des **6 SKUs `.3ds` déchiffrés** (`CTR-P-ALZP`, `ALZF`, `ALZD`, `ALZI`, `ALZS` + USA `ALZE`), preuves et clustering **REA v7.2.0** (`inspect_byte_entropy`, `inspect_file_strings`, `inspect_artifact`, `cluster_artifacts` `ev_aa034e92...`, `compare_artifacts` `ev_2f441a59...` / `ev_266d704b...`), décodage ARM32 du stub `0x00527420..0x00527443` (`sub r2, r1, #{1..4}`), carte de décalages `.text` EU→USA (`0`, `+0x04`, `+0x30`, `+0x0C`, `-0x10`), drapeau régional `.data 0x00905D5D`, et preuve d'identité bit-à-bit de tout le contenu interne `yw_a.fa` (`53 128` fichiers) et `yw_lg_en.fa` (`9 010` fichiers) entre EU EN et USA (seuls `16` o `ARC0+0x28..0x37` diffèrent).
- **`tools/rom_diff.py`** : nouvel outil stdlib d'inspection et de comparaison multi-ROMs (NCSD/NCCH/ExeFS/SMDH/RomFS/`ARC0`, streaming SHA-256, vérification `data/addresses.yml`, caviardage automatique `--redact` des plages SKU 16 o).
- **`tools/validate.py` & `tools/yokai.py`** : extension `--lang` à `en|fr|de|es|it` et correctif dans `validate_table` lorsqu'une table localisée omet `size` / `string_table_offset` / `string_table_size` / `node_walk_gap_bytes` (`98/98 --strict` validées sur les 5 langues EU).
- **`docs/17-methodologie-re.md`**, **`docs/21-differences-en-fr.md`**, **`docs/99-impasses.md`** : renvois croisés et précision sur la limite Ghidra P0 Windows pour les wrappers ELF ARM32.
- **`tests/test_rom_diff.py`** : tests synthétiques (`parse_smdh`, caviardage `diff_code_buffers`, schéma/hygiène `data/skus.json`, `validate_table` localisé) + test réel optionnel (`YKW3_ROMS_DIR`).

## 1.1.0 — 2026-12-21 (Prédicteur Crank-a-kai, CLIs complets, parité FR & Release GitHub)
- **`tools/crank_predict.py`** : prédicteur CLI Crank-a-kai (`74` pièces BBQ + Granval, `SaveXorshift128` `0x00518700`, sous-commandes `list-coins`, `predict`, `from-save`).
- **`tools/yw_save.py`** : ajout CLI (`inspect`, `decrypt`) + décodeurs vérifiés (`parse_head_slots`, `get_section_payload`, `parse_inventory_section` pas `12` o).
- **CLIs Phase 3–6 & Azahar** : ajout d'interfaces `argparse` dans `tools/yokai.py` (`summary`, `catalog --lang en|fr`, `exp`, `stats`), `tools/items_shops.py`, `tools/busters_t.py`, `tools/world_events.py`, `tools/minigames.py`, `tools/azahar_gdb.py` (`read-prng`, `read-mem`).
- **`tools/validate.py`** : support `--lang en|fr` pour valider aussi `yw_lg_fr.fa` (`CTR-P-ALZF`).
- **Docs approfondies** : `docs/04-ram-et-save.md` (structs `head.yw` + inventaire 12 o + section `0x09`), `docs/07-combat-formules-et-ia.md` (chaîne `base_dmg 0x00671514 → 0x0068FCEC`), `docs/18..20` (commandes CLI).
- **CI & Tests** : `.github/workflows/test.yml` active désormais `python -m compileall -q tools tests` et `YKW3_RELEASE_CHECK=1` en permanence ; ajout de `tests/test_cli_and_crank.py` (`39/39` tests).

## 1.0.0 — 2026-12-20 (22/22 pages ✅ — zéro `[à confirmer]` restant)
- `docs/01-romfs-arc0.md` (**✅**) : `ARC0::FindFile` (`0x001F4880..0x001F4A40`) prouve `ARC0+0x18` (`uint16 dir_count`) et `ARC0+0x1A` (`uint16 dir_hash_count = dir_count - 1`).
- `docs/04-ram-et-save.md` & `tools/yw_save.py` (**✅**) : **déchiffrement bit-à-bit complet de `game1.yw` (`113 856` o)** en stdlib pure — dérivation de clé AES-128 depuis `head.yw` (`0x007615E0..0x00761660`), AES-128-CCM (`0x00352FE8`/`0x00353098`, `MAC_OK=True`), `YWCipher`, et parseur de l'arbre complet des **`46` sections `0xFFFE`** (`0x00000..0x1BC98`).
- `docs/06-combat-grille-3x3.md` (**✅**) : masque 9 bits `SKILL_TARGET_RANGE_INFO`, jauge Blaster (`0x0067E088`, `+40`, cap `1 000`), cooldowns de déplacement (`0x00697C74..0x00697E88` : `8.0/12.0/18.0/35.0/45.0`) et bits d'état de case/combattant.
- `docs/07-combat-formules-et-ia.md` (**✅**) : jauge d'Âmultime (`0x006A2E00`, cap `100`, gains `[10..15]`/`[15..20]` @ `0x0068F220`), probabilités Lueurs (`BTL_SPIRIT_APPEAR_LV_INFO` & `TIME_INFO`), pondérations des `12` attitudes (`BTL_AI_GAMBIT_INFO`, `101` règles).
- `docs/08-rng.md` (**✅**) : correspondance exacte PRNG Crank-a-kai (`0x00518700..0x00518774`, état `Xorshift128` 4×u32 par pièce via `0x007B28E4`) et réinitialisation quotidienne (`game1.yw` section `0x02`, `GetGashaRestCount`, `GetOneDayBitFlag`).
- `docs/09-stats-exp-et-ames.md` (**✅**) : 7 courbes EXP (`.ro 0x008A7868`, calcul `k[type]*(L^3-(L-1)^3)` @ `0x003EFDF4`), 6 multiplicateurs Gemmes d'Âme (`.ro 0x008A7910`), formule exacte 5 stats + IV (`0x003F08DC..0x003F0A00`, `1/98.0f`, clamp `1..999`).
- `docs/10-recrutement-et-originyan.md` (**✅**) : 38 champs complets `CHARA_FRIEND_RATE_INFO` (`D = 8..1024`, nourriture, Popularité, Blaster, Parfums) + `BTL_FRIEND_BONUS_INFO` (`16` lignes).
- `docs/12-busters-t-donjons.md` (**✅**) : graine PRNG d'étage (`0x004701D0..0x00470204` : `0x00123240 → 0x00779D48 → 0x00779E4C → 0x00779E00`) et commandes natives équipe T (`0x008E5A70..0x008E64A0`).
- `docs/14-protagonistes-horloge-meteo.md` (**✅**) : convergence inventaires `0x03`/`0x18` au chapitre 6 (`c06_trigger_0.01.xq`, `GetPlayerVarID`) et commandes natives horloge/quotidien/Terreur/Zombie/Auberge (`0x008E5E00..0x008E64C8`).
- `docs/16-mini-jeux-et-codes.md` (**✅**) : `DinnerGameMenu_00338.xq` (`0x008EB630`), distributions `QR1_INFO`/`QR2_INFO`/`PASSWORD_INFO`, contrôle régional SKU et `Final Check`.
- `tests/test_rng_capsule.py` : roundtrip AES-128-CCM + parseur `0xFFFE` + test réel optionnel `YKW3_GAME_YW` ; `YKW3_RELEASE_CHECK=1` passe avec **0 balise `[à confirmer]`**.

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
