# ykw3-re-data-map

[![Tests](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml)
[![Release v1.3.0](https://img.shields.io/badge/release-v1.3.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)
[![Docs: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%26%20data-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE-docs.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-blue.svg)](https://www.python.org/)

[Français](README.fr.md) | [English](README.md) | [Changelog](CHANGELOG.md) | [Contribuer](CONTRIBUTING.md) | [Licence](LICENSE)

> **Écosystème Yo-kai Watch 3DS RE :** [YKW1 Data Map](https://github.com/Falioro/ykw1-re-data-map) · [YKW2 Spectres Psychiques Data Map](https://github.com/Falioro/ykw2-re-data-map) · **[YKW3 Data Map](https://github.com/Falioro/ykw3-re-data-map)**

Cartographie technique de **Yo-kai Watch 3** (Nintendo 3DS, version
européenne) : conteneurs NCSD/NCCH/ExeFS/RomFS, archives `ARC0`, tables
`.cfg.bin` T2b, fichiers `XQ32`/`XPCK`, PRNG, chiffrement AES-128, moteur de
combat 3×3, mode Busters T, monde/mini-jeux et adresses `.code` vérifiées —
accompagnée d'outils Python autonomes (bibliothèque standard uniquement) pour
re-vérifier chaque mesure soi-même.

**Discipline de preuve :** chaque affirmation cite son **offset fichier** ou son
**adresse `.code`/RAM** exacte. Ce qui n'est pas encore prouvé porte la balise
`[à confirmer]`. Aucun fichier du jeu, binaire `.code`, sauvegarde ou clé n'est
présent dans ce dépôt (voir [LEGAL.md](LEGAL.md)).

## Cible mesurée

| Champ | Valeur |
|---|---|
| Jeu | Yo-kai Watch 3 (Level-5) — **Europe** (`CTR-P-ALZP`, archive `En,Fr,De,Es,It`) |
| Support | `.3ds` (CCI/NCSD), `4 Gio` (`4 294 967 296` o, utilisé `0xD6B64000`), **non chiffrée** |
| Product Code | `CTR-P-ALZP` |
| Title ID | `00040000001D6800` |
| `.code` décompressé | `0x828000` octets (`8 552 448` o), base ARM32 `0x00100000` |

## Carte des systèmes

| # | Page | Système | Statut |
|---|---|---|---|
| 00 | [Conteneur](docs/00-conteneur.md) | NCSD / NCCH / ExHeader / ExeFS / `.code` LZSS (`0x828000` o, EN-only `yw_lg_en`, SMDH EU+AU `0x0C`) | ✅ |
| 01 | [RomFS & ARC0](docs/01-romfs-arc0.md) | IVFC L3, `yw_a.fa` (`53 128` fichiers), `yw_lg_en.fa` (`9 010` fichiers), L5CC, CRC32 100 %, `ARC0::FindFile` (`0x001F4880`) | ✅ |
| 02 | [CfgBin](docs/02-cfgbin.md) | Format `.cfg.bin` T2b-32 (drapeau CP932/UTF-8 `buf[-0x0A]`, `14 827` fichiers scannés, `0` erreur) | ✅ |
| 03 | [Tables](docs/03-tables.md) | `98` tables `.cfg.bin` validées dans `data/tables.json` (`count × stride == section_size`) | ✅ |
| 04 | [RAM & Sauvegarde](docs/04-ram-et-save.md) | `head.yw` (`420` o, **`YWCipher`**), `sys1.yw` (`188` o), **`game1.yw` (`113 856` o, AES-128-CCM `0x00352FE8` + `46` sections `0xFFFE` déchiffrées bit-à-bit)** | ✅ |
| 05 | [Scripts `XQ32` & `XPCK`](docs/05-xq-et-conteneurs.md) | `XQ32` (`4 679` `.xq` : `func=24`, `jump=12`, `instr=12`, `arg=8`) & `XPCK` (`1 670` `.pck`, `17 295` `.xc`) | ✅ |
| 06 | [Grille de combat 3×3](docs/06-combat-grille-3x3.md) | Masques 9 bits (`74×24`), pièges (`48×92`), cooldowns (`0x00697C74` : `8..45`), jauge Blaster (`0x0067E088`, cap `1 000`) | ✅ |
| 07 | [Formules de combat & IA](docs/07-combat-formules-et-ia.md) | `110/227` `battle_variable_config` dans `.text`, Âmultime (`0x006A2E00`, cap `100`), Lueurs (`LV`/`TIME`), `12` Attitudes (`101` règles) | ✅ |
| 08 | [Aléa (PRNG)](docs/08-rng.md) | LCG (`0x0017DEE0`), Xorshift128 global/inst (`0x00123240`/`0x00779D48`), MT19937 (`0x002B1AA0`), Crank-a-kai par pièce (`0x00518700`) | ✅ |
| 09 | [Stats, EXP & Âmes](docs/09-stats-exp-et-ames.md) | 7 courbes EXP (`.ro 0x008A7868`, `0x003EFDF4`), 5 stats+IV (`0x003F08DC`, `1/98.0f`, `1..999`), mult. Âmes (`0x008A7910`), Cercles (`30`) | ✅ |
| 10 | [Recrutement & Originyan](docs/10-recrutement-et-originyan.md) | `CHARA_FRIEND_RATE_INFO` (`10×38`, `D=8..1024`), `BTL_FRIEND_BONUS_INFO` (`16`), Blaster, Mon Nyan (`avatar_*`), Auras (`97`), Médailles Rêve (`187`) | ✅ |
| 11 | [Bingo-kai & Légendaires](docs/11-bingo-kai-et-legendaires.md) | `legend_config` (`8`), `5` machines (`72` Granval + `72` BBQ + `3` spéciaux), `field[4..7]` → `270` pools | ✅ |
| 12 | [Busters T : donjons](docs/12-busters-t-donjons.md) | `97` missions, `14` ruines, `48` donjons, `223/255` `hackslash_variable_config` dans `.text`, graine PRNG étage (`0x004701D0`) & équipe T | ✅ |
| 13 | [Busters T : progression](docs/13-busters-t-progression.md) | `45` armes/boucliers BT (`ITEM_HACKSLASH_EQUIPMENT`), `59` objets BT, Clu-T-facts (`thunt_menu`), `820` commandes, `1 403` techniques, `348` talents | ✅ |
| 14 | [Protagonistes, Météo & Nuits](docs/14-protagonistes-horloge-meteo.md) | Nathan/Ariane (`phs/*`, fusion ch.6 `0x03`/`0x18`), météo (`72`/`91`), Terreur (`262`), Nuit Zombie (`468`), commandes horloge/quotidien/Auberge | ✅ |
| 15 | [Quêtes, Monde & Spots](docs/15-quetes-monde-et-spots.md) | `141` quêtes, `25` mystères, `58` recherchés, `795` cartes, `207` habitats, `349` rencontres, `242` insectes/poissons (`121×2`), `75` trophées | ✅ |
| 16 | [Mini-jeux & Codes](docs/16-mini-jeux-et-codes.md) | Aspirateur, Tunnel (`97`), rythme (`34`), Repas (`DinnerGameMenu_00338.xq`), loterie, grattage, QR (`2 228 + 256`), MDP (`59`), Final Check | ✅ |
| 17 | [Méthodologie RE](docs/17-methodologie-re.md) | Procédure complète : `lzss`/`arc0`/`cfgbin`/`xq`, Rizin `0.9.1`, corrélation CRC-32 `.text`, Azahar GDB (`-g 24689`) | ✅ |
| 18 | [Catalogue Yo-kai & Boss](docs/18-catalogue-yokai-et-boss.md) | Effectifs & schémas vérifiés : `CHARA_BASE` (`951`), `CHARA_PARAM` (`1 156`), `BOSS_PARTS` (`311`), Médaillier (`698`), `SKILL_CONFIG` (`2 497`) | ✅ |
| 19 | [Catalogue Objets & Âmes](docs/19-catalogue-objets-et-ames.md) | Répartition exacte des `1 872` objets (`== item_text_en NOUN_INFO`) : Âmes, Consommables, Créatures, Équipements, Busters T | ✅ |
| 20 | [Catalogue Boutiques & Fusions](docs/20-catalogue-boutiques-fusions.md) | Effectifs vérifiés : `84 == 84` boutiques, `another_shop` (`155`), `purchase_campaign` (`208`), `combine_config` (`111`), Friendbook (`75`) | ✅ |
| 21 | [Différences EN vs FR](docs/21-differences-en-fr.md) | `CTR-P-ALZP` (`001D6800`) vs `CTR-P-ALZF` (`001D6900`) : `yw_a.fa` identique bit-à-bit, `93` o de diff `.code`, `3 032` assets localisés | ✅ |
| 22 | [Comparaison multi-régions (6 SKUs)](docs/22-comparaison-roms-multi-regions.md) | EU `ALZP/ALZF/ALZD/ALZI/ALZS` + USA `ALZE` : `data/skus.json`, clustering REA v7.2.0, `ARC0+0x28..0x37`, carte de décalages US (`-0x10`), `98/98` tables sur 5 langues EU | ✅ |
| 99 | [Impasses](docs/99-impasses.md) | Hypothèses réfutées (`yw3_a.fa` vs `yw_a.fa`, T2b `-0x0B` vs `-0x0A`, pas `XQ32`, HTTP 403 Mt. Wildwood) | — |

✅ prouvé · 🟡 partiel (points `[à confirmer]` ouverts) · ❌ inconnu

## Outils (`tools/` — stdlib Python uniquement)

| Script | Rôle |
|---|---|
| `tools/lzss.py` | Extraire et décompresser `.code` depuis un `.3ds` déchiffré (0 octet d'écart vs `ctrtool`) |
| `tools/romfs_extract.py` | Extracteur sélectif RomFS IVFC Level 3 (`yw_a.fa`, `yw_lg_en.fa`) |
| `tools/l5cc.py` | Décompresser les flux Level-5 L5CC (méthodes `0`..`4`) |
| `tools/arc0_extract.py` | Lister, vérifier (CRC-32 100 %) et extraire des fichiers de `yw_a.fa` / `yw_lg_en.fa` |
| `tools/cfgbin.py` | Parseur CfgBin T2b-32 (correctif YKW3 `buf[-0x0A]` CP932/UTF-8, `count × stride`) |
| `tools/xq.py` | Inspecter et décompresser les scripts `XQ32` (`.xq`) et archives `XPCK` (`.pck`, `.xc`) |
| `tools/validate.py` | Valider en lecture seule les tables extraites contre [`data/tables.json`](data/tables.json) |
| `tools/rng.py` | Implémentations bit-à-bit `Lcg` (`0x0017DEE0`), `Xorshift128` (`0x00123240`/`0x00758D7C`), `Mt19937` (`0x002B1AA0`) |
| `tools/yw_save.py` | **`YWCipher` bit-à-bit** (`head.yw`), **AES-128-CCM** pur stdlib (dérivation clé + déchiffrement `game1.yw` + parseur `0xFFFE`) et CRC-32 IEEE |
| `tools/capsule.py` | Inspecter les machines Crank-a-kai, tables de lots, taux et tirages pondérés |
| `tools/crank_predict.py` | Prédicteur CLI Crank-a-kai (74 pièces BBQ + Granval, `Xorshift128` `0x00518700`, mode `from-save`) |
| `tools/battle_calc.py` | Modificateurs dégâts/précision 3×3 et parseurs `BTL_TURN_WAIT_TIME_INFO` / `BTL_FIELD_EFF_INFO` / `VALUE_INFO` |
| `tools/yokai.py` | Résumer bases/params Yo-kai, évolutions, amitié, légendaires, cercles et auras |
| `tools/busters_t.py` | Résumer missions Busters T (`97`), ruines (`14`), donjons (`48`), pièges, boss, équipements et variables |
| `tools/world_events.py` | Résumer cartes (`795`), quêtes (`141`), créatures (`242`), trophées (`75`) et météo |
| `tools/minigames.py` | Résumer Tunnel sans fin (`97`), mini-jeux musicaux (`34`), loterie, grattage, QR (`2 228 + 256`) et mots de passe (`59`) |
| `tools/items_shops.py` | Résumer les `1 872` objets, `111` fusions, `84` boutiques et le Médaillier |
| `tools/azahar_gdb.py` | Client TCP GDB RSP minimal (stdlib) pour lire la RAM/PRNG en direct sur Azahar (`-g 24689`) |
| `tools/rom_diff.py` | Inspecteur/comparateur multi-ROMs NCSD/NCCH/ExeFS/SMDH/RomFS/`ARC0` avec caviardage auto des chaînes SKU 16 o (`--redact`) |

## Miroir CLI Rust (`rust/` — `ykw3`)

Un miroir autonome en Rust pur des 19 outils Python est disponible dans
[`rust/`](rust/), sans dépendance Python à l'exécution (incluant AES-128-CCM
pur Rust FIPS 197 + RFC 3610, comparateur multi-ROMs SHA-256, extracteur RomFS
IVFC Level-3 et client TCP GDB RSP natif) et vérifié par tests différentiels
Rust vs Python (`cargo test`). `tools/` et `tests/` restent intacts.

| Outil Python | Sous-commande Rust |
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
cargo test            # tests unitaires + parité différentielle Rust vs Python
cargo clippy --all-targets -- -D warnings
```

## Démarrage rapide

```powershell
# 1. Tests unitaires autonomes (aucune ROM requise, CI)
python -W error::ResourceWarning -m unittest discover -s tests -v

# 2. Validation stricte des 98 tables extraites de votre propre dump
python tools/validate.py --dir C:\chemin\vers\ykw3\work\extracted --strict

# 3. Tests complets avec artefacts locaux (hors dépôt)
$env:YKW3_ROM_PATH = "C:\chemin\vers\Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds"
$env:YKW3_WORK_DIR = "C:\chemin\vers\ykw3\work"
$env:YKW3_DIR      = "C:\chemin\vers\ykw3\work\extracted"
python -W error::ResourceWarning -m unittest discover -s tests -v
```

## FAQ pratique

- **Pourquoi l'archive principale s'appelle-t-elle `yw_a.fa` et non `yw3_a.fa` ?**
  Dans Yo-kai Watch 3 EU (`CTR-P-ALZP`), la racine RomFS contient `yw_a.fa` (`1 808 973 332` o) et `yw_lg_en.fa` (`189 018 504` o) — voir [docs/01-romfs-arc0.md](docs/01-romfs-arc0.md) et [docs/99-impasses.md](docs/99-impasses.md).
- **Pourquoi certaines pages portent-elles 🟡 au lieu de ✅ ?**
  Les pages qui contiennent au moins une balise `[à confirmer]` (par exemple les points nécessitant une trace dynamique Azahar ou une vraie sauvegarde) sont marquées 🟡 en toute transparence tant qu'elles ne sont pas intégralement prouvées.
- **Pourquoi aucune ROM ni aucun `.cfg.bin` n'est fourni ?**
  Par sécurité et légalité ([LEGAL.md](LEGAL.md)). Tous les tests unitaires fonctionnent hors ligne sans fichier protégé, et `tests/test_repo_integrity.py` vérifie automatiquement l'absence de binaires interdits dans Git.

## Licence

- `docs/` et `data/` : [CC BY-NC-SA 4.0](LICENSE-docs.md)
- `tools/`, `tests/` et `rust/` : [MIT](LICENSE)

## Avertissement

Projet de recherche indépendant, sans affiliation avec Nintendo, Level-5 ou
leurs filiales. Aucun fichier du jeu n'est hébergé ni distribué ici : uniquement
des notes, des structures, des mesures et des scripts. Voir [LEGAL.md](LEGAL.md).
