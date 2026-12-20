# ykw3-re-data-map

[![Tests](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml/badge.svg)](https://github.com/Falioro/ykw3-re-data-map/actions/workflows/test.yml)
[![Release v0.8.0](https://img.shields.io/badge/release-v0.8.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-blue.svg)](https://www.python.org/)

[Français](README.fr.md) | [English](README.md) | [Changelog](CHANGELOG.md) | [Contribuer](CONTRIBUTING.md) | [Licence](LICENSE)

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
| 01 | [RomFS & ARC0](docs/01-romfs-arc0.md) | IVFC L3, `yw_a.fa` (`53 128` fichiers), `yw_lg_en.fa` (`9 010` fichiers), L5CC, CRC32 100 % | 🟡 |
| 02 | [CfgBin](docs/02-cfgbin.md) | Format `.cfg.bin` T2b-32 (drapeau CP932/UTF-8 `buf[-0x0A]`, `14 827` fichiers scannés, `0` erreur) | ✅ |
| 03 | [Tables](docs/03-tables.md) | `98` tables `.cfg.bin` validées dans `data/tables.json` (`count × stride == section_size`) | ✅ |
| 04 | [RAM & Sauvegarde](docs/04-ram-et-save.md) | `head.yw` (`420` o, **`YWCipher` déchiffré bit-à-bit**), `sys1.yw` (`188` o, `0xFFFE`), `game1.yw` (`113 856` o, nonce AES-128-CCM), vtable AES-128 `0x008D723C` | 🟡 |
| 05 | [Scripts `XQ32` & `XPCK`](docs/05-xq-et-conteneurs.md) | `XQ32` (`4 679` `.xq` : `func=24`, `jump=12`, `instr=12`, `arg=8`) & `XPCK` (`1 670` `.pck`, `17 295` `.xc`) | ✅ |
| 06 | [Grille de combat 3×3](docs/06-combat-grille-3x3.md) | Grille 3×3, `SKILL_TARGET_RANGE_INFO` (`74×24`), pièges `BTL_FIELD_EFF_INFO` (`48×92`), `BATTLE_COMMAND` (`669 == 669`), Blaster `.xq` | 🟡 |
| 07 | [Formules de combat & IA](docs/07-combat-formules-et-ia.md) | `110/227` hashes `battle_variable_config` dans `.text` (`0x0066F6C4`, `0x00675490`, `0x0068FC40`, `0x006906B0`, `0x00691CE0`, `0x006ADDF0`), IA (`107`), règles officielles (`134`) | 🟡 |
| 08 | [Aléa (PRNG)](docs/08-rng.md) | LCG (`0x0017DEE0` / `0x00912D74`), Xorshift128 global (`0x00123240` / `0x00930CF4`), instance (`0x00758D28`/`0x00758D7C`), MT19937 (`0x002B1AA0`) | 🟡 |
| 09 | [Stats, EXP & Âmes](docs/09-stats-exp-et-ames.md) | `CHARA_BASE` (`951`), `CHARA_PARAM` (`1 156`), évolutions (`39`), fusions (`111`), Gemmes d'Âme (`707`), Cercles (`30`) | 🟡 |
| 10 | [Recrutement & Originyan](docs/10-recrutement-et-originyan.md) | `CHARA_FRIEND_RATE_INFO` (`10`), Blaster, consommables/parfums (`365`), Mon Nyan (`avatar_*`), Auras (`97`), Médailles Rêve (`187`) | 🟡 |
| 11 | [Bingo-kai & Légendaires](docs/11-bingo-kai-et-legendaires.md) | `legend_config` (`8`), `5` machines (`72` Granval + `72` BBQ + `3` spéciaux), `field[4..7]` → `270` pools | ✅ |
| 12 | [Busters T : donjons](docs/12-busters-t-donjons.md) | `97` missions, `14` ruines, `48` donjons, `504` objets, `107` pièges, `223/255` hashes `hackslash_variable_config` dans `.text` (`0x00446000..0x004FD7FF`) | 🟡 |
| 13 | [Busters T : progression](docs/13-busters-t-progression.md) | `45` armes/boucliers BT (`ITEM_HACKSLASH_EQUIPMENT`), `59` objets BT, Clu-T-facts (`thunt_menu`), `820` commandes, `1 403` techniques, `348` talents | ✅ |
| 14 | [Protagonistes, Météo & Nuits](docs/14-protagonistes-horloge-meteo.md) | Nathan/Ariane (`phs/*`), `weather_schedule` (`72`), `weather_forecast` (`91`), Terreur (`262` fichiers), Nuit Zombie (`468` fichiers) | 🟡 |
| 15 | [Quêtes, Monde & Spots](docs/15-quetes-monde-et-spots.md) | `141` quêtes, `25` mystères, `58` recherchés, `795` cartes, `207` habitats, `349` rencontres, `242` insectes/poissons (`121×2`), `75` trophées | ✅ |
| 16 | [Mini-jeux & Codes](docs/16-mini-jeux-et-codes.md) | Aspirateur, Tunnel sans fin (`97`), rythme (`34`), loterie (`132`), grattage (`270`), robots, Pierrot, QR (`2 228 + 256`), mots de passe (`59`) | 🟡 |
| 17 | [Méthodologie RE](docs/17-methodologie-re.md) | Procédure complète : `lzss`/`arc0`/`cfgbin`/`xq`, Rizin `0.9.1`, corrélation CRC-32 `.text`, Azahar GDB (`-g 24689`) | ✅ |
| 18 | [Catalogue Yo-kai & Boss](docs/18-catalogue-yokai-et-boss.md) | Effectifs & schémas vérifiés : `CHARA_BASE` (`951`), `CHARA_PARAM` (`1 156`), `BOSS_PARTS` (`311`), Médaillier (`698`), `SKILL_CONFIG` (`2 497`) | ✅ |
| 19 | [Catalogue Objets & Âmes](docs/19-catalogue-objets-et-ames.md) | Répartition exacte des `1 872` objets (`== item_text_en NOUN_INFO`) : Âmes, Consommables, Créatures, Équipements, Busters T | ✅ |
| 20 | [Catalogue Boutiques & Fusions](docs/20-catalogue-boutiques-fusions.md) | Effectifs vérifiés : `84 == 84` boutiques, `another_shop` (`155`), `purchase_campaign` (`208`), `combine_config` (`111`), Friendbook (`75`) | ✅ |
| 21 | [Différences EN vs FR](docs/21-differences-en-fr.md) | `CTR-P-ALZP` (`001D6800`) vs `CTR-P-ALZF` (`001D6900`) : `yw_a.fa` identique bit-à-bit, `93` o de diff `.code`, `3 032` assets localisés | ✅ |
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
| `tools/yw_save.py` | **`YWCipher` bit-à-bit** (`head.yw` déchiffré/re-chiffré vérifié), AES-128 pur stdlib (FIPS 197) et CRC-32 IEEE |
| `tools/capsule.py` | Inspecter les machines Crank-a-kai, tables de lots, taux et tirages pondérés |
| `tools/battle_calc.py` | Modificateurs dégâts/précision 3×3 et parseurs `BTL_TURN_WAIT_TIME_INFO` / `BTL_FIELD_EFF_INFO` / `VALUE_INFO` |
| `tools/yokai.py` | Résumer bases/params Yo-kai, évolutions, amitié, légendaires, cercles et auras |
| `tools/busters_t.py` | Résumer missions Busters T (`97`), ruines (`14`), donjons (`48`), pièges, boss, équipements et variables |
| `tools/world_events.py` | Résumer cartes (`795`), quêtes (`141`), créatures (`242`), trophées (`75`) et météo |
| `tools/minigames.py` | Résumer Tunnel sans fin (`97`), mini-jeux musicaux (`34`), loterie, grattage, QR (`2 228 + 256`) et mots de passe (`59`) |
| `tools/items_shops.py` | Résumer les `1 872` objets, `111` fusions, `84` boutiques et le Médaillier |
| `tools/azahar_gdb.py` | Client TCP GDB RSP minimal (stdlib) pour lire la RAM/PRNG en direct sur Azahar (`-g 24689`) |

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
- `tools/` et `tests/` : [MIT](LICENSE)

## Avertissement

Projet de recherche indépendant, sans affiliation avec Nintendo, Level-5 ou
leurs filiales. Aucun fichier du jeu n'est hébergé ni distribué ici : uniquement
des notes, des structures, des mesures et des scripts. Voir [LEGAL.md](LEGAL.md).
