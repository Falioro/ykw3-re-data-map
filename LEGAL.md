# Avertissement légal

## Absence d'affiliation

Ce projet est un travail de recherche indépendant (reverse engineering,
datamining et documentation). Il n'est en aucun cas affilié, associé, autorisé,
approuvé par Nintendo, Level-5 ou l'une de leurs filiales. Toutes les marques,
logos et noms de jeux cités appartiennent à leurs propriétaires respectifs.

## Ce que ce dépôt contient

Ce dépôt contient uniquement des créations originales : des notes d'analyse, de
la documentation technique (adresses, structures de données, cartographie des
mécanismes) et des scripts Python stdlib écrits par l'auteur. Les valeurs
numériques citées — offsets, tailles, compteurs, hashes, strides — sont des
**mesures**, pas des assets.

## Ce que ce dépôt ne contient pas

De façon explicite, et vérifiable par quiconque inspecte l'arborescence comme
l'historique :

- **aucun fichier du jeu** : ni ROM (`.3ds`, `.cia`, `.cxi`), ni `.code`, ni
  `.cfg.bin` extrait, ni archive `yw_a.fa` / `yw_lg_en.fa`, ni script `.xq`, ni
  modèle, texture, son ou vidéo ;
- **aucune sauvegarde** : ni `head.yw`, ni `game1.yw`, ni dump de mémoire ;
- **aucune clé** : ni `boot9.bin`, ni `movable.sed`, ni clé de chiffrement, ni
  aucun secret de console ;
- **aucun outil de contournement** : rien qui permette de casser une signature
  ou de neutraliser une mesure technique de protection ;
- **aucune table complète extraite** : les pages documentent les **schémas**,
  compteurs et invariants, pas des dumps intégraux de textes ou d'assets ;
- **aucun code décompilé recopié** : les scripts sont écrits à partir des
  formats observés, pas extraits du binaire.

Le fichier `.gitignore` bloque ces extensions et `tests/test_repo_integrity.py`
vérifie automatiquement l'absence de fichiers interdits dans le dépôt.

## Aucune distribution de matériel protégé

Ce dépôt ne fournit ni n'héberge aucun moyen d'obtenir une copie du jeu. Pour
reproduire les vérifications, vous devez disposer de votre propre dump, réalisé
à partir d'un exemplaire que vous possédez légalement.

## Usage éducatif et préservation

Ce travail est réalisé dans un but éducatif, de recherche et de préservation du
savoir. Le partage de ces connaissances est destiné à aider la communauté des
moddeurs et des chercheurs.
