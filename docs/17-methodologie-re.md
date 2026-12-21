# 17 — Méthodologie de rétro-ingénierie (`CTR-P-ALZP`)

## 1. Chaîne d'outillage utilisée

- **Extraction `.3ds` & vérification `.code`** : [`tools/lzss.py`](../tools/lzss.py), contre-vérifié octet pour octet avec `ctrtool.exe` v1.3.0 (`0` octet d'écart, SHA-256 `DA2C294E22EC692306C1C5837FB019520BF9202163A75D4EC4B96B011083D8B0`).
- **Désassemblage ARM32 (`0x00100000`)** : `rizin` 0.9.1 (`-n -q -a arm -b 32 -m 0x00100000`).
- **Cartographie automatique des constantes** : corrélation directe des empreintes CRC-32 de `battle_variable_config_0.01.cfg.bin` (`110/227` dans `.text`) et `hackslash_variable_config.cfg.bin` (`223/255` dans `.text`).
- **Inspection dynamique optionnelle** : Azahar avec stub GDB (`-g 24689`) via [`tools/azahar_gdb.py`](../tools/azahar_gdb.py) (client RSP TCP pur stdlib).
- **Comparaison multi-ROMs & passe REA v7.2.0** : [`tools/rom_diff.py`](../tools/rom_diff.py) automatise l'inspection NCSD/NCCH/ExHeader/ExeFS/SMDH/RomFS/`ARC0`, le diff `.code` (avec caviardage `--redact`) et la vérification locale de `data/addresses.yml` ; le serveur MCP `rea_rea` (`inspect_byte_entropy`, `inspect_file_strings`, `inspect_artifact`, `cluster_artifacts`, `compare_artifacts`) documente les empreintes et clusters inter-SKUs dans [22-comparaison-roms-multi-regions.md](22-comparaison-roms-multi-regions.md) et [`data/skus.json`](../data/skus.json).

## 2. Reproductibilité & hygiène

```powershell
# Tests unitaires autonomes (CI GitHub Actions, 0 fichier du jeu requis)
python -W error::ResourceWarning -m unittest discover -s tests -v

# Validation complète de data/tables.json sur votre dump extrait
python tools/validate.py --dir C:\chemin\vers\ykw3\work\extracted --strict
```

Toutes les tables de [`data/tables.json`](../data/tables.json) vérifient `count × stride == section_size` et chaque adresse de [`data/addresses.yml`](../data/addresses.yml) reste dans la plage `.code`/`.ro`/`.data`/`.bss` (`0x00100000..0x0097A00C`).
