# Contribuer / Contributing

Merci de vouloir contribuer à **ykw3-re-data-map**.
Toute contribution doit respecter les règles ci-dessous (voir aussi [LEGAL.md](LEGAL.md)).

## 1. Discipline de preuve (zéro invention)

- Chaque affirmation technique doit citer son **offset fichier** (hex) ou son **adresse `.code`/RAM** exacte (`0x00100000..0x0097A00C`) et la méthode de vérification (Python, Rizin, Ghidra headless, ou session dynamique Azahar).
- Toute table binaire doit vérifier arithmétiquement **`nombre × pas == taille de section`** et être déclarée dans [`data/tables.json`](data/tables.json).
- Toute hypothèse non encore démontrée doit porter explicitement la balise **`[à confirmer]`**.
- Toute hypothèse testée et réfutée doit être consignée dans [`docs/99-impasses.md`](docs/99-impasses.md) avec la preuve qui l'a invalidée.
- Ne jamais recopier une adresse, un offset de sauvegarde ou une constante de formule depuis YKW1 ou YKW2 sans preuve directe sur YKW3 (`CTR-P-ALZP`).

## 2. Hygiène légale ([LEGAL.md](LEGAL.md))

Ne commitez **jamais** :
- de ROM (`.3ds`, `.cia`, `.cxi`, `.ncch`, `.ncsd`, `.7z`) ni binaire `.code` ;
- d'archives (`.fa`), de tables (`.cfg.bin`), de scripts (`.xq`) ni d'assets du jeu ;
- de sauvegardes (`.yw`, `.sav`) ni de dumps RAM ;
- de clés de chiffrement, projets Ghidra (`.gpr`/`.rep/`) ou code décompilé recopié tel quel.

## 3. Outils Python & Tests

- Les scripts de `tools/` doivent utiliser **exclusivement la bibliothèque standard Python 3.10+** (aucune dépendance externe).
- Chaque script doit être couvert par des tests `unittest` autonomes dans `tests/` utilisant des données binaires synthétiques en mémoire (les tests réels sont optionnels via `YKW3_ROM_PATH`, `YKW3_WORK_DIR`, `YKW3_DIR`).
- Avant toute Pull Request :

```powershell
# Tests autonomes + intégrité du dépôt (0 warning)
python -W error::ResourceWarning -m unittest discover -s tests -v

# Validation stricte sur votre propre dump extrait
python tools/validate.py --dir C:\chemin\vers\ykw3\work\extracted --strict
```
