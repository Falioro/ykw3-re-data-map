# ykw3-re-data-map

Cartographie technique (rétro-ingénierie) de **Yo-kai Watch 3** (Nintendo 3DS, Europe — `CTR-P-ALZP`, Title ID `00040000001D6800`).

> English: [README.md](README.md) · Avertissement légal : [LEGAL.md](LEGAL.md) · Contribuer : [CONTRIBUTING.md](CONTRIBUTING.md)

## Principes

- **Zéro matériel protégé** : aucune ROM, `.code`, `.fa`, `.cfg.bin`, `.xq`, sauvegarde ni clé n'est stockée ici ([LEGAL.md](LEGAL.md)).
- **Discipline de preuve** : chaque affirmation cite son offset fichier ou son adresse `.code`/RAM (`0x00100000..0x0097A00C`) vérifiée sur `CTR-P-ALZP`. Tout point nécessitant une trace dynamique ou un dump externe porte `[à confirmer]`.
- **98 tables `.cfg.bin` vérifiées** dans [`data/tables.json`](data/tables.json) (`count × stride == section_size`).
- **Python 3.10+ stdlib uniquement** : aucune dépendance externe pour `tools/` et `tests/`.

## Feuille de route (6 phases terminées)

| Phase | Contenu | Statut |
|---|---|---|
| Phase 1 | Socle technique : NCSD/NCCH, `.code` LZSS, RomFS `yw_a.fa`/`yw_lg_en.fa`, T2b `-0x0A`, `XQ32`/`XPCK`, AES-128 & PRNG | Validée |
| Phase 2 | Combat 3×3 : grille, pièges, formules `.code`, éléments, garde, IA, combats officiels | Validée |
| Phase 3 | Progression, recrutement, Blaster, Parfums, Âmes, Cercles, Mon Nyan, Auras, Médailles Rêve, Légendaires | Validée |
| Phase 4 | Mode Busters T : 97 missions, génération de donjons, armes/boucliers, Clu-T-facts | Validée |
| Phase 5 | Monde, cycles & mini-jeux : météo, Terreur, Nuit Zombie, insectes/pêche, Aspirateur, Tunnel sans fin, loterie, QR/MDP | Validée |
| Phase 6 | Catalogues vérifiés (effectifs & schémas), client Azahar GDB RSP & CI complète | Validée |

Voir [README.md](README.md) pour la table complète des 22 documents `docs/`.

## Vérification rapide

```powershell
python -W error::ResourceWarning -m unittest discover -s tests -v
python tools/validate.py --dir C:\chemin\vers\ykw3\work\extracted --strict
```
